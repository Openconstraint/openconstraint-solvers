"""Validate the project and check licences before running the unit suite."""

import subprocess
import sys
from pathlib import Path

from ocs.internal.licenses import verify_component
from ocs.internal.sources import SourceError
from ocs.manifest import Component, Toolchain, build_order, load_components, load_toolchain


def check_licenses(root: Path, name: str | None = None) -> None:
    toolchain: Toolchain = load_toolchain(root / "toolchains.toml")
    components: dict[str, Component] = load_components(root / "components")
    selected: list[str] = list(components) if name is None else build_order(components, [name])
    problems: list[str] = []
    part: str
    for part in selected:
        component: Component = components[part]
        print(f"{part} {component.version}: {', '.join(component.licenses)}", flush=True)
        try:
            verify_component(component, toolchain, root / ".ocs" / "sources")
        except SourceError as error:
            problems.append(str(error))
    if problems:
        raise SourceError("\n".join(problems))


def check(root: Path, name: str | None) -> int:
    check_licenses(root, name)
    return subprocess.run([sys.executable, "-m", "pytest", "tests/unit"], cwd=root).returncode
