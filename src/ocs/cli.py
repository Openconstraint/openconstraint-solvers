"""The `ocs` command. Parses arguments and prints results; the work is done elsewhere."""

import argparse
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from ocs.assemble import assemble
from ocs.build import build_components
from ocs.internal.base import BaseImageError, update
from ocs.internal.distribution import CollisionError
from ocs.internal.engine import NAMES, EngineError, default_engine
from ocs.internal.manifest import ManifestError, load_toolchain
from ocs.internal.project import BuildError, Project, load_project
from ocs.internal.sources import SourceError
from ocs.licenses import check_licenses
from ocs.publish import publish
from ocs.test import run_tests


class _RejectRepeatedOption(argparse.Action):
    """Store an option's value, but refuse the option when it is given twice.

    The justfile recipes pass options before the user's own arguments: `just test` runs
    `ocs test --engine podman --target image "$@"`. By default argparse keeps the last value, so
    `just test --engine docker` would silently override the recipe.
    """

    # The namespace of the last parse that gave this option. Comparing the value with the default
    # is not enough, because the user may give the default value explicitly.
    _last_namespace: argparse.Namespace | None = None

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: str | Sequence[object] | None,
        option_string: str | None = None,
    ) -> None:
        if namespace is self._last_namespace:
            raise argparse.ArgumentError(
                self, "may be given only once; a just recipe may give it already"
            )
        self._last_namespace = namespace
        setattr(namespace, self.dest, values)


def _find_root() -> Path:
    here: Path = Path.cwd()
    path: Path
    for path in (here, *here.parents):
        if (path / "toolchains.toml").is_file():
            return path
    raise ManifestError(f"no toolchains.toml in {here} or above it")


def _licenses(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    check_licenses(project)
    return 0


def _build(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    build_components(project, args.engine, args.names, rebuild=args.rebuild)
    return 0


def _publish(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    publish(project, args.engine)
    return 0


def _assemble(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    assemble(project, args.engine, args.version)
    return 0


def _test(args: argparse.Namespace) -> int:
    project: Project = load_project(_find_root())
    return run_tests(
        project,
        args.engine,
        target=args.target,
        solver=args.solver,
        version=args.version,
    )


def _update_base_image(args: argparse.Namespace) -> int:
    path: Path = _find_root() / "toolchains.toml"
    changed: bool = update(path, subprocess.run)
    image: str = load_toolchain(path).base_image
    print(f"updated to {image}" if changed else f"already the newest: {image}")
    return 0


def _add_engine(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--engine",
        action=_RejectRepeatedOption,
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
        "assemble", help="make the images and archive from local component images"
    )
    assemble_.add_argument("--version", default="dev", help="default: dev")
    _add_engine(assemble_)
    assemble_.set_defaults(run=_assemble)

    test: argparse.ArgumentParser = commands.add_parser(
        "test", help="run conformance tests on an existing package"
    )
    test.add_argument(
        "solver", nargs="?", help="test this solver component only (default: all solvers)"
    )
    test.add_argument(
        "--target",
        action=_RejectRepeatedOption,
        choices=("image", "archive"),
        default="image",
        help="package format to test (default: image)",
    )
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
    parser: argparse.ArgumentParser = _parser()
    args: argparse.Namespace = parser.parse_args(argv)
    # argparse checks `choices` only on the command line, not on the default from $OCS_ENGINE.
    if "engine" in args and args.engine not in NAMES:
        parser.error(f"OCS_ENGINE is {args.engine!r}, use one of: {', '.join(NAMES)}")
    try:
        return args.run(args)
    except ERRORS as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
