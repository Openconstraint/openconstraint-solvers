"""The package around the solvers: licences, contents, and unusual ways to run it."""

import hashlib
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import checkers
import pytest
from conftest import MODELS

from ocs.assemble import NAME
from ocs.runner import TreeTarget

GECODE = "org.gecode.gecode"

# Libraries that minizinc loads at run time, by the directory they are in.
PRIVATE_LIBRARIES = {"highs": "libhighs.so", "scip": "libscip.so"}

# One solver module per program: with two, all constraints go to the one imported first.
PICAT_OPTIMUM = """
main =>
    [X, Y] :: 0..40, 2 * X + Y #=< 40, X + 3 * Y #=< 45,
    solve([$max(3 * X + 4 * Y)], [X, Y]), println([X, Y]).
"""
PICAT_PLAN = """
main => best_plan(0, _Plan, Cost), println(Cost).
final(7) => true.
action(S, S1, Action, Cost), S < 7 ?=> S1 = S + 3, Action = add3, Cost = 1.
action(S, S1, Action, Cost) => S1 = S + 1, Action = add1, Cost = 1.
"""
PICAT_PROGRAMS = {
    "cp": (PICAT_OPTIMUM, "[15,10]"),  # where both limits meet
    "sat": (PICAT_OPTIMUM, "[15,10]"),
    "mip": (PICAT_OPTIMUM, "[15,10]"),
    "planner": (PICAT_PLAN, "3"),  # 7 = 3 + 3 + 1
}


def contents(tree) -> dict[str, tuple[str, bool]]:
    """SHA-256 and executable bit of every file."""
    return {
        path.relative_to(tree).as_posix(): (
            hashlib.sha256(path.read_bytes()).hexdigest(),
            bool(path.stat().st_mode & 0o100),
        )
        for path in tree.rglob("*")
        if path.is_file()
    }


def assert_solves_knapsack(target):
    result = target.solve(GECODE, "knapsack/model.mzn")
    assert result.errors == []
    assert checkers.knapsack_value(result.solutions[-1]) == checkers.KNAPSACK_OPTIMUM
    assert result.leftover == 0


def test_every_component_has_licence_files(project, tree):
    for component in project.components.values():
        directory = tree / "licenses" / component.name
        for source in component.sources:
            assert source.license_files or source.license_exception
            for path, expected in source.license_files.items():
                text = (directory / source.name / path.replace("/", "__")).read_bytes()
                assert hashlib.sha256(text).hexdigest() == expected
            for pin in (source.repo, source.commit, source.url):
                assert pin in (directory / "SOURCE").read_text()
        for need in component.needs:
            assert (directory / "contains" / need / "SOURCE").is_file()
        notice = component.dir / "NOTICE"
        if notice.exists():
            assert (directory / "NOTICE").read_bytes() == notice.read_bytes()


def test_every_global_library_has_an_instance(tree):
    """Flag new entries in globals.mzn when upgrading MiniZinc."""
    include = re.compile(r'^\s*include\s+"([^"]+)"', re.MULTILINE)
    globals_file = tree / "share/minizinc/std/globals.mzn"
    libraries = set(include.findall(globals_file.read_text()))
    assert libraries
    covered = set()
    for model in MODELS.glob("*/model.mzn"):
        if any(model.parent.glob("*.json")):
            covered.update(include.findall(model.read_text()))
    assert libraries - covered == set()


def test_no_python_in_tree(tree):
    names = [path.name for path in tree.rglob("*")]
    assert "minizinc" in names
    assert not [name for name in names if name.endswith(".py") or name.startswith("python")]


def test_no_python_in_image(engine, version):
    if engine is None:
        pytest.skip("only images have more than the tree")
    command = engine.run_command(f"{NAME}:{version}", entrypoint="sh")
    search = "command -v sh && ! command -v python && ! command -v python3"
    assert subprocess.run([*command, "-c", search], capture_output=True).returncode == 0


def test_restrictions_are_in_force(engine, version):
    """Looks from inside the container, since a flag can be accepted and still do nothing."""
    if engine is None:
        pytest.skip("only containers are restricted")
    look = """
        id -u
        grep CapEff /proc/self/status
        ls /sys/class/net
        touch /opt/minizinc/x 2>/dev/null || touch /x 2>/dev/null || echo read-only
        touch /tmp/x && echo writable /tmp
    """
    command = engine.run_command(f"{NAME}:{version}", entrypoint="sh")
    done = subprocess.run([*command, "-c", look], capture_output=True, text=True, check=True)
    assert done.stdout.split() == [
        "65532",
        *("CapEff:", "0000000000000000"),
        "lo",
        "read-only",
        *("writable", "/tmp"),
    ]


def test_arbitrary_user_id(engine, make_target):
    if engine is None:
        pytest.skip("only containers run as another user")
    # Rootless Podman cannot map user IDs above 65535.
    assert_solves_knapsack(make_target(user="12345:0"))


def test_runs_through_symlink(engine, unpacked, tmp_path):
    if engine is not None:
        pytest.skip("only the archive is installed by hand")
    link = tmp_path / "bin" / "minizinc"
    link.parent.mkdir()
    link.symlink_to(unpacked / "bin" / "minizinc")
    assert_solves_knapsack(TreeTarget(link, MODELS))


def copy_without_times(tree: Path, copy: Path) -> TreeTarget:
    """Copy like `cp -r`, which gives every file a new time, in any order.

    Picat compiles a module again if its source is newer, so make that the case.
    """
    shutil.copytree(tree, copy, symlinks=True, copy_function=shutil.copy)
    for source in copy.rglob("*.pi"):
        written = source.stat().st_mtime
        os.utime(source, (written, written + 3600))
    return TreeTarget(copy / "bin" / "minizinc", MODELS)


def test_solvers_work_from_a_read_only_tree(engine, unpacked, project, tmp_path):
    if engine is not None:
        pytest.skip("the containers are always read-only")
    copy = tmp_path / "copy"
    target = copy_without_times(unpacked, copy)
    before = contents(copy)
    subprocess.run(["chmod", "-R", "a-w", copy], check=True)
    try:
        solvers = [c.solver.id for c in project.components.values() if c.solver]
        results = {solver: target.solve(solver, "queens/model.mzn") for solver in solvers}
    finally:
        subprocess.run(["chmod", "-R", "u+w", copy], check=True)
    failed = {
        solver: result.errors or result.status
        for solver, result in results.items()
        if not any(map(checkers.queens, result.solutions))
    }
    assert failed == {}
    assert contents(copy) == before


def test_first_starts_at_the_same_time(engine, unpacked, component, tmp_path):
    """A solver that writes files on its first run must not disturb the others."""
    if engine is not None:
        pytest.skip("the containers are always read-only")
    target = copy_without_times(unpacked, tmp_path / "copy")
    with ThreadPoolExecutor(20) as pool:
        runs = [
            pool.submit(target.solve, component.solver.id, "queens/model.mzn") for _ in range(20)
        ]
    results = [run.result() for run in runs]
    assert [any(map(checkers.queens, result.solutions)) for result in results] == [True] * 20


@pytest.mark.parametrize("name", PRIVATE_LIBRARIES)
def test_private_library_comes_from_the_tree(engine, unpacked, name):
    if engine is not None:
        pytest.skip("the containers run the same files")
    command = [unpacked / "bin" / "minizinc", "--solvers-json"]
    env = {**os.environ, "LD_DEBUG": "libs"}
    done = subprocess.run(command, env=env, capture_output=True, text=True, check=True)
    loaded = re.findall(r"calling init: (\S.*)", done.stderr)
    wanted = unpacked / "lib" / "minizinc" / name / PRIVATE_LIBRARIES[name]
    copies = {Path(path).resolve() for path in loaded if Path(path).name.startswith(wanted.name)}
    assert copies == {wanted.resolve()}


def test_scip_program_starts(engine, unpacked, project, version):
    """MiniZinc loads the library. The program is for Picat, which finds it on the PATH."""
    if engine is None:
        scip = [unpacked / "bin" / "scip"]
    else:
        scip = engine.run_command(f"{NAME}:{version}", entrypoint="scip")
    done = subprocess.run([*scip, "--version"], capture_output=True, text=True)
    assert done.stdout.startswith(f"SCIP version {project.components['scip'].version} ")


@pytest.mark.parametrize("module", PICAT_PROGRAMS)
def test_picat_command(engine, unpacked, version, tmp_path, module):
    """The module mip starts our scip, and writes files to the current directory."""
    program, expected = PICAT_PROGRAMS[module]
    script = 'cd "${TMPDIR:-/tmp}" && echo "$1" > program.pi && exec picat program.pi'
    if engine is None:
        shell = ["sh"]
        env = {"PATH": f"{unpacked / 'bin'}:/usr/bin:/bin", "TMPDIR": str(tmp_path)}
    else:
        shell = engine.run_command(f"{NAME}:{version}", entrypoint="sh")
        env = None
    command = [*shell, "-c", script, "sh", f"import {module}.\n{program}"]
    done = subprocess.run(command, env=env, capture_output=True, text=True)
    assert (done.stdout, done.stderr, done.returncode) == (f"{expected}\n", "", 0)


def test_same_tree_everywhere(engine, tree, unpacked, version, tmp_path):
    if engine is None:
        pytest.skip("the container targets compare their images with the archive")
    engine.export(f"{NAME}:{version}-dist", "/opt/minizinc", tmp_path)
    expected = contents(unpacked)
    assert "bin/minizinc" in expected
    assert contents(tree) == expected
    assert contents(tmp_path) == expected
