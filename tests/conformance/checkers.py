"""Checks solutions in plain Python. Shares no code with MiniZinc or the solvers."""

import re
from collections import Counter
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path
from typing import TypeGuard

from reference import canonical

LINEAR01 = Path(__file__).parents[1] / "models" / "linear01" / "model.mzn"

WEIGHTS = (5, 8, 3, 11, 7, 9, 4, 6)
VALUES = (12, 17, 6, 25, 14, 19, 9, 13)
CAPACITY = 26
KNAPSACK_OPTIMUM = 59

ENUMERATE_COUNT = 15


def trunc_div_mod(x: int, y: int) -> tuple[int, int]:
    """Integer division and remainder rounded towards zero, matching MiniZinc."""
    sign = -1 if (x < 0) ^ (y < 0) else 1
    quotient = sign * (abs(x) // abs(y))
    return quotient, x - y * quotient


DIVISION = [(-7, -2, -1), (-6, -2, 0), (-5, -1, -2)]  # x, quotient, remainder

DIVISION_CASES = {
    "division": [(x, *trunc_div_mod(x, 3)) for x in range(-7, -4)],
    "division_neg_divisor": [(x, *trunc_div_mod(x, -3)) for x in range(5, 8)],
    "division_neg_var_divisor": [
        (x, y, *trunc_div_mod(x, y)) for x in range(5, 8) for y in range(-3, 0)
    ],
    "division_var_divisor": [(x, y, *trunc_div_mod(x, y)) for x in range(-7, -4) for y in (2, 3)],
    "division_zero": [(x, *trunc_div_mod(x, 3)) for x in range(-4, 1)],
    "division_zero_quotient": [(x, *trunc_div_mod(x, 3)) for x in range(-2, 1)],
    "division_mixed": [(x, y, *trunc_div_mod(x, y)) for x in range(-3, 4) for y in (-2, -1, 1, 2)],
}

FLOATS_OPTIMUM = 34.0
TOLERANCE = 1e-4

GOLOMB_MARKS = 14


def queens(solution: dict) -> bool:
    q = solution["q"]
    columns = range(len(q))
    return (
        len(q) == 10
        and all(1 <= row <= 10 for row in q)
        and len(set(q)) == 10
        and len({q[i] + i for i in columns}) == 10
        and len({q[i] - i for i in columns}) == 10
    )


def knapsack(solution: dict) -> bool:
    x = solution["x"]
    weight = sum(w * taken for w, taken in zip(WEIGHTS, x, strict=True))
    return all(taken in (0, 1) for taken in x) and weight <= CAPACITY


def knapsack_value(solution: dict) -> int:
    return sum(v * taken for v, taken in zip(VALUES, solution["x"], strict=True))


def enumerate_(solution: dict) -> bool:
    a, b, c = solution["x"]
    return {a, b, c} <= {1, 2, 3} and (a < b or c == 1)


def sets(solution: dict) -> bool:
    s, t = solution["s"], solution["t"]
    return s | t <= {1, 2, 3, 4, 5} and len(s) == len(t) == 2 and not s & t and sum(s) == 9


def floats(solution: dict) -> bool:
    x, y = solution["x"], solution["y"]
    return (
        x + 2 * y <= 14 + TOLERANCE
        and 3 * x - y >= -TOLERANCE
        and x - y <= 2 + TOLERANCE
        and all(-TOLERANCE <= value <= 10 + TOLERANCE for value in (x, y))
    )


def floats_value(solution: dict) -> float:
    return 3 * solution["x"] + 4 * solution["y"]


def golomb(solution: dict) -> bool:
    mark: Sequence[int] = solution["mark"]
    distances = [b - a for i, a in enumerate(mark) for b in mark[i + 1 :]]
    return (
        len(mark) == GOLOMB_MARKS
        and mark[0] == 0
        and min(distances) > 0
        and len(set(distances)) == len(distances)
    )


def cumulative(solution: dict) -> bool:
    tasks = [(3, 1, 2), (2, 1, 1), (2, 1, 1), (3, solution["B"], 2)]  # start, duration, units
    used = [sum(u for s, d, u in tasks if s <= time < s + d) for time in range(5)]
    return solution["B"] in (0, 1) and max(used) <= 2


def linear01(solution: dict) -> bool:
    """Check the 15 sums, whose 600 coefficients are read from the model."""
    lines = LINEAR01.read_text().splitlines()
    sums = [line.split("==") for line in lines if line.startswith("constraint ")]
    terms = [re.findall(r"(\d+)\*(x\d+)", left) for left, _ in sums]
    assert [len(row) for row in terms] == [40] * 15
    return all(value in (0, 1) for value in solution.values()) and all(
        sum(int(factor) * solution[name] for factor, name in row) == int(total.strip(" ;"))
        for row, (_, total) in zip(terms, sums, strict=True)
    )


def _integers(values: object, size: int, domain: range) -> TypeGuard[Sequence[int]]:
    return (
        isinstance(values, Sequence)
        and len(values) == size
        and all(type(v) is int and v in domain for v in values)
    )


# For minimisation, return the cost of the assignment, or None if it is infeasible.
def tsp(solution: dict) -> int | None:
    successor: object = solution["successor"]
    if not _integers(values=successor, size=5, domain=range(1, 6)):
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
    while city not in visited:
        visited.add(city)
        destination = successor[city] - 1
        cost += distance[city][destination]
        city = destination
    return cost if city == 0 and len(visited) == 5 else None


def warehouse_location(solution: dict) -> int | None:
    active, supplier = solution["active"], solution["supplier"]
    if len(active) != 3 or not all(type(flag) is bool for flag in active):
        return None
    if not _integers(supplier, 5, range(1, 4)):
        return None
    shipping = [(3, 2, 7), (4, 1, 3), (7, 3, 2), (2, 8, 3), (7, 9, 2)]
    total = 4 * sum(active)
    for costs, warehouse in zip(shipping, supplier, strict=True):
        if not active[warehouse - 1] or supplier.count(warehouse) > 3:
            return None
        total += costs[warehouse - 1]
    return total


def job_shop(solution: dict) -> int | None:
    start = solution["start"]
    durations = [3, 1, 4, 2, 1, 2]
    if not _integers(start, 6, range(sum(durations) + 1)):
        return None
    end = [s + d for s, d in zip(start, durations, strict=True)]
    if any(end[i] > start[i + 1] for i in (0, 2, 4)):
        return None
    for machine in ((0, 3, 4), (1, 2, 5)):
        order = sorted(machine, key=lambda i: start[i])
        if any(end[i] > start[j] for i, j in pairwise(order)):
            return None
    return max(end)


def bin_packing(solution: dict) -> int | None:
    bins = solution["bin"]
    if not _integers(bins, 7, range(1, 6)):
        return None
    loads = [0] * 5
    for index, weight in zip(bins, [7, 6, 5, 4, 3, 3, 2], strict=True):
        loads[index - 1] += weight
    return max(bins) if max(loads) <= 10 else None


def graph_coloring(solution: dict) -> int | None:
    colours = solution["colour"]
    if not _integers(colours, 5, range(1, 6)):
        return None
    if colours[0] == colours[-1] or any(a == b for a, b in pairwise(colours)):
        return None
    return max(colours)


def solution_set_problems(result, expected: list[str], complete: bool) -> list[str]:
    """Compare the solutions found with all solutions, as reference.py stores them.

    A solver that cannot look for all solutions must find one of them.
    """
    found = Counter(map(canonical, result.solutions))
    problems = [f"invalid: {solution}" for solution in found if solution not in expected]
    problems += [f"found {n} times: {solution}" for solution, n in found.items() if n > 1]
    if complete:
        problems += [f"missing: {solution}" for solution in expected if solution not in found]
        status = "ALL_SOLUTIONS"
    else:
        if expected and len(result.solutions) != 1:
            problems.append(f"{len(result.solutions)} solutions instead of one")
        status = None  # MiniZinc gives no status when it stops at the first solution
    if not expected:
        status = "UNSATISFIABLE"
    if result.status != status:
        problems.append(f"status {result.status} instead of {status}")
    return problems


def stopped_problems(result) -> list[str]:
    """Say what is wrong with the result of a solver that was stopped during the Golomb model.

    It may have found rulers or nothing yet. It must not claim more, and must not have crashed.
    """
    problems = [f"error: {error}" for error in result.errors]
    problems += [f"not a Golomb ruler: {s}" for s in result.solutions if not golomb(s)]
    expected = None if result.solutions else "UNKNOWN"
    if result.status != expected:
        problems.append(f"status {result.status} after {len(result.solutions)} solutions")
    if result.seconds < 1.5:
        problems.append(f"it ended by itself after {result.seconds:.2f} s")
    return problems
