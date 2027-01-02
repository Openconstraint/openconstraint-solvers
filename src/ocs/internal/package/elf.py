"""Checks which libraries and which glibc a binary needs."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from io import BufferedReader
from pathlib import Path
from typing import Protocol, cast

from elftools.common.exceptions import ELFError
from elftools.elf.dynamic import DynamicSection
from elftools.elf.elffile import ELFFile
from elftools.elf.gnuversions import GNUVerNeedSection, Version, VersionAuxiliary
from elftools.elf.sections import Section

from ocs.internal.package.distribution import stays_inside

NEWEST_GLIBC: tuple[int, int] = (2, 28)

GLIBC_LIBRARIES: frozenset[str] = frozenset(
    {
        "ld-linux-x86-64.so.2",
        "libc.so.6",
        "libdl.so.2",
        "libm.so.6",
        "libpthread.so.0",
        "librt.so.1",
    }
)


@dataclass(frozen=True)
class ElfInfo:
    needed: tuple[str, ...]
    versions: tuple[str, ...]
    run_path: str = ""
    is_program: bool = False


class _NeededTag(Protocol):
    """A DT_NEEDED tag. pyelftools sets `needed` with setattr, so checkers miss it."""

    needed: str


class _RunPathTag(Protocol):
    """A DT_RUNPATH or DT_RPATH tag, with attributes set in the same way."""

    runpath: str
    rpath: str


def _tags(dynamic: DynamicSection, kind: str) -> Iterator[object]:
    """Yield the tags as plain objects, which can be cast to the protocols above.

    PyCharm rejects a cast straight from DynamicTag, which does not declare those attributes.
    """
    return dynamic.iter_tags(kind)


def read_elf(path: Path) -> ElfInfo | None:
    """Return what a program or library needs, or None if it is not a dynamic ELF file."""
    file: BufferedReader
    with path.open("rb") as file:
        if file.read(4) != b"\x7fELF":
            return None
        elf: ELFFile = ELFFile(file)
        dynamic: Section | None = elf.get_section_by_name(".dynamic")
        if dynamic is None:
            return None
        if not isinstance(dynamic, DynamicSection):
            raise ELFError(".dynamic has the wrong section type")
        needed: tuple[str, ...] = tuple(
            cast(_NeededTag, tag).needed for tag in _tags(dynamic, "DT_NEEDED")
        )
        # The loader ignores DT_RPATH if there is a DT_RUNPATH.
        run_paths: list[str] = [
            cast(_RunPathTag, tag).runpath for tag in _tags(dynamic, "DT_RUNPATH")
        ] or [cast(_RunPathTag, tag).rpath for tag in _tags(dynamic, "DT_RPATH")]
        versions: set[str] = set()
        section: Section | None = elf.get_section_by_name(".gnu.version_r")
        if section is not None:
            if not isinstance(section, GNUVerNeedSection):
                raise ELFError(".gnu.version_r has the wrong section type")
            _: Version
            entries: Iterator[VersionAuxiliary]
            for _, entries in section.iter_versions():
                versions.update(entry.name for entry in entries)
        # Only a program names the loader that starts it.
        is_program: bool = any(elf.iter_segments("PT_INTERP"))
        return ElfInfo(needed, tuple(sorted(versions)), ":".join(run_paths), is_program)


def _is_new_glibc(version: str) -> bool:
    if not version.startswith("GLIBC_"):
        return False
    match: re.Match[str] | None = re.fullmatch(r"GLIBC_(\d+(?:\.\d+)*)", version)
    # Names such as GLIBC_ABI_DT_RELR stand for features of newer versions.
    return match is None or tuple(map(int, match[1].split("."))) > NEWEST_GLIBC


def elf_problems(info: ElfInfo, own_libraries: set[str]) -> list[str]:
    """Check one file. own_libraries are those of ours that the loader finds for it."""
    problems: list[str] = [
        f"needs {library}, which is neither glibc nor on its run path"
        for library in info.needed
        if library not in GLIBC_LIBRARIES and library not in own_libraries
    ]
    newest: str = ".".join(map(str, NEWEST_GLIBC))
    problems += [
        f"needs {version}, but {newest} is the newest glibc we may rely on"
        for version in info.versions
        if _is_new_glibc(version)
    ]
    return problems


def _run_path_directories(tree: Path, path: Path, info: ElfInfo) -> dict[str, Path | None]:
    """Map each entry of the run path to its directory, or to None if it leaves the tree.

    The tree may be unpacked anywhere, so only entries that start at $ORIGIN can stay inside.
    """
    if not info.run_path:
        return {}  # the loader ignores an empty run path, but not an empty entry in a longer one
    # $ORIGIN is the directory of the program itself, but of the link through which a library
    # was opened.
    origin: Path = (path.resolve() if info.is_program else path).parent
    directories: dict[str, Path | None] = {}
    entry: str
    for entry in info.run_path.split(":"):
        start: str
        _: str
        rest: str
        start, _, rest = entry.replace("${ORIGIN}", "$ORIGIN").partition("/")
        way: Path = Path(rest.lstrip("/"))
        inside: bool = start == "$ORIGIN" and stays_inside(tree, origin, way)
        # Not resolved: a missing directory followed by .. leads nowhere.
        directories[entry] = origin / way if inside else None
    return directories


def check_tree(tree: Path) -> list[str]:
    """Check every ELF file by itself, under each of its names.

    A library must find what it needs on its own run path, even if the program that opens it may
    have loaded that already. Solver libraries are opened at run time, so no file tells us that.
    """
    files: list[Path] = sorted(path for path in tree.rglob("*") if path.is_file())
    problems: list[str] = []
    path: Path
    for path in files:
        name: str = path.relative_to(tree).as_posix()
        try:
            info: ElfInfo | None = read_elf(path)
        except (ELFError, ValueError) as error:
            problems.append(f"{name}: damaged ELF file: {error}")
            continue
        if not info:
            continue
        found: set[str] = set()
        entry: str
        directory: Path | None
        for entry, directory in _run_path_directories(tree, path, info).items():
            if directory is None:
                problems.append(f"{name}: has {entry!r} on its run path, which leaves the tree")
            elif directory.is_dir():
                found.update(file.name for file in directory.iterdir() if file.is_file())
        problems += [f"{name}: {problem}" for problem in elf_problems(info, found)]
    return problems
