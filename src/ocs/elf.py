"""Checks which libraries and which glibc a binary needs."""

import re
from dataclasses import dataclass
from pathlib import Path

from elftools.common.exceptions import ELFError
from elftools.elf.dynamic import DynamicSection
from elftools.elf.elffile import ELFFile
from elftools.elf.gnuversions import GNUVerNeedSection

NEWEST_GLIBC = (2, 28)

GLIBC_LIBRARIES = frozenset(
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


def read_elf(path: Path) -> ElfInfo | None:
    """Return what a program or library needs, or None if it is not a dynamic ELF file."""
    with path.open("rb") as file:
        if file.read(4) != b"\x7fELF":
            return None
        elf = ELFFile(file)
        dynamic = elf.get_section_by_name(".dynamic")
        if dynamic is None:
            return None
        if not isinstance(dynamic, DynamicSection):
            raise ELFError(".dynamic has the wrong section type")
        # pyelftools sets tag.needed with setattr, so type checkers cannot see it.
        needed = tuple(
            tag.needed  # type: ignore[attr-defined]
            for tag in dynamic.iter_tags("DT_NEEDED")
        )
        versions: set[str] = set()
        section = elf.get_section_by_name(".gnu.version_r")
        if section is not None:
            if not isinstance(section, GNUVerNeedSection):
                raise ELFError(".gnu.version_r has the wrong section type")
            for _, entries in section.iter_versions():
                versions.update(entry.name for entry in entries)
        return ElfInfo(needed, tuple(sorted(versions)))


def _is_new_glibc(version: str) -> bool:
    if not version.startswith("GLIBC_"):
        return False
    match = re.fullmatch(r"GLIBC_(\d+(?:\.\d+)*)", version)
    # Names such as GLIBC_ABI_DT_RELR stand for features of newer versions.
    return match is None or tuple(map(int, match[1].split("."))) > NEWEST_GLIBC


def elf_problems(info: ElfInfo, own_libraries: set[str]) -> list[str]:
    problems = [
        f"needs {library}, which is neither glibc nor ours"
        for library in info.needed
        if library not in GLIBC_LIBRARIES and library not in own_libraries
    ]
    newest = ".".join(map(str, NEWEST_GLIBC))
    problems += [
        f"needs {version}, but {newest} is the newest glibc we may rely on"
        for version in info.versions
        if _is_new_glibc(version)
    ]
    return problems


def check_tree(tree: Path) -> list[str]:
    files = sorted(path for path in tree.rglob("*") if path.is_file())
    own_libraries = {path.name for path in files if ".so" in path.name}
    problems = []
    for path in files:
        name = path.relative_to(tree).as_posix()
        try:
            info = read_elf(path)
        except (ELFError, ValueError) as error:
            problems.append(f"{name}: damaged ELF file: {error}")
            continue
        if info:
            problems += [f"{name}: {problem}" for problem in elf_problems(info, own_libraries)]
    return problems
