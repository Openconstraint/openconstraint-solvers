"""Checks the checkers, and by brute force the expected values the conformance tests rely on."""

import dataclasses
from collections.abc import Callable, Collection, Iterator
from itertools import combinations, permutations, product
from typing import TypedDict, Unpack

import brute_force
import checkers
import pytest
from brute_force import normalize_solution
from known_failures import BY_CASE, KNOWN_FAILURES

from ocs.internal.minizinc.runner import Result


def test_queens() -> None:
    assert checkers.is_valid_queens_solution({"q": [1, 3, 6, 8, 10, 5, 9, 2, 4, 7]})
    assert not checkers.is_valid_queens_solution(
        {"q": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]}
    )  # one diagonal
    assert not checkers.is_valid_queens_solution({"q": [1, 1, 6, 8, 10, 5, 9, 2, 4, 7]})  # same row
    assert not checkers.is_valid_queens_solution({"q": [1, 3, 5, 2, 4]})  # wrong size


def test_tsp() -> None:
    costs: list[int | None] = [
        checkers.evaluate_tsp_solution({"successor": p}) for p in permutations(range(1, 6))
    ]
    tours: list[int] = [cost for cost in costs if cost is not None]
    assert len(tours) == 24 and min(tours) == checkers.OPTIMA["tsp"][1] == 15
    assert (
        checkers.evaluate_tsp_solution({"successor": [2, 1, 4, 5, 3]}) is None
    )  # two disjoint cycles


def test_warehouse_location() -> None:
    costs: Iterator[int | None] = (
        checkers.evaluate_warehouse_solution({"active": active, "supplier": supplier})
        for active in product((False, True), repeat=3)
        for supplier in product(range(1, 4), repeat=5)
    )
    best: int = min(cost for cost in costs if cost is not None)
    assert best == checkers.OPTIMA["warehouse_location"][1] == 18
    assert checkers.evaluate_warehouse_solution({"active": [True] * 3, "supplier": [1] * 5}) is None


def test_job_shop() -> None:
    # Machine 2 has work for 1 + 4 + 2 time units. This schedule attains that lower bound.
    schedule: dict[str, object] = {"start": [0, 4, 0, 4, 3, 5]}
    assert checkers.evaluate_job_shop_solution(schedule) == checkers.OPTIMA["job_shop"][1] == 7
    assert (
        checkers.evaluate_job_shop_solution({"start": [0, 4, 0, 4, 2, 5]}) is None
    )  # machine 1 is busy
    assert (
        checkers.evaluate_job_shop_solution({"start": [0, 4, 0, 3, 5, 5]}) is None
    )  # jobs out of order


def test_bin_packing() -> None:
    # Total weight 30, capacity 10. A packing in three bins is optimal.
    packing: dict[str, object] = {"bin": [1, 2, 3, 2, 1, 3, 3]}
    assert (
        checkers.evaluate_bin_packing_solution(packing)
        == checkers.OPTIMA["bin_packing_opt"][1]
        == 3
    )
    assert checkers.evaluate_bin_packing_solution({"bin": [1, 1, 3, 2, 1, 3, 3]}) is None


def test_graph_coloring() -> None:
    colouring: dict[str, object] = {"colour": [1, 2, 1, 2, 3]}
    assert (
        checkers.evaluate_graph_coloring_solution(colouring)
        == checkers.OPTIMA["graph_coloring"][1]
        == 3
    )
    assert (
        checkers.evaluate_graph_coloring_solution({"colour": [1, 2, 1, 2, 1]}) is None
    )  # closing edge
    assert checkers.evaluate_graph_coloring_solution({"colour": [2, 3, 2, 3, True]}) is None


def test_knapsack() -> None:
    good: dict[str, list[int]] = {"x": [1, 0, 1, 0, 1, 0, 1, 1]}  # weight 22
    assert checkers.is_valid_knapsack_solution(good)
    assert checkers.calculate_knapsack_value(good) == 12 + 6 + 14 + 9 + 13
    assert not checkers.is_valid_knapsack_solution({"x": [1] * 8})  # too heavy
    assert not checkers.is_valid_knapsack_solution({"x": [2, 0, 0, 0, 0, 0, 0, 0]})


def test_knapsack_optimum() -> None:
    fitting: list[dict[str, list[int]]] = [
        {"x": list(x)}
        for x in product((0, 1), repeat=8)
        if checkers.is_valid_knapsack_solution({"x": x})
    ]
    assert max(map(checkers.calculate_knapsack_value, fitting)) == checkers.KNAPSACK_OPTIMUM == 59
    assert checkers.OPTIMA["knapsack"][1] == 59


def test_enumerate() -> None:
    assert checkers.is_valid_enumeration_solution({"x": [1, 2, 3]})
    assert not checkers.is_valid_enumeration_solution({"x": [2, 1, 3]})
    assert not checkers.is_valid_enumeration_solution({"x": [0, 1, 1]})
    every: list[dict[str, object]] = [{"x": list(x)} for x in product((1, 2, 3), repeat=3)]
    accepted: set[str] = {
        normalize_solution(x) for x in every if checkers.is_valid_enumeration_solution(x)
    }
    assert len(accepted) == 15
    assert accepted == brute_force.find_solutions_by_brute_force("enumerate")


def test_sets() -> None:
    assert checkers.is_valid_set_solution({"s": {4, 5}, "t": {1, 3}})
    assert not checkers.is_valid_set_solution({"s": {4, 5}, "t": {4, 1}})  # not disjoint
    assert not checkers.is_valid_set_solution({"s": {4, 5}, "t": {1}})
    assert not checkers.is_valid_set_solution({"s": {4, 5}, "t": {0, 1}})
    pairs: list[set[int]] = [set(pair) for pair in combinations(range(1, 6), 2)]
    assert sum(checkers.is_valid_set_solution({"s": s, "t": t}) for s in pairs for t in pairs) == 3


def test_floats() -> None:
    assert checkers.is_valid_floats_solution({"x": 6.0, "y": 4.0})
    assert checkers.is_valid_floats_solution({"x": 6.00001, "y": 4.0})  # within the tolerance
    assert not checkers.is_valid_floats_solution({"x": 7.0, "y": 4.0})
    assert not checkers.is_valid_floats_solution({"x": 1.0, "y": 4.0})
    assert checkers.calculate_floats_objective({"x": 6.0, "y": 4.0}) == pytest.approx(
        checkers.FLOATS_OPTIMUM
    )


def test_floats_optimum() -> None:
    grid: list[float] = [i / 10 for i in range(101)]
    points: list[dict[str, float]] = [{"x": x, "y": y} for x in grid for y in grid]
    assert max(
        checkers.calculate_floats_objective(p)
        for p in points
        if checkers.is_valid_floats_solution(p)
    ) == pytest.approx(34)


MARKS: list[int] = [0, 4, 6, 20, 35, 52, 59, 77, 78, 86, 89, 99, 122, 127]
RULER: dict[str, object] = {"mark": MARKS}


def test_golomb() -> None:
    assert checkers.is_valid_golomb_ruler(RULER)
    assert not checkers.is_valid_golomb_ruler({"mark": [*MARKS[:-1], 126]})  # 4 = 126 - 122 = 4 - 0
    assert not checkers.is_valid_golomb_ruler({"mark": MARKS[:-1]})  # 13 marks
    assert not checkers.is_valid_golomb_ruler({"mark": [1 + mark for mark in MARKS]})
    assert not checkers.is_valid_golomb_ruler({"mark": MARKS[::-1]})


# Which of x1 to x40 are 1. SCIP and Gecode both found this.
LINEAR01: set[int] = {2, 5, 6, 7, 12, 14, 15, 16, 17, 20, 22, 28, 29, 30, 31, 33, 34, 36, 39}


def test_linear01() -> None:
    good: dict[str, int] = {f"x{i}": int(i in LINEAR01) for i in range(1, 41)}
    assert checkers.is_valid_linear01_solution(good)
    assert not checkers.is_valid_linear01_solution(good | {"x40": 1})
    assert not checkers.is_valid_linear01_solution(
        good | {"x2": 0, "x4": 1, "x32": 1}
    )  # the first sum is right
    assert not checkers.is_valid_linear01_solution({f"x{i}": 0 for i in range(1, 41)})


class ResultFields(TypedDict, total=False):
    """The fields of Result, for the tests that change some of them."""

    exit_code: int
    solutions: list[dict[str, object]]
    status: str | None
    errors: list[str]
    bad_lines: list[str]
    seconds: float
    leftover: int


def stopped(**changes: Unpack[ResultFields]) -> Result:
    """What a good solver returns when it is stopped during the Golomb model."""
    good: Result = Result(
        exit_code=0,
        solutions=[],
        status="UNKNOWN",
        errors=[],
        bad_lines=[],
        seconds=3.0,
        leftover=0,
    )
    return dataclasses.replace(good, **changes)


def test_stopped_solver_may_have_found_something_or_nothing() -> None:
    assert checkers.check_interrupted_solver(stopped()) == []
    assert checkers.check_interrupted_solver(stopped(status=None, solutions=[RULER])) == []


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
def test_stopped_solver_must_not_claim_or_crash(wrong: ResultFields) -> None:
    assert checkers.check_interrupted_solver(stopped(**wrong)) != []


SOLUTIONS: list[dict[str, object]] = [{"x": [1, 2]}, {"x": [2, 1]}]
EXPECTED: list[str] = [normalize_solution(solution) for solution in SOLUTIONS]


def answer(solutions: list[dict[str, object]], status: str | None) -> Result:
    return stopped(solutions=solutions, status=status)


def test_solution_set() -> None:
    compare: Callable[[Result, Collection[str], bool], list[str]] = checkers.compare_solution_sets
    assert compare(answer(SOLUTIONS[::-1], "ALL_SOLUTIONS"), EXPECTED, True) == []
    assert compare(answer(SOLUTIONS[1:], None), EXPECTED, False) == []
    complete: bool
    for complete in (True, False):
        assert compare(answer([], "UNSATISFIABLE"), [], complete) == []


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
def test_wrong_solution_set(
    solutions: list[dict[str, object]],
    status: str | None,
    expected: list[str],
    complete: bool,
    problem: str,
) -> None:
    solver_result: Result = answer(solutions, status)
    assert problem in checkers.compare_solution_sets(solver_result, expected, complete)


BEST: dict[str, object] = {"x": [1, 0, 0, 1, 0, 0, 1, 1], "_objective": 59}  # weight 26
WORSE: dict[str, object] = {"x": [1, 0, 0, 0, 0, 0, 0, 0], "_objective": 12}
HEAVY: dict[str, object] = {"x": [1] * 8, "_objective": 106}
# CP-SAT prints 4 for 4.0.
FOUR: dict[str, object] = {"a": 2, "b": 6, "cost": 4, "_objective": 4}


def test_optimum() -> None:
    check: Callable[..., list[str]] = checkers.check_optimal_solution
    assert check(answer([WORSE, BEST], "OPTIMAL_SOLUTION"), "knapsack") == []
    assert check(answer([], "UNSATISFIABLE"), "float_objective/lower") == []
    # CP-SAT does not say that the optimum of a float objective is one.
    assert check(answer([FOUR], None), "float_objective/fewer", proven=False) == []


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
        (
            [FOUR | {"_objective": float("nan")}],
            "OPTIMAL_SOLUTION",
            "float_objective/fewer",
            f"objective nan instead of 4.0: {FOUR | {'_objective': float('nan')}}",
        ),
    ],
)
def test_wrong_optimum(
    solutions: list[dict[str, object]], status: str | None, case: str, problem: str
) -> None:
    assert problem in checkers.check_optimal_solution(answer(solutions, status), case)


@pytest.mark.parametrize(
    "case, solution",
    [
        ("float_bound_opt/upper", {"x": 6.0, "cost": 3.0, "_objective": 6.0}),
        ("float_objective/upper", {"a": 0.5, "b": 5.5, "cost": 3.0, "_objective": 3.0}),
        (
            "large_float_bound/excluding",
            {"x": 999999.00005, "cost": 999999.5, "_objective": 999999.5},
        ),
        ("knapsack", {"x": [1.0, 0, 0, 1, 0, 0, 1, 1], "_objective": 59.00005}),
        ("negative_optimum/1", {"x": 1.0, "double": 2, "rest": 1, "_objective": 4}),
        ("negative_optimum/1", {"x": 1, "double": 2.0, "rest": 1, "_objective": 4.00005}),
        ("negative_optimum/1", {"x": 1, "double": 2, "rest": 1.0, "_objective": 4.00005}),
    ],
)
def test_tolerance_is_not_for_integer_variables(case: str, solution: dict[str, object]) -> None:
    """The cost and the objective are right, but an integer variable has a float."""
    solver_result: Result = answer([solution], "OPTIMAL_SOLUTION")
    assert f"invalid: {solution}" in checkers.check_optimal_solution(solver_result, case)


@pytest.mark.parametrize(
    "case, wrong, best, problem",
    [
        (
            "float_objective/loose",
            {"a": 0, "b": 2, "cost": True, "_objective": 1.0},
            {"a": 3, "b": 6, "cost": 4.5, "_objective": 4.5},
            "invalid",
        ),
        (
            "float_objective/loose",
            {"a": 0, "b": 2, "cost": 1.0, "_objective": True},
            {"a": 3, "b": 6, "cost": 4.5, "_objective": 4.5},
            "objective True instead of 1.0",
        ),
        (
            "float_bound_opt/upper",
            {"x": 2, "cost": True, "_objective": 2},
            {"x": 6, "cost": 3.0, "_objective": 6},
            "invalid",
        ),
    ],
)
def test_boolean_is_not_a_float(
    case: str, wrong: dict[str, object], best: dict[str, object], problem: str
) -> None:
    """Python finds True equal to 1.0. The same solution with an integer 1 is right."""
    number: dict[str, object] = {k: 1 if v is True else v for k, v in wrong.items()}
    check: Callable[..., list[str]] = checkers.check_optimal_solution
    assert check(answer([number, best], "OPTIMAL_SOLUTION"), case) == []
    assert check(answer([wrong, best], "OPTIMAL_SOLUTION"), case) == [f"{problem}: {wrong}"]


@pytest.mark.parametrize("sign", [1, -1])
def test_negative_optimum(sign: int) -> None:
    """4 is only reached at x = sign."""
    values: dict[int, int | None] = {
        x: checkers.evaluate_negative_optimum_solution(
            {"x": x, "double": 2 * x, "rest": sign * x}, sign
        )
        for x in (-1, 0, 1)
    }
    assert None not in values.values()  # every x here is feasible
    assert (
        max(value for value in values.values() if value is not None)
        == checkers.OPTIMA[f"negative_optimum/{sign}"][1]
        == 4
    )
    assert [x for x, value in values.items() if value == 4] == [sign]
    assert (
        checkers.evaluate_negative_optimum_solution({"x": sign, "double": 0, "rest": 1}, sign)
        is None
    )


@pytest.mark.parametrize("name", ["four", "five"])
def test_signed_choice_optimum(name: str) -> None:
    data: checkers.CaseData
    optimum: float | None
    data, optimum = checkers.OPTIMA[f"signed_choice/{name}"]
    values: list[int] = data["values"]
    weights: tuple[int, int] = (data["step_weight"], data["value_weight"])
    found: list[int | None] = [
        checkers.evaluate_signed_choice_solution(
            {"step": index - 2, "value": value}, values, *weights
        )
        for index, value in enumerate(values)
    ]
    assert max(objective for objective in found if objective is not None) == optimum
    assert (
        checkers.evaluate_signed_choice_solution({"step": -2, "value": values[1]}, values, *weights)
        is None
    )


def test_empty_seats_optimum() -> None:
    names: tuple[str, ...] = ("empty", "first", "second", "extra")
    values: dict[tuple[int, ...], float | None] = {
        seats: checkers.evaluate_empty_seats_solution(dict(zip(names, seats, strict=True)))
        for seats in product(range(2), repeat=4)
    }
    best: float = min(value for value in values.values() if value is not None)
    assert best == checkers.OPTIMA["empty_seats"][1] == -6
    assert [seats for seats, value in values.items() if value == best] == [(1, 1, 0, 1)]
    assert values[1, 0, 1, 1] == -5
    assert values[1, 1, 1, 1] is None


def test_early_start_optimum() -> None:
    names: tuple[str, ...] = ("day", "helpers", "hours", "bonus", "early", "late")
    plans: Iterator[tuple[int, ...]] = product(
        range(1, 3), range(3), range(1, 5), range(2), range(2), range(2)
    )
    values: dict[tuple[int, ...], float | None] = {
        plan: checkers.evaluate_early_start_solution(dict(zip(names, plan, strict=True)))
        for plan in plans
    }
    best: float = max(value for value in values.values() if value is not None)
    assert best == checkers.OPTIMA["early_start"][1] == -1
    assert [plan for plan, value in values.items() if value == best] == [(2, 0, 1, 1, 0, 0)]
    assert values[1, 2, 3, 1, 1, 0] == -8
    assert values[1, 0, 1, 1, 0, 0] is None


def test_search_strategy_optimum() -> None:
    values: dict[tuple[int, ...], int | None] = {
        x: checkers.evaluate_search_strategy_solution({"x": list(x)})
        for x in product(range(-1, 3), repeat=3)
    }
    best: int = max(value for value in values.values() if value is not None)
    assert best == checkers.OPTIMA["search_strategy_opt"][1] == 4
    assert [x for x, value in values.items() if value == best] == [(0, -1, 2)]


@pytest.mark.parametrize("name, x, cost", [("upper", 6, 3.0), ("lower", 4, 2.0)])
def test_float_bound_optimum(name: str, x: int, cost: float) -> None:
    data: checkers.CaseData
    optimum: float | None
    data, optimum = checkers.OPTIMA[f"float_bound_opt/{name}"]
    bounds: tuple[int, float, float] = (data["sign"], data["low_cost"], data["high_cost"])
    values: list[int | None] = [
        checkers.evaluate_float_bound_solution({"x": n, "cost": 0.5 * n}, *bounds)
        for n in range(11)
    ]
    assert max(value for value in values if value is not None) == optimum == data["sign"] * x
    assert checkers.evaluate_float_bound_solution({"x": x, "cost": cost}, *bounds) == optimum
    assert checkers.evaluate_float_bound_solution({"x": x, "cost": cost + 0.5}, *bounds) is None


@pytest.mark.parametrize(
    "case", [case for case in checkers.OPTIMA if case.startswith("float_objective/")]
)
def test_float_objective_optimum(case: str) -> None:
    data: checkers.CaseData
    optimum: float | None
    data, optimum = checkers.OPTIMA[case]
    limits: tuple[float, float, float, float, int] = (
        data["rate"],
        data["fee"],
        data["low_cost"],
        data["high_cost"],
        data["most"],
    )
    values: list[float | None] = []
    a: int
    b: int
    for a, b in product(range(4), range(7)):
        cost: float = data["rate"] * a + data["rate"] * b + data["fee"]
        values.append(
            checkers.evaluate_float_objective_solution({"a": a, "b": b, "cost": cost}, *limits)
        )
    allowed: list[float] = [value for value in values if value is not None]
    if optimum is None:
        assert allowed == []
    else:
        assert max(allowed) == pytest.approx(optimum, abs=checkers.TOLERANCE)


@pytest.mark.parametrize("name, x", [("excluding", 999999), ("exact", 1000000)])
def test_large_float_optimum(name: str, x: int) -> None:
    data: checkers.CaseData
    optimum: float | None
    data, optimum = checkers.OPTIMA[f"large_float_bound/{name}"]
    high_cost: float = data["high_cost"]
    assert (
        checkers.evaluate_large_float_bound_solution({"x": x, "cost": x + 0.5}, high_cost)
        == optimum
    )
    # The next x, if the domain has one, is above the bound.
    beyond: dict[str, object] = {"x": x + 1, "cost": x + 1.5}
    assert checkers.evaluate_large_float_bound_solution(beyond, high_cost) is None
    assert (
        checkers.evaluate_large_float_bound_solution({"x": x, "cost": float(x)}, high_cost) is None
    )


def test_each_known_failure_is_listed_once() -> None:
    """A second entry for a solver and a case would silently replace the first."""
    assert len(BY_CASE) == sum(len(failure[1]) for failure in KNOWN_FAILURES)
