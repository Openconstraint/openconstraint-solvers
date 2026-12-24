"""Finds all solutions of small models by brute force, in plain Python.

Each function has the name of a model, tests/models/<name>/model.mzn, and takes the data of one of
its instances, the JSON files next to it. MiniZinc reads the same files. Only the data is shared: a
function tries all values of the decision variables, and says in its own way which ones are right.

The conformance tests use the solutions stored in tests/solutions, and the unit tests check that
these are still what the functions find. After adding an instance, store its solutions with
`uv run python tests/conformance/reference.py`.
"""

import json
from collections.abc import Iterator
from itertools import combinations, pairwise, permutations, product
from pathlib import Path

from ocs.runner import decode

MODELS = Path(__file__).parents[1] / "models"
SOLUTIONS = Path(__file__).parents[1] / "solutions"
INSTANCES = sorted(str(path.relative_to(MODELS)) for path in MODELS.glob("*/*.json"))


def canonical(solution: dict) -> str:
    """The same text for equal solutions. Unlike Python's ==, it tells true from 1."""
    return json.dumps(solution, sort_keys=True, default=lambda members: {"set": sorted(members)})


def find(instance: str) -> list[str]:
    """Find all solutions of an instance, such as "sudoku/first_row.json"."""
    model, _, _ = instance.partition("/")
    data = decode(json.loads((MODELS / instance).read_text()))
    return sorted(map(canonical, globals()[model](**data)))


def stored(instance: str) -> list[str]:
    return [canonical(decode(s)) for s in json.loads((SOLUTIONS / instance).read_text())]


def store(instance: str) -> None:
    path = SOLUTIONS / instance
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[\n" + ",\n".join(find(instance)) + "\n]\n")


def domino_packing(columns: int, rows: int, dominoes: int) -> Iterator[dict]:
    places = list(product(range(columns - 1), range(rows)))
    for chosen in product(places, repeat=dominoes):
        cells = {(x + offset, y) for x, y in chosen for offset in (0, 1)}
        if len(cells) == 2 * dominoes and all(a < b for a, b in pairwise(chosen)):
            yield {"x": [x for x, _ in chosen], "y": [y for _, y in chosen]}


def knight_moves(columns: int, rows: int, moves: int) -> Iterator[dict]:
    squares = product(range(1, columns + 1), range(1, rows + 1))
    for path in product(squares, repeat=moves + 1):
        jumps = all((a - c) ** 2 + (b - d) ** 2 == 5 for (a, b), (c, d) in pairwise(path))
        if jumps and path[0] != path[-1]:
            yield {"x": [x for x, _ in path], "y": [y for _, y in path]}


def first_index(first: int, size: int) -> Iterator[dict]:
    indexes = range(first, first + size)
    for x in permutations(indexes):
        y = [first + x.index(i) for i in indexes]
        yield {"x": x, "y": y, "place": first + x.index(max(x))}


def race_order(runners: int, faster: int, slower: int, not_winner: int) -> Iterator[dict]:
    for runner in permutations(range(1, runners + 1)):
        place = [runner.index(r) + 1 for r in range(1, runners + 1)]
        if runner[0] != not_winner and runner.index(faster) < runner.index(slower):
            yield {"runner": runner, "place": place}


def shift_pattern(days: int, workdays: int, window: int, least: int, most: int) -> Iterator[dict]:
    for work in product((0, 1), repeat=days):
        windows = [work[i : i + window] for i in range(days - window + 1)]
        if sum(work) == workdays and all(least <= sum(w) <= most for w in windows):
            yield {"work": work}


def team_partition(people: int, teams: int) -> Iterator[dict]:
    numbers = list(range(1, teams + 1))
    for team in product(numbers, repeat=people):
        if list(dict.fromkeys(team)) == numbers:  # in order of first appearance
            yield {"team": team}


def score_ranking(scores: int, low: int, high: int, largest_sum: int) -> Iterator[dict]:
    for score in product(range(low, high + 1), repeat=scores):
        if abs(sum(score)) <= largest_sum:
            yield {
                "score": score,
                "ordered": sorted(score),
                "ranking": [i for _, i in sorted((s, i) for i, s in enumerate(score, start=1))],
                "lowest": score.index(min(score)) + 1,
                "highest": score.index(max(score)) + 1,
            }


def weighted_scores(factor: list[int], low: int, high: int) -> Iterator[dict]:
    for score in product(range(low, high + 1), repeat=len(factor)):
        weighted = [f * s for f, s in zip(factor, score, strict=True)]
        yield {"score": score, "winner": weighted.index(max(weighted)) + 1}


def concert_program(slots: int, acts: int, booked: int, window: int, most: int) -> Iterator[dict]:
    for slot in product(range(acts + 1), repeat=slots):
        program = [act for act in slot if act]
        if len(program) != booked or len(set(program)) != booked:
            continue
        if 2 in program and 1 not in program[: program.index(2)]:
            continue
        windows = [slot[i : i + window] for i in range(slots - window + 1)]
        if all(sum(act != 0 for act in w) <= most for w in windows):
            yield {"slot": slot}


def parcel_loads(bins: int, capacity: int, weight: list[int]) -> Iterator[dict]:
    numbers = range(1, bins + 1)
    for bin_ in product(numbers, repeat=len(weight)):
        load = [sum(w for w, b in zip(weight, bin_, strict=True) if b == n) for n in numbers]
        if load[0] <= capacity and all(a >= b for a, b in pairwise(load)):
            yield {"bin": bin_, "load": load, "parcels": [bin_.count(n) for n in numbers]}


def fruit_basket(
    kind: list[int], price: list[int], fruits: int, different: int, budget: int
) -> Iterator[dict]:
    kind_of = dict(enumerate(kind, start=1))
    for chosen in combinations(kind_of, fruits):
        kinds = {kind_of[i] for i in chosen}
        cost = sum(price[i - 1] for i in chosen)
        if len(kinds) == different and cost <= budget:
            matching = {i for i in kind_of if kind_of[i] in kinds}
            yield {"chosen": set(chosen), "kinds": kinds, "matching": matching, "cost": cost}


def prize_tour(
    time: list[int], points: list[int], time_limit: int, least_points: int
) -> Iterator[dict]:
    nodes = range(1, len(time) + 1)
    for successor in product(nodes, repeat=len(time)):
        visited, node = set(), 1
        while node not in visited:
            visited.add(node)
            node = successor[node - 1]
        # A tour must return to node 1 and go somewhere else. All other nodes stay out of it.
        if node != 1 or len(visited) == 1:
            continue
        if any(successor[i - 1] != i for i in nodes if i not in visited):
            continue
        time_spent = sum(time[i - 1] for i in visited)
        prize = sum(points[i - 1] for i in visited)
        if time_spent <= time_limit and prize >= least_points:
            yield {
                "successor": successor,
                "visited": visited,
                "time_spent": time_spent,
                "prize": prize,
            }


def delivery_flow(
    arcs: list[list[int]], balance: list[int], unit_cost: list[int], capacity: int, budget: int
) -> Iterator[dict]:
    for flow in product(range(capacity + 1), repeat=len(arcs)):
        net = [0] * len(balance)
        for (source, target), units in zip(arcs, flow, strict=True):
            net[source - 1] += units
            net[target - 1] -= units
        cost = sum(units * price for units, price in zip(flow, unit_cost, strict=True))
        if net == balance and cost <= budget:
            yield {"flow": flow, "cost": cost, "peak": max(flow)}


def repair_schedule(
    options: list[int], second: int, latest_repair: int, latest_inspection: int, longest: int
) -> Iterator[dict]:
    starts = product(range(latest_inspection + 1), repeat=3)
    for (a, b, inspection), (option, duration) in product(starts, enumerate(options)):
        a_end, b_end = a + duration, b + second
        elapsed = max(a_end, b_end, inspection) - min(a, b, inspection)
        if (
            max(a, b) <= latest_repair
            and (a_end <= b or b_end <= a)
            and not a < inspection < a_end
            and not b < inspection < b_end
            and elapsed <= longest
        ):
            yield {
                "option_start": [a if i == option else None for i in range(len(options))],
                "start": [a, b, inspection],
                "duration": duration,
                "opening": min(a, b, inspection),
                "elapsed": elapsed,
            }


def machine_assignment(
    start: list[int],
    duration: list[int],
    usage: list[int],
    capacity: list[int],
    least: int,
    most: int,
) -> Iterator[dict]:
    tasks = list(zip(start, duration, usage, strict=True))
    machines = range(1, len(capacity) + 1)

    def fits(group: set[int], limit: int) -> bool:
        chosen = [tasks[i - 1] for i in group]
        # The load can only grow when a job starts.
        return all(sum(u for s, d, u in chosen if s <= t < s + d) <= limit for t in start)

    for machine in product(machines, repeat=len(tasks)):
        jobs = [{i for i, m in enumerate(machine, start=1) if m == k} for k in machines]
        if (
            machine[0] <= machine[1]
            and all(least <= len(group) <= most for group in jobs)
            and all(map(fits, jobs, capacity))
        ):
            yield {"machine": machine, "jobs": jobs}


def balanced_grid(rows: int, columns: int) -> Iterator[dict]:
    for grid in product(product((0, 1), repeat=columns), repeat=rows):
        turned = list(zip(*grid, strict=True))
        if (
            len({sum(row) for row in grid}) == 1
            and set(grid[0]) == {0, 1}
            and list(grid) == sorted(grid)
            and turned == sorted(turned)
        ):
            yield {"grid": grid}


def sudoku(block: int, clues: list[list[int]]) -> Iterator[dict]:
    size = block * block
    corners = list(product(range(0, size, block), repeat=2))

    def rows(given: list[int]) -> list[tuple[int, ...]]:
        lines = permutations(range(1, size + 1))
        return [r for r in lines if all(g in (0, v) for g, v in zip(given, r, strict=True))]

    for grid in product(*map(rows, clues)):
        blocks = [
            {v for row in grid[r : r + block] for v in row[c : c + block]} for r, c in corners
        ]
        if all(len(set(line)) == size for line in (*zip(*grid, strict=True), *blocks)):
            yield {"grid": grid}


def magic_square(n: int) -> Iterator[dict]:
    for cells in permutations(range(1, n * n + 1)):
        square = [cells[i : i + n] for i in range(0, n * n, n)]
        diagonals = [[square[i][i] for i in range(n)], [square[i][-1 - i] for i in range(n)]]
        if len({sum(line) for line in (*square, *zip(*square, strict=True), *diagonals)}) == 1:
            yield {"square": square}


def all_interval_series(n: int) -> Iterator[dict]:
    for series in permutations(range(n)):
        if sorted(abs(a - b) for a, b in pairwise(series)) == list(range(1, n)):
            yield {"series": series}


def send_more_money(base: int) -> Iterator[dict]:
    def number(*digits: int) -> int:
        return sum(digit * base**i for i, digit in enumerate(reversed(digits)))

    for digits in permutations(range(base), 8):
        s, e, n, d, m, o, r, y = digits
        # Most digits fail in the last column, which is quick to check.
        if s and m and (d + e - y) % base == 0:
            if number(s, e, n, d) + number(m, o, r, e) == number(m, o, n, e, y):
                yield dict(zip("SENDMORY", digits, strict=True))


def stable_marriage(
    n: int, men_rank: list[list[int]], women_rank: list[list[int]]
) -> Iterator[dict]:
    for wife in permutations(range(n)):
        husband = [wife.index(w) for w in range(n)]
        unstable = any(
            men_rank[m][w] < men_rank[m][wife[m]] and women_rank[w][m] < women_rank[w][husband[w]]
            for m, w in product(range(n), repeat=2)
        )
        if not unstable:
            yield {"wife": [w + 1 for w in wife], "husband": [m + 1 for m in husband]}


def nonogram(row_runs: list[int], column_runs: list[int]) -> Iterator[dict]:
    def lines(run: int, length: int) -> list[tuple[int, ...]]:
        starts = range(length - run + 1)
        return [tuple(2 if s <= i < s + run else 1 for i in range(length)) for s in starts]

    columns = [lines(run, len(row_runs)) for run in column_runs]
    for grid in product(*(lines(run, len(column_runs)) for run in row_runs)):
        turned = zip(*grid, strict=True)
        if all(column in allowed for column, allowed in zip(turned, columns, strict=True)):
            yield {"grid": grid}


def nurse_rostering(
    days: int, first: list[int], last: list[int], demand: list[int]
) -> Iterator[dict]:
    staffed = [
        day
        for day in product((1, 2, 3), repeat=len(first))
        if [day.count(shift) for shift in (1, 2, 3)] == demand
    ]
    for roster in product(staffed, repeat=days):
        shift = list(zip(*roster, strict=True))
        if (
            list(roster[0]) == first
            and list(roster[-1]) == last
            and all(1 in nurse and (3, 2) not in pairwise(nurse) for nurse in shift)
        ):
            yield {"shift": shift}


if __name__ == "__main__":
    for name in INSTANCES:
        store(name)
