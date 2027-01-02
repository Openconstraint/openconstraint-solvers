"""How solvers behave: options, limits, stopping, and what must be refused."""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import cast

import brute_force
import checkers
import pytest
from conftest import (
    CreateTestTarget,
    RunSolver,
    declares_capability,
    fixed_or_free_search,
)
from known_failures import mark_known_failure

from ocs.internal.manifest import Component
from ocs.internal.minizinc.runner import ContainerTarget, Result, TreeTarget

# One worker runs these one after the other, so that they do not disturb each other's timing.
timing: pytest.MarkDecorator = pytest.mark.xdist_group("timing")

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
    component: Component, create_test_target: CreateTestTarget, request: pytest.FixtureRequest
) -> None:
    """`-s -v` makes a solver print more statistics, and MiniZinc must survive all of them."""
    assert component.solver is not None
    solver_result: Result = create_test_target().solve(
        component.solver.id, "queens/model.mzn", "-s", "-v"
    )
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
    assert (solver_result.solutions, solver_result.status, solver_result.exit_code) == ([], None, 1)
    assert len(solver_result.errors) == 1
    assert "free variable in non-positive context" in solver_result.errors[0]


def test_guarded_inverse(run_solver: RunSolver) -> None:
    """Without an unconditional definition, reusing the inverse would also admit b = false."""
    data: str = "guarded = true;"
    solver_result: Result = run_solver("reused_inverse/model.mzn", "-D", data)
    assert (solver_result.solutions, solver_result.status, solver_result.exit_code) == ([], None, 1)
    assert len(solver_result.errors) == 1
    assert "free variable in non-positive context" in solver_result.errors[0]


def test_reused_local_variable(run_solver: RunSolver) -> None:
    """MiniZinc must refuse the second use of a rule if its price is free after the first."""
    data: str = "form = 6; lightest = -3; unsigned = false;"
    solver_result: Result = run_solver("insured_parcel/model.mzn", "-D", data)
    assert (solver_result.solutions, solver_result.status, solver_result.exit_code) == ([], None, 1)
    assert len(solver_result.errors) == 1
    assert "free variable in non-positive context" in solver_result.errors[0]


@pytest.mark.parametrize(
    ("from_node", "to_node"),
    [([1, 2, 1], [2, 3, 2]), ([1, 2, 2], [2, 3, 1]), ([1, 2, 3], [2, 3, 3])],
    ids=["same", "reversed", "loop"],
)
def test_chuffed_tree_refuses(
    create_test_target: CreateTestTarget,
    select_solver: Callable[[str], str],
    from_node: list[int],
    to_node: list[int],
) -> None:
    """Chuffed finds an edge by its nodes, so it would lose trees or crash for these graphs."""
    solver: str = select_solver("chuffed")
    graph: str = f"nodes = 3; from_node = {from_node}; to_node = {to_node}; weight = [2, 1, 2];"
    solver_result: Result = create_test_target().solve(
        solver, "chuffed_tree/model.mzn", "-a", "-D", graph
    )
    assert (solver_result.solutions, solver_result.status) == ([], "ERROR")


def test_chuffed_refuses_large_integers(
    create_test_target: CreateTestTarget,
    select_solver: Callable[[str], str],
) -> None:
    solver: str = select_solver("chuffed")
    solver_result: Result = create_test_target().solve(solver, "chuffed_wide_integers/model.mzn")
    assert (solver_result.solutions, solver_result.status) == ([], "ERROR")


@pytest.mark.parametrize("name", ["picat", "picat-cp"])
def test_picat_refuses_large_powers(
    create_test_target: CreateTestTarget,
    select_solver: Callable[[str], str],
    name: str,
) -> None:
    """5 ^ 27 fits into 64 bits but not into Picat's numbers, so the model is not unsatisfiable."""
    solver: str = select_solver(name)
    # With one exponent left, MiniZinc would calculate the power itself.
    powers: str = (
        "low_base = 5; high_base = 5; low_exp = 26; high_exp = 27;"
        " low_value = 7450580596923828125; high_value = 7450580596923828125;"
    )
    solver_result: Result = create_test_target().solve(solver, "powers/model.mzn", "-D", powers)
    assert (solver_result.solutions, solver_result.status) == ([], "UNKNOWN")


@pytest.mark.parametrize(
    "options",
    ["-a", "-a -f", "-a -p 4", "-a -f -p 4", "-a -r 3 -f", "-a --time-limit 30000", "-n 20"],
)
def test_choco_finds_all_solutions_with_every_option(
    create_test_target: CreateTestTarget, select_solver: Callable[[str], str], options: str
) -> None:
    """Choco never said that it had found all solutions, and lost some with several threads."""
    solver: str = select_solver("choco")
    target: ContainerTarget | TreeTarget = create_test_target()
    # Only some of the runs with several threads lost solutions.
    runs: int = 10 if "-p" in options else 1
    pool: ThreadPoolExecutor
    with ThreadPoolExecutor(4) as pool:
        results: list[Future[Result]] = [
            pool.submit(target.solve, solver, "enumerate/model.mzn", *options.split())
            for _ in range(runs)
        ]
    expected_solutions: frozenset[str] = brute_force.find_solutions_by_brute_force("enumerate")
    result: Future[Result]
    for result in results:
        solver_result: Result = result.result()
        assert checkers.compare_solution_sets(solver_result, expected_solutions, True) == []
        assert (solver_result.errors, solver_result.exit_code) == ([], 0)
        assert solver_result.leftover == 0


@pytest.mark.parametrize("options", ["-n 2", "-n 2 -p 4", "-n 15", "-n 15 -f"])
def test_choco_stops_at_the_number_of_solutions(
    create_test_target: CreateTestTarget, select_solver: Callable[[str], str], options: str
) -> None:
    """It must not say that these are all solutions, even if they are: it did not look for more."""
    solver: str = select_solver("choco")
    solver_result: Result = create_test_target().solve(
        solver, "enumerate/model.mzn", *options.split()
    )
    found: set[str] = {str(solution["x"]) for solution in solver_result.solutions}
    assert len(found) == len(solver_result.solutions) == int(options.split()[1])
    assert all(map(checkers.is_valid_enumeration_solution, solver_result.solutions))
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)


@fixed_or_free_search
def test_choco_counts_a_repeated_solution_once(
    create_test_target: CreateTestTarget,
    select_solver: Callable[[str], str],
    solver_args: tuple[str, ...],
) -> None:
    """Choco finds two of the four seats twice, and counted them twice for -n."""
    solver: str = select_solver("choco")
    solver_result: Result = create_test_target().solve(
        solver, "second_guest/model.mzn", "-n", "4", *solver_args
    )
    seats: list[int] = [cast(int, solution["second"]) for solution in solver_result.solutions]
    assert sorted(seats) == [0, 1, 2, 3]
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)


@fixed_or_free_search
@pytest.mark.parametrize("nights", [3, 20])
def test_choco_finds_each_solution_once(
    create_test_target: CreateTestTarget,
    select_solver: Callable[[str], str],
    nights: int,
    solver_args: tuple[str, ...],
) -> None:
    """Choco went through all values of the helper variables that MiniZinc leaves free.

    MiniZinc drops the copies, so this asks for them. For 20 nights, the search never ended.
    """
    solver: str = select_solver("choco")
    options: tuple[str, ...] = ("-a", "--non-unique", "--time-limit", "10000", *solver_args)
    solver_result: Result = create_test_target().solve(
        solver, "night_guards/model.mzn", *options, "-D", f"nights = {nights};"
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
    create_test_target: CreateTestTarget,
    select_solver: Callable[[str], str],
    solver_args: tuple[str, ...],
) -> None:
    solver: str = select_solver("choco")
    solver_result: Result = create_test_target().solve(
        solver, "many_rulers/model.mzn", "-a", "--time-limit", "2000", *solver_args
    )
    assert len(solver_result.solutions) > 1
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)
    assert solver_result.seconds >= 1.5, "it ended by itself"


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


# CBC took "out of time" for "infeasible" in one step of pre-processing, see components/cbc/patches.
# That step ends about 13% later than it starts. These limits are 7% apart, so that one of them ends
# in it, even on a machine four times slower than ours. They go to CBC itself: MiniZinc's own
# limit includes the time to flatten the model, which varies too much.
@pytest.mark.parametrize("seconds", [round(0.35 * 1.07**i, 2) for i in range(22)])
def test_cbc_stopped_in_preprocessing(
    create_test_target: CreateTestTarget, select_solver: Callable[[str], str], seconds: float
) -> None:
    solver: str = select_solver("cbc")
    solver_result: Result = create_test_target().solve(
        solver, "golomb/model.mzn", "--cbcArgs", f"-sec {seconds}"
    )
    assert all(map(checkers.is_valid_golomb_ruler, solver_result.solutions))
    assert solver_result.status == (None if solver_result.solutions else "UNKNOWN")
    assert (solver_result.errors, solver_result.exit_code) == ([], 0)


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
