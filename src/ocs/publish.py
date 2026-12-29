"""Publish only the complete set of component images supplied by CI."""

from ocs.internal.engine import ContainerEngine
from ocs.internal.licenses import verify_component
from ocs.internal.project import Project
from ocs.manifest import build_order


def publish(project: Project, engine: ContainerEngine) -> None:
    order: list[str] = build_order(project.components, project.components)
    tags: list[str] = [project.local_image(name, engine) for name in order]
    name: str
    for name in order:
        verify_component(project.components[name], project.toolchain, project.work / "sources")

    # Check every tag before the first push. An uncertain answer here aborts the batch.
    missing: list[str] = []
    tag: str
    for tag in tags:
        if engine.remote_exists(tag):
            print(f"already published: {tag}", flush=True)
        else:
            missing.append(tag)

    for tag in missing:
        # A publisher outside the workflow can have pushed this tag since the first check.
        if engine.remote_exists(tag):
            print(f"already published: {tag}", flush=True)
            continue
        engine.push(tag)
        print(f"published: {tag}", flush=True)
