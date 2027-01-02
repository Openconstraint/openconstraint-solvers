"""Make both distribution images and the archive from one installation tree."""

import os
import shutil
from pathlib import Path

from ocs.internal.engine import ContainerEngine, open_engine
from ocs.internal.manifest import build_order
from ocs.internal.package.base import find
from ocs.internal.package.distribution import (
    archive_path,
    check_version,
    dist_image,
    export_installation,
    runtime_image,
    write_archive,
    write_manifest,
)
from ocs.internal.package.elf import check_tree
from ocs.internal.project import BuildError, Project


def assemble(project: Project, engine_name: str, version: str) -> Path:
    check_version(version)
    engine: ContainerEngine = open_engine(engine_name)
    order: list[str] = build_order(project.components, project.components)
    try:
        tags: dict[str, str] = {name: project.local_image(name, engine) for name in order}
    except BuildError as error:
        command: str = f"`uv run ocs build --engine {engine.name}`"
        if engine.name == "docker":
            command += " (or `just build-docker`)"
        raise BuildError(f"{error}. Run {command} first.") from error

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
    for target, tag in (("runtime", runtime_image(version)), ("dist", dist_image(version))):
        engine.build(base, tag, target=target, build_args=build_args)
        print(f"image: {tag}", flush=True)

    archive: Path = archive_path(project, engine.name, version)
    write_archive(tree, archive, archive.name.removesuffix(".tar.gz"))
    print(f"archive: {os.path.relpath(archive)}", flush=True)
    return archive
