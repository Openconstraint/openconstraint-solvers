"""Checks the checkers, and by brute force the expected values the conformance tests rely on."""

from collections.abc import Callable
from itertools import combinations, permutations, product

import checkers
import pytest
import reference
from known_failures import BY_CASE, KNOWN_FAILURES
from reference import canonical

from ocs.runner import Result


def test_queens():
    assert checkers.queens({"q": [1, 3, 6, 8, 10, 5, 9, 2, 4, 7]})
    assert not checkers.queens({"q": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]})  # one diagonal
    assert not checkers.queens({"q": [1, 1, 6, 8, 10, 5, 9, 2, 4, 7]})  # same row
    assert not checkers.queens({"q": [1, 3, 5, 2, 4]})  # wrong size


def test_tsp():
    costs = [checkers.tsp({"successor": p}) for p in permutations(range(1, 6))]
    tours = [cost for cost in costs if cost is not None]
    assert len(tours) == 24 and min(tours) == checkers.OPTIMA["tsp"][1] == 15
    assert checkers.tsp({"successor": [2, 1, 4, 5, 3]}) is None  # two disjoint cycles


def test_warehouse_location():
    costs = (
        checkers.warehouse_location({"active": active, "supplier": supplier})
        for active in product((False, True), repeat=3)
        for supplier in product(range(1, 4), repeat=5)
    )
    best: int = min(cost for cost in costs if cost is not None)
    assert best == checkers.OPTIMA["warehouse_location"][1] == 18
    assert checkers.warehouse_location({"active": [True] * 3, "supplier": [1] * 5}) is None


def test_job_shop():
    # Machine 2 has work for 1 + 4 + 2 time units. This schedule attains that lower bound.
    schedule: dict = {"start": [0, 4, 0, 4, 3, 5]}
    assert checkers.job_shop(schedule) == checkers.OPTIMA["job_shop"][1] == 7
    assert checkers.job_shop({"start": [0, 4, 0, 4, 2, 5]}) is None  # machine 1 is busy
    assert checkers.job_shop({"start": [0, 4, 0, 3, 5, 5]}) is None  # jobs out of order


def test_bin_packing():
    # Total weight 30, capacity 10. A packing in three bins is optimal.
    packing: dict = {"bin": [1, 2, 3, 2, 1, 3, 3]}
    assert checkers.bin_packing(packing) == checkers.OPTIMA["bin_packing_opt"][1] == 3
    assert checkers.bin_packing({"bin": [1, 1, 3, 2, 1, 3, 3]}) is None


def test_graph_coloring():
    colouring: dict = {"colour": [1, 2, 1, 2, 3]}
    assert checkers.graph_coloring(colouring) == checkers.OPTIMA["graph_coloring"][1] == 3
    assert checkers.graph_coloring({"colour": [1, 2, 1, 2, 1]}) is None  # closing edge
    assert checkers.graph_coloring({"colour": [2, 3, 2, 3, True]}) is None


def test_knapsack():
    good = {"x": [1, 0, 1, 0, 1, 0, 1, 1]}  # weight 22
    assert checkers.knapsack(good)
    assert checkers.knapsack_value(good) == 12 + 6 + 14 + 9 + 13
    assert not checkers.knapsack({"x": [1] * 8})  # too heavy
    assert not checkers.knapsack({"x": [2, 0, 0, 0, 0, 0, 0, 0]})


def test_knapsack_optimum():
    fitting = [{"x": list(x)} for x in product((0, 1), repeat=8) if checkers.knapsack({"x": x})]
    assert max(map(checkers.knapsack_value, fitting)) == checkers.KNAPSACK_OPTIMUM == 59
    assert checkers.OPTIMA["knapsack"][1] == 59


def test_enumerate():
    assert checkers.enumerate_({"x": [1, 2, 3]})
    assert not checkers.enumerate_({"x": [2, 1, 3]})
    assert not checkers.enumerate_({"x": [0, 1, 1]})
    every: list[dict] = [{"x": list(x)} for x in product((1, 2, 3), repeat=3)]
    accepted: set[str] = {canonical(x) for x in every if checkers.enumerate_(x)}
    assert len(accepted) == 15
    assert accepted == reference.solutions("enumerate")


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


# Which of x1 to x40 are 1. SCIP and Gecode both found this.
LINEAR01 = {2, 5, 6, 7, 12, 14, 15, 16, 17, 20, 22, 28, 29, 30, 31, 33, 34, 36, 39}


def test_linear01():
    good = {f"x{i}": int(i in LINEAR01) for i in range(1, 41)}
    assert checkers.linear01(good)
    assert not checkers.linear01(good | {"x40": 1})
    assert not checkers.linear01(good | {"x2": 0, "x4": 1, "x32": 1})  # the first sum is right
    assert not checkers.linear01({f"x{i}": 0 for i in range(1, 41)})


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


SOLUTIONS = [{"x": [1, 2]}, {"x": [2, 1]}]
EXPECTED = [canonical(solution) for solution in SOLUTIONS]


def answer(solutions, status) -> Result:
    return stopped(solutions=solutions, status=status)


def test_solution_set():
    problems = checkers.solution_set_problems
    assert problems(answer(SOLUTIONS[::-1], "ALL_SOLUTIONS"), EXPECTED, True) == []
    assert problems(answer(SOLUTIONS[1:], None), EXPECTED, False) == []
    for complete in (True, False):
        assert problems(answer([], "UNSATISFIABLE"), [], complete) == []


@pytest.mark.parametrize(
    "solutions, status, expected, complete, problem",
    [
        (SOLUTIONS[:1], "ALL_SOLUTIONS", EXPECTED, True, 'missing: {"x": [2, 1]}'),
        ([*SOLUTIONS, {"x": [1, 1]}], "ALL_SOLUTIONS", EXPECTED, True, 'invalid: {"x": [1, 1]}'),
        (
            [*SOLUTIONS, SOLUTIONS[0]],
            "ALL_SOLUTIONS",
            EXPECTED,
            True,
            'found 2 times: {"x": [1, 2]}',
        ),
        ([{"x": [True, 2]}], None, EXPECTED, False, 'invalid: {"x": [true, 2]}'),
        (SOLUTIONS, None, EXPECTED, True, "status None instead of ALL_SOLUTIONS"),
        (SOLUTIONS, None, EXPECTED, False, "2 solutions instead of one"),
        ([], None, EXPECTED, False, "0 solutions instead of one"),
        ([], "UNSATISFIABLE", EXPECTED, False, "status UNSATISFIABLE instead of None"),
        ([], "UNKNOWN", [], False, "status UNKNOWN instead of UNSATISFIABLE"),
        (SOLUTIONS[:1], "ALL_SOLUTIONS", [], True, 'invalid: {"x": [1, 2]}'),
    ],
)
def test_wrong_solution_set(solutions, status, expected, complete, problem):
    result = answer(solutions, status)
    assert problem in checkers.solution_set_problems(result, expected, complete)


BEST: dict = {"x": [1, 0, 0, 1, 0, 0, 1, 1], "_objective": 59}  # weight 26
WORSE: dict = {"x": [1, 0, 0, 0, 0, 0, 0, 0], "_objective": 12}
HEAVY: dict = {"x": [1] * 8, "_objective": 106}


def test_optimum():
    problems: Callable = checkers.optimum_problems
    assert problems(answer([WORSE, BEST], "OPTIMAL_SOLUTION"), "knapsack") == []
    assert problems(answer([], "UNSATISFIABLE"), "float_objective/lower") == []
    # CP-SAT prints 4 for 4.0, and does not say that the optimum of a float objective is one.
    four: dict = {"a": 2, "b": 6, "cost": 4, "_objective": 4}
    assert problems(answer([four], None), "float_objective/fewer", proven=False) == []


@pytest.mark.parametrize(
    "solutions, status, case, problem",
    [
        ([], "OPTIMAL_SOLUTION", "knapsack", "the last value is None, not 59"),
        ([BEST, WORSE], "OPTIMAL_SOLUTION", "knapsack", "the last value is 12, not 59"),
        ([HEAVY, BEST], "OPTIMAL_SOLUTION", "knapsack", f"invalid: {HEAVY}"),
        (
            [BEST | {"_objective": 58}],
            "OPTIMAL_SOLUTION",
            "knapsack",
            f"objective 58 instead of 59: {BEST | {'_objective': 58}}",
        ),
        (
            [BEST | {"_objective": 59.0}],
            "OPTIMAL_SOLUTION",
            "knapsack",
            f"objective 59.0 instead of 59: {BEST | {'_objective': 59.0}}",
        ),
        ([BEST], None, "knapsack", "status None instead of OPTIMAL_SOLUTION"),
        (
            [],
            "UNKNOWN",
            "float_objective/lower",
            "status UNKNOWN with 0 solutions, not unsatisfiable",
        ),
    ],
)
def test_wrong_optimum(solutions, status, case, problem):
    assert problem in checkers.optimum_problems(answer(solutions, status), case)


@pytest.mark.parametrize("sign", [1, -1])
def test_negative_optimum(sign: int):
    """4 is only reached at x = sign."""
    values: dict = {
        x: checkers.negative_optimum({"x": x, "double": 2 * x, "rest": sign * x}, sign)
        for x in (-1, 0, 1)
    }
    assert max(values.values()) == checkers.OPTIMA[f"negative_optimum/{sign}"][1] == 4
    assert [x for x, value in values.items() if value == 4] == [sign]
    assert checkers.negative_optimum({"x": sign, "double": 0, "rest": 1}, sign) is None


def test_search_strategy_optimum():
    values: dict = {
        x: checkers.search_strategy_opt({"x": list(x)}) for x in product(range(-1, 3), repeat=3)
    }
    best: int = max(value for value in values.values() if value is not None)
    assert best == checkers.OPTIMA["search_strategy_opt"][1] == 4
    assert [x for x, value in values.items() if value == best] == [(0, -1, 2)]


@pytest.mark.parametrize("name, x, cost", [("upper", 6, 3.0), ("lower", 4, 2.0)])
def test_float_bound_optimum(name: str, x: int, cost: float):
    data: dict
    optimum: float
    data, optimum = checkers.OPTIMA[f"float_bound_opt/{name}"]
    values: list = [checkers.float_bound_opt({"x": n, "cost": 0.5 * n}, **data) for n in range(11)]
    assert max(value for value in values if value is not None) == optimum == data["sign"] * x
    assert checkers.float_bound_opt({"x": x, "cost": cost}, **data) == optimum
    assert checkers.float_bound_opt({"x": x, "cost": cost + 0.5}, **data) is None


@pytest.mark.parametrize(
    "case", [case for case in checkers.OPTIMA if case.startswith("float_objective/")]
)
def test_float_objective_optimum(case: str):
    data: dict
    optimum: float | None
    data, optimum = checkers.OPTIMA[case]
    values: list = []
    a: int
    b: int
    for a, b in product(range(4), range(7)):
        cost: float = data["rate"] * a + data["rate"] * b + data["fee"]
        values.append(checkers.float_objective({"a": a, "b": b, "cost": cost}, **data))
    allowed: list[float] = [value for value in values if value is not None]
    if optimum is None:
        assert allowed == []
    else:
        assert max(allowed) == pytest.approx(optimum, abs=checkers.TOLERANCE)


@pytest.mark.parametrize("name, x", [("excluding", 999999), ("exact", 1000000)])
def test_large_float_optimum(name: str, x: int):
    data: dict
    optimum: float
    data, optimum = checkers.OPTIMA[f"large_float_bound/{name}"]
    assert checkers.large_float_bound({"x": x, "cost": x + 0.5}, **data) == optimum
    # The next x, if the domain has one, is above the bound.
    beyond: dict = {"x": x + 1, "cost": x + 1.5}
    assert checkers.large_float_bound(beyond, **data) is None
    assert checkers.large_float_bound({"x": x, "cost": float(x)}, **data) is None


def test_each_known_failure_is_listed_once():
    """A second entry for a solver and a case would silently replace the first."""
    assert len(BY_CASE) == sum(len(failure[1]) for failure in KNOWN_FAILURES)
