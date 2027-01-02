import hashlib
import json
import os
import tarfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import IO, TypedDict

import pytest
from support import FakeContainerEngine, files_in, use_engine

from ocs.assemble import assemble
from ocs.cli import main
from ocs.internal.manifest import Source
from ocs.internal.package.base import copy_of
from ocs.internal.package.distribution import (
    CollisionError,
    merge_trees,
    write_archive,
    write_manifest,
)
from ocs.internal.project import BuildError, Project, load_project


def tree(base: Path, name: str, *files: str) -> Path:
    file: str
    for file in files:
        path: Path = base / name / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name}:{file}")
    return base / name


def test_merge_joins_directories(tmp_path: Path) -> None:
    a: Path = tree(tmp_path, "a", "bin/a", "share/x/a")
    b: Path = tree(tmp_path, "b", "bin/b", "share/x/b")
    merge_trees({"a": a, "b": b}, tmp_path / "out")
    assert files_in(tmp_path / "out") == ["bin/a", "bin/b", "share/x/a", "share/x/b"]
    assert (tmp_path / "out/bin/b").read_text() == "b:bin/b"


def test_collision_names_file_and_both_components(tmp_path: Path) -> None:
    highs: Path = tree(tmp_path, "highs", "bin/solver")
    scip: Path = tree(tmp_path, "scip", "bin/solver")
    with pytest.raises(CollisionError, match=r"bin/solver.*highs.*scip"):
        merge_trees({"highs": highs, "scip": scip}, tmp_path / "out")


@pytest.mark.parametrize("order", [("file", "dir"), ("dir", "file")])
def test_file_and_directory_of_the_same_name_collide(
    tmp_path: Path, order: tuple[str, str]
) -> None:
    trees: dict[str, Path] = {
        "file": tree(tmp_path, "file", "share/x"),
        "dir": tree(tmp_path, "dir", "share/x/y"),
    }
    with pytest.raises(CollisionError, match="share/x "):
        merge_trees({name: trees[name] for name in order}, tmp_path / "out")


def test_merge_starts_from_an_empty_directory(tmp_path: Path) -> None:
    a: Path = tree(tmp_path, "a", "bin/a")
    tree(tmp_path, "out", "bin/stale")
    merge_trees({"a": a}, tmp_path / "out")
    assert files_in(tmp_path / "out") == ["bin/a"]


def test_merge_keeps_symlinks(tmp_path: Path) -> None:
    a: Path = tree(tmp_path, "a", "lib/minizinc/a/libx.so.1.2")
    (a / "lib/minizinc/a/libx.so.1").symlink_to("libx.so.1.2")
    merge_trees({"a": a}, tmp_path / "out")
    assert os.readlink(tmp_path / "out/lib/minizinc/a/libx.so.1") == "libx.so.1.2"


def test_solvers_keep_different_copies_of_the_same_library(tmp_path: Path) -> None:
    highs: Path = tree(tmp_path, "highs", "lib/minizinc/highs/libhighs.so.1")
    scip: Path = tree(tmp_path, "scip", "lib/minizinc/scip/libhighs.so.1")
    dest: Path = tmp_path / "out"
    merge_trees({"highs": highs, "scip": scip}, dest)
    assert (dest / "lib/minizinc/highs/libhighs.so.1").read_text().startswith("highs:")
    assert (dest / "lib/minizinc/scip/libhighs.so.1").read_text().startswith("scip:")


@pytest.mark.parametrize("library", ["lib/libx.so", "lib/minizinc/other/libx.so"])
def test_library_cannot_be_shared_or_installed_in_another_solver(
    tmp_path: Path, library: str
) -> None:
    with pytest.raises(BuildError, match="must stay under lib/minizinc/a"):
        merge_trees({"a": tree(tmp_path, "a", library)}, tmp_path / "out")


@pytest.mark.parametrize(
    ("link", "target"),
    [
        ("lib/minizinc/a/libx.so", "../b/libx.so.1"),
        ("lib/minizinc/a/libx.so", "../../../../a/lib/minizinc/a/libx.so.1"),
        ("lib", "share"),
    ],
)
def test_library_link_must_stay_under_its_solver(tmp_path: Path, link: str, target: str) -> None:
    a: Path = tree(tmp_path, "a", "share/libx.so.1")
    (a / link).parent.mkdir(parents=True, exist_ok=True)
    (a / link).symlink_to(target)
    with pytest.raises(BuildError, match="must stay under lib/minizinc/a"):
        merge_trees({"a": a}, tmp_path / "out")


@pytest.mark.parametrize(
    "target",
    [
        "/etc/passwd",
        "{a}/share/data",
        "../../out/bin/x",
        "../..",
        "../../a/share/data",  # the merged tree is not named after the component
    ],
)
def test_link_outside_lib_must_stay_inside_the_tree(tmp_path: Path, target: str) -> None:
    a: Path = tree(tmp_path, "a", "bin/run", "share/data")
    (a / "bin/x").symlink_to(target.replace("{a}", str(a)))
    with pytest.raises(BuildError, match="a: link bin/x must stay inside the tree"):
        merge_trees({"a": a}, tmp_path / "out")


def test_link_to_another_directory_of_the_tree_is_kept(tmp_path: Path) -> None:
    a: Path = tree(tmp_path, "a", "bin/run", "lib/minizinc/a/program")
    (a / "bin/program").symlink_to("../lib/minizinc/a/program")
    merge_trees({"a": a}, tmp_path / "out")
    assert os.readlink(tmp_path / "out/bin/program") == "../lib/minizinc/a/program"


def test_component_cannot_replace_the_distribution_manifest(tmp_path: Path) -> None:
    with pytest.raises(CollisionError, match="manifest.json"):
        merge_trees({"a": tree(tmp_path, "a", "manifest.json")}, tmp_path / "out")


def test_every_user_can_read_the_merged_tree(tmp_path: Path) -> None:
    a: Path = tree(tmp_path, "a", "bin/run", "share/data")
    (a / "bin/run").chmod(0o700)
    (a / "share/data").chmod(0o600)
    before: int = os.umask(0o077)
    try:
        merge_trees({"a": a}, tmp_path / "out")
    finally:
        os.umask(before)
    modes: dict[str, int] = {
        p.name: p.stat().st_mode & 0o777 for p in (tmp_path / "out").rglob("*")
    }
    assert modes == {"bin": 0o755, "run": 0o755, "share": 0o755, "data": 0o644}


def sample(base: Path) -> Path:
    path: Path = tree(base, "sample", "bin/run", "share/data")
    (path / "bin/run").chmod(0o755)
    (path / "bin/link").symlink_to("run")
    return path


def test_archive_is_deterministic(tmp_path: Path) -> None:
    digests: set[str] = set()
    number: int
    umask: int
    for number, umask in ((1, 0o022), (2, 0o077)):
        before: int = os.umask(umask)
        try:
            source: Path = sample(tmp_path / str(number))
            path: Path
            for path in source.rglob("*"):
                os.utime(path, (number * 1000, number * 1000), follow_symlinks=False)
            write_archive(source, tmp_path / f"{number}.tar.gz", "top")
        finally:
            os.umask(before)
        digests.add(hashlib.sha256((tmp_path / f"{number}.tar.gz").read_bytes()).hexdigest())
    assert len(digests) == 1


def test_archive_owner_and_modes(tmp_path: Path) -> None:
    write_archive(sample(tmp_path), tmp_path / "x.tar.gz", "top")
    tar: tarfile.TarFile
    with tarfile.open(tmp_path / "x.tar.gz") as tar:
        members: dict[str, tarfile.TarInfo] = {member.name: member for member in tar}
    assert {(m.uid, m.gid, m.mtime) for m in members.values()} == {(0, 0, 0)}
    assert {name: m.mode for name, m in members.items() if not m.issym()} == {
        "top": 0o755,
        "top/bin": 0o755,
        "top/bin/run": 0o755,
        "top/share": 0o755,
        "top/share/data": 0o644,
    }
    assert members["top/bin/link"].linkname == "run"


def test_interrupted_archive_keeps_the_old_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source: Path = sample(tmp_path)
    archive: Path = tmp_path / "dist" / "x.tar.gz"
    write_archive(source, archive, "top")
    before: bytes = archive.read_bytes()
    add_file: Callable[[tarfile.TarFile, tarfile.TarInfo, IO[bytes] | None], None]
    add_file = tarfile.TarFile.addfile

    def interrupt(
        tar: tarfile.TarFile, info: tarfile.TarInfo, file: IO[bytes] | None = None
    ) -> None:
        if info.name == "top/share/data":
            raise KeyboardInterrupt
        add_file(tar, info, file)

    monkeypatch.setattr(tarfile.TarFile, "addfile", interrupt)
    with pytest.raises(KeyboardInterrupt):
        write_archive(source, archive, "top")
    assert list(archive.parent.iterdir()) == [archive]
    assert archive.read_bytes() == before


class Manifest(TypedDict):
    """manifest.json, as this test reads it."""

    schema: int
    version: str
    platform: str
    components: list[dict[str, object]]


def test_manifest_lists_components_and_sources(root: Path) -> None:
    project: Project = load_project(root)
    write_manifest(project, root, "2026.12.0")
    manifest: Manifest = json.loads((root / "manifest.json").read_text())
    assert (manifest["schema"], manifest["version"]) == (1, "2026.12.0")
    assert manifest["platform"] == "linux-amd64"
    assert [c["name"] for c in manifest["components"]] == ["alpha", "cbc", "minizinc"]
    cbc: dict[str, object] = manifest["components"][1]
    source: Source = project.components["cbc"].sources[0]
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


class TreeEngine(FakeContainerEngine):
    """Component images hold one file each, or a copy of `program` for minizinc."""

    program: bytes = b"#!/bin/sh\n"

    def __init__(self) -> None:
        super().__init__(local=("alpha", "cbc", "minizinc"))
        self.exported: list[str] = []
        self.targets: dict[str, tuple[str, list[str]]] = {}

    def build(
        self,
        context: Path,
        tag: str,
        *,
        target: str | None = None,
        build_args: Mapping[str, str] | None = None,
        no_cache: bool = False,
    ) -> None:
        super().build(context, tag, target=target, build_args=build_args, no_cache=no_cache)
        if target:
            self.targets[tag] = (target, files_in(context))

    def export(self, tag: str, path: str, dest: Path) -> None:
        assert path == "/tree" and self.exists(tag)
        self.exported.append(tag)
        name: str = self._name(tag)
        (dest / "bin").mkdir(parents=True)
        (dest / "bin" / name).write_bytes(self.program if name == "minizinc" else b"text")


def test_assemble_makes_images_and_archive_from_one_tree(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project: Project = load_project(root)
    engine: TreeEngine = TreeEngine()
    use_engine(monkeypatch, engine)
    archive: Path = assemble(project, "podman", "1.0")
    assert sorted(engine.exported) == sorted(project.tag(name) for name in project.components)
    assert engine.exported.index(project.tag("cbc")) < engine.exported.index(
        project.tag("minizinc")
    )
    files: list[str] = ["bin/alpha", "bin/cbc", "bin/minizinc", "manifest.json"]
    context: list[str] = sorted(["Containerfile", *(f"tree/{file}" for file in files)])
    assert engine.targets == {
        "minizinc-solvers:1.0": ("runtime", context),
        "minizinc-solvers:1.0-dist": ("dist", context),
    }
    assert archive == root / ".ocs/dist/podman/minizinc-solvers-1.0-linux-x86_64.tar.gz"
    # There is no copy of the base image in our registry here, so it comes from upstream.
    upstream: str = project.toolchain.base_image
    assert engine.build_args["minizinc-solvers"] == {"BASE_IMAGE": upstream}
    top: str = "minizinc-solvers-1.0-linux-x86_64"
    tar: tarfile.TarFile
    with tarfile.open(archive) as tar:
        assert sorted(m.name for m in tar if m.isfile()) == [f"{top}/{file}" for file in files]


def test_assemble_uses_our_copy_of_the_base_image(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project: Project = load_project(root)
    copy: str = copy_of(project.toolchain.base_image)
    engine: TreeEngine = TreeEngine()
    engine.registry = {engine._name(copy)}
    use_engine(monkeypatch, engine)
    assemble(project, "podman", "1.0")
    assert engine.build_args["minizinc-solvers"] == {"BASE_IMAGE": copy}


def test_assemble_refuses_a_binary_that_needs_a_newer_system(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: TreeEngine = TreeEngine()
    engine.program = Path("/bin/sh").read_bytes()
    use_engine(monkeypatch, engine)
    with pytest.raises(BuildError, match="bin/minizinc: .*GLIBC_"):
        assemble(load_project(root), "podman", "1.0")
    assert engine.targets == {}


def test_assemble_requires_all_local_images_before_export(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine: TreeEngine = TreeEngine()
    engine.local.remove("minizinc")
    engine.registry = {"minizinc"}
    use_engine(monkeypatch, engine)
    with pytest.raises(
        BuildError, match="minizinc.*no local image.*`uv run ocs build --engine podman` first"
    ):
        assemble(load_project(root), "podman", "1.0")
    assert engine.exported == []
    assert engine.built == []
    assert engine.pulls == []


def test_assemble_command_suggests_build_for_the_selected_engine(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    engine: TreeEngine = TreeEngine()
    engine.name = "docker"
    engine.local.remove("minizinc")
    use_engine(monkeypatch, engine)
    assert main(["assemble", "--engine", "docker"]) == 1
    error: str = capsys.readouterr().err
    assert load_project(root).tag("minizinc") in error
    assert "`uv run ocs build --engine docker` (or `just build-docker`) first" in error
    engine.local.add("minizinc")
    assert main(["assemble", "--engine", "docker"]) == 0
    assert engine.built == ["minizinc-solvers", "minizinc-solvers"]


@pytest.mark.usefixtures("no_engine")
def test_assemble_command_checks_the_version_before_the_engine(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["assemble", "--version", "1.0 beta"]) == 1
    assert "1.0 beta" in capsys.readouterr().err
