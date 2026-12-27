"""Merges the components into one tree, and makes the images and the archive from it."""

import gzip
import json
import os
import shutil
import tarfile
import tempfile
from collections.abc import Callable
from io import BufferedWriter
from pathlib import Path

from ocs.base import find
from ocs.build import BuildError, Project, build_component
from ocs.elf import check_tree
from ocs.engine import Engine
from ocs.keys import component_tag
from ocs.manifest import VERSION, build_order

NAME: str = "minizinc-solvers"

# Archives use the name that `uname -m` prints.
ARCHIVE_PLATFORMS: dict[str, str] = {"linux-amd64": "linux-x86_64"}


class CollisionError(RuntimeError):
    """Two components provide the same file."""


def _set_mode(path: Path) -> None:
    # Everyone may read the tree, whatever the umask was: the image runs as any user.
    executable: int = path.is_dir() or path.stat().st_mode & 0o100
    path.chmod(0o755 if executable else 0o644)


def merge_trees(trees: dict[str, Path], dest: Path) -> None:
    """Copy the trees into dest, which is emptied first. No file may come from two of them."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    _set_mode(dest)
    owners: dict[Path, tuple[str, bool]] = {}
    component: str
    tree: Path
    for component, tree in trees.items():
        source: Path
        for source in sorted(tree.rglob("*")):
            path: Path = source.relative_to(tree)
            is_directory: bool = source.is_dir() and not source.is_symlink()
            owner: str
            was_directory: bool
            owner, was_directory = owners.setdefault(path, (component, is_directory))
            if owner != component:
                if is_directory and was_directory:
                    continue
                raise CollisionError(f"{path.as_posix()} is in both {owner} and {component}")
            if is_directory:
                (dest / path).mkdir()
                _set_mode(dest / path)
            else:
                shutil.copy2(source, dest / path, follow_symlinks=False)
                if not source.is_symlink():
                    _set_mode(dest / path)


def write_manifest(project: Project, tree: Path, version: str) -> None:
    components: list[dict[str, object]] = [
        {
            "name": component.name,
            "version": component.version,
            "licenses": list(component.licenses),
            "key": project.keys[name],
            "sources": [
                {"name": s.name, "url": s.url, "commit": s.commit, "sha256": s.sha256}
                for s in component.sources
            ],
        }
        for name, component in sorted(project.components.items())
    ]
    manifest: dict[str, object] = {
        "schema": 1,
        "version": version,
        "platform": project.toolchain.platform,
        "components": components,
    }
    path: Path = tree / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    _set_mode(path)


def write_archive(tree: Path, dest: Path, top: str) -> None:
    """Write a .tar.gz that depends only on the names, contents and executable bits."""

    def normalise(info: tarfile.TarInfo) -> tarfile.TarInfo:
        info.uid = info.gid = info.mtime = 0
        info.uname = info.gname = ""
        info.mode = 0o755 if info.isdir() or info.mode & 0o100 else 0o644
        return info

    dest.parent.mkdir(parents=True, exist_ok=True)
    file: BufferedWriter
    compressed: gzip.GzipFile
    tar: tarfile.TarFile
    with (
        dest.open("wb") as file,
        gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as compressed,
        tarfile.open(fileobj=compressed, mode="w") as tar,
    ):
        path: Path
        for path in [tree, *sorted(tree.rglob("*"))]:
            name: str = Path(top, path.relative_to(tree)).as_posix()
            tar.add(path, name, recursive=False, filter=normalise)


def archive_path(project: Project, engine: str, version: str) -> Path:
    # One per engine: two builds of the same component need not be identical, and the archive
    # must hold the same files as the images it was made with.
    top: str = f"{NAME}-{version}-{ARCHIVE_PLATFORMS[project.toolchain.platform]}"
    return project.work / "dist" / engine / f"{top}.tar.gz"


def _local_image(project: Project, name: str, engine: Engine) -> str:
    tag: str = component_tag(project.components[name], project.toolchain, project.keys[name])
    if not engine.exists(tag):
        raise BuildError(f"{name}: there is no local image {tag}")
    return tag


def assemble(project: Project, engine: Engine, version: str, *, build_missing: bool = True) -> Path:
    """Make the runtime image, the dist image and the archive.

    A component without a local image is pulled or built first, or refused if build_missing is
    false.
    """
    if not VERSION.fullmatch(version):
        raise BuildError(f"version {version!r} cannot be used in an image tag")
    base: Path = project.work / "trees" / engine.name
    tree: Path = base / "tree"
    work: Path = project.work / "work"
    work.mkdir(parents=True, exist_ok=True)
    directory: str
    with tempfile.TemporaryDirectory(dir=work, prefix="assemble-") as directory:
        trees: dict[str, Path] = {}
        name: str
        for name in build_order(project.components, project.components):
            make: Callable[[Project, str, Engine], str] = (
                build_component if build_missing else _local_image
            )
            tag: str = make(project, name, engine)
            trees[name] = Path(directory, name)
            engine.export(tag, "/tree", trees[name])
        merge_trees(trees, tree)
    write_manifest(project, tree, version)
    problems: list[str] = check_tree(tree)
    if problems:
        raise BuildError("the tree has unsuitable binaries:\n" + "\n".join(problems))

    shutil.copyfile(project.root / "dist" / "Containerfile", base / "Containerfile")
    base_image: str = find(project.toolchain.base_image, engine)
    print(f"base image: {base_image}", flush=True)
    build_args: dict[str, str] = {"BASE_IMAGE": base_image}
    target: str
    for target, tag in (("runtime", f"{NAME}:{version}"), ("dist", f"{NAME}:{version}-dist")):
        engine.build(base, tag, target=target, build_args=build_args)
        print(f"image: {tag}", flush=True)

    archive: Path = archive_path(project, engine.name, version)
    write_archive(tree, archive, archive.name.removesuffix(".tar.gz"))
    print(f"archive: {os.path.relpath(archive)}", flush=True)
    return archive
