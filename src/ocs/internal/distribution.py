"""Merge component trees and write the distribution manifest and reproducible archive."""

import gzip
import json
import shutil
import tarfile
from collections.abc import Mapping, Sequence
from io import BufferedWriter
from pathlib import Path

from ocs.internal.engine import ContainerEngine
from ocs.internal.manifest import ARCHIVE_PLATFORMS, VERSION
from ocs.internal.project import BuildError, Project

NAME: str = "minizinc-solvers"


class CollisionError(RuntimeError):
    """Two components provide the same file."""


def check_version(version: str) -> None:
    if not VERSION.fullmatch(version):
        raise BuildError(f"version {version!r} cannot be used in an image tag")


def export_installation(project: Project, engine: ContainerEngine, tags: dict[str, str]) -> Path:
    tree: Path = project.work / "trees" / engine.name / "tree"
    directory: Path
    with project.temporary_directory("assemble") as directory:
        trees: dict[str, Path] = {}
        name: str
        tag: str
        for name, tag in tags.items():
            trees[name] = directory / name
            engine.export(tag, "/tree", trees[name])
        merge_trees(trees, tree)
    return tree


def stays_inside(tree: Path, start: Path, target: Path) -> bool:
    """Tell whether the whole way from the directory start to target is inside the tree.

    The end alone is not enough: ../../scip/x leads back into a tree that is named scip, until
    the tree is copied or unpacked under another name.
    """
    root: Path = tree.resolve()
    steps: list[Path] = [target, *target.parents]
    return all((start / step).resolve().is_relative_to(root) for step in steps)


def _check_destination(component: str, tree: Path, path: Path) -> None:
    if path == Path("manifest.json"):
        raise CollisionError(f"{component}: manifest.json is reserved for the distribution")
    source: Path = tree / path
    area: Path = Path()  # a link must not point out of this part of the tree
    rule: str = "stay inside the tree"
    if path.parts[0] == "lib":
        private: Path = Path("lib/minizinc", component)
        if path in private.parents and not source.is_symlink() and source.is_dir():
            return
        rule = f"stay under {private}"
        if not path.is_relative_to(private):
            raise BuildError(f"{component}: {path} must {rule}")
        area = private
    if source.is_symlink():
        inside: bool = stays_inside(tree, source.parent, source.readlink())
        if not inside or not source.resolve().is_relative_to(tree.resolve() / area):
            raise BuildError(f"{component}: link {path} must {rule}")


def _set_mode(path: Path) -> None:
    # Everyone may read the tree, whatever the umask was: the image runs as any user.
    executable: bool = path.is_dir() or bool(path.stat().st_mode & 0o100)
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
            _check_destination(component, tree, path)
            is_directory: bool = not source.is_symlink() and source.is_dir()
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
    components: Sequence[Mapping[str, object]] = [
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
    """Write a .tar.gz that depends only on the names, contents and executable bits.

    dest appears only when it is complete: an archive cut short can still be readable.
    """

    def normalise(info: tarfile.TarInfo) -> tarfile.TarInfo:
        info.uid = info.gid = info.mtime = 0
        info.uname = info.gname = ""
        info.mode = 0o755 if info.isdir() or info.mode & 0o100 else 0o644
        return info

    dest.parent.mkdir(parents=True, exist_ok=True)
    partial: Path = dest.with_name(f"{dest.name}.part")
    try:
        file: BufferedWriter
        compressed: gzip.GzipFile
        tar: tarfile.TarFile
        with (
            partial.open("wb") as file,
            gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as compressed,
            tarfile.open(fileobj=compressed, mode="w") as tar,
        ):
            path: Path
            for path in [tree, *sorted(tree.rglob("*"))]:
                name: str = Path(top, path.relative_to(tree)).as_posix()
                tar.add(path, name, recursive=False, filter=normalise)
        partial.replace(dest)
    finally:
        partial.unlink(missing_ok=True)


def runtime_image(version: str) -> str:
    return f"{NAME}:{version}"


def dist_image(version: str) -> str:
    """Name the image that holds only the files, for `COPY --from`."""
    return f"{NAME}:{version}-dist"


def archive_path(project: Project, engine: str, version: str) -> Path:
    # One per engine: two builds of the same component need not be identical, and the archive
    # must hold the same files as the images it was made with.
    top: str = f"{NAME}-{version}-{ARCHIVE_PLATFORMS[project.toolchain.platform]}"
    return project.work / "dist" / engine / f"{top}.tar.gz"
