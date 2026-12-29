"""Temporary workspaces and files sent to the container engine."""

import os
import shutil
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from ocs.internal.keys import component_files
from ocs.internal.licenses import VerifiedComponent
from ocs.internal.project import BuildError
from ocs.manifest import Component, Toolchain


@contextmanager
def temporary_context(work: Path, name: str) -> Generator[Path]:
    parent: Path = work / "work"
    parent.mkdir(parents=True, exist_ok=True)
    directory: str
    with tempfile.TemporaryDirectory(dir=parent, prefix=f"{name}-") as directory:
        yield Path(directory)


def build_arguments(toolchain: Toolchain) -> dict[str, str]:
    return {"BUILD_IMAGE": toolchain.build_image, "JOBS": str(os.cpu_count() or 1)}


def stage_recipe_and_sources(checked: VerifiedComponent, dest: Path) -> None:
    name: str = checked.component.name
    component: Component = checked.component
    path: Path
    for path in component_files(component):
        if path.parts[0] in ("deps", "vendor"):
            raise BuildError(
                f"{name}: {path.as_posix()} is not allowed, {path.parts[0]}/ is reserved"
            )
        target: Path = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(component.dir / path, target)

    (dest / "sources").mkdir(parents=True)
    source: str
    archive: Path
    for source, archive in checked.archives.items():
        shutil.copyfile(archive, dest / "sources" / f"{source}.tar.gz")
