"""Choco's answers with each option, and the launcher that passes the options to it."""

import subprocess
from collections.abc import Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Protocol, cast

import brute_force
import checkers
import pytest
from harness import SelectSolver, SolveWith, fixed_or_free_search, timing

from ocs.internal.engine import ContainerEngine
from ocs.internal.minizinc.runner import Result
from ocs.internal.package.distribution import runtime_image


@pytest.mark.parametrize(
    "options",
    ["-a", "-a -f", "-a -p 4", "-a -f -p 4", "-a -r 3 -f", "-a --time-limit 30000", "-n 20"],
)
def test_choco_finds_all_solutions_with_every_option(solve_with: SolveWith, options: str) -> None:
    """Choco never said that it had found all solutions, and lost some with several threads."""
    # Only some of the runs with several threads lost solutions.
    runs: int = 10 if "-p" in options else 1
    pool: ThreadPoolExecutor
    with ThreadPoolExecutor(4) as pool:
        results: list[Future[Result]] = [
            pool.submit(solve_with, "choco", "enumerate/model.mzn", *options.split())
            for _ in range(runs)
        ]
    expected_solutions: frozenset[str] = brute_force.find_solutions_by_brute_force("enumerate")
    result: Future[Result]
    for result in results:
        solver_result: Result = result.result()
        assert checkers.compare_solution_sets(solver_result, expected_solutions, True) == []
        assert (solver_result.errors, solver_result.exit_code) == ([], 0)


@pytest.mark.parametrize("options", ["-n 2", "-n 2 -p 4", "-n 15", "-n 15 -f"])
def test_choco_stops_at_the_number_of_solutions(solve_with: SolveWith, options: str) -> None:
    """It must not say that these are all solutions, even if they are: it did not look for more."""
    solver_result: Result = solve_with("choco", "enumerate/model.mzn", *options.split())
    found: set[str] = {str(solution["x"]) for solution in solver_result.solutions}
    assert len(found) == len(solver_result.solutions) == int(options.split()[1])
    assert all(map(checkers.is_valid_enumeration_solution, solver_result.solutions))
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)


@fixed_or_free_search
def test_choco_counts_a_repeated_solution_once(
    solve_with: SolveWith, solver_args: tuple[str, ...]
) -> None:
    """Choco finds two of the four seats twice, and counted them twice for -n."""
    solver_result: Result = solve_with("choco", "second_guest/model.mzn", "-n", "4", *solver_args)
    seats: list[int] = [cast(int, solution["second"]) for solution in solver_result.solutions]
    assert sorted(seats) == [0, 1, 2, 3]
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)


@fixed_or_free_search
@pytest.mark.parametrize("nights", [3, 20])
def test_choco_finds_each_solution_once(
    solve_with: SolveWith, nights: int, solver_args: tuple[str, ...]
) -> None:
    """Choco went through all values of the helper variables that MiniZinc leaves free.

    MiniZinc drops the copies, so this asks for them. For 20 nights, the search never ended.
    """
    options: tuple[str, ...] = ("-a", "--non-unique", "--time-limit", "10000", *solver_args)
    solver_result: Result = solve_with(
        "choco", "night_guards/model.mzn", *options, "-D", f"nights = {nights};"
    )
    found: list[tuple[int, ...]] = [
        tuple(cast(list[int], solution["last_night"])) for solution in solver_result.solutions
    ]
    assert all(max(last_night) >= nights for last_night in found)
    # All pairs, except those in which both guards leave before the last night.
    assert len(found) == len(set(found)) == (nights + 3) ** 2 - nights**2
    assert solver_result.status == "ALL_SOLUTIONS"
    assert (solver_result.errors, solver_result.exit_code) == ([], 0)


@timing
@fixed_or_free_search
def test_choco_time_limit_ends_before_all_solutions(
    solve_with: SolveWith, solver_args: tuple[str, ...]
) -> None:
    solver_result: Result = solve_with(
        "choco", "many_rulers/model.mzn", "-a", "--time-limit", "2000", *solver_args
    )
    assert len(solver_result.solutions) > 1
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)
    assert solver_result.seconds >= 1.5, "it ended by itself"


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
    select_solver: SelectSolver,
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
