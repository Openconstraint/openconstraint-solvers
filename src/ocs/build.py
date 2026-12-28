"""Builds a component image, or finds one that was built from the same inputs before."""

import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from ocs.containerengine import ContainerEngine, EngineError
from ocs.crates import crate_problems, vendor, write_crate_licenses
from ocs.keys import component_files, component_keys, component_tag
from ocs.manifest import (
    Component,
    Source,
    Toolchain,
    build_order,
    load_components,
    load_toolchain,
)
from ocs.sources import extract_licenses, fetch, license_problems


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


def prepare_context(project: Project, name: str, dest: Path) -> None:
    """Add the component's files, licences and sources to dest. The build has no network."""
    component: Component = project.components[name]
    cache: Path = project.work / "sources"
    path: Path
    for path in component_files(component):
        # What the component needs goes into dest/deps and its crates into dest/vendor. Its own
        # files there would be overwritten or mixed in.
        if path.parts[0] in ("deps", "vendor"):
            raise BuildError(
                f"{name}: {path.as_posix()} is not allowed, {path.parts[0]}/ is reserved"
            )
        target: Path = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(component.dir / path, target)
    extract_licenses(component, cache, dest / "licenses")
    write_crate_licenses(component, cache, dest / "licenses" / name)
    need: str
    # What a component needs can be linked into it, and its image is also published on its own.
    contains: Path = dest / "licenses" / name / "contains"
    for need in build_order(project.components, [name])[:-1]:
        extract_licenses(project.components[need], cache, contains)
        write_crate_licenses(project.components[need], cache, contains / need)
    vendor(component, cache, dest / "vendor")
    (dest / "sources").mkdir()
    source: Source
    for source in component.sources:
        shutil.copyfile(fetch(source, cache), dest / "sources" / f"{source.name}.tar.gz")


def _crate_problems(project: Project, name: str) -> list[str]:
    cache: Path = project.work / "sources"
    problems: list[str] = []
    part: str
    for part in build_order(project.components, [name]):
        problems += crate_problems(project.components[part], project.toolchain, cache)
    return problems


def _build(project: Project, name: str, engine: ContainerEngine, tag: str, push: bool) -> None:
    # Before any container starts, also those of what the component needs.
    problems: list[str] = _crate_problems(project, name)
    if problems:
        raise BuildError(f"{name} cannot be built:\n" + "\n".join(problems))
    work: Path = project.work / "work"
    work.mkdir(parents=True, exist_ok=True)
    directory: str
    with tempfile.TemporaryDirectory(dir=work, prefix=f"{name}-") as directory:
        context: Path = Path(directory)
        need: str
        for need in project.components[name].needs:
            need_tag: str = build_component(project, need, engine, push=push)
            engine.export(need_tag, "/dev-files", context / "deps" / need)
        prepare_context(project, name, context)
        print(f"{name}: building {tag}", flush=True)
        jobs: str = str(os.cpu_count() or 1)
        build_args: dict[str, str] = {"BUILD_IMAGE": project.toolchain.build_image, "JOBS": jobs}
        engine.build(context, tag, build_args=build_args)


def _refuse_unlicensed(project: Project, name: str) -> None:
    # What a component needs can be linked into it, so those licences count too.
    problems: list[str] = []
    part: str
    for part in build_order(project.components, [name]):
        problems += license_problems(project.components[part], project.toolchain)
    problems += _crate_problems(project, name)
    if problems:
        raise BuildError(f"{name} must not be published:\n" + "\n".join(problems))


def pull_if_possible(engine: ContainerEngine, tag: str) -> bool:
    try:
        return engine.pull(tag)
    except EngineError as error:
        # Building needs no registry, so a developer without a network can go on.
        print(f"warning: {error}", file=sys.stderr)
        return False


def build_component(
    project: Project, name: str, engine: ContainerEngine, *, push: bool = False
) -> str:
    """Make sure the component's image exists locally, and in the registry too if push is set."""
    tag: str = project.tag(name)
    if push:
        _refuse_unlicensed(project, name)
        # A published image is never replaced: others may already have used it. So this stops when
        # the registry does not say whether it has the image.
        if engine.pull(tag):
            print(f"{name}: already published as {tag}", flush=True)
            return tag

    if engine.exists(tag):
        print(f"{name}: using existing image {tag}", flush=True)
    elif not push and pull_if_possible(engine, tag):
        print(f"{name}: pulled {tag}", flush=True)
    else:
        _build(project, name, engine, tag, push)

    if push:
        engine.push(tag)
        print(f"{name}: published {tag}", flush=True)
    return tag
