"""How solvers behave: options, limits, stopping, and what must be refused."""

import checkers
import pytest
from conftest import declares, fixed_or_free_search

from ocs.runner import Result

# One worker runs these one after the other, so that they do not disturb each other's timing.
timing: pytest.MarkDecorator = pytest.mark.xdist_group("timing")

# Stopping a solver must also stop the threads or processes it started for `-p`.
one_or_two_threads: pytest.MarkDecorator = pytest.mark.parametrize(
    "args", [(), ("-p", "2")], ids=["p1", "p2"]
)


def test_satisfaction(solve):
    result: Result = solve("queens/model.mzn")
    assert len(result.solutions) == 1
    assert checkers.queens(result.solutions[0])
    # MiniZinc gives no status when it stops at the first solution.
    assert (result.status, result.exit_code) == (None, 0)


@fixed_or_free_search
def test_num_solutions(component, solve, args: tuple[str, ...]):
    result: Result = solve("enumerate/model.mzn", "-n", "2", *args)
    if declares(component, "num_solutions"):
        assert len({tuple(solution["x"]) for solution in result.solutions}) == 2
        assert len(result.solutions) == 2
        assert all(map(checkers.enumerate_, result.solutions))
        assert result.exit_code == 0
    else:
        assert result.exit_code != 0
        assert any("`-n'" in error for error in result.errors)


def test_intermediate_solutions(component, solve):
    result: Result = solve("knapsack/model.mzn", "-i")
    assert all(map(checkers.knapsack, result.solutions))
    values: list[int] = [checkers.knapsack_value(solution) for solution in result.solutions]
    assert values == sorted(values)
    assert values[-1] == checkers.KNAPSACK_OPTIMUM
    if declares(component, "intermediate_solutions"):
        assert len(values) >= 2


def test_sets(component, solve):
    result: Result = solve("sets/model.mzn", "--time-limit", "10000")
    if declares(component, "set_vars"):
        assert len(result.solutions) == 1
        assert checkers.sets(result.solutions[0])
    else:
        assert result.solutions == []
        assert result.status != "UNSATISFIABLE"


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
def test_unneeded_local_variable(solve, form: str):
    """MiniZinc must refuse a local variable that may be unneeded, and not lose weights silently."""
    result: Result = solve("unneeded_price/model.mzn", "-D", f'form = "{form}";')
    assert (result.solutions, result.status, result.exit_code) == ([], None, 1)
    assert len(result.errors) == 1
    assert "free variable in non-positive context" in result.errors[0]


def test_guarded_inverse(solve):
    """Without an unconditional definition, reusing the inverse would also admit b = false."""
    data: str = "guarded = true;"
    result: Result = solve("reused_inverse/model.mzn", "-D", data)
    assert (result.solutions, result.status, result.exit_code) == ([], None, 1)
    assert len(result.errors) == 1
    assert "free variable in non-positive context" in result.errors[0]


def test_reused_local_variable(solve):
    """MiniZinc must refuse the second use of a rule if its price is free after the first."""
    data: str = "form = 6; lightest = -3; unsigned = false;"
    result: Result = solve("insured_parcel/model.mzn", "-D", data)
    assert (result.solutions, result.status, result.exit_code) == ([], None, 1)
    assert len(result.errors) == 1
    assert "free variable in non-positive context" in result.errors[0]


@pytest.mark.parametrize(
    ("from_node", "to_node"),
    [([1, 2, 1], [2, 3, 2]), ([1, 2, 2], [2, 3, 1]), ([1, 2, 3], [2, 3, 3])],
    ids=["same", "reversed", "loop"],
)
def test_chuffed_tree_refuses(make_target, only_solver, from_node: list[int], to_node: list[int]):
    """Chuffed finds an edge by its nodes, so it would lose trees or crash for these graphs."""
    solver: str = only_solver("chuffed")
    graph: str = f"nodes = 3; from_node = {from_node}; to_node = {to_node}; weight = [2, 1, 2];"
    result: Result = make_target().solve(solver, "chuffed_tree/model.mzn", "-a", "-D", graph)
    assert (result.solutions, result.status) == ([], "ERROR")


@timing
@one_or_two_threads
def test_time_limit(component, solve, args: tuple[str, ...]):
    result: Result = solve("golomb/model.mzn", "--time-limit", "3000", *args)
    assert checkers.stopped_problems(result) == []
    assert result.exit_code == 0
    assert result.seconds <= 3 + component.solver.time_limit_grace


# CBC took "out of time" for "infeasible" in one step of pre-processing, see components/cbc/patches.
# That step ends about 13% later than it starts. These limits are 7% apart, so that one of them ends
# in it, even on a machine four times slower than ours. They go to CBC itself: MiniZinc's own
# limit includes the time to flatten the model, which varies too much.
@pytest.mark.parametrize("seconds", [round(0.35 * 1.07**i, 2) for i in range(22)])
def test_cbc_stopped_in_preprocessing(make_target, only_solver, seconds: float):
    solver: str = only_solver("cbc")
    result: Result = make_target().solve(solver, "golomb/model.mzn", "--cbcArgs", f"-sec {seconds}")
    assert all(map(checkers.golomb, result.solutions))
    assert result.status == (None if result.solutions else "UNKNOWN")
    assert (result.errors, result.exit_code) == ([], 0)


@timing
@one_or_two_threads
def test_terminate(component, solve, args: tuple[str, ...]):
    result: Result = solve("golomb/model.mzn", *args, term_after=2)
    assert all(map(checkers.golomb, result.solutions))
    assert result.status in (None, "UNKNOWN")
    assert result.exit_code == 143
    assert result.seconds <= 2 + component.solver.time_limit_grace
