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


class _NeededTag(Protocol):
    """A DT_NEEDED tag. pyelftools sets `needed` with setattr, so checkers miss it."""

    needed: str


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
            cast(_NeededTag, tag).needed for tag in dynamic.iter_tags("DT_NEEDED")
        )
        versions: set[str] = set()
        section: Section | None = elf.get_section_by_name(".gnu.version_r")
        if section is not None:
            if not isinstance(section, GNUVerNeedSection):
                raise ELFError(".gnu.version_r has the wrong section type")
            _: Version
            entries: Iterator[VersionAuxiliary]
            for _, entries in section.iter_versions():
                versions.update(entry.name for entry in entries)
        return ElfInfo(needed, tuple(sorted(versions)))


def _is_new_glibc(version: str) -> bool:
    if not version.startswith("GLIBC_"):
        return False
    match: re.Match[str] | None = re.fullmatch(r"GLIBC_(\d+(?:\.\d+)*)", version)
    # Names such as GLIBC_ABI_DT_RELR stand for features of newer versions.
    return match is None or tuple(map(int, match[1].split("."))) > NEWEST_GLIBC


def elf_problems(info: ElfInfo, own_libraries: set[str]) -> list[str]:
    problems: list[str] = [
        f"needs {library}, which is neither glibc nor ours"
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


def check_tree(tree: Path) -> list[str]:
    files: list[Path] = sorted(path for path in tree.rglob("*") if path.is_file())
    own_libraries: set[str] = {path.name for path in files if ".so" in path.name}
    problems: list[str] = []
    path: Path
    for path in files:
        name: str = path.relative_to(tree).as_posix()
        try:
            info: ElfInfo | None = read_elf(path)
        except (ELFError, ValueError) as error:
            problems.append(f"{name}: damaged ELF file: {error}")
            continue
        if info:
            problems += [f"{name}: {problem}" for problem in elf_problems(info, own_libraries)]
    return problems
