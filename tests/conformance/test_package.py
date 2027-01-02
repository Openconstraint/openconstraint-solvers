"""The package around the solvers: licences, contents, and unusual ways to run it."""

import hashlib
import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Protocol

import checkers
import pytest
from conftest import MODELS, CreateTestTarget, tree_target

from ocs.internal.engine import ContainerEngine
from ocs.internal.manifest import Component, Source
from ocs.internal.minizinc.runner import ContainerTarget, Result, TreeTarget
from ocs.internal.package.distribution import dist_image, runtime_image
from ocs.internal.project import Project

GECODE: str = "org.gecode.gecode"

# Libraries that minizinc loads at run time, by the directory they are in.
PRIVATE_LIBRARIES: dict[str, str] = {"highs": "libhighs.so", "scip": "libscip.so"}

# One solver module per program: with two, all constraints go to the one imported first.
PICAT_OPTIMUM: str = """
main =>
    [X, Y] :: 0..40, 2 * X + Y #=< 40, X + 3 * Y #=< 45,
    solve([$max(3 * X + 4 * Y)], [X, Y]), println([X, Y]).
"""
PICAT_PLAN: str = """
main => best_plan(0, _Plan, Cost), println(Cost).
final(7) => true.
action(S, S1, Action, Cost), S < 7 ?=> S1 = S + 3, Action = add3, Cost = 1.
action(S, S1, Action, Cost) => S1 = S + 1, Action = add1, Cost = 1.
"""
PICAT_PROGRAMS: dict[str, tuple[str, str]] = {
    "cp": (PICAT_OPTIMUM, "[15,10]"),  # where both limits meet
    "sat": (PICAT_OPTIMUM, "[15,10]"),
    "mip": (PICAT_OPTIMUM, "[15,10]"),
    "planner": (PICAT_PLAN, "3"),  # 7 = 3 + 3 + 1
}


def contents(tree: Path) -> dict[str, tuple[str, bool]]:
    """SHA-256 and executable bit of every file."""
    return {
        path.relative_to(tree).as_posix(): (
            hashlib.sha256(path.read_bytes()).hexdigest(),
            bool(path.stat().st_mode & 0o100),
        )
        for path in tree.rglob("*")
        if path.is_file()
    }


def assert_solves_knapsack(target: ContainerTarget | TreeTarget) -> None:
    solver_result: Result = target.solve(GECODE, "knapsack/model.mzn")
    assert solver_result.errors == []
    assert (
        checkers.calculate_knapsack_value(solver_result.solutions[-1]) == checkers.KNAPSACK_OPTIMUM
    )
    assert solver_result.leftover == 0


def test_version_matches_pin(
    component: Component, engine: ContainerEngine | None, tree: Path, version: str
) -> None:
    minizinc: Sequence[str | Path]
    if engine is None:
        minizinc = [tree / "bin" / "minizinc"]
    else:
        minizinc = engine.run_command(runtime_image(version))  # with the image's own entrypoint
    done: subprocess.CompletedProcess[bytes] = subprocess.run(
        [*minizinc, "--solvers-json"], capture_output=True, check=True
    )
    versions: dict[str, str] = {
        solver["id"]: solver["version"] for solver in json.loads(done.stdout)
    }
    # CBC reports "2.10.13/1.17.11", with the version of Clp. SCIP reports four numbers, "10.1.1.0".
    assert component.solver is not None
    reported: str = versions[component.solver.id].partition("/")[0]
    assert reported in (component.version, f"{component.version}.0")


def test_every_component_has_licence_files(project: Project, tree: Path) -> None:
    component: Component
    source: Source
    path: str
    expected: str
    pin: str
    need: str
    for component in project.components.values():
        directory: Path = tree / "licenses" / component.name
        for source in component.sources:
            assert source.license_files
            for path, expected in source.license_files.items():
                text: bytes = (directory / source.name / path.replace("/", "__")).read_bytes()
                assert hashlib.sha256(text).hexdigest() == expected
            for pin in (source.repo, source.commit, source.url):
                assert pin in (directory / "SOURCE").read_text()
        for need in component.needs:
            assert (directory / "contains" / need / "SOURCE").is_file()
        notice: Path = component.dir / "NOTICE"
        if notice.exists():
            assert (directory / "NOTICE").read_bytes() == notice.read_bytes()


def test_every_linked_crate_has_a_notice(project: Project, tree: Path) -> None:
    """A Rust solver's recipe writes LINKED from `cargo tree`. It must not name a crate that has
    no licence text, such as one that unlinked_crates calls absent.
    """
    component: Component
    line: str
    for component in project.components.values():
        if component.build_system != "rust":
            continue
        directory: Path = tree / "licenses" / component.name
        linked: list[str] = (directory / "LINKED").read_text().splitlines()
        assert any((directory / "crates").iterdir())
        assert linked
        for line in linked:
            name: str
            version: str
            name, version = line.split()[:2]  # such as "fnv v1.0.7 (https://github.com/…)"
            crate: Path = directory / "crates" / f"{name}-{version.removeprefix('v')}"
            own: bool = "(/src/" in line  # a package of the solver's own repository
            pinned: bool = any(s.repo in line and s.commit[:8] in line for s in component.sources)
            assert own or pinned or any(crate.glob("*")), line


def test_every_global_library_has_an_instance(tree: Path) -> None:
    """Flag new entries in globals.mzn when upgrading MiniZinc."""
    include: re.Pattern[str] = re.compile(r'^\s*include\s+"([^"]+)"', re.MULTILINE)
    globals_file: Path = tree / "share/minizinc/std/globals.mzn"
    libraries: set[str] = set(include.findall(globals_file.read_text()))
    assert libraries
    covered: set[str] = set()
    model_file: Path
    for model_file in MODELS.glob("*/model.mzn"):
        if any(model_file.parent.glob("*.json")):
            covered.update(include.findall(model_file.read_text()))
    assert libraries - covered == set()


def test_no_python_or_probe_in_tree(tree: Path) -> None:
    names: list[str] = [path.name for path in tree.rglob("*")]
    assert "minizinc" in names
    assert "probe.sh" not in names
    assert not [name for name in names if name.endswith(".py") or name.startswith("python")]


def test_no_python_in_image(engine: ContainerEngine | None, version: str) -> None:
    if engine is None:
        pytest.skip("only images have more than the tree")
    command: list[str] = engine.run_command(runtime_image(version), entrypoint="sh")
    search: str = "command -v sh && ! command -v python && ! command -v python3"
    assert subprocess.run([*command, "-c", search], capture_output=True).returncode == 0


def test_restrictions_are_in_force(engine: ContainerEngine | None, version: str) -> None:
    """Looks from inside the container, since a flag can be accepted and still do nothing."""
    if engine is None:
        pytest.skip("only containers are restricted")
    look: str = """
        id -u
        grep CapEff /proc/self/status
        ls /sys/class/net
        touch /opt/minizinc/x 2>/dev/null || touch /x 2>/dev/null || echo read-only
        touch /tmp/x && echo writable /tmp
    """
    command: list[str] = engine.run_command(runtime_image(version), entrypoint="sh")
    done: subprocess.CompletedProcess[str] = subprocess.run(
        [*command, "-c", look], capture_output=True, text=True, check=True
    )
    assert done.stdout.split() == [
        "65532",
        *("CapEff:", "0000000000000000"),
        "lo",
        "read-only",
        *("writable", "/tmp"),
    ]


def test_arbitrary_user_id(
    engine: ContainerEngine | None, create_test_target: CreateTestTarget
) -> None:
    if engine is None:
        pytest.skip("only containers run as another user")
    # Rootless Podman cannot map user IDs above 65535.
    assert_solves_knapsack(create_test_target(user="12345:0"))


def test_runs_through_symlink(
    engine: ContainerEngine | None, unpacked: Path, tmp_path: Path
) -> None:
    if engine is not None:
        pytest.skip("only the archive is installed by hand")
    link: Path = tmp_path / "bin" / "minizinc"
    link.parent.mkdir()
    link.symlink_to(unpacked / "bin" / "minizinc")
    assert_solves_knapsack(tree_target(link))


def copy_without_times(tree: Path, copy: Path) -> TreeTarget:
    """Copy like `cp -r`, which gives every file a new time, in any order.

    Picat compiles a module again if its source is newer, so make that the case.
    """
    shutil.copytree(tree, copy, symlinks=True, copy_function=shutil.copy)
    source: Path
    for source in copy.rglob("*.pi"):
        written: float = source.stat().st_mtime
        os.utime(source, (written, written + 3600))
    return tree_target(copy / "bin" / "minizinc")


def test_solvers_work_from_a_read_only_tree(
    engine: ContainerEngine | None, unpacked: Path, project: Project, tmp_path: Path
) -> None:
    if engine is not None:
        pytest.skip("the containers are always read-only")
    copy: Path = tmp_path / "copy"
    target: TreeTarget = copy_without_times(unpacked, copy)
    before: dict[str, tuple[str, bool]] = contents(copy)
    subprocess.run(["chmod", "-R", "a-w", copy], check=True)
    try:
        solvers: list[str] = [c.solver.id for c in project.components.values() if c.solver]
        solver_results: dict[str, Result] = {
            solver: target.solve(solver, "queens/model.mzn") for solver in solvers
        }
    finally:
        subprocess.run(["chmod", "-R", "u+w", copy], check=True)
    failed: dict[str, list[str] | str | None] = {
        solver: solver_result.errors or solver_result.status
        for solver, solver_result in solver_results.items()
        if not any(map(checkers.is_valid_queens_solution, solver_result.solutions))
    }
    assert failed == {}
    assert contents(copy) == before


def test_first_starts_at_the_same_time(
    engine: ContainerEngine | None, unpacked: Path, component: Component, tmp_path: Path
) -> None:
    """A solver that writes files on its first run must not disturb the others."""
    if engine is not None:
        pytest.skip("the containers are always read-only")
    target: TreeTarget = copy_without_times(unpacked, tmp_path / "copy")
    assert component.solver is not None
    pool: ThreadPoolExecutor
    with ThreadPoolExecutor(20) as pool:
        runs: list[Future[Result]] = [
            pool.submit(target.solve, component.solver.id, "queens/model.mzn") for _ in range(20)
        ]
    solver_results: list[Result] = [run.result() for run in runs]
    assert [
        any(map(checkers.is_valid_queens_solution, solver_result.solutions))
        for solver_result in solver_results
    ] == [True] * 20


@pytest.mark.parametrize("name", PRIVATE_LIBRARIES)
def test_private_library_comes_from_the_tree(
    engine: ContainerEngine | None, unpacked: Path, name: str
) -> None:
    if engine is not None:
        pytest.skip("the containers run the same files")
    command: list[str | Path] = [unpacked / "bin" / "minizinc", "--solvers-json"]
    env: dict[str, str] = {**os.environ, "LD_DEBUG": "libs"}
    done: subprocess.CompletedProcess[str] = subprocess.run(
        command, env=env, capture_output=True, text=True, check=True
    )
    loaded: list[str] = re.findall(r"calling init: (\S.*)", done.stderr)
    wanted: Path = unpacked / "lib" / "minizinc" / name / PRIVATE_LIBRARIES[name]
    copies: set[Path] = {
        Path(path).resolve() for path in loaded if Path(path).name.startswith(wanted.name)
    }
    assert copies == {wanted.resolve()}


def test_scip_program_starts(
    engine: ContainerEngine | None, unpacked: Path, project: Project, version: str
) -> None:
    """MiniZinc loads the library. The program is for Picat, which finds it on the PATH."""
    scip: Sequence[str | Path]
    if engine is None:
        scip = [unpacked / "bin" / "scip"]
    else:
        scip = engine.run_command(runtime_image(version), entrypoint="scip")
    done: subprocess.CompletedProcess[str] = subprocess.run(
        [*scip, "--version"], capture_output=True, text=True
    )
    assert done.stdout.startswith(f"SCIP version {project.components['scip'].version} ")


@pytest.mark.parametrize("module", PICAT_PROGRAMS)
def test_picat_command(
    engine: ContainerEngine | None, unpacked: Path, version: str, tmp_path: Path, module: str
) -> None:
    """The module mip starts our scip, and writes files to the current directory."""
    program: str
    expected: str
    program, expected = PICAT_PROGRAMS[module]
    script: str = 'cd "${TMPDIR:-/tmp}" && echo "$1" > program.pi && exec picat program.pi'
    shell: list[str]
    env: dict[str, str] | None
    if engine is None:
        shell = ["sh"]
        env = {"PATH": f"{unpacked / 'bin'}:/usr/bin:/bin", "TMPDIR": str(tmp_path)}
    else:
        shell = engine.run_command(runtime_image(version), entrypoint="sh")
        env = None
    command: list[str] = [*shell, "-c", script, "sh", f"import {module}.\n{program}"]
    done: subprocess.CompletedProcess[str] = subprocess.run(
        command, env=env, capture_output=True, text=True
    )
    assert (done.stdout, done.stderr, done.returncode) == (f"{expected}\n", "", 0)


# What MiniZinc sends before the name of the model, and what Choco must get after it. Choco reads
# the word after a plain -a as its value, loses solutions with several threads, needs -a for more
# than one solution, and takes one -limit only.
CHOCO_OPTIONS: dict[str, str] = {
    "": "",
    "-a": "-a=true",
    "-n 2": "-a=true -limit=[2sols]",
    "-t 5000": "-limit=[5000ms]",
    "-f": "-f=true",
    "-p 4": "-p 4",
    "-r 3": "-seed 3",
    "-s": "-stasol=true",
    "-a -p 4": "-a=true",
    "-p 4 -a": "-a=true",
    "-n 2 -p 4": "-a=true -limit=[2sols]",
    "-a -n 2": "-a=true -limit=[2sols]",
    "-n 2 -t 5000": "-a=true -limit=[2sols,5000ms]",
    "-t 5000 -a -f -r 3": "-a=true -limit=[5000ms] -f=true -seed 3",
    "-s -f -p 4 -t 5000": "-p 4 -limit=[5000ms] -stasol=true -f=true",
}


class RunLauncher(Protocol):
    def __call__(
        self, *arguments: str, java_options: str = ""
    ) -> subprocess.CompletedProcess[str]: ...


@pytest.fixture
def choco_launcher(
    engine: ContainerEngine | None,
    unpacked: Path,
    version: str,
    tmp_path: Path,
    select_solver: Callable[[str], str],
) -> RunLauncher:
    """Runs fzn-choco with a Java of the user that only prints its arguments, one per line."""
    select_solver("choco")
    home: Path = tmp_path / "my java"
    java: Path = home / "bin" / "java"
    java.parent.mkdir(parents=True)
    java.write_text("""#!/bin/sh\nprintf '%s\\n' "$@"\n""")
    path: Path
    for path in (home, java.parent, java):
        path.chmod(0o755)  # a container runs as another user

    def run(*arguments: str, java_options: str = "") -> subprocess.CompletedProcess[str]:
        command: Sequence[str | Path]
        env: dict[str, str] = {"OCS_JAVA_OPTS": java_options}
        if engine is None:
            command = [unpacked / "bin" / "fzn-choco"]
            env |= {"PATH": "/usr/bin:/bin", "OCS_JAVA_HOME": str(home)}
        else:
            env["OCS_JAVA_HOME"] = "/my java"
            command = engine.run_command(
                runtime_image(version),
                mounts={home: "/my java"},
                env=env,
                entrypoint="fzn-choco",
            )
        return subprocess.run([*command, *arguments], env=env, capture_output=True, text=True)

    return run


@pytest.mark.parametrize(("options", "expected"), CHOCO_OPTIONS.items(), ids=CHOCO_OPTIONS)
def test_choco_launcher(choco_launcher: RunLauncher, options: str, expected: str) -> None:
    model: str = "/my models/a *.fzn"
    done: subprocess.CompletedProcess[str] = choco_launcher(*options.split(), model)
    assert (done.stderr, done.returncode) == ("", 0)
    lines: list[str] = done.stdout.splitlines()
    main_class: int = lines.index("org.chocosolver.parser.flatzinc.ChocoFZN")
    assert lines[main_class + 1 :] == [model, *expected.split()]
    assert lines[: main_class - 1] == [
        *("-XX:+UseSerialGC", "-Xss64m", "-XX:MaxRAMPercentage=70", "-cp")
    ]
    assert lines[main_class - 1].endswith("/lib/minizinc/choco/*")
    # Our startup cache works only with our own Java.
    assert not any("AOT" in line for line in lines)


def test_choco_java_options_override_ours(choco_launcher: RunLauncher) -> None:
    done: subprocess.CompletedProcess[str] = choco_launcher(
        "a.fzn", java_options="-Xss8m -XX:MaxRAMPercentage=40"
    )
    lines: list[str] = done.stdout.splitlines()
    added: int = lines.index("-XX:MaxRAMPercentage=40")
    assert lines[added - 1] == "-Xss8m"
    assert lines.index("-XX:MaxRAMPercentage=70") < added - 1
    assert added < lines.index("-cp")


@pytest.mark.parametrize("option", ["-lcg", "-v", "--cp-profiler"])
def test_choco_launcher_refuses_other_options(choco_launcher: RunLauncher, option: str) -> None:
    """Such as -lcg, with which Choco 6.0.5 gives wrong answers."""
    done: subprocess.CompletedProcess[str] = choco_launcher(option, "a.fzn")
    assert (done.stdout, done.returncode) == ("", 2)
    assert option in done.stderr


def test_same_tree_everywhere(
    engine: ContainerEngine | None, tree: Path, unpacked: Path, version: str, tmp_path: Path
) -> None:
    if engine is None:
        pytest.skip("the container targets compare their images with the archive")
    engine.export(dist_image(version), "/opt/minizinc", tmp_path)
    expected: dict[str, tuple[str, bool]] = contents(unpacked)
    assert "bin/minizinc" in expected
    assert contents(tree) == expected
    assert contents(tmp_path) == expected
