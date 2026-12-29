from pathlib import Path

import pytest
from support import ARCHIVE, LICENSE, FakeContainerEngine, files_in, make_crate, sha256, write_rust

from ocs.build import Build, BuildError, Project, load_project, prepare_context
from ocs.cli import main
from ocs.containerengine import EngineError


def test_context_contents(root: Path, tmp_path: Path) -> None:
    minizinc: Path = root / "components/minizinc"
    (minizinc / "NOTICE").write_text("Thanks.\n")
    (minizinc / "Containerfile~").write_text("old")
    dest: Path = tmp_path / "context"
    build: Build = Build(load_project(root), FakeContainerEngine())
    prepare_context("minizinc", build.verify_inputs("minizinc"), dest)
    assert files_in(dest) == [
        "Containerfile",
        "NOTICE",
        "licenses/minizinc/NOTICE",
        "licenses/minizinc/SOURCE",
        "licenses/minizinc/contains/cbc/SOURCE",
        "licenses/minizinc/contains/cbc/demo/LICENSE",
        "licenses/minizinc/demo/LICENSE",
        "sources/demo.tar.gz",
    ]
    assert (dest / "sources/demo.tar.gz").read_bytes() == ARCHIVE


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
    monkeypatch.setattr("ocs.cli.ContainerEngine", lambda name: engine)
    assert main(["build", "minizinc", "cbc", "cbc", "--rebuild"]) == 0
    assert engine.pulls == []
    assert engine.built == engine.uncached == ["cbc", "minizinc"]
    assert "deps/cbc/lib/libcbc.a" in engine.contexts["minizinc"]
    assert main(["build", "minizinc"]) == 0
    assert engine.built == ["cbc", "minizinc"]


def test_rebuild_reuses_unselected_dependencies(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(registry=["cbc", "minizinc"])
    Build(load_project(root), engine).build_component("minizinc", rebuild=True)
    assert engine.pulls == ["cbc"]
    assert engine.built == engine.uncached == ["minizinc"]


def test_rebuild_without_names_selects_every_component(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=load_project(root).components)
    monkeypatch.setattr("ocs.cli.ContainerEngine", lambda name: engine)
    assert main(["build", "--rebuild"]) == 0
    assert sorted(engine.uncached) == ["alpha", "cbc", "minizinc"]
    assert engine.uncached == engine.built


def test_rebuild_cannot_publish() -> None:
    with pytest.raises(SystemExit) as error:
        main(["build", "--rebuild", "--push"])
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


def test_only_missing_needs_are_built(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(registry=["cbc"])
    Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == ["minizinc"]


def test_contexts_are_removed_after_the_build(root: Path) -> None:
    Build(load_project(root), FakeContainerEngine()).build_component("minizinc")
    assert files_in(root / ".ocs" / "work") == []


def test_nothing_is_pushed_by_default(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    Build(load_project(root), engine).build_component("minizinc")
    assert engine.pushed == []


def test_push_publishes_what_was_built(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    Build(load_project(root), engine, push=True).build_component("minizinc")
    assert engine.pushed == ["cbc", "minizinc"]


def test_push_publishes_an_image_that_was_built_earlier(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    Build(load_project(root), engine, push=True).build_component("cbc")
    assert (engine.built, engine.pushed) == ([], ["cbc"])


def test_push_never_replaces_a_published_image(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"], registry=["cbc"])
    Build(load_project(root), engine, push=True).build_component("cbc")
    assert (engine.built, engine.pushed) == ([], [])


def test_push_stops_when_the_registry_does_not_answer(root: Path) -> None:
    # The image may be published already, and a second build of it need not be identical.
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    engine.registry_answers = False
    with pytest.raises(EngineError, match="503"):
        Build(load_project(root), engine, push=True).build_component("cbc")
    assert engine.pushed == []


def test_build_works_without_the_registry(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    engine.registry_answers = False
    Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == ["cbc", "minizinc"]
    assert "503" in capsys.readouterr().err


@pytest.fixture
def unlicensed(root: Path) -> Path:
    manifest_path: Path = root / "components/alpha/component.toml"
    manifest_path.write_text(manifest_path.read_text().replace("MIT", "AGPL-3.0-only"))
    return root


def test_push_refuses_unlicensed_component(unlicensed: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["alpha"])
    with pytest.raises(BuildError, match="AGPL-3.0-only"):
        Build(load_project(unlicensed), engine, push=True).build_component("alpha")
    assert engine.pushed == []


def test_rebuild_refuses_unlicensed_component(unlicensed: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["alpha"])
    with pytest.raises(BuildError, match="AGPL-3.0-only"):
        Build(load_project(unlicensed), engine).build_component("alpha", rebuild=True)
    assert engine.built == []


def test_push_checks_dependency_licence_hash_even_for_local_images(root: Path) -> None:
    lock: Path = root / "components/cbc/sources.lock.toml"
    lock.write_text(lock.read_text().replace(sha256(LICENSE), "0" * 64))
    engine: FakeContainerEngine = FakeContainerEngine(local=["minizinc", "cbc"])
    with pytest.raises(BuildError, match="cbc: licence file LICENSE.*has changed"):
        Build(load_project(root), engine, push=True).build_component("minizinc")
    assert engine.built == engine.pulls == engine.pushed == []


def test_missing_licence_stops_the_build_before_dependencies(root: Path) -> None:
    lock: Path = root / "components/minizinc/sources.lock.toml"
    lock.write_text(lock.read_text().replace("LICENSE", "MISSING"))
    engine: FakeContainerEngine = FakeContainerEngine()
    with pytest.raises(BuildError, match="MISSING.*not in the archive"):
        Build(load_project(root), engine).build_component("minizinc")
    assert engine.built == []


def test_push_refuses_component_that_contains_an_unlicensed_one(unlicensed: Path) -> None:
    path: Path = unlicensed / "components/minizinc/component.toml"
    path.write_text(path.read_text().replace('["cbc"]', '["alpha"]'))
    engine: FakeContainerEngine = FakeContainerEngine(local=["minizinc"])
    with pytest.raises(BuildError, match="AGPL-3.0-only"):
        Build(load_project(unlicensed), engine, push=True).build_component("minizinc")
    assert engine.pushed == []


def test_build_command(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    monkeypatch.setattr("ocs.cli.ContainerEngine", lambda name: engine)
    assert main(["build", "minizinc", "--engine", "podman"]) == 0
    assert engine.built == ["minizinc"]
    engine.local.clear()
    engine.built.clear()
    assert main(["build"]) == 0
    assert sorted(engine.built) == ["alpha", "cbc", "minizinc"]
    assert main(["build", "gecoed"]) == 1
    assert "gecoed" in capsys.readouterr().err


def add_rust(root: Path, license: str = "MIT") -> None:
    """A component "rusty" with one crate, "alpha"."""
    cache: Path = root / ".ocs" / "sources"
    path: Path = write_rust(
        root / "components",
        cache,
        {"alpha": make_crate("alpha", license=license)},
        directory="rusty",
    )
    (path / "Containerfile").write_text("FROM scratch\n")


def test_context_has_the_crates_and_their_notices(root: Path, tmp_path: Path) -> None:
    add_rust(root)
    dest: Path = tmp_path / "context"
    build: Build = Build(load_project(root), FakeContainerEngine())
    prepare_context("rusty", build.verify_inputs("rusty"), dest)
    assert {
        "vendor/alpha-1.0.0/.cargo-checksum.json",
        "licenses/rusty/CRATES",
        "licenses/rusty/crates/alpha-1.0.0/LICENSE",
    } <= set(files_in(dest))


def test_contained_rust_component_keeps_its_crate_notices(root: Path, tmp_path: Path) -> None:
    add_rust(root)
    path: Path = root / "components/cbc/component.toml"
    path.write_text('needs = ["rusty"]\n' + path.read_text())
    dest: Path = tmp_path / "context"
    build: Build = Build(load_project(root), FakeContainerEngine())
    prepare_context("minizinc", build.verify_inputs("minizinc"), dest)
    licenses: Path = dest / "licenses/minizinc"
    assert (licenses / "contains/rusty/CRATES").read_text() == "alpha 1.0.0 MIT\n"
    assert (licenses / "contains/rusty/crates/alpha-1.0.0/LICENSE").is_file()
    assert "Rust crates" in (licenses / "contains/rusty/SOURCE").read_text()
    assert "Rust crates" not in (licenses / "SOURCE").read_text()
    assert not (dest / "vendor").exists()


def test_build_stops_before_the_container(root: Path) -> None:
    add_rust(root, license="GPL-3.0-only")
    path: Path = root / "components/rusty/component.toml"
    path.write_text('needs = ["cbc"]\n' + path.read_text())
    engine: FakeContainerEngine = FakeContainerEngine()
    with pytest.raises(BuildError, match="crate alpha-1.0.0 has licence GPL-3.0-only"):
        Build(load_project(root), engine).build_component("rusty")
    assert engine.built == []


def test_push_refuses_a_forbidden_crate(root: Path) -> None:
    add_rust(root, license="GPL-3.0-only")
    engine: FakeContainerEngine = FakeContainerEngine(local=["rusty"])
    with pytest.raises(BuildError, match="GPL-3.0-only"):
        Build(load_project(root), engine, push=True).build_component("rusty")
    assert engine.pushed == []
