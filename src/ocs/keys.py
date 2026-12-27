"""Computes a content key per component. Equal keys mean an image can be reused."""

import hashlib
import json
from collections.abc import Iterator
from pathlib import Path

from ocs.manifest import Component, Toolchain, build_order

IMAGE: str = "ghcr.io/openconstraint/minizinc-solvers"

# Raise this when a change in ocs itself makes the same recipe build something else.
KEY_FORMAT: int = 2

# Tables that do not affect the build.
NOT_BUILD_INPUT: tuple[str, ...] = ("solver", "update")


def component_files(component: Component) -> list[Path]:
    """List the files that belong to the component, relative to its directory.

    Hidden files and editor backups do not count. Builds must not see them either, or a file
    outside the key could change a build.
    """
    paths: Iterator[Path] = (
        path.relative_to(component.dir) for path in component.dir.rglob("*") if path.is_file()
    )
    return sorted(
        path
        for path in paths
        if not any(part.startswith(".") or part.endswith("~") for part in path.parts)
    )


def _key(component: Component, toolchain: Toolchain, needs: dict[str, str]) -> str:
    files: list[list[str | bool]] = []
    path: Path
    for path in component_files(component):
        if path == Path("component.toml"):
            continue
        full: Path = component.dir / path
        executable: bool = bool(full.stat().st_mode & 0o100)
        files.append([path.as_posix(), executable, hashlib.sha256(full.read_bytes()).hexdigest()])
    inputs: dict[str, object] = {
        "format": KEY_FORMAT,
        "manifest": {k: v for k, v in component.raw.items() if k not in NOT_BUILD_INPUT},
        "files": files,
        "build_image": toolchain.build_image,
        "platform": toolchain.platform,
        "cpu_baseline": toolchain.cpu_baseline,
        "needs": needs,
    }
    text: str = json.dumps(inputs, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def component_keys(components: dict[str, Component], toolchain: Toolchain) -> dict[str, str]:
    keys: dict[str, str] = {}
    name: str
    for name in build_order(components, components):
        component: Component = components[name]
        keys[name] = _key(component, toolchain, {need: keys[need] for need in component.needs})
    return keys


def component_tag(component: Component, toolchain: Toolchain, key: str) -> str:
    version: str = f"{component.version}-{toolchain.platform}-{key[:16]}"
    return f"{IMAGE}/components/{component.name}:{version}"
