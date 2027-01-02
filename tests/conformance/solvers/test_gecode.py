"""Gecode's conditions on floats."""

import json
from typing import cast

import pytest
from harness import SolveWith

from ocs.internal.minizinc.runner import Result


def test_gecode_bound_that_leaves_one_value(solve_with: SolveWith) -> None:
    """Gecode needs two decisions for each tank, and no search for the water."""
    options: tuple[str, ...] = ("--fzn-flags", "-node 1000", "-D", "tanks = 100;")
    solver_result: Result = solve_with("gecode", "gecode_full_tanks/model.mzn", *options)
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (None, [], 0)
    full: dict[str, object] = {"water": [0.0] * 100, "stone": [1] * 100, "fits": [True] * 100}
    assert solver_result.solutions == [full]


@pytest.mark.parametrize("decide_first", [False, True], ids=["price_first", "condition_first"])
@pytest.mark.parametrize("negative", [False, True], ids=["above_zero", "below_zero"])
def test_gecode_neighbouring_floats(
    solve_with: SolveWith, negative: bool, decide_first: bool
) -> None:
    """A condition holds for the printed float. normalize_solution() would round the floats away."""
    data: str = f"negative = {json.dumps(negative)}; decide_first = {json.dumps(decide_first)};"
    solver_result: Result = solve_with(
        "gecode", "gecode_neighbouring_floats/model.mzn", "-a", "-D", data
    )
    assert (solver_result.status, solver_result.errors, solver_result.exit_code) == (
        "ALL_SOLUTIONS",
        [],
        0,
    )
    sign: float = -1.0 if negative else 1.0
    assert sorted(
        (sign * cast(float, s["price"]), s["within"]) for s in solver_result.solutions
    ) == [
        (0.9999999999999998, True),
        (0.9999999999999999, True),
        (1.0, True),
        (1.0000000000000002, False),
    ]
