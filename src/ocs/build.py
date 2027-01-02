"""Build component images in dependency order, reusing existing images."""

import os
import shutil
from collections.abc import Sequence
from pathlib import Path

from ocs.internal.engine import ContainerEngine, open_engine
from ocs.internal.keys import component_files
from ocs.internal.manifest import Component, build_order
from ocs.internal.project import BuildError, Project
from ocs.internal.sources.download import SourceError
from ocs.internal.sources.verify import VerifiedComponent, verify_component, write_notices


def build_component(
    project: Project, engine: ContainerEngine, name: str, *, rebuild: bool = False
) -> str:
    """Return the tag of the component's image, and build the image unless it can be reused."""
    tag: str = project.tag(name)
    if not rebuild and engine.exists(tag):
        print(f"{name}: using existing image {tag}", flush=True)
        return tag
    if not rebuild and engine.pull_if_possible(tag):
        print(f"{name}: pulled {tag}", flush=True)
        return tag

    # Check the whole dependency tree before starting a dependency build.
    order: list[str] = build_order(project.components, [name])
    try:
        inputs: dict[str, VerifiedComponent] = {
            part: verify_component(
                project.components[part], project.toolchain, project.work / "sources"
            )
            for part in order
        }
    except SourceError as error:
        raise BuildError(f"Cannot prepare {name}:\n{error}") from error

    component: Component = project.components[name]
    context: Path
    with project.temporary_directory(name) as context:
        need: str
        for need in component.needs:
            need_tag: str = build_component(project, engine, need)
            engine.export(need_tag, "/dev-files", context / "deps" / need)

        path: Path
        for path in component_files(component):
            if path.parts[0] in ("deps", "vendor"):
                raise BuildError(
                    f"{name}: {path.as_posix()} is not allowed, {path.parts[0]}/ is reserved"
                )
            target: Path = context / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(component.dir / path, target)

        (context / "sources").mkdir()
        source: str
        archive: Path
        for source, archive in inputs[name].archives.items():
            shutil.copyfile(archive, context / "sources" / f"{source}.tar.gz")

        inputs[name].dependencies.prepare_dependencies(context / "vendor")
        write_notices(name, inputs, context / "licenses" / name)

        print(f"{name}: building {tag}", flush=True)
        engine.build(
            context,
            tag,
            build_args={
                "BUILD_IMAGE": project.toolchain.build_image,
                "JOBS": str(os.cpu_count() or 1),
            },
            no_cache=rebuild,
        )
        project.local_image(name, engine)

    return tag


def build_components(
    project: Project, engine_name: str, names: Sequence[str], *, rebuild: bool = False
) -> None:
    """Build the named components, or all of them if there are no names."""
    wanted: set[str] = set(names or project.components)
    # Rejects unknown names before the engine is touched.
    order: list[str] = build_order(project.components, wanted)
    engine: ContainerEngine = open_engine(engine_name)
    # A dependency that was not named is built only if a named component needs a build.
    selected_names: list[str] = [name for name in order if name in wanted]
    name: str
    for name in selected_names:
        build_component(project, engine, name, rebuild=rebuild)
