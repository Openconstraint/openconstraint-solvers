import hashlib
import io
import tarfile
from pathlib import Path

import pytest
from support import write, write_toolchain

from ocs.build import BuildError, build_component, load_project, prepare_context
from ocs.cli import main

LICENSE = b"Do what you like.\n"


def make_archive() -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        info = tarfile.TarInfo("demo-1.2.3/LICENSE")
        info.size = len(LICENSE)
        tar.addfile(info, io.BytesIO(LICENSE))
    return buffer.getvalue()


ARCHIVE = make_archive()


def files_in(directory: Path) -> list[str]:
    return sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file())


class FakeEngine:
    """An engine whose images are entries in `local` and `registry`."""

    name = "podman"

    def __init__(self, local=(), registry=()):
        self.local = {self._name(tag) for tag in local}
        self.registry = {self._name(tag) for tag in registry}
        self.built: list[str] = []
        self.pushed: list[str] = []
        self.contexts: dict[str, list[str]] = {}
        self.build_args: dict[str, dict] = {}

    @staticmethod
    def _name(tag: str) -> str:
        return tag.rpartition("/")[2].partition(":")[0]

    def verify(self):
        pass

    def exists(self, tag):
        return self._name(tag) in self.local

    def pull(self, tag):
        if self._name(tag) not in self.registry:
            return False
        self.local.add(self._name(tag))
        return True

    def build(self, context, tag, *, target=None, build_args=None):
        name = self._name(tag)
        self.built.append(name)
        self.contexts[name] = files_in(context)
        self.build_args[name] = build_args
        self.local.add(name)

    def push(self, tag):
        self.pushed.append(self._name(tag))

    def export(self, tag, path, dest):
        assert self.exists(tag) and path == "/dev-files"
        (dest / "lib").mkdir(parents=True)
        (dest / "lib" / f"lib{self._name(tag)}.a").write_text("x")


@pytest.fixture
def root(tmp_path, monkeypatch):
    """cbc, minizinc (needs cbc) and an AGPL component. The source is already in the cache."""
    write_toolchain(tmp_path)
    digest = hashlib.sha256(ARCHIVE).hexdigest()
    pins = {"sha256": digest, "license_files": {"LICENSE": hashlib.sha256(LICENSE).hexdigest()}}
    components = tmp_path / "components"
    write(components, "cbc", **pins)
    write(components, "minizinc", needs=["cbc"], solver=False, **pins)
    write(components, "bad", licenses=["AGPL-3.0-only"], **pins)
    for path in components.iterdir():
        (path / "Containerfile").write_text("FROM scratch\n")
    cache = tmp_path / ".ocs" / "sources"
    cache.mkdir(parents=True)
    (cache / digest).write_bytes(ARCHIVE)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_context_contents(root, tmp_path):
    minizinc = root / "components/minizinc"
    (minizinc / "NOTICE").write_text("Thanks.\n")
    (minizinc / "Containerfile~").write_text("old")
    libraries = tmp_path / "cbc-files"
    (libraries / "lib").mkdir(parents=True)
    (libraries / "lib/libcbc.a").write_text("x")
    dest = tmp_path / "context"
    prepare_context(load_project(root), "minizinc", {"cbc": libraries}, dest)
    assert files_in(dest) == [
        "Containerfile",
        "NOTICE",
        "component.toml",
        "deps/cbc/lib/libcbc.a",
        "licenses/minizinc/NOTICE",
        "licenses/minizinc/demo/LICENSE",
        "sources/demo.tar.gz",
    ]
    assert (dest / "sources/demo.tar.gz").read_bytes() == ARCHIVE


def test_existing_image_is_not_built(root):
    engine = FakeEngine(local=["minizinc"])
    project = load_project(root)
    tag = build_component(project, "minizinc", engine)
    assert engine.built == []
    assert tag.endswith(project.keys["minizinc"][:16])


def test_pulled_image_is_not_built(root):
    engine = FakeEngine(registry=["minizinc"])
    build_component(load_project(root), "minizinc", engine)
    assert engine.built == []


def test_needs_are_built_first(root):
    engine = FakeEngine()
    build_component(load_project(root), "minizinc", engine)
    assert engine.built == ["cbc", "minizinc"]
    assert "deps/cbc/lib/libcbc.a" in engine.contexts["minizinc"]
    assert engine.build_args["minizinc"]["BUILD_IMAGE"].startswith("quay.io/example/build@sha256:")
    assert int(engine.build_args["minizinc"]["JOBS"]) >= 1


def test_only_missing_needs_are_built(root):
    engine = FakeEngine(registry=["cbc"])
    build_component(load_project(root), "minizinc", engine)
    assert engine.built == ["minizinc"]


def test_contexts_are_removed_after_the_build(root):
    build_component(load_project(root), "minizinc", FakeEngine())
    assert files_in(root / ".ocs" / "work") == []


def test_nothing_is_pushed_by_default(root):
    engine = FakeEngine()
    build_component(load_project(root), "minizinc", engine)
    assert engine.pushed == []


def test_push_publishes_what_was_built(root):
    engine = FakeEngine()
    build_component(load_project(root), "minizinc", engine, push=True)
    assert engine.pushed == ["cbc", "minizinc"]


def test_push_publishes_an_image_that_was_built_earlier(root):
    engine = FakeEngine(local=["cbc"])
    build_component(load_project(root), "cbc", engine, push=True)
    assert (engine.built, engine.pushed) == ([], ["cbc"])


def test_push_never_replaces_a_published_image(root):
    engine = FakeEngine(local=["cbc"], registry=["cbc"])
    build_component(load_project(root), "cbc", engine, push=True)
    assert (engine.built, engine.pushed) == ([], [])


def test_push_refuses_unlicensed_component(root):
    engine = FakeEngine(local=["bad"])
    with pytest.raises(BuildError, match="AGPL-3.0-only"):
        build_component(load_project(root), "bad", engine, push=True)
    assert engine.pushed == []


def test_push_refuses_component_that_contains_an_unlicensed_one(root):
    path = root / "components/minizinc/component.toml"
    path.write_text(path.read_text().replace('["cbc"]', '["bad"]'))
    engine = FakeEngine(local=["minizinc"])
    with pytest.raises(BuildError, match="AGPL-3.0-only"):
        build_component(load_project(root), "minizinc", engine, push=True)
    assert engine.pushed == []


def test_build_command(root, monkeypatch, capsys):
    engine = FakeEngine(local=["cbc"])
    monkeypatch.setattr("ocs.cli.Engine", lambda name: engine)
    assert main(["build", "minizinc", "--engine", "podman"]) == 0
    assert engine.built == ["minizinc"]
    engine.local.clear()
    engine.built.clear()
    assert main(["build"]) == 0
    assert sorted(engine.built) == ["bad", "cbc", "minizinc"]
    assert main(["build", "gecoed"]) == 1
    assert "gecoed" in capsys.readouterr().err
