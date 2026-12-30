"""The `ocs` command. Parses arguments and prints results; the work is done elsewhere."""

import argparse
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from ocs.assemble import assemble
from ocs.build import Build
from ocs.check import check, check_licenses
from ocs.internal.base import BaseImageError, update
from ocs.internal.distribution import CollisionError
from ocs.internal.engine import NAMES, ContainerEngine, EngineError, default_engine
from ocs.internal.project import BuildError, Project, load_project
from ocs.internal.sources import SourceError
from ocs.manifest import ManifestError, build_order, load_toolchain
from ocs.publish import publish
from ocs.test import run_tests


def _find_root() -> Path:
    here: Path = Path.cwd()
    path: Path
    for path in (here, *here.parents):
        if (path / "toolchains.toml").is_file():
            return path
    raise ManifestError(f"no toolchains.toml in {here} or above it")


def _check(args: argparse.Namespace) -> int:
    return check(_find_root(), args.name)


def _licenses(args: argparse.Namespace) -> int:
    check_licenses(_find_root())
    return 0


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
    return run_tests(
        project,
        args.engine,
        target=args.target,
        solver=args.solver,
        version=args.version,
        assemble_first=not args.no_assemble,
    )


def _update_base_image(args: argparse.Namespace) -> int:
    path: Path = _find_root() / "toolchains.toml"
    changed: bool = update(path, subprocess.run)
    image: str = load_toolchain(path).base_image
    print(f"updated to {image}" if changed else f"already the newest: {image}")
    return 0


class _Once(argparse.Action):
    """Refuse a repeated option, so that nothing overrides what a just recipe passes."""

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: str | Sequence[object] | None,
        option_string: str | None = None,
    ) -> None:
        # The default cannot tell: the given value may be the very same string.
        given: str = f"{self.dest}_given"
        if hasattr(namespace, given):
            message: str = "may be given only once; a just recipe may give it already"
            parser.error(f"{option_string} {message}")
        setattr(namespace, given, True)
        setattr(namespace, self.dest, values)


def _add_engine(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--engine",
        action=_Once,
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
    check_: argparse.ArgumentParser = commands.add_parser(
        "check", help="validate the project, check licences and run unit tests"
    )
    check_.add_argument(
        "name", nargs="?", help="check licences for this component and its dependencies"
    )
    check_.set_defaults(run=_check)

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

    test: argparse.ArgumentParser = commands.add_parser(
        "test", help="assemble the package and run the conformance tests"
    )
    test.add_argument(
        "solver", nargs="?", help="test this solver component only (default: all solvers)"
    )
    test.add_argument(
        "--target", action=_Once, choices=(*NAMES, "archive"), help="default: the engine"
    )
    test.add_argument("--version", default="dev", help="default: dev")
    test.add_argument(
        "--no-assemble",
        action="store_true",
        help="use the existing images and archive instead of assembling first",
    )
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
    parser: argparse.ArgumentParser = _parser()
    args: argparse.Namespace = parser.parse_args(argv)
    try:
        return args.run(args)
    except ERRORS as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
