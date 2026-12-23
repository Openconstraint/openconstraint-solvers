"""The `ocs` command. Parses arguments and prints results; the work is done elsewhere."""

import argparse
import sys
import tempfile
from pathlib import Path

from ocs import sources
from ocs.assemble import CollisionError, assemble
from ocs.build import BuildError, build_component, load_project
from ocs.engine import NAMES, Engine, EngineError, default_engine
from ocs.manifest import ManifestError, build_order, load_components, load_toolchain


def _find_root() -> Path:
    here = Path.cwd()
    for path in (here, *here.parents):
        if (path / "toolchains.toml").is_file():
            return path
    raise ManifestError(f"no toolchains.toml in {here} or above it")


def _licenses(args: argparse.Namespace) -> int:
    root = _find_root()
    toolchain = load_toolchain(root / "toolchains.toml")
    problems = []
    for component in load_components(root / "components").values():
        print(f"{component.name} {component.version}: {', '.join(component.licenses)}")
        problems += sources.license_problems(component, toolchain)
        with tempfile.TemporaryDirectory() as directory:
            try:
                sources.extract_licenses(component, root / ".ocs" / "sources", Path(directory))
            except sources.SourceError as error:
                problems.append(str(error))
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    return 1 if problems else 0


def _build(args: argparse.Namespace) -> int:
    project = load_project(_find_root())
    wanted = args.names or project.components
    order = build_order(project.components, wanted)
    engine = Engine(args.engine)
    engine.verify()
    for name in order:
        if name in wanted:
            build_component(project, name, engine, push=args.push)
    return 0


def _assemble(args: argparse.Namespace) -> int:
    project = load_project(_find_root())
    engine = Engine(args.engine)
    engine.verify()
    assemble(project, engine, args.version)
    return 0


def _add_engine(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--engine",
        choices=NAMES,
        default=default_engine(),
        help="container tool (default: $OCS_ENGINE, else podman if it is installed)",
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ocs", description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="command")
    licenses = commands.add_parser("licenses", help="list licences and check their files")
    licenses.set_defaults(run=_licenses)

    build = commands.add_parser("build", help="build components, or reuse existing images")
    build.add_argument("names", nargs="*", metavar="name", help="default: all components")
    build.add_argument("--push", action="store_true", help="publish the images")
    _add_engine(build)
    build.set_defaults(run=_build)

    assemble_ = commands.add_parser("assemble", help="make the images and the archive")
    assemble_.add_argument("--version", default="dev", help="default: dev")
    _add_engine(assemble_)
    assemble_.set_defaults(run=_assemble)
    return parser


ERRORS = (ManifestError, sources.SourceError, EngineError, BuildError, CollisionError)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return args.run(args)
    except ERRORS as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
