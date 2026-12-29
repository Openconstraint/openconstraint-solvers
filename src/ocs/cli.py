"""The `ocs` command. Parses arguments and prints results; the work is done elsewhere."""

import argparse
import subprocess
import sys
from pathlib import Path

from ocs.assemble import assemble
from ocs.build import Build
from ocs.internal.base import BaseImageError, update
from ocs.internal.distribution import NAME, CollisionError, archive_path
from ocs.internal.engine import NAMES, ContainerEngine, EngineError, default_engine
from ocs.internal.licenses import verify_component
from ocs.internal.project import BuildError, Project, load_project
from ocs.internal.sources import SourceError
from ocs.manifest import (
    Component,
    ManifestError,
    Toolchain,
    build_order,
    load_components,
    load_toolchain,
)
from ocs.publish import publish


def _find_root() -> Path:
    here: Path = Path.cwd()
    path: Path
    for path in (here, *here.parents):
        if (path / "toolchains.toml").is_file():
            return path
    raise ManifestError(f"no toolchains.toml in {here} or above it")


def _licenses(args: argparse.Namespace) -> int:
    root: Path = _find_root()
    toolchain: Toolchain = load_toolchain(root / "toolchains.toml")
    cache: Path = root / ".ocs" / "sources"
    problems: list[str] = []
    component: Component
    for component in load_components(root / "components").values():
        print(f"{component.name} {component.version}: {', '.join(component.licenses)}")
        try:
            verify_component(component, toolchain, cache)
        except SourceError as error:
            problems.append(str(error))
    problem: str
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    return 1 if problems else 0


def _build(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    wanted: set[str] = set(args.names or project.components)
    order: list[str] = build_order(project.components, wanted)
    engine: ContainerEngine = ContainerEngine(args.engine)
    engine.verify()
    build: Build = Build(project, engine)
    name: str
    for name in order:
        if name in wanted:
            build.build_component(name, rebuild=args.rebuild)
    return 0


def _publish(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    engine: ContainerEngine = ContainerEngine(args.engine)
    engine.verify()
    publish(project, engine)
    return 0


def _assemble(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    engine: ContainerEngine = ContainerEngine(args.engine)
    engine.verify()
    assemble(project, engine, args.version, build_missing=not args.no_build)
    return 0


def _test(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    target: str = args.target or args.engine
    built_by: str = args.engine if target == "archive" else target
    found: bool = archive_path(project, built_by, args.version).is_file()
    if target != "archive":
        engine: ContainerEngine = ContainerEngine(target)
        engine.verify()
        found = found and engine.exists(f"{NAME}:{args.version}")
    if not found:
        raise BuildError(
            f"nothing to test, run this first: "
            f"ocs assemble --engine {built_by} --version {args.version}"
        )
    command: list[str] = [sys.executable, "-m", "pytest", "tests/conformance", "-n", "4"]
    command += ["--dist", "loadgroup", "--target", target, "--archive-engine", built_by]
    command += ["--package-version", args.version]
    if args.solver:
        command += ["--solver", args.solver]
    return subprocess.run(command, cwd=project.root).returncode


def _update_base_image(args: argparse.Namespace) -> int:
    path: Path = _find_root() / "toolchains.toml"
    changed: bool = update(path, subprocess.run)
    image: str = load_toolchain(path).base_image
    print(f"updated to {image}" if changed else f"already the newest: {image}")
    return 0


def _add_engine(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--engine",
        choices=NAMES,
        default=default_engine(),
        help="container tool (default: $OCS_ENGINE, else podman if it is installed)",
    )


def _parser() -> argparse.ArgumentParser:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="ocs", description="Build, assemble and test the openconstraint-solvers package."
    )
    commands: argparse._SubParsersAction[argparse.ArgumentParser] = parser.add_subparsers(
        required=True, metavar="command"
    )
    licenses: argparse.ArgumentParser = commands.add_parser(
        "licenses", help="list licences and check their files"
    )
    licenses.set_defaults(run=_licenses)

    build: argparse.ArgumentParser = commands.add_parser(
        "build", help="build components, or reuse existing images"
    )
    build.add_argument("names", nargs="*", metavar="name", help="default: all components")
    build.add_argument(
        "--rebuild",
        action="store_true",
        help="rebuild selected components without image or layer caches",
    )
    _add_engine(build)
    build.set_defaults(run=_build)

    publish_: argparse.ArgumentParser = commands.add_parser(
        "publish", help="publish the complete set of tested local components (needs skopeo)"
    )
    _add_engine(publish_)
    publish_.set_defaults(run=_publish)

    assemble_: argparse.ArgumentParser = commands.add_parser(
        "assemble", help="make the images and the archive"
    )
    assemble_.add_argument("--version", default="dev", help="default: dev")
    assemble_.add_argument(
        "--no-build", action="store_true", help="stop if a component has no local image"
    )
    _add_engine(assemble_)
    assemble_.set_defaults(run=_assemble)

    test: argparse.ArgumentParser = commands.add_parser("test", help="run the conformance tests")
    test.add_argument("--target", choices=(*NAMES, "archive"), help="default: the engine")
    test.add_argument("--solver", help="test this component only")
    test.add_argument("--version", default="dev", help="default: dev")
    _add_engine(test)
    test.set_defaults(run=_test)

    base: argparse.ArgumentParser = commands.add_parser(
        "update-base-image",
        help="pin the newest Debian image, and copy it to our registry (needs skopeo and a login)",
    )
    base.set_defaults(run=_update_base_image)
    return parser


ERRORS: tuple[type[Exception], ...] = (
    ManifestError,
    SourceError,
    EngineError,
    BuildError,
    CollisionError,
    BaseImageError,
)


def main(argv: list[str] | None = None) -> int:
    args: argparse.Namespace = _parser().parse_args(argv)
    try:
        return args.run(args)
    except ERRORS as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
