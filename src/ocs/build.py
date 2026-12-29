"""Builds a component image, or finds one that was built from the same inputs before."""

import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from ocs.containerengine import ContainerEngine, EngineError
from ocs.internal.licenses import VerifiedComponent, verify_component
from ocs.internal.sources import SourceError
from ocs.keys import component_files, component_keys, component_tag
from ocs.manifest import (
    Component,
    Toolchain,
    build_order,
    load_components,
    load_toolchain,
)


class BuildError(RuntimeError):
    """A component cannot be built or published."""


@dataclass(frozen=True)
class Project:
    root: Path
    components: dict[str, Component]
    toolchain: Toolchain
    keys: dict[str, str]
    work: Path

    def tag(self, name: str) -> str:
        """Name the component's image."""
        return component_tag(self.components[name], self.toolchain, self.keys[name])


def load_project(root: Path) -> Project:
    components: dict[str, Component] = load_components(root / "components")
    toolchain: Toolchain = load_toolchain(root / "toolchains.toml")
    keys: dict[str, str] = component_keys(components, toolchain)
    return Project(root, components, toolchain, keys, root / ".ocs")


@dataclass
class Build:
    """Share checked inputs and completed images within one command."""

    project: Project
    engine: ContainerEngine
    push: bool = False
    checked: dict[str, VerifiedComponent] = field(default_factory=dict, init=False)
    ready: set[str] = field(default_factory=set, init=False)

    def build_component(self, name: str, *, rebuild: bool = False) -> str:
        tag: str = self.project.tag(name)
        if name in self.ready:
            return tag

        if self.push:
            self._publish(name, tag)
        elif not rebuild and self.engine.exists(tag):
            print(f"{name}: using existing image {tag}", flush=True)
        elif not rebuild and pull_if_possible(self.engine, tag):
            print(f"{name}: pulled {tag}", flush=True)
        else:
            self._compile(name, tag, self.verify_inputs(name), rebuild)

        self.ready.add(name)
        return tag

    def _publish(self, name: str, tag: str) -> None:
        # Check even local images. Never replace a published tag.
        inputs: dict[str, VerifiedComponent] = self.verify_inputs(name)
        if self.engine.pull(tag):
            print(f"{name}: already published as {tag}", flush=True)
            return
        if not self.engine.exists(tag):
            self._compile(name, tag, inputs, rebuild=False)
        self.engine.push(tag)
        print(f"{name}: published {tag}", flush=True)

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

    def _compile(
        self, name: str, tag: str, inputs: dict[str, VerifiedComponent], rebuild: bool
    ) -> None:
        work: Path = self.project.work / "work"
        work.mkdir(parents=True, exist_ok=True)
        directory: str
        with tempfile.TemporaryDirectory(dir=work, prefix=f"{name}-") as directory:
            context: Path = Path(directory)
            need: str
            for need in self.project.components[name].needs:
                need_tag: str = self.build_component(need)
                self.engine.export(need_tag, "/dev-files", context / "deps" / need)
            prepare_context(name, inputs, context)
            print(f"{name}: building {tag}", flush=True)
            build_args: dict[str, str] = {
                "BUILD_IMAGE": self.project.toolchain.build_image,
                "JOBS": str(os.cpu_count() or 1),
            }
            self.engine.build(context, tag, build_args=build_args, no_cache=rebuild)


def prepare_context(name: str, inputs: dict[str, VerifiedComponent], dest: Path) -> None:
    """Stage only this component's sources, but include notices for everything it links."""
    checked: VerifiedComponent = inputs[name]
    component: Component = checked.component
    path: Path
    for path in component_files(component):
        if path.parts[0] in ("deps", "vendor"):
            raise BuildError(
                f"{name}: {path.as_posix()} is not allowed, {path.parts[0]}/ is reserved"
            )
        target: Path = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(component.dir / path, target)

    (dest / "sources").mkdir(parents=True)
    source: str
    archive: Path
    for source, archive in checked.archives.items():
        shutil.copyfile(archive, dest / "sources" / f"{source}.tar.gz")
    checked.dependencies.prepare_dependencies(dest / "vendor")

    licenses: Path = dest / "licenses" / name
    checked.write_notices(licenses)
    part: str
    dependency: VerifiedComponent
    for part, dependency in inputs.items():
        if part != name:
            dependency.write_notices(licenses / "contains" / part)


def pull_if_possible(engine: ContainerEngine, tag: str) -> bool:
    try:
        return engine.pull(tag)
    except EngineError as error:
        # Building needs no registry, so a developer without a network can go on.
        print(f"warning: {error}", file=sys.stderr)
        return False
