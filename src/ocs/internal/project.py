"""The checked-out project and its expected component images."""

import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from ocs.internal.engine import ContainerEngine
from ocs.internal.keys import component_keys, component_tag
from ocs.internal.manifest import Component, Toolchain, load_components, load_toolchain


class BuildError(RuntimeError):
    """A component cannot be built, assembled or published."""


@dataclass(frozen=True)
class Project:
    root: Path
    components: dict[str, Component]
    toolchain: Toolchain
    keys: dict[str, str]
    work: Path

    def tag(self, name: str) -> str:
        """Name the component's image."""
        return component_tag(self.components[name], self.toolchain, self.keys[name])

    def local_image(self, name: str, engine: ContainerEngine) -> str:
        tag: str = self.tag(name)
        if not engine.exists(tag):
            raise BuildError(f"{name}: there is no local image {tag}")
        return tag

    @contextmanager
    def temporary_directory(self, name: str) -> Generator[Path]:
        """Yield a new directory under work/, and remove it afterwards."""
        parent: Path = self.work / "work"
        parent.mkdir(parents=True, exist_ok=True)
        directory: str
        with tempfile.TemporaryDirectory(dir=parent, prefix=f"{name}-") as directory:
            yield Path(directory)


def load_project(root: Path) -> Project:
    components: dict[str, Component] = load_components(root / "components")
    toolchain: Toolchain = load_toolchain(root / "toolchains.toml")
    keys: dict[str, str] = component_keys(components, toolchain)
    return Project(root, components, toolchain, keys, root / ".ocs")
