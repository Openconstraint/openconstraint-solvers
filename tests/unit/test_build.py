from pathlib import Path
from typing import NoReturn

import pytest
from support import ARCHIVE, FakeContainerEngine, add_rust

from ocs.build import Build
from ocs.cli import main
from ocs.internal.project import BuildError, Project, load_project


def test_context_contents(root: Path) -> None:
    minizinc: Path = root / "components/minizinc"
    (minizinc / "NOTICE").write_text("Thanks.\n")
    (minizinc / "Containerfile~").write_text("old")
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    Build(load_project(root), engine).build_component("minizinc")
    files: dict[str, bytes] = engine.contexts["minizinc"]
    assert sorted(files) == [
        "Containerfile",
        "NOTICE",
        "deps/cbc/lib/libcbc.a",
        "licenses/minizinc/NOTICE",
        "licenses/minizinc/SOURCE",
        "licenses/minizinc/contains/cbc/SOURCE",
        "licenses/minizinc/contains/cbc/demo/LICENSE",
        "licenses/minizinc/demo/LICENSE",
        "sources/demo.tar.gz",
    ]
    assert files["sources/demo.tar.gz"] == ARCHIVE


def test_existing_image_is_not_built(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["minizinc"])
    project: Project = load_project(root)
    build: Build = Build(project, engine)
    tag: str = build.build_component("minizinc")
    assert not build.checked
    assert engine.built == []
    assert tag.endswith(project.keys["minizinc"][:16])


def test_pulled_image_is_not_built(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(registry=["minizinc"])
    Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == []
    assert engine.pulls == ["minizinc"]


def test_rebuild_skips_both_caches_in_dependency_order(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"], registry=["minizinc"])
    monkeypatch.setattr("ocs.build.ContainerEngine", lambda name: engine)
    assert main(["build", "minizinc", "cbc", "cbc", "--rebuild"]) == 0
    assert engine.pulls == []
    assert engine.built == engine.uncached == ["cbc", "minizinc"]
    assert "deps/cbc/lib/libcbc.a" in engine.contexts["minizinc"]
    assert main(["build", "minizinc"]) == 0
    assert engine.built == ["cbc", "minizinc"]


def test_rebuild_reuses_unselected_dependencies(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(registry=["cbc", "minizinc"])
    monkeypatch.setattr("ocs.build.ContainerEngine", lambda name: engine)
    assert main(["build", "minizinc", "--rebuild"]) == 0
    assert engine.pulls == ["cbc"]
    assert engine.built == engine.uncached == ["minizinc"]


def test_rebuild_without_names_selects_every_component(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=load_project(root).components)
    monkeypatch.setattr("ocs.build.ContainerEngine", lambda name: engine)
    assert main(["build", "--rebuild"]) == 0
    assert sorted(engine.uncached) == ["alpha", "cbc", "minizinc"]
    assert engine.uncached == engine.built


def test_build_has_no_push_option() -> None:
    error: pytest.ExceptionInfo[SystemExit]
    with pytest.raises(SystemExit) as error:
        main(["build", "--push"])
    assert error.value.code == 2


def test_needs_are_built_first(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == ["cbc", "minizinc"]
    assert "deps/cbc/lib/libcbc.a" in engine.contexts["minizinc"]
    assert engine.build_args["minizinc"] is not None
    assert engine.build_args["minizinc"]["BUILD_IMAGE"].startswith("quay.io/example/build@sha256:")
    assert int(engine.build_args["minizinc"]["JOBS"]) >= 1


@pytest.mark.parametrize(
    "path", ["deps/cbc/lib/libcbc.a", "deps/cbc/extra", "deps/other", "deps", "vendor/x/Cargo.toml"]
)
def test_component_files_cannot_be_under_deps_or_vendor(root: Path, path: str) -> None:
    # What a component needs and its crates are put there, and its own files would be mixed in.
    file: Path = root / "components/minizinc" / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("mine")
    engine: FakeContainerEngine = FakeContainerEngine()
    with pytest.raises(BuildError, match=f"minizinc: {path} .*reserved"):
        Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == ["cbc"]
    assert not list((root / ".ocs/work").iterdir())


def test_only_missing_needs_are_built(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(registry=["cbc"])
    Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == ["minizinc"]


def test_contexts_are_removed_after_the_build(root: Path) -> None:
    Build(load_project(root), FakeContainerEngine()).build_component("minizinc")
    assert not list((root / ".ocs/work").iterdir())


def test_build_requires_the_expected_output_tag(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    monkeypatch.setattr(engine, "exists", lambda tag: False)
    build: Build = Build(load_project(root), engine)
    with pytest.raises(BuildError, match="alpha.*no local image"):
        build.build_component("alpha")
    assert not build.ready
    assert not list((root / ".ocs/work").iterdir())


def test_nothing_is_pushed_by_default(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    Build(load_project(root), engine).build_component("minizinc")
    assert engine.pushed == []


def test_build_works_without_the_registry(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    engine.registry_answers = False
    Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == ["cbc", "minizinc"]
    assert "503" in capsys.readouterr().err


def test_rebuild_refuses_unlicensed_component(root: Path) -> None:
    path: Path = root / "components/alpha/component.toml"
    path.write_text(path.read_text().replace("MIT", "AGPL-3.0-only"))
    engine: FakeContainerEngine = FakeContainerEngine(local=["alpha"])
    with pytest.raises(BuildError, match="AGPL-3.0-only"):
        Build(load_project(root), engine).build_component("alpha", rebuild=True)
    assert engine.built == []


def test_missing_licence_stops_the_build_before_dependencies(root: Path) -> None:
    lock: Path = root / "components/minizinc/sources.lock.toml"
    lock.write_text(lock.read_text().replace("LICENSE", "MISSING"))
    engine: FakeContainerEngine = FakeContainerEngine()
    with pytest.raises(BuildError, match="MISSING.*not in the archive"):
        Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == []


def test_build_command(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    monkeypatch.setattr("ocs.build.ContainerEngine", lambda name: engine)
    assert main(["build", "minizinc", "--engine", "podman"]) == 0
    assert engine.built == ["minizinc"]
    engine.local.clear()
    engine.built.clear()
    assert main(["build"]) == 0
    assert sorted(engine.built) == ["alpha", "cbc", "minizinc"]


def test_unknown_component_fails_before_the_engine(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def forbid_engine(name: str) -> NoReturn:
        raise AssertionError(f"engine {name!r} must not be instantiated")

    monkeypatch.setattr("ocs.build.ContainerEngine", forbid_engine)
    assert main(["build", "gecoed"]) == 1
    assert "gecoed" in capsys.readouterr().err


def test_context_has_the_crates_and_their_notices(root: Path) -> None:
    add_rust(root)
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    Build(load_project(root), engine).build_component("rusty")
    files: dict[str, bytes] = engine.contexts["rusty"]
    assert {
        "vendor/alpha-1.0.0/.cargo-checksum.json",
        "licenses/rusty/CRATES",
        "licenses/rusty/crates/alpha-1.0.0/LICENSE",
    } <= files.keys()


def test_contained_rust_component_keeps_its_crate_notices(root: Path) -> None:
    add_rust(root)
    path: Path = root / "components/cbc/component.toml"
    path.write_text('needs = ["rusty"]\n' + path.read_text())
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    Build(load_project(root), engine).build_component("minizinc")
    files: dict[str, bytes] = engine.contexts["minizinc"]
    assert files["licenses/minizinc/contains/rusty/CRATES"].decode() == "alpha 1.0.0 MIT\n"
    assert "licenses/minizinc/contains/rusty/crates/alpha-1.0.0/LICENSE" in files
    assert "Rust crates" in files["licenses/minizinc/contains/rusty/SOURCE"].decode()
    assert "Rust crates" not in files["licenses/minizinc/SOURCE"].decode()
    assert not any(file.startswith("vendor/") for file in files)


def test_build_stops_before_the_container(root: Path) -> None:
    add_rust(root, license="GPL-3.0-only")
    path: Path = root / "components/rusty/component.toml"
    path.write_text('needs = ["cbc"]\n' + path.read_text())
    engine: FakeContainerEngine = FakeContainerEngine()
    with pytest.raises(BuildError, match="crate alpha-1.0.0 has licence GPL-3.0-only"):
        Build(load_project(root), engine).build_component("rusty")
    assert engine.built == []
