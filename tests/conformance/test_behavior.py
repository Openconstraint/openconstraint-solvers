"""How solvers behave: options, limits, stopping, and what must be refused."""

from typing import cast

import checkers
import pytest
from harness import RunSolver, Target, declares_capability, fixed_or_free_search, timing
from known_failures import mark_known_failure

from ocs.internal.manifest import Component
from ocs.internal.minizinc.runner import Result

# Stopping a solver must also stop the threads or processes it started for `-p`.
one_or_two_threads: pytest.MarkDecorator = pytest.mark.parametrize(
    "solver_args", [(), ("-p", "2")], ids=["p1", "p2"]
)


def test_satisfaction(run_solver: RunSolver) -> None:
    solver_result: Result = run_solver("queens/model.mzn")
    assert len(solver_result.solutions) == 1
    assert checkers.is_valid_queens_solution(solver_result.solutions[0])
    # MiniZinc gives no status when it stops at the first solution.
    assert (solver_result.status, solver_result.exit_code) == (None, 0)


def test_verbose_statistics(
    component: Component, target: Target, request: pytest.FixtureRequest
) -> None:
    """`-s -v` makes a solver print more statistics, and MiniZinc must survive all of them."""
    assert component.solver is not None
    solver_result: Result = target.solve(component.solver.id, "queens/model.mzn", "-s", "-v")
    mark_known_failure(request, component.name, "verbose_statistics", solver_result, [])
    # HiGHS writes its log to standard output, so this does not look for other lines.
    assert (solver_result.errors, solver_result.exit_code) == ([], 0)
    assert len(solver_result.solutions) == 1
    assert solver_result.leftover == 0


@fixed_or_free_search
def test_num_solutions(
    component: Component, run_solver: RunSolver, solver_args: tuple[str, ...]
) -> None:
    solver_result: Result = run_solver("enumerate/model.mzn", "-n", "2", *solver_args)
    if declares_capability(component, "num_solutions"):
        assert (
            len({tuple(cast(list[int], solution["x"])) for solution in solver_result.solutions})
            == 2
        )
        assert len(solver_result.solutions) == 2
        assert all(map(checkers.is_valid_enumeration_solution, solver_result.solutions))
        assert solver_result.exit_code == 0
    else:
        assert solver_result.exit_code != 0
        assert any("`-n'" in error for error in solver_result.errors)


def test_intermediate_solutions(component: Component, run_solver: RunSolver) -> None:
    solver_result: Result = run_solver("knapsack/model.mzn", "-i")
    assert all(map(checkers.is_valid_knapsack_solution, solver_result.solutions))
    values: list[int] = [
        checkers.calculate_knapsack_value(solution) for solution in solver_result.solutions
    ]
    assert values == sorted(values)
    assert values[-1] == checkers.KNAPSACK_OPTIMUM
    if declares_capability(component, "intermediate_solutions"):
        assert len(values) >= 2


def test_sets(component: Component, run_solver: RunSolver) -> None:
    solver_result: Result = run_solver("sets/model.mzn", "--time-limit", "10000")
    if declares_capability(component, "set_vars"):
        assert len(solver_result.solutions) == 1
        assert checkers.is_valid_set_solution(solver_result.solutions[0])
    else:
        assert solver_result.solutions == []
        assert solver_result.status != "UNSATISFIABLE"


def assert_refuses_free_variable(solver_result: Result) -> None:
    assert (solver_result.solutions, solver_result.status, solver_result.exit_code) == ([], None, 1)
    assert len(solver_result.errors) == 1
    assert "free variable in non-positive context" in solver_result.errors[0]


@pytest.mark.parametrize(
    "form",
    [
        "xorall",
        "iffall",
        "bool2int",
        "sum",
        "count",
        "predicate",
        "predicate_array",
        "index",
        "tuple",
        "concatenation",
        "array1d",
        "equal_arrays",
        "order_of_arrays",
        "local_array",
        "nested_local_array",
        "branch",
        "function",
        "function_bool2int",
    ],
)
def test_unneeded_local_variable(run_solver: RunSolver, form: str) -> None:
    """MiniZinc must refuse a local variable that may be unneeded, and not lose weights silently."""
    solver_result: Result = run_solver("unneeded_price/model.mzn", "-D", f'form = "{form}";')
    assert_refuses_free_variable(solver_result)


def test_guarded_inverse(run_solver: RunSolver) -> None:
    """Without an unconditional definition, reusing the inverse would also admit b = false."""
    data: str = "guarded = true;"
    solver_result: Result = run_solver("reused_inverse/model.mzn", "-D", data)
    assert_refuses_free_variable(solver_result)


def test_reused_local_variable(run_solver: RunSolver) -> None:
    """MiniZinc must refuse the second use of a rule if its price is free after the first."""
    data: str = "form = 6; lightest = -3; unsigned = false;"
    solver_result: Result = run_solver("insured_parcel/model.mzn", "-D", data)
    assert_refuses_free_variable(solver_result)


@timing
@one_or_two_threads
def test_time_limit(
    component: Component, run_solver: RunSolver, solver_args: tuple[str, ...]
) -> None:
    solver_result: Result = run_solver("golomb/model.mzn", "--time-limit", "3000", *solver_args)
    assert checkers.check_interrupted_solver(solver_result) == []
    assert solver_result.exit_code == 0
    assert component.solver is not None
    assert solver_result.seconds <= 3 + component.solver.time_limit_grace


@timing
@one_or_two_threads
def test_terminate(
    component: Component, run_solver: RunSolver, solver_args: tuple[str, ...]
) -> None:
    solver_result: Result = run_solver("golomb/model.mzn", *solver_args, term_after=2)
    assert all(map(checkers.is_valid_golomb_ruler, solver_result.solutions))
    assert solver_result.status in (None, "UNKNOWN")
    assert solver_result.exit_code == 143
    assert component.solver is not None
    assert solver_result.seconds <= 2 + component.solver.time_limit_grace
