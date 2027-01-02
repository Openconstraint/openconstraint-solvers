"""Computes a content key per component. Equal keys mean an image can be reused."""

import hashlib
import json
from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path

from ocs.internal.manifest import Component, Toolchain, build_order

IMAGE: str = "ghcr.io/openconstraint/minizinc-solvers"

# Raise this when a change in ocs itself makes the same recipe build something else.
KEY_FORMAT: int = 4


def component_files(component: Component) -> list[Path]:
    """List the recipe files to hash and stage, relative to the component directory.

    OCS reads both manifests itself. Only their validated build inputs enter the key.
    """
    paths: Iterator[Path] = (
        path.relative_to(component.dir) for path in component.dir.rglob("*") if path.is_file()
    )
    return sorted(
        path
        for path in paths
        if path not in (Path("component.toml"), Path("sources.lock.toml"))
        and not any(part.startswith(".") or part.endswith("~") for part in path.parts)
    )


def _key(component: Component, toolchain: Toolchain, needs: dict[str, str]) -> str:
    files: list[list[str | bool]] = []
    path: Path
    for path in component_files(component):
        full: Path = component.dir / path
        executable: bool = bool(full.stat().st_mode & 0o100)
        files.append([path.as_posix(), executable, hashlib.sha256(full.read_bytes()).hexdigest()])
    inputs: dict[str, object] = {
        "format": KEY_FORMAT,
        "name": component.name,
        "version": component.version,
        "build_system": component.build_system,
        "licenses": component.licenses,
        "sources": [asdict(source) for source in component.sources],
        "cargo_locks": component.cargo_locks,
        "unlinked_crates": component.unlinked_crates,
        "files": files,
        "build_image": toolchain.build_image,
        "platform": toolchain.platform,
        "cpu_baseline": toolchain.cpu_baseline,
        "needs": needs,
    }
    # Only if there are any, so the keys of all other components stay as they are.
    if component.license_texts:
        inputs["license_texts"] = [asdict(text) for text in component.license_texts]
    if component.jars:
        inputs["jars"] = [asdict(jar) for jar in component.jars]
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
