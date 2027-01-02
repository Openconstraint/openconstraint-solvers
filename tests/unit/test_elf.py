import shutil
from io import BufferedRandom
from pathlib import Path
from typing import cast

import pytest
from elftools.elf.dynamic import DynamicSection
from elftools.elf.elffile import ELFFile

from ocs.internal.package.elf import ElfInfo, check_tree, elf_problems, read_elf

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
    assert info.is_program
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


def test_library_is_not_a_program(tmp_path: Path) -> None:
    library: Path = tmp_path / "libfoo.so"
    shutil.copy("/bin/sh", library)
    file: BufferedRandom
    with library.open("r+b") as file:
        elf: ELFFile = ELFFile(file)
        types: list[str] = [segment["p_type"] for segment in elf.iter_segments()]
        file.seek(elf["e_phoff"] + types.index("PT_INTERP") * elf["e_phentsize"])
        file.write((0).to_bytes(4, "little"))  # PT_NULL: only a program names its loader
    info: ElfInfo | None = read_elf(library)
    assert info is not None
    assert not info.is_program


def test_reads_the_run_path(tmp_path: Path) -> None:
    program: Path = tmp_path / "program"
    shutil.copy("/bin/sh", program)
    file: BufferedRandom
    with program.open("r+b") as file:
        dynamic: DynamicSection = cast(
            DynamicSection, ELFFile(file).get_section_by_name(".dynamic")
        )
        tags: list[str] = [tag.entry.d_tag for tag in dynamic.iter_tags()]
        file.seek(dynamic["sh_offset"] + tags.index("DT_NEEDED") * dynamic["sh_entsize"])
        file.write((29).to_bytes(8, "little"))  # DT_RUNPATH: the library's name is the run path
    info: ElfInfo | None = read_elf(program)
    assert info is not None
    assert info.run_path == "libc.so.6"


def check_files(
    tree: Path, monkeypatch: pytest.MonkeyPatch, infos: dict[str, ElfInfo], *others: str
) -> list[str]:
    """Check a tree with these ELF files, and with other files that need nothing."""
    name: str
    for name in (*infos, *others):
        path: Path = tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_symlink():
            path.touch()

    def read(path: Path) -> ElfInfo | None:
        return infos.get(path.relative_to(tree).as_posix())

    monkeypatch.setattr("ocs.internal.package.elf.read_elf", read)
    return check_tree(tree)


def check_program(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_path: str) -> list[str]:
    """Check a tree in which bin/solver needs libfoo.so, a library of another solver."""
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside/libfoo.so").touch()
    program: ElfInfo = ElfInfo(("libfoo.so",), (), run_path, is_program=True)
    return check_files(
        tmp_path / "tree", monkeypatch, {"bin/solver": program}, "lib/minizinc/a/libfoo.so"
    )


@pytest.mark.parametrize(
    "run_path",
    [
        "$ORIGIN/../lib/minizinc/a",
        "${ORIGIN}/../lib/minizinc/a",
        "$ORIGIN/../lib/minizinc/b:$ORIGIN/../lib/minizinc/a",
    ],
)
def test_library_on_the_run_path_is_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_path: str
) -> None:
    assert check_program(tmp_path, monkeypatch, run_path) == []


@pytest.mark.parametrize(
    "run_path",
    [
        "",  # the loader ignores it: only an empty entry next to others is a directory
        "$ORIGIN",
        "$ORIGIN/../lib",
        "$ORIGIN/missing/../../lib/minizinc/a",  # the system does not simplify the path
    ],
)
def test_library_must_be_on_the_run_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, run_path: str
) -> None:
    problem: str
    (problem,) = check_program(tmp_path, monkeypatch, run_path)
    assert problem.startswith("bin/solver: needs libfoo.so, ")


@pytest.mark.parametrize(
    "entry",
    [
        "",  # the directory in which the user starts the program
        "../lib/minizinc/a",
        "/usr/local/lib",
        "{tmp_path}/tree/lib/minizinc/a",  # the tree may be unpacked anywhere
        "$ORIGIN/../../outside",
        "$ORIGIN/../../tree/lib/minizinc/a",  # and under any name
    ],
)
def test_run_path_must_stay_inside_the_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, entry: str
) -> None:
    entry = entry.replace("{tmp_path}", str(tmp_path))
    problems: list[str] = check_program(tmp_path, monkeypatch, f"$ORIGIN:{entry}")
    assert len(problems) == 2
    assert problems[0].startswith(f"bin/solver: has {entry!r} on its run path, ")
    assert problems[1].startswith("bin/solver: needs libfoo.so, ")


@pytest.mark.parametrize(("is_program", "expected"), [(True, 0), (False, 1)])
def test_origin_of_a_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, is_program: bool, expected: int
) -> None:
    # The loader starts at the target of a link to a program, but at the link to a library.
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/link").symlink_to("../real/file")
    info: ElfInfo = ElfInfo(("libfoo.so",), (), "$ORIGIN", is_program=is_program)
    infos: dict[str, ElfInfo] = {"real/file": info, "bin/link": info}
    problems: list[str] = check_files(tmp_path, monkeypatch, infos, "real/libfoo.so")
    assert len(problems) == expected
    assert all(problem.startswith("bin/link: needs libfoo.so, ") for problem in problems)


def test_library_must_find_even_what_the_program_has_loaded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    infos: dict[str, ElfInfo] = {
        "bin/solver": ElfInfo(("liba.so", "libb.so"), (), "$ORIGIN/../lib", is_program=True),
        "lib/liba.so": ElfInfo(("libb.so",), ()),
    }
    problem: str
    (problem,) = check_files(tmp_path, monkeypatch, infos, "lib/libb.so")
    assert problem.startswith("lib/liba.so: needs libb.so, ")
