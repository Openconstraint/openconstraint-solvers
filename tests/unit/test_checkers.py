"""Checks the checkers, and by brute force the expected values the conformance tests rely on."""

from itertools import combinations, product

import checkers
import pytest

from ocs.runner import Result


def test_queens():
    assert checkers.queens({"q": [1, 3, 6, 8, 10, 5, 9, 2, 4, 7]})
    assert not checkers.queens({"q": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]})  # one diagonal
    assert not checkers.queens({"q": [1, 1, 6, 8, 10, 5, 9, 2, 4, 7]})  # same row
    assert not checkers.queens({"q": [1, 3, 5, 2, 4]})  # wrong size


def test_knapsack():
    good = {"x": [1, 0, 1, 0, 1, 0, 1, 1]}  # weight 22
    assert checkers.knapsack(good)
    assert checkers.knapsack_value(good) == 12 + 6 + 14 + 9 + 13
    assert not checkers.knapsack({"x": [1] * 8})  # too heavy
    assert not checkers.knapsack({"x": [2, 0, 0, 0, 0, 0, 0, 0]})


def test_knapsack_optimum():
    fitting = [{"x": list(x)} for x in product((0, 1), repeat=8) if checkers.knapsack({"x": x})]
    assert max(map(checkers.knapsack_value, fitting)) == checkers.KNAPSACK_OPTIMUM == 59


def test_enumerate():
    assert checkers.enumerate_({"x": [1, 2, 3]})
    assert not checkers.enumerate_({"x": [2, 1, 3]})
    assert not checkers.enumerate_({"x": [0, 1, 1]})
    count = sum(checkers.enumerate_({"x": list(x)}) for x in product((1, 2, 3), repeat=3))
    assert count == checkers.ENUMERATE_COUNT == 15


def test_sets():
    assert checkers.sets({"s": {4, 5}, "t": {1, 3}})
    assert not checkers.sets({"s": {4, 5}, "t": {4, 1}})  # not disjoint
    assert not checkers.sets({"s": {4, 5}, "t": {1}})
    assert not checkers.sets({"s": {4, 5}, "t": {0, 1}})
    pairs = [set(pair) for pair in combinations(range(1, 6), 2)]
    assert sum(checkers.sets({"s": s, "t": t}) for s in pairs for t in pairs) == 3


def test_floats():
    assert checkers.floats({"x": 6.0, "y": 4.0})
    assert checkers.floats({"x": 6.00001, "y": 4.0})  # within the tolerance
    assert not checkers.floats({"x": 7.0, "y": 4.0})
    assert not checkers.floats({"x": 1.0, "y": 4.0})
    assert checkers.floats_value({"x": 6.0, "y": 4.0}) == pytest.approx(checkers.FLOATS_OPTIMUM)


def test_floats_optimum():
    grid = [i / 10 for i in range(101)]
    points = [{"x": x, "y": y} for x in grid for y in grid]
    assert max(checkers.floats_value(p) for p in points if checkers.floats(p)) == pytest.approx(34)


RULER = {"mark": [0, 4, 6, 20, 35, 52, 59, 77, 78, 86, 89, 99, 122, 127]}


def test_golomb():
    assert checkers.golomb(RULER)
    assert not checkers.golomb({"mark": [*RULER["mark"][:-1], 126]})  # 4 = 126 - 122 = 4 - 0
    assert not checkers.golomb({"mark": RULER["mark"][:-1]})  # 13 marks
    assert not checkers.golomb({"mark": [1 + mark for mark in RULER["mark"]]})
    assert not checkers.golomb({"mark": RULER["mark"][::-1]})


def test_cumulative():
    assert checkers.cumulative({"B": 0})
    assert not checkers.cumulative({"B": 1})  # tasks 1 and 4 would need 4 of the 2 units
    assert not checkers.cumulative({"B": -1})


# Which of x1 to x40 are 1. SCIP and Gecode both found this.
LINEAR01 = {2, 5, 6, 7, 12, 14, 15, 16, 17, 20, 22, 28, 29, 30, 31, 33, 34, 36, 39}


def test_linear01():
    good = {f"x{i}": int(i in LINEAR01) for i in range(1, 41)}
    assert checkers.linear01(good)
    assert not checkers.linear01(good | {"x40": 1})
    assert not checkers.linear01(good | {"x2": 0, "x4": 1, "x32": 1})  # the first sum is right
    assert not checkers.linear01({f"x{i}": 0 for i in range(1, 41)})


def test_division():
    assert checkers.trunc_div_mod(-7, 3) == (-2, -1)
    assert checkers.trunc_div_mod(-5, 3) == (-1, -2)
    assert checkers.trunc_div_mod(5, -3) == (-1, 2)
    assert checkers.trunc_div_mod(-5, -3) == (1, -2)
    assert checkers.trunc_div_mod(0, -3) == (0, 0)
    assert checkers.DIVISION_CASES["division.mzn"] == checkers.DIVISION
    assert len(checkers.DIVISION_CASES["division_mixed.mzn"]) == 28


def stopped(**changes) -> Result:
    """What a good solver returns when it is stopped during the Golomb model."""
    good = {"exit_code": 0, "solutions": [], "status": "UNKNOWN", "errors": [], "bad_lines": []}
    return Result(**(good | {"seconds": 3.0, "leftover": 0} | changes))


def test_stopped_solver_may_have_found_something_or_nothing():
    assert checkers.stopped_problems(stopped()) == []
    assert checkers.stopped_problems(stopped(status=None, solutions=[RULER])) == []


@pytest.mark.parametrize(
    "wrong",
    [
        {"status": "UNSATISFIABLE"},  # the worst answer: the model has solutions
        {"status": "OPTIMAL_SOLUTION", "solutions": [RULER]},
        {"status": "ERROR"},
        {"status": None},  # neither a solution nor a status
        {"solutions": [RULER]},  # a solution, yet "unknown"
        {"status": None, "solutions": [{"mark": list(range(14))}]},
        {"errors": ["evaluation error: crash"]},
        {"seconds": 0.1},  # it gave up at once
    ],
)
def test_stopped_solver_must_not_claim_or_crash(wrong):
    assert checkers.stopped_problems(stopped(**wrong)) != []
