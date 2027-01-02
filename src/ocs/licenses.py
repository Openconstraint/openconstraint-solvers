"""List licences and verify the source archives and licence files for every component."""

from ocs.internal.manifest import Component
from ocs.internal.project import Project
from ocs.internal.sources.download import SourceError
from ocs.internal.sources.verify import verify_component


def check_licenses(project: Project) -> None:
    problems: list[str] = []
    component: Component
    for component in project.components.values():
        print(f"{component.name} {component.version}: {', '.join(component.licenses)}", flush=True)
        try:
            verify_component(component, project.toolchain, project.work / "sources")
        except SourceError as error:
            problems.append(str(error))
    if problems:
        raise SourceError("\n".join(problems))
