"""Publish only the complete set of component images supplied by CI."""

from ocs.internal.engine import ContainerEngine, open_engine
from ocs.internal.manifest import build_order
from ocs.internal.project import Project
from ocs.internal.sources.verify import verify_component


def publish(project: Project, engine_name: str) -> None:
    engine: ContainerEngine = open_engine(engine_name)
    order: list[str] = build_order(project.components, project.components)
    tags: list[str] = [project.local_image(name, engine) for name in order]
    name: str
    for name in order:
        verify_component(project.components[name], project.toolchain, project.work / "sources")

    def published(tag: str) -> bool:
        found: bool = engine.remote_exists(tag)
        if found:
            print(f"already published: {tag}", flush=True)
        return found

    # Check every tag before the first push. An uncertain answer here aborts the batch.
    missing: list[str] = [tag for tag in tags if not published(tag)]
    tag: str
    for tag in missing:
        # A publisher outside the workflow can have pushed this tag since the first check.
        if not published(tag):
            engine.push(tag)
            print(f"published: {tag}", flush=True)
