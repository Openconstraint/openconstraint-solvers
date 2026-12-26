import hashlib
import json
import os
import tarfile
from pathlib import Path

import pytest
from support import FakeEngine, files_in

from ocs.assemble import CollisionError, assemble, merge_trees, write_archive, write_manifest
from ocs.base import copy_of
from ocs.build import BuildError, Project, load_project
from ocs.cli import main


def tree(base: Path, name: str, *files: str) -> Path:
    for file in files:
        path = base / name / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name}:{file}")
    return base / name


def test_merge_joins_directories(tmp_path):
    a = tree(tmp_path, "a", "bin/a", "share/x/a")
    b = tree(tmp_path, "b", "bin/b", "share/x/b")
    merge_trees({"a": a, "b": b}, tmp_path / "out")
    assert files_in(tmp_path / "out") == ["bin/a", "bin/b", "share/x/a", "share/x/b"]
    assert (tmp_path / "out/bin/b").read_text() == "b:bin/b"


def test_collision_names_file_and_both_components(tmp_path):
    highs = tree(tmp_path, "highs", "lib/libhighs.so.1")
    scip = tree(tmp_path, "scip", "lib/libhighs.so.1")
    with pytest.raises(CollisionError, match=r"lib/libhighs\.so\.1.*highs.*scip"):
        merge_trees({"highs": highs, "scip": scip}, tmp_path / "out")


@pytest.mark.parametrize("order", [("file", "dir"), ("dir", "file")])
def test_file_and_directory_of_the_same_name_collide(tmp_path, order):
    trees = {"file": tree(tmp_path, "file", "lib/x"), "dir": tree(tmp_path, "dir", "lib/x/y")}
    with pytest.raises(CollisionError, match="lib/x "):
        merge_trees({name: trees[name] for name in order}, tmp_path / "out")


def test_merge_starts_from_an_empty_directory(tmp_path):
    a = tree(tmp_path, "a", "bin/a")
    tree(tmp_path, "out", "bin/stale")
    merge_trees({"a": a}, tmp_path / "out")
    assert files_in(tmp_path / "out") == ["bin/a"]


def test_merge_keeps_symlinks(tmp_path):
    a = tree(tmp_path, "a", "lib/libx.so.1.2")
    (a / "lib/libx.so.1").symlink_to("libx.so.1.2")
    merge_trees({"a": a}, tmp_path / "out")
    assert os.readlink(tmp_path / "out/lib/libx.so.1") == "libx.so.1.2"


def test_every_user_can_read_the_merged_tree(tmp_path):
    a = tree(tmp_path, "a", "bin/run", "share/data")
    (a / "bin/run").chmod(0o700)
    (a / "share/data").chmod(0o600)
    before = os.umask(0o077)
    try:
        merge_trees({"a": a}, tmp_path / "out")
    finally:
        os.umask(before)
    modes = {p.name: p.stat().st_mode & 0o777 for p in (tmp_path / "out").rglob("*")}
    assert modes == {"bin": 0o755, "run": 0o755, "share": 0o755, "data": 0o644}


def sample(base: Path) -> Path:
    path = tree(base, "sample", "bin/run", "share/data")
    (path / "bin/run").chmod(0o755)
    (path / "bin/link").symlink_to("run")
    return path


def test_archive_is_deterministic(tmp_path):
    digests = set()
    for number, umask in ((1, 0o022), (2, 0o077)):
        before = os.umask(umask)
        try:
            source = sample(tmp_path / str(number))
            for path in source.rglob("*"):
                os.utime(path, (number * 1000, number * 1000), follow_symlinks=False)
            write_archive(source, tmp_path / f"{number}.tar.gz", "top")
        finally:
            os.umask(before)
        digests.add(hashlib.sha256((tmp_path / f"{number}.tar.gz").read_bytes()).hexdigest())
    assert len(digests) == 1


def test_archive_owner_and_modes(tmp_path):
    write_archive(sample(tmp_path), tmp_path / "x.tar.gz", "top")
    with tarfile.open(tmp_path / "x.tar.gz") as tar:
        members = {member.name: member for member in tar}
    assert {(m.uid, m.gid, m.mtime) for m in members.values()} == {(0, 0, 0)}
    assert {name: m.mode for name, m in members.items() if not m.issym()} == {
        "top": 0o755,
        "top/bin": 0o755,
        "top/bin/run": 0o755,
        "top/share": 0o755,
        "top/share/data": 0o644,
    }
    assert members["top/bin/link"].linkname == "run"


def test_manifest_lists_components_and_sources(root):
    project = load_project(root)
    write_manifest(project, root, "2026.12.0")
    manifest = json.loads((root / "manifest.json").read_text())
    assert (manifest["schema"], manifest["version"]) == (1, "2026.12.0")
    assert manifest["platform"] == "linux-amd64"
    assert [c["name"] for c in manifest["components"]] == ["bad", "cbc", "minizinc"]
    cbc = manifest["components"][1]
    source = project.components["cbc"].sources[0]
    assert cbc == {
        "name": "cbc",
        "version": "1.2.3",
        "licenses": ["MIT"],
        "key": project.keys["cbc"],
        "sources": [
            {
                "name": "demo",
                "url": "https://example.org/demo.tar.gz",
                "commit": "a" * 40,
                "sha256": source.sha256,
            }
        ],
    }


class TreeEngine(FakeEngine):
    """Component images hold one file each, or a copy of `program` for minizinc."""

    program = b"#!/bin/sh\n"

    def __init__(self):
        super().__init__()
        self.targets: dict[str, tuple[str, list[str]]] = {}

    def build(self, context, tag, *, target=None, build_args=None):
        super().build(context, tag, target=target, build_args=build_args)
        if target:
            self.targets[tag] = (target, files_in(context))

    def export(self, tag, path, dest):
        if path == "/dev-files":
            return super().export(tag, path, dest)
        name = self._name(tag)
        (dest / "bin").mkdir(parents=True)
        (dest / "bin" / name).write_bytes(self.program if name == "minizinc" else b"text")


def test_assemble_makes_images_and_archive_from_one_tree(root):
    (root / "dist").mkdir()
    (root / "dist/Containerfile").write_text("FROM scratch\n")
    engine = TreeEngine()
    archive = assemble(load_project(root), engine, "1.0")
    files = ["bin/bad", "bin/cbc", "bin/minizinc", "manifest.json"]
    context = sorted(["Containerfile", *(f"tree/{file}" for file in files)])
    assert engine.targets == {
        "minizinc-solvers:1.0": ("runtime", context),
        "minizinc-solvers:1.0-dist": ("dist", context),
    }
    assert archive == root / ".ocs/dist/podman/minizinc-solvers-1.0-linux-x86_64.tar.gz"
    # There is no copy of the base image in our registry here, so it comes from upstream.
    upstream: str = load_project(root).toolchain.base_image
    assert engine.build_args["minizinc-solvers"] == {"BASE_IMAGE": upstream}
    top = "minizinc-solvers-1.0-linux-x86_64"
    with tarfile.open(archive) as tar:
        assert sorted(m.name for m in tar if m.isfile()) == [f"{top}/{file}" for file in files]


def test_assemble_uses_our_copy_of_the_base_image(root):
    (root / "dist").mkdir()
    (root / "dist/Containerfile").write_text("FROM scratch\n")
    project: Project = load_project(root)
    copy: str = copy_of(project.toolchain.base_image)
    engine: TreeEngine = TreeEngine()
    engine.registry = {engine._name(copy)}
    assemble(project, engine, "1.0")
    assert engine.build_args["minizinc-solvers"] == {"BASE_IMAGE": copy}


def test_assemble_refuses_a_binary_that_needs_a_newer_system(root):
    engine = TreeEngine()
    engine.program = Path("/bin/sh").read_bytes()
    with pytest.raises(BuildError, match="bin/minizinc: .*GLIBC_"):
        assemble(load_project(root), engine, "1.0")
    assert engine.targets == {}


def test_no_build_refuses_a_missing_image(root):
    engine = TreeEngine()
    engine.local = {"bad", "cbc"}
    engine.registry = {"minizinc"}
    with pytest.raises(BuildError, match="minizinc.*no local image"):
        assemble(load_project(root), engine, "1.0", build_missing=False)
    assert engine.built == []
    assert engine.local == {"bad", "cbc"}  # nothing was pulled either


def test_no_build_option_uses_the_images_that_are_there(root, monkeypatch, capsys):
    (root / "dist").mkdir()
    (root / "dist/Containerfile").write_text("FROM scratch\n")
    engine = TreeEngine()
    monkeypatch.setattr("ocs.cli.Engine", lambda name: engine)
    assert main(["assemble", "--no-build"]) == 1
    assert "no local image" in capsys.readouterr().err
    engine.local = {"bad", "cbc", "minizinc"}
    assert main(["assemble", "--no-build"]) == 0
    assert set(engine.built) == {"minizinc-solvers"}


def test_assemble_command_checks_the_version(root, monkeypatch, capsys):
    monkeypatch.setattr("ocs.cli.Engine", lambda name: TreeEngine())
    assert main(["assemble", "--version", "1.0 beta"]) == 1
    assert "1.0 beta" in capsys.readouterr().err
