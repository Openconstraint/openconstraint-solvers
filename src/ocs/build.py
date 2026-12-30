"""Build component images in dependency order, reusing checked inputs within one command."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from ocs.internal.context import build_arguments, stage_recipe_and_sources, temporary_context
from ocs.internal.engine import ContainerEngine
from ocs.internal.licenses import VerifiedComponent, verify_component, write_notices
from ocs.internal.project import BuildError, Project
from ocs.internal.sources import SourceError
from ocs.manifest import build_order


@dataclass
class Build:
    project: Project
    engine: ContainerEngine
    checked: dict[str, VerifiedComponent] = field(default_factory=dict, init=False)
    ready: set[str] = field(default_factory=set, init=False)

    def build_component(self, name: str, *, rebuild: bool = False) -> str:
        tag: str = self.project.tag(name)
        if name in self.ready:
            return tag

        if not rebuild and self.engine.exists(tag):
            print(f"{name}: using existing image {tag}", flush=True)
        elif not rebuild and self.engine.pull_if_possible(tag):
            print(f"{name}: pulled {tag}", flush=True)
        else:
            inputs: dict[str, VerifiedComponent] = self.verify_inputs(name)
            context: Path
            with temporary_context(self.project.work, name) as context:
                need: str
                for need in self.project.components[name].needs:
                    need_tag: str = self.build_component(need)
                    self.engine.export(need_tag, "/dev-files", context / "deps" / need)

                stage_recipe_and_sources(inputs[name], context)
                inputs[name].dependencies.prepare_dependencies(context / "vendor")
                write_notices(name, inputs, context / "licenses" / name)

                print(f"{name}: building {tag}", flush=True)
                self.engine.build(
                    context,
                    tag,
                    build_args=build_arguments(self.project.toolchain),
                    no_cache=rebuild,
                )
                self.project.local_image(name, self.engine)

        self.ready.add(name)
        return tag

    def verify_inputs(self, name: str) -> dict[str, VerifiedComponent]:
        """Check the whole dependency tree before starting a dependency build."""
        project: Project = self.project
        order: list[str] = build_order(project.components, [name])
        part: str
        for part in order:
            if part in self.checked:
                continue
            try:
                self.checked[part] = verify_component(
                    project.components[part], project.toolchain, project.work / "sources"
                )
            except SourceError as error:
                raise BuildError(f"Cannot prepare {name}:\n{error}") from error
        return {part: self.checked[part] for part in order}


def build_components(
    project: Project, engine_name: str, names: Sequence[str], *, rebuild: bool = False
) -> None:
    """Build the named components, or all of them if there are no names."""
    wanted: set[str] = set(names or project.components)
    # Rejects unknown names before the engine is touched.
    order: list[str] = build_order(project.components, wanted)
    engine: ContainerEngine = ContainerEngine(engine_name)
    engine.verify()
    build: Build = Build(project, engine)
    # A dependency that was not named is built only if a named component needs a build.
    selected_names: list[str] = [name for name in order if name in wanted]
    name: str
    for name in selected_names:
        build.build_component(name, rebuild=rebuild)
