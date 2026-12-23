"""Checks solutions in plain Python. Shares no code with MiniZinc or the solvers."""

WEIGHTS = (5, 8, 3, 11, 7, 9, 4, 6)
VALUES = (12, 17, 6, 25, 14, 19, 9, 13)
CAPACITY = 26
KNAPSACK_OPTIMUM = 59

ENUMERATE_COUNT = 15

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
    mark = solution["mark"]
    distances = [b - a for i, a in enumerate(mark) for b in mark[i + 1 :]]
    return (
        len(mark) == GOLOMB_MARKS
        and mark[0] == 0
        and min(distances) > 0
        and len(set(distances)) == len(distances)
    )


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
