from pathlib import Path

import pytest
from support import ARCHIVE, FakeContainerEngine, files_in, make_crate, write_rust

from ocs.build import BuildError, Project, build_component, load_project, prepare_context
from ocs.cli import main
from ocs.containerengine import EngineError


def test_context_contents(root: Path, tmp_path: Path) -> None:
    minizinc: Path = root / "components/minizinc"
    (minizinc / "NOTICE").write_text("Thanks.\n")
    (minizinc / "Containerfile~").write_text("old")
    dest: Path = tmp_path / "context"
    prepare_context(load_project(root), "minizinc", dest)
    assert files_in(dest) == [
        "Containerfile",
        "NOTICE",
        "component.toml",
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
    tag: str = build_component(project, "minizinc", engine)
    assert engine.built == []
    assert tag.endswith(project.keys["minizinc"][:16])


def test_pulled_image_is_not_built(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(registry=["minizinc"])
    build_component(load_project(root), "minizinc", engine)
    assert engine.built == []


def test_needs_are_built_first(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    build_component(load_project(root), "minizinc", engine)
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
        build_component(load_project(root), "minizinc", engine)
    assert engine.built == ["cbc"]


def test_only_missing_needs_are_built(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(registry=["cbc"])
    build_component(load_project(root), "minizinc", engine)
    assert engine.built == ["minizinc"]


def test_contexts_are_removed_after_the_build(root: Path) -> None:
    build_component(load_project(root), "minizinc", FakeContainerEngine())
    assert files_in(root / ".ocs" / "work") == []


def test_nothing_is_pushed_by_default(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    build_component(load_project(root), "minizinc", engine)
    assert engine.pushed == []


def test_push_publishes_what_was_built(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    build_component(load_project(root), "minizinc", engine, push=True)
    assert engine.pushed == ["cbc", "minizinc"]


def test_push_publishes_an_image_that_was_built_earlier(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    build_component(load_project(root), "cbc", engine, push=True)
    assert (engine.built, engine.pushed) == ([], ["cbc"])


def test_push_never_replaces_a_published_image(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"], registry=["cbc"])
    build_component(load_project(root), "cbc", engine, push=True)
    assert (engine.built, engine.pushed) == ([], [])


def test_push_stops_when_the_registry_does_not_answer(root: Path) -> None:
    # The image may be published already, and a second build of it need not be identical.
    engine: FakeContainerEngine = FakeContainerEngine(local=["cbc"])
    engine.registry_answers = False
    with pytest.raises(EngineError, match="503"):
        build_component(load_project(root), "cbc", engine, push=True)
    assert engine.pushed == []


def test_build_works_without_the_registry(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    engine: FakeContainerEngine = FakeContainerEngine()
    engine.registry_answers = False
    build_component(load_project(root), "minizinc", engine)
    assert engine.built == ["cbc", "minizinc"]
    assert "503" in capsys.readouterr().err


def test_push_refuses_unlicensed_component(root: Path) -> None:
    engine: FakeContainerEngine = FakeContainerEngine(local=["bad"])
    with pytest.raises(BuildError, match="AGPL-3.0-only"):
        build_component(load_project(root), "bad", engine, push=True)
    assert engine.pushed == []


def test_push_refuses_component_that_contains_an_unlicensed_one(root: Path) -> None:
    path: Path = root / "components/minizinc/component.toml"
    path.write_text(path.read_text().replace('["cbc"]', '["bad"]'))
    engine: FakeContainerEngine = FakeContainerEngine(local=["minizinc"])
    with pytest.raises(BuildError, match="AGPL-3.0-only"):
        build_component(load_project(root), "minizinc", engine, push=True)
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
    assert sorted(engine.built) == ["bad", "cbc", "minizinc"]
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
    prepare_context(load_project(root), "rusty", dest)
    assert {
        "vendor/alpha-1.0.0/.cargo-checksum.json",
        "licenses/rusty/CRATES",
        "licenses/rusty/crates/alpha-1.0.0/LICENSE",
    } <= set(files_in(dest))


def test_contained_rust_component_keeps_its_crate_notices(root: Path, tmp_path: Path) -> None:
    add_rust(root)
    path: Path = root / "components/minizinc/component.toml"
    path.write_text(path.read_text().replace('["cbc"]', '["rusty"]'))
    dest: Path = tmp_path / "context"
    prepare_context(load_project(root), "minizinc", dest)
    assert "licenses/minizinc/contains/rusty/CRATES" in files_in(dest)


def test_build_stops_before_the_container(root: Path) -> None:
    add_rust(root, license="GPL-3.0-only")
    engine: FakeContainerEngine = FakeContainerEngine()
    with pytest.raises(BuildError, match="crate alpha-1.0.0 has licence GPL-3.0-only"):
        build_component(load_project(root), "rusty", engine)
    assert engine.built == []


def test_push_refuses_a_forbidden_crate(root: Path) -> None:
    add_rust(root, license="GPL-3.0-only")
    engine: FakeContainerEngine = FakeContainerEngine(local=["rusty"])
    with pytest.raises(BuildError, match="GPL-3.0-only"):
        build_component(load_project(root), "rusty", engine, push=True)
    assert engine.pushed == []
