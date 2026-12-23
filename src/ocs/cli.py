"""The `ocs` command. Parses arguments and prints results; the work is done elsewhere."""

import argparse
import sys
import tempfile
from pathlib import Path

from ocs import sources
from ocs.manifest import ManifestError, load_components, load_toolchain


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


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ocs", description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="command")
    licenses = commands.add_parser("licenses", help="list licences and check their files")
    licenses.set_defaults(run=_licenses)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return args.run(args)
    except (ManifestError, sources.SourceError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
