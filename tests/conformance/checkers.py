"""Checks solutions in plain Python. Shares no code with MiniZinc or the solvers.

The brute_force package lists all solutions of small models. This module says what is right about
the others: one solution of a model with too many, or the solutions of an optimisation.
"""

import re
from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence
from itertools import pairwise
from pathlib import Path
from typing import TypedDict, TypeGuard, cast

from brute_force import normalize_solution

from ocs.internal.minizinc.runner import Result

LINEAR01: Path = Path(__file__).parents[1] / "models" / "linear01" / "model.mzn"

WEIGHTS: tuple[int, ...] = (5, 8, 3, 11, 7, 9, 4, 6)
VALUES: tuple[int, ...] = (12, 17, 6, 25, 14, 19, 9, 13)
CAPACITY: int = 26
KNAPSACK_OPTIMUM: int = 59


FLOATS_OPTIMUM: float = 34.0
TOLERANCE: float = 1e-4

GOLOMB_MARKS: int = 14


def is_valid_queens_solution(solution: Mapping[str, object]) -> bool:
    q: list[int] = cast(list[int], solution["q"])
    columns: range = range(len(q))
    return (
        len(q) == 10
        and all(1 <= row <= 10 for row in q)
        and len(set(q)) == 10
        and len({q[i] + i for i in columns}) == 10
        and len({q[i] - i for i in columns}) == 10
    )


def is_valid_knapsack_solution(solution: Mapping[str, object]) -> bool:
    x: object = solution["x"]
    if not _is_integer_sequence_in_domain(x, len(WEIGHTS), range(2)):
        return False
    return sum(w * taken for w, taken in zip(WEIGHTS, x, strict=True)) <= CAPACITY


def calculate_knapsack_value(solution: Mapping[str, object]) -> int:
    return sum(v * taken for v, taken in zip(VALUES, cast(list[int], solution["x"]), strict=True))


def is_valid_enumeration_solution(solution: Mapping[str, object]) -> bool:
    a: int
    b: int
    c: int
    a, b, c = cast(list[int], solution["x"])
    return {a, b, c} <= {1, 2, 3} and (a < b or c == 1)


def is_valid_set_solution(solution: Mapping[str, object]) -> bool:
    s: set[int]
    t: set[int]
    s, t = cast(set[int], solution["s"]), cast(set[int], solution["t"])
    return s | t <= {1, 2, 3, 4, 5} and len(s) == len(t) == 2 and not s & t and sum(s) == 9


def is_valid_floats_solution(solution: Mapping[str, object]) -> bool:
    x: float
    y: float
    x, y = cast(float, solution["x"]), cast(float, solution["y"])
    return (
        x + 2 * y <= 14 + TOLERANCE
        and 3 * x - y >= -TOLERANCE
        and x - y <= 2 + TOLERANCE
        and all(-TOLERANCE <= value <= 10 + TOLERANCE for value in (x, y))
    )


def calculate_floats_objective(solution: Mapping[str, object]) -> float:
    return 3 * cast(float, solution["x"]) + 4 * cast(float, solution["y"])


def is_valid_golomb_ruler(solution: Mapping[str, object]) -> bool:
    mark: Sequence[int] = cast(Sequence[int], solution["mark"])
    distances: list[int] = [b - a for i, a in enumerate(mark) for b in mark[i + 1 :]]
    return (
        len(mark) == GOLOMB_MARKS
        and mark[0] == 0
        and min(distances) > 0
        and len(set(distances)) == len(distances)
    )


def is_valid_linear01_solution(solution: Mapping[str, object]) -> bool:
    """Check the 15 sums, whose 600 coefficients are read from the model."""
    lines: list[str] = LINEAR01.read_text().splitlines()
    sums: list[list[str]] = [line.split("==") for line in lines if line.startswith("constraint ")]
    terms: list[list[tuple[str, str]]] = [re.findall(r"(\d+)\*(x\d+)", left) for left, _ in sums]
    assert [len(row) for row in terms] == [40] * 15
    return all(value in (0, 1) for value in solution.values()) and all(
        sum(int(factor) * cast(int, solution[name]) for factor, name in row)
        == int(total.strip(" ;"))
        for row, (_, total) in zip(terms, sums, strict=True)
    )


def _is_integer_in_domain(value: object, domain: range) -> TypeGuard[int]:
    """Python finds 6.0 and True in a range of integers too, so look at the type."""
    return type(value) is int and value in domain


def _is_integer_sequence_in_domain(
    values: object, size: int, domain: range
) -> TypeGuard[Sequence[int]]:
    return (
        isinstance(values, Sequence)
        and len(values) == size
        and all(_is_integer_in_domain(v, domain) for v in values)
    )


def _is_number_close_to(value: object, expected: float) -> bool:
    """Accept an integer too, because CP-SAT prints 4 for 4.0, but not True, which equals 1.0."""
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        # Not "> TOLERANCE": every comparison with NaN is false, and NaN must not pass.
        and abs(value - expected) <= TOLERANCE
    )


# For minimisation, return the cost of the assignment, or None if it is infeasible.
def evaluate_tsp_solution(solution: Mapping[str, object]) -> int | None:
    successor: object = solution["successor"]
    if not _is_integer_sequence_in_domain(successor, 5, range(1, 6)):
        return None
    distance: list[list[int]] = [
        [0, 2, 7, 5, 4],
        [2, 0, 3, 1, 8],
        [7, 3, 0, 4, 6],
        [5, 1, 4, 0, 2],
        [4, 8, 6, 2, 0],
    ]
    city: int = 0
    cost: int = 0
    visited: set[int] = set()
    destination: int
    while city not in visited:
        visited.add(city)
        destination = successor[city] - 1
        cost += distance[city][destination]
        city = destination
    return cost if city == 0 and len(visited) == 5 else None


def evaluate_warehouse_solution(solution: Mapping[str, object]) -> int | None:
    active: list[bool]
    supplier: list[int]
    active, supplier = (
        cast(list[bool], solution["active"]),
        cast(list[int], solution["supplier"]),
    )
    if len(active) != 3 or not all(type(flag) is bool for flag in active):
        return None
    if not _is_integer_sequence_in_domain(supplier, 5, range(1, 4)):
        return None
    shipping: list[tuple[int, int, int]] = [(3, 2, 7), (4, 1, 3), (7, 3, 2), (2, 8, 3), (7, 9, 2)]
    total: int = 4 * sum(active)
    costs: tuple[int, int, int]
    warehouse: int
    for costs, warehouse in zip(shipping, supplier, strict=True):
        if not active[warehouse - 1] or supplier.count(warehouse) > 3:
            return None
        total += costs[warehouse - 1]
    return total


def evaluate_job_shop_solution(solution: Mapping[str, object]) -> int | None:
    start: object = solution["start"]
    durations: list[int] = [3, 1, 4, 2, 1, 2]
    if not _is_integer_sequence_in_domain(start, 6, range(sum(durations) + 1)):
        return None
    end: list[int] = [s + d for s, d in zip(start, durations, strict=True)]
    if any(end[i] > start[i + 1] for i in (0, 2, 4)):
        return None
    machine: tuple[int, ...]
    for machine in ((0, 3, 4), (1, 2, 5)):
        order: list[int] = sorted(machine, key=start.__getitem__)
        if any(end[i] > start[j] for i, j in pairwise(order)):
            return None
    return max(end)


def evaluate_bin_packing_solution(solution: Mapping[str, object]) -> int | None:
    bins: object = solution["bin"]
    if not _is_integer_sequence_in_domain(bins, 7, range(1, 6)):
        return None
    loads: list[int] = [0] * 5
    index: int
    weight: int
    for index, weight in zip(bins, [7, 6, 5, 4, 3, 3, 2], strict=True):
        loads[index - 1] += weight
    return max(bins) if max(loads) <= 10 else None


def evaluate_graph_coloring_solution(solution: Mapping[str, object]) -> int | None:
    colours: object = solution["colour"]
    if not _is_integer_sequence_in_domain(colours, 5, range(1, 6)):
        return None
    if colours[0] == colours[-1] or any(a == b for a, b in pairwise(colours)):
        return None
    return max(colours)


def evaluate_knapsack_solution(solution: Mapping[str, object]) -> int | None:
    return calculate_knapsack_value(solution) if is_valid_knapsack_solution(solution) else None


def evaluate_negative_optimum_solution(solution: Mapping[str, object], sign: int) -> int | None:
    x: object = solution["x"]
    double: object = solution["double"]
    rest: object = solution["rest"]
    if not (
        _is_integer_in_domain(x, range(-1, 2))
        and _is_integer_in_domain(double, range(-2, 3))
        and _is_integer_in_domain(rest, range(-3, 4))
    ):
        return None
    if 2 * x != double or sign * x != rest:
        return None
    return 2 * rest + sign * double


def evaluate_signed_choice_solution(
    solution: Mapping[str, object], values: list[int], step_weight: int, value_weight: int
) -> int | None:
    step: object = solution["step"]
    value: object = solution["value"]
    if not (
        _is_integer_in_domain(step, range(-2, len(values) - 2))
        and _is_integer_in_domain(value, range(min(values), max(values) + 1))
        and values[step + 2] == value
    ):
        return None
    return step_weight * step + value_weight * value


def evaluate_unbounded_profit_solution(solution: Mapping[str, object]) -> int | None:
    x: object = solution["x"]
    if (
        not _is_integer_sequence_in_domain(x, 2, range(-2, 5))
        or x[0] not in (-2, -1, 1)
        or x[1] < 0
    ):
        return None
    return x[0] - x[1]


def evaluate_search_strategy_solution(solution: Mapping[str, object]) -> int | None:
    x: object = solution["x"]
    if not _is_integer_sequence_in_domain(x, 3, range(-1, 3)) or sum(x) != 1 or x[0] == x[1]:
        return None
    return x[0] + 2 * x[2]


def evaluate_float_bound_solution(
    solution: Mapping[str, object], sign: int, low_cost: float, high_cost: float
) -> int | None:
    x: object = solution["x"]
    if not _is_integer_in_domain(x, range(11)):
        return None
    cost: float = 0.5 * x
    right: bool = _is_number_close_to(solution["cost"], cost)
    return sign * x if right and low_cost <= cost <= high_cost else None


def evaluate_float_objective_solution(
    solution: Mapping[str, object],
    rate: float,
    fee: float,
    low_cost: float,
    high_cost: float,
    most: int,
) -> float | None:
    a: object = solution["a"]
    b: object = solution["b"]
    if not (_is_integer_in_domain(a, range(most + 1)) and _is_integer_in_domain(b, range(7))):
        return None
    cost: float = rate * (a + b) + fee
    right: bool = _is_number_close_to(solution["cost"], cost)
    return cost if right and low_cost <= cost <= high_cost else None


def evaluate_large_float_bound_solution(
    solution: Mapping[str, object], high_cost: float
) -> float | None:
    x: object = solution["x"]
    if not _is_integer_in_domain(x, range(1000001)):
        return None
    cost: float = x + 0.5
    right: bool = _is_number_close_to(solution["cost"], cost)
    return cost if right and cost <= high_cost else None


def evaluate_night_shifts_solution(solution: Mapping[str, object]) -> int | None:
    start: object = solution["start"]
    if not _is_integer_sequence_in_domain(start, 3, range(-5, 6)):
        return None
    # A job takes two hours, so three jobs are busy at once if all start within one hour.
    return max(start) if max(start) - min(start) >= 2 else None


def evaluate_loading_dock_solution(solution: Mapping[str, object]) -> int | None:
    first: object = solution["first"]
    second: object = solution["second"]
    third: object = solution["third"]
    if not (
        _is_integer_in_domain(first, range(3, 5))
        and _is_integer_in_domain(second, range(-5, 1))
        and second in (-5, -3, -1, 0)
        and _is_integer_in_domain(third, range(5))
    ):
        return None
    # The start and the workers of each load.
    loads: tuple[tuple[int, int], ...] = ((second, 2), (first, 3), (third, 2))
    hour: int
    for hour, _ in loads:
        if sum(workers for start, workers in loads if start <= hour < start + 2) > 4:
            return None
    return 3 * second + 3 * third - first


def evaluate_empty_seats_solution(solution: Mapping[str, object]) -> int | None:
    empty: object = solution["empty"]
    first: object = solution["first"]
    second: object = solution["second"]
    extra: object = solution["extra"]
    if not (
        _is_integer_in_domain(empty, range(2))
        and _is_integer_in_domain(first, range(2))
        and _is_integer_in_domain(second, range(2))
        and _is_integer_in_domain(extra, range(2))
        and first + second + empty == 2
    ):
        return None
    return -2 * empty - 2 * first - second - 2 * extra


def evaluate_short_visit_solution(solution: Mapping[str, object]) -> int | None:
    late: object = solution.get("late_start")
    early: object = solution.get("early_start")
    if not (_is_integer_in_domain(late, range(2)) and _is_integer_in_domain(early, range(1, 3))):
        return None
    # The other visit ends at 2, so one that starts before must be empty.
    late_length: object = solution.get("late_length")
    early_length: object = solution.get("early_length")
    if late_length != 0 or early_length not in ((0,) if early < 2 else range(3)):
        return None
    return late - early


def evaluate_free_members_solution(solution: Mapping[str, object]) -> int | None:
    leader: object = solution.get("leader")
    members: object = solution.get("members")
    if not (isinstance(members, set) and members <= {1, 2, 3} and leader in members):
        return None
    return leader if _is_integer_in_domain(leader, range(1, 4)) else None


def evaluate_early_start_solution(solution: Mapping[str, object]) -> int | None:
    day: object = solution["day"]
    helpers: object = solution["helpers"]
    hours: object = solution["hours"]
    bonus: object = solution["bonus"]
    early: object = solution["early"]
    late: object = solution["late"]
    if not (
        _is_integer_in_domain(day, range(1, 3))
        and _is_integer_in_domain(helpers, range(3))
        and _is_integer_in_domain(hours, range(1, 5))
        and _is_integer_in_domain(bonus, range(2))
        and _is_integer_in_domain(early, range(2))
        and _is_integer_in_domain(late, range(2))
        and early == (1 if day == 1 else 0)
    ):
        return None
    return -day - 2 * helpers - hours + 2 * bonus - 2 * early - late


# By model: the objective value of a solution, or None if it is wrong. It takes the data.
OBJECTIVES: dict[str, Callable[..., float | None]] = {
    "tsp": evaluate_tsp_solution,
    "warehouse_location": evaluate_warehouse_solution,
    "job_shop": evaluate_job_shop_solution,
    "bin_packing_opt": evaluate_bin_packing_solution,
    "graph_coloring": evaluate_graph_coloring_solution,
    "knapsack": evaluate_knapsack_solution,
    "negative_optimum": evaluate_negative_optimum_solution,
    "signed_choice": evaluate_signed_choice_solution,
    "unbounded_profit": evaluate_unbounded_profit_solution,
    "night_shifts": evaluate_night_shifts_solution,
    "loading_dock": evaluate_loading_dock_solution,
    "empty_seats": evaluate_empty_seats_solution,
    "early_start": evaluate_early_start_solution,
    "short_visit": evaluate_short_visit_solution,
    "free_members_opt": evaluate_free_members_solution,
    "search_strategy_opt": evaluate_search_strategy_solution,
    "float_bound_opt": evaluate_float_bound_solution,
    "float_objective": evaluate_float_objective_solution,
    "large_float_bound": evaluate_large_float_bound_solution,
}


class CaseData(TypedDict, total=False):
    """The data of a case. Each model takes its own keys."""

    sign: int
    low_cost: float
    high_cost: float
    rate: float
    fee: float
    most: int
    values: list[int]
    step_weight: int
    value_weight: int


def _bounded(rate: float, fee: float, low_cost: float, high_cost: float, most: int) -> CaseData:
    """The data of float_objective."""
    return {"rate": rate, "fee": fee, "low_cost": low_cost, "high_cost": high_cost, "most": most}


# By case, "<model>" or "<model>/<name>": the data and the optimum. None: there is no solution.
OPTIMA: dict[str, tuple[CaseData, float | None]] = {
    "tsp": (CaseData(), 15),
    "warehouse_location": (CaseData(), 18),
    "job_shop": (CaseData(), 7),
    "bin_packing_opt": (CaseData(), 3),
    "graph_coloring": (CaseData(), 3),
    "knapsack": (CaseData(), KNAPSACK_OPTIMUM),
    # Picat SAT lost solutions once the search for the optimum had fixed the sign of a variable.
    "negative_optimum/1": (CaseData(sign=1), 4),
    "negative_optimum/-1": (CaseData(sign=-1), 4),
    # Picat SAT 4.0#1 got the first wrong. 4.0#4 crashed after the optimum of the second.
    "signed_choice/four": (
        CaseData(values=[-2, 4, -1, 1], step_weight=3, value_weight=-4),
        4,
    ),
    "signed_choice/five": (
        CaseData(values=[0, 1, -5, 25, -125], step_weight=3, value_weight=1),
        28,
    ),
    # Huub 100.1.0 crashed on the unbounded objective.
    "unbounded_profit": (CaseData(), -6),
    # SCIP proved -5, where all three jobs run at once.
    "night_shifts": (CaseData(), -3),
    # SCIP proved 0: it took the objective of a start that it replaced by another one for 0.
    "loading_dock": (CaseData(), 2),
    # Picat SAT stopped at -5, because a step of its search failed on a variable that was fixed.
    "empty_seats": (CaseData(), -6),
    # Picat SAT found -1, and then printed a solution with the value -8 as the optimum.
    "early_start": (CaseData(), -1),
    # Choco proved 0: it took the visit without any length for one that needs the room.
    "short_visit": (CaseData(), 0),
    # Choco left the set open, and stopped with an error when it printed it.
    "free_members_opt": (CaseData(), 3),
    # The strategy is the data, and test_search_strategy_optimisation gives it.
    "search_strategy_opt": (CaseData(), 4),
    # CP-SAT must refuse the float variable, not take it for the objective and drop its bounds.
    "float_bound_opt/upper": (CaseData(sign=1, low_cost=0.0, high_cost=3.0), 6),
    "float_bound_opt/lower": (CaseData(sign=-1, low_cost=2.0, high_cost=5.0), -4),
    # CP-SAT supports a float objective, but only if its bounds exclude nothing.
    "float_objective/upper": (_bounded(0.5, 0.0, 0.0, 3.0, 3), 3.0),
    # No solution, because a is at most 2.
    "float_objective/lower": (_bounded(0.5, 0.0, 4.25, 1000.0, 2), None),
    "float_objective/loose": (_bounded(0.5, 0.0, -1000.0, 1000.0, 3), 4.5),
    # The bound excludes nothing, because a is at most 2.
    "float_objective/fewer": (_bounded(0.5, 0.0, 0.0, 4.0, 2), 4.0),
    # MiniZinc rounds the bounds that it computes.
    "float_objective/rounded": (_bounded(1.1, 0.7, -1000.0, 1000.0, 3), 10.6),
    # A bound that excludes a value must not pass for a rounding error because it is large.
    "large_float_bound/excluding": (CaseData(high_cost=1000000.4999), 999999.5),
    "large_float_bound/exact": (CaseData(high_cost=1000000.5), 1000000.5),
}


def check_optimal_solution(solver_result: Result, case: str, proven: bool = True) -> list[str]:
    """Compare the solutions of an optimization with its case of OPTIMA.

    Every solution must be right and have its value as the objective of the solver, and the last one
    must be optimal. Unless proven is false, the solver must also say that it is.
    """
    data: CaseData
    optimum: float | None
    data, optimum = OPTIMA[case]
    if optimum is None:  # the case has no solution
        if (solver_result.status, solver_result.solutions) == ("UNSATISFIABLE", []):
            return []
        count: int = len(solver_result.solutions)
        return [f"status {solver_result.status} with {count} solutions, not unsatisfiable"]
    value: Callable[..., float | None] = OBJECTIVES[case.partition("/")[0]]
    validation_errors: list[str] = []
    last: float | None = None
    solution: dict[str, object]
    for solution in solver_result.solutions:
        last = value(solution, **data)
        objective: float | None = cast(float | None, solution.get("_objective"))
        if last is None:
            validation_errors.append(f"invalid: {solution}")
        elif (
            not _is_number_close_to(objective, last)
            # An integer objective must be printed as one.
            or (type(last) is int and type(objective) is not int)
        ):
            validation_errors.append(f"objective {objective} instead of {last}: {solution}")
    if last is None or abs(last - optimum) > TOLERANCE:
        validation_errors.append(f"the last value is {last}, not {optimum}")
    status: str | None = "OPTIMAL_SOLUTION" if proven else None
    if solver_result.status != status:
        validation_errors.append(f"status {solver_result.status} instead of {status}")
    return validation_errors


def compare_solution_sets(
    solver_result: Result, expected_solutions: Collection[str], complete: bool
) -> list[str]:
    """Compare the solutions found with all solutions, as the brute_force package finds them.

    A solver that cannot look for all solutions must find one of them.
    """
    actual_solutions: Counter[str] = Counter(map(normalize_solution, solver_result.solutions))
    validation_errors: list[str] = [
        f"invalid: {s}" for s in actual_solutions if s not in expected_solutions
    ]
    validation_errors += [
        f"found {n} times: {solution}" for solution, n in actual_solutions.items() if n > 1
    ]
    if complete:
        validation_errors += [
            f"missing: {s}" for s in sorted(expected_solutions) if s not in actual_solutions
        ]
        status: str | None = "ALL_SOLUTIONS"
    else:
        if expected_solutions and len(solver_result.solutions) != 1:
            validation_errors.append(f"{len(solver_result.solutions)} solutions instead of one")
        status = None  # MiniZinc gives no status when it stops at the first solution
    if not expected_solutions:
        status = "UNSATISFIABLE"
    if solver_result.status != status:
        validation_errors.append(f"status {solver_result.status} instead of {status}")
    return validation_errors


def check_interrupted_solver(solver_result: Result) -> list[str]:
    """Say what is wrong with the result of a solver that was stopped during the Golomb model.

    It may have found rulers or nothing yet. It must not claim more, and must not have crashed.
    """
    validation_errors: list[str] = [f"error: {error}" for error in solver_result.errors]
    validation_errors += [
        f"not a Golomb ruler: {s}" for s in solver_result.solutions if not is_valid_golomb_ruler(s)
    ]
    expected: str | None = None if solver_result.solutions else "UNKNOWN"
    if solver_result.status != expected:
        validation_errors.append(
            f"status {solver_result.status} after {len(solver_result.solutions)} solutions"
        )
    if solver_result.seconds < 1.5:
        validation_errors.append(f"it ended by itself after {solver_result.seconds:.2f} s")
    return validation_errors
