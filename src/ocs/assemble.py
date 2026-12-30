"""Make both distribution images and the archive from one installation tree."""

import os
import shutil
from pathlib import Path

from ocs.build import Build
from ocs.internal.base import find
from ocs.internal.distribution import (
    NAME,
    archive_path,
    export_installation,
    write_archive,
    write_manifest,
)
from ocs.internal.elf import check_tree
from ocs.internal.engine import ContainerEngine
from ocs.internal.project import BuildError, Project
from ocs.manifest import VERSION, build_order


def check_version(version: str) -> None:
    if not VERSION.fullmatch(version):
        raise BuildError(f"version {version!r} cannot be used in an image tag")


def assemble(
    project: Project, engine: ContainerEngine, version: str, *, build_missing: bool = True
) -> Path:
    check_version(version)
    order: list[str] = build_order(project.components, project.components)
    tags: dict[str, str]
    if build_missing:
        build: Build = Build(project, engine)
        tags = {name: build.build_component(name) for name in order}
    else:
        tags = {name: project.local_image(name, engine) for name in order}

    tree: Path = export_installation(project, engine, tags)
    write_manifest(project, tree, version)
    problems: list[str] = check_tree(tree)
    if problems:
        raise BuildError("the tree has unsuitable binaries:\n" + "\n".join(problems))

    base: Path = tree.parent
    shutil.copyfile(project.root / "dist" / "Containerfile", base / "Containerfile")
    base_image: str = find(project.toolchain.base_image, engine)
    print(f"base image: {base_image}", flush=True)
    build_args: dict[str, str] = {"BASE_IMAGE": base_image}
    target: str
    tag: str
    for target, tag in (("runtime", f"{NAME}:{version}"), ("dist", f"{NAME}:{version}-dist")):
        engine.build(base, tag, target=target, build_args=build_args)
        print(f"image: {tag}", flush=True)

    archive: Path = archive_path(project, engine.name, version)
    write_archive(tree, archive, archive.name.removesuffix(".tar.gz"))
    print(f"archive: {os.path.relpath(archive)}", flush=True)
    return archive
