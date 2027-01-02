"""Checks solutions in plain Python. Shares no code with MiniZinc or the solvers.

The brute_force package lists all solutions of small models, and compare_solution_sets looks for
them in a result. For a model with too many, this module says whether one solution is right. The
optimisation models are in optima.py.
"""

import re
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import TypeGuard, cast

from brute_force import MODELS, normalize_solution

from ocs.internal.minizinc.runner import Result

LINEAR01: Path = MODELS / "linear01" / "model.mzn"

WEIGHTS: tuple[int, ...] = (5, 8, 3, 11, 7, 9, 4, 6)
VALUES: tuple[int, ...] = (12, 17, 6, 25, 14, 19, 9, 13)
CAPACITY: int = 26
KNAPSACK_OPTIMUM: int = 59

FLOATS_OPTIMUM: float = 34.0
TOLERANCE: float = 1e-4

GOLOMB_MARKS: int = 14


def is_integer_in_domain(value: object, domain: range) -> TypeGuard[int]:
    """Python finds 6.0 and True in a range of integers too, so look at the type."""
    return type(value) is int and value in domain


def is_integer_sequence_in_domain(
    values: object, size: int, domain: range
) -> TypeGuard[Sequence[int]]:
    return (
        isinstance(values, Sequence)
        and len(values) == size
        and all(is_integer_in_domain(v, domain) for v in values)
    )


def is_number_close_to(value: object, expected: float) -> bool:
    """Accept an integer too, because CP-SAT prints 4 for 4.0, but not True, which equals 1.0."""
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        # Not "> TOLERANCE": every comparison with NaN is false, and NaN must not pass.
        and abs(value - expected) <= TOLERANCE
    )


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
    if not is_integer_sequence_in_domain(x, len(WEIGHTS), range(2)):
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
