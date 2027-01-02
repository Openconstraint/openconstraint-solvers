"""Picat's own limits, and its command, which the package has for programs in Picat."""

import subprocess
from pathlib import Path

import checkers
import pytest
from harness import SolveWith

from ocs.internal.engine import ContainerEngine
from ocs.internal.minizinc.runner import Result
from ocs.internal.package.distribution import runtime_image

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


@pytest.mark.parametrize("name", ["picat", "picat-cp"])
def test_picat_refuses_large_powers(solve_with: SolveWith, name: str) -> None:
    """5 ^ 27 fits into 64 bits but not into Picat's numbers, so the model is not unsatisfiable."""
    # With one exponent left, MiniZinc would calculate the power itself.
    powers: str = (
        "low_base = 5; high_base = 5; low_exp = 26; high_exp = 27;"
        " low_value = 7450580596923828125; high_value = 7450580596923828125;"
    )
    solver_result: Result = solve_with(name, "powers/model.mzn", "-D", powers)
    assert (solver_result.solutions, solver_result.status) == ([], "UNKNOWN")


# Only for Picat, whose bug it was. Other solvers can take much longer.
def test_picat_linear01(solve_with: SolveWith) -> None:
    solver_result: Result = solve_with("picat", "linear01/model.mzn")
    assert len(solver_result.solutions) == 1
    assert checkers.is_valid_linear01_solution(solver_result.solutions[0])
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)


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
