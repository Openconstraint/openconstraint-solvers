import shutil
from io import BufferedRandom
from pathlib import Path

import pytest
from elftools.elf.elffile import ELFFile

from ocs.internal.elf import ElfInfo, check_tree, elf_problems, read_elf

GLIBC: tuple[str, ...] = ("libc.so.6", "libm.so.6", "ld-linux-x86-64.so.2")


def test_rejects_libraries_missing_from_debian_slim() -> None:
    # A test build of minizinc without --as-needed really asked for these.
    info: ElfInfo = ElfInfo(("libatomic.so.1", "libz.so.1", "libc.so.6"), ("GLIBC_2.26",))
    problems: list[str] = elf_problems(info, set())
    assert len(problems) == 2
    assert "libatomic.so.1" in problems[0] and "libz.so.1" in problems[1]


@pytest.mark.parametrize("version", ["GLIBC_2.2.5", "GLIBC_2.9", "GLIBC_2.28", "GLIBCXX_3.4.30"])
def test_accepts_old_glibc(version: str) -> None:
    assert elf_problems(ElfInfo(GLIBC, (version,)), set()) == []


@pytest.mark.parametrize(
    "version", ["GLIBC_2.29", "GLIBC_2.28.1", "GLIBC_3.0", "GLIBC_PRIVATE", "GLIBC_ABI_DT_RELR"]
)
def test_rejects_new_glibc(version: str) -> None:
    problem: str
    (problem,) = elf_problems(ElfInfo(GLIBC, ("GLIBC_2.17", version)), set())
    assert version in problem


def test_rejects_shared_libstdcxx() -> None:
    problem: str
    (problem,) = elf_problems(ElfInfo(("libstdc++.so.6", "libc.so.6"), ()), set())
    assert "libstdc++.so.6" in problem


def test_accepts_own_library() -> None:
    assert elf_problems(ElfInfo(("libscip.so.10.1",), ()), {"libscip.so.10.1"}) == []


def test_reads_a_real_program() -> None:
    info: ElfInfo | None = read_elf(Path("/bin/sh"))
    assert info is not None
    assert "libc.so.6" in info.needed
    assert any(version.startswith("GLIBC_2.") for version in info.versions)


def test_other_files_are_not_elf(tmp_path: Path) -> None:
    name: str
    content: bytes
    for name, content in (("empty", b""), ("script", b"#!/bin/sh\n"), ("cut", b"\x7fEL")):
        (tmp_path / name).write_bytes(content)
        assert read_elf(tmp_path / name) is None


def test_check_tree_names_the_file(tmp_path: Path) -> None:
    # Every distribution that can run these tests has a glibc newer than 2.28.
    (tmp_path / "bin").mkdir()
    shutil.copy("/bin/sh", tmp_path / "bin" / "solver")
    (tmp_path / "bin" / "readme").write_text("text")
    problems: list[str] = check_tree(tmp_path)
    assert problems
    assert all(problem.startswith("bin/solver: ") for problem in problems)


def test_check_tree_reports_a_damaged_binary(tmp_path: Path) -> None:
    (tmp_path / "solver").write_bytes(Path("/bin/sh").read_bytes()[:200])
    problem: str
    (problem,) = check_tree(tmp_path)
    assert problem.startswith("solver: ")


@pytest.mark.parametrize("section", [".dynamic", ".gnu.version_r"])
def test_check_tree_reports_a_section_of_the_wrong_type(tmp_path: Path, section: str) -> None:
    solver: Path = tmp_path / "solver"
    shutil.copy("/bin/sh", solver)
    file: BufferedRandom
    with solver.open("r+b") as file:
        elf: ELFFile = ELFFile(file)
        header: int = elf["e_shoff"] + elf.get_section_index(section) * elf["e_shentsize"]
        file.seek(header + 4)  # sh_type follows the 4-byte sh_name
        file.write((1).to_bytes(4, "little"))  # SHT_PROGBITS
    problem: str
    (problem,) = check_tree(tmp_path)
    assert problem.startswith("solver: damaged ELF file: ") and section in problem
