"""Only Rust needs extra dependencies outside the pinned source archives."""

from pathlib import Path

from ocs.internal.manifest import Component, Toolchain
from ocs.internal.strategies import rust


class Native:
    def prepare_dependencies(self, dest: Path) -> None:
        pass

    def write_notices(self, dest: Path) -> str:
        return ""


type Dependencies = Native | rust.Rust


def check_dependencies(
    component: Component, archives: dict[str, Path], toolchain: Toolchain, cache: Path
) -> Dependencies:
    if component.build_system == "rust":
        return rust.check_dependencies(component, archives, toolchain, cache)
    return Native()
