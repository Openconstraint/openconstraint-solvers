"""List licences and verify the source archives and licence files for every component."""

from pathlib import Path

from ocs.internal.licenses import verify_component
from ocs.internal.sources import SourceError
from ocs.manifest import Component, Toolchain, load_components, load_toolchain


def check_licenses(root: Path) -> None:
    toolchain: Toolchain = load_toolchain(root / "toolchains.toml")
    components: dict[str, Component] = load_components(root / "components")
    problems: list[str] = []
    component: Component
    for component in components.values():
        print(f"{component.name} {component.version}: {', '.join(component.licenses)}", flush=True)
        try:
            verify_component(component, toolchain, root / ".ocs" / "sources")
        except SourceError as error:
            problems.append(str(error))
    if problems:
        raise SourceError("\n".join(problems))
