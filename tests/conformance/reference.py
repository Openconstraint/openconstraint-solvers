"""Finds all solutions of small models by brute force, in plain Python.

Each function has the name of a model, tests/models/<name>/model.mzn, and takes the data of one of
its instances, the JSON files next to it. MiniZinc reads the same files. Only the data is shared: a
function tries all values of the decision variables, and says in its own way which ones are right.

The conformance tests use the solutions stored in tests/solutions, and the unit tests check that
these are still what the functions find. After adding an instance, store its solutions with
`uv run python tests/conformance/reference.py`.
"""

import json
from collections.abc import Callable, Iterable, Iterator, Sequence
from fractions import Fraction
from inspect import signature
from itertools import combinations, compress, pairwise, permutations, product
from math import gcd, prod
from operator import mul
from pathlib import Path

from ocs.runner import decode

MODELS = Path(__file__).parents[1] / "models"
SOLUTIONS = Path(__file__).parents[1] / "solutions"
INSTANCES = sorted(str(path.relative_to(MODELS)) for path in MODELS.glob("*/*.json"))


def canonical(solution: dict) -> str:
    """The same text for equal solutions. Unlike Python's ==, it tells true from 1."""
    # Scalar float outputs lie on a quarter-unit grid. CBC can print 1.7500000000000002, and HiGHS
    # -0.0, which + 0.0 turns into 0.0.
    solution = {
        key: round(value, 8) + 0.0 if isinstance(value, float) else value
        for key, value in solution.items()
    }
    return json.dumps(solution, sort_keys=True, default=lambda members: {"set": sorted(members)})


def find(instance: str) -> list[str]:
    """Find all solutions of an instance, such as "sudoku/first_row.json"."""
    function = globals()[instance.partition("/")[0]]
    data = decode(json.loads((MODELS / instance).read_text()))
    # A data file can fix decision variables too. For b <-> p(x), fixing b to true
    # tests the posted constraint, while leaving it free tests both truth values.
    fixed = {key: data.pop(key) for key in data.keys() - signature(function).parameters}
    solutions = function(**data)
    if fixed:
        required = canonical(fixed)
        solutions = (s for s in solutions if canonical({key: s[key] for key in fixed}) == required)
    return sorted(map(canonical, solutions))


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


def reused_inverse(guarded: bool) -> Iterator[dict]:
    x: tuple[int, ...]
    b: bool
    for x, b in product(permutations(range(1, 4)), (False, True)):
        if guarded and x != (3, 1, 2):
            continue
        if ((guarded and not b) or x[1] == 1) and b == (x[2] == 2):
            yield {"x": x, "b": b}


def reused_pair(as_array: bool, exact: bool) -> Iterator[dict]:
    x: int
    b: bool
    for x, b in product(range(1, 4), (False, True)):
        if (x == 2 if exact else x <= 2) and b == (x + 1 == 3):
            yield {"x": x, "b": b}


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


def exact_multiple(factor: int, low: int, high: int) -> Iterator[dict]:
    for x, y in product(range(low, high + 1), repeat=2):
        yield {"x": x, "y": y, "is_multiple": y == factor * x}


def unit_factor(fixed_factor: int, high: int) -> Iterator[dict]:
    values = product(range(1, high + 1), range(1, 3 * high + 1), (False, True))
    for x, y, a in values:
        if not a or y == fixed_factor * x:
            b = y == (fixed_factor + 2) * x
            yield {"factor": fixed_factor, "x": x, "y": y, "a": a, "b": b}


def free_days(days: int, free: list[set[int]]) -> Iterator[dict]:
    for day in range(1, days + 1):
        if all(day in person for person in free):
            yield {"day": day}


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


def seat_swap(first: int, last: int, low: int, high: int) -> Iterator[dict]:
    people = range(first, last + 1)
    for seat in product(range(low, high + 1), repeat=len(people)):
        seat_of = dict(zip(people, seat, strict=True))
        in_pairs = all(seat_of.get(seat_of[person]) == person for person in people)
        yield {"seat": seat, "in_pairs": in_pairs}


def subsets(values: Iterable[int]) -> list[set[int]]:
    values = list(values)
    return [set(chosen) for size in range(len(values) + 1) for chosen in combinations(values, size)]


def shared_toys(children: int, toys: int) -> Iterator[dict]:
    for choice in product(subsets(range(1, toys + 1)), repeat=children):
        taken = [toy for chosen in choice for toy in chosen]
        pairs = list(combinations(choice, 2))
        yield {
            "choice": choice,
            "no_toy_twice": len(set(taken)) == len(taken),
            "first_two_differ": not choice[0] & choice[1],
            "each_toy_once": sorted(taken) == list(range(1, toys + 1)),
            "one_in_common": all(len(a & b) <= 1 for a, b in pairs),
            "all_unlike": all(a != b for a, b in pairs),
            "all_alike": all(a == b for a, b in pairs),
        }


def locker_choice(people: int, low: int, high: int) -> Iterator[dict]:
    for locker in product((None, *range(low, high + 1)), repeat=people):
        taken = [number for number in locker if number is not None]
        used = len(set(taken))
        yield {
            "locker": locker,
            "used": used,
            "nobody_shares": used == len(taken),
            "all_share": used <= 1,
        }


def weather_trend(first: int, last: int, low: int, high: int) -> Iterator[dict]:
    def trend(values: Sequence[int]) -> list[bool]:
        pairs = list(pairwise(values))
        return [
            all(a <= b for a, b in pairs),
            all(a < b for a, b in pairs),
            all(a >= b for a, b in pairs),
            all(a > b for a, b in pairs),
            len(set(values)) == 1,
        ]

    for temperature in product(range(low, high + 1), repeat=last - first + 1):
        frost = [degrees < 0 for degrees in temperature]
        yield {
            "temperature": temperature,
            "frost": frost,
            "trend": [*trend(temperature), len(set(temperature)) == len(temperature)],
            "frost_trend": trend(frost),
        }


def compare(count: int, number: int) -> dict[str, bool]:
    """MiniZinc's count_lt(votes, value, number) tests number < count, and so on."""
    return {
        "=": number == count,
        "!=": number != count,
        "<": number < count,
        "<=": number <= count,
        ">": number > count,
        ">=": number >= count,
        "at least": count >= number,
        "at most": count <= number,
        "exactly": count == number,
    }


def vote_count(
    voters: int, low: int, high: int, favourite: int, quorum: int, biggest: int
) -> Iterator[dict]:
    values = range(low, high + 1)
    for vote in product(values, repeat=voters):
        count = vote.count(favourite)
        met = [count >= quorum, count <= quorum, count == quorum]
        for candidate, number in product(values, range(biggest + 1)):
            holds = compare(vote.count(candidate), number)
            yield {
                "vote": vote,
                "candidate": candidate,
                "number": number,
                "equal": holds["="],
                "different": holds["!="],
                "more": holds["<"],
                "enough": holds["<="],
                "fewer": holds[">"],
                "not_more": holds[">="],
                "quorum_met": met,
            }


def club_quorum(
    voters: int, low: int, high: int, favourite: int, number: int, rule: str
) -> Iterator[dict]:
    for vote in product(range(low, high + 1), repeat=voters):
        if compare(vote.count(favourite), number)[rule]:
            yield {"vote": vote}


def yes_votes(voters: int, guests: int) -> Iterator[dict]:
    yes_or_no = (False, True)
    for vote, answer in product(product(yes_or_no, repeat=voters), yes_or_no):
        for guest_vote in product((None, *yes_or_no), repeat=guests):
            guest_number = guest_vote.count(answer)
            tests = compare(vote.count(answer), guest_number)
            yield {
                "vote": vote,
                "guest_vote": guest_vote,
                "answer": answer,
                "number": vote.count(answer),
                "guest_number": guest_number,
                "compared": [tests[op] for op in ("!=", "<", "<=", ">", ">=")],
            }


def approval_votes(
    voters: int, candidates: int, slate: set[int], slate_number: int
) -> Iterator[dict]:
    for vote in product(subsets(range(1, candidates + 1)), repeat=voters):
        slate_count = compare(vote.count(slate), slate_number)
        for choice, number in product(subsets(slate), range(voters + 1)):
            tests = compare(vote.count(choice), number)
            yield {
                "vote": vote,
                "choice": choice,
                "number": number,
                "compared": [tests[op] for op in ("=", "!=", "<", "<=", ">", ">=")],
                "slate_votes": [slate_count[op] for op in ("at least", "at most", "exactly")],
            }


def shirt_orders(
    ordered: Iterable[Sequence], name: str, listed: list[int], least: list[int], most: list[int]
) -> Iterator[dict]:
    """The same checks for one size, one size or none, and any number of sizes per person."""
    for sizes in ordered:
        chosen = [s if isinstance(s, set) else {s} for s in sizes if s is not None]
        orders = [sum(size in some for some in chosen) for size in listed]
        all_listed = set().union(*chosen) <= set(listed)
        within = all(a <= n <= b for a, n, b in zip(least, orders, most, strict=True))
        yield {
            name: sizes,
            "orders": orders,
            "all_listed": all_listed,
            "within_limits": within,
            "accepted": all_listed and within,
        }


def shirt_order(
    people: int, low: int, high: int, listed: list[int], least: list[int], most: list[int]
) -> Iterator[dict]:
    ordered = product(range(low, high + 1), repeat=people)
    return shirt_orders(ordered, "size", listed, least, most)


def optional_shirt_order(
    people: int, low: int, high: int, listed: list[int], least: list[int], most: list[int]
) -> Iterator[dict]:
    ordered = product((None, *range(low, high + 1)), repeat=people)
    return shirt_orders(ordered, "size", listed, least, most)


def team_shirts(
    people: int, low: int, high: int, listed: list[int], least: list[int], most: list[int]
) -> Iterator[dict]:
    ordered = product(subsets(range(low, high + 1)), repeat=people)
    return shirt_orders(ordered, "sizes", listed, least, most)


def in_order(first: Sequence, second: Sequence) -> dict[str, bool]:
    """Python compares sequences like a dictionary compares words."""
    return {
        "before": first < second,
        "not_after": first <= second,
        "after": first > second,
        "not_before": first >= second,
    }


def word_order(low: int, high: int, first_length: int, second_length: int) -> Iterator[dict]:
    letters = range(low, high + 1)
    for first in product(letters, repeat=first_length):
        for second in product(letters, repeat=second_length):
            yield {"first": first, "second": second, **in_order(first, second)}


def signal_order(first_length: int, second_length: int) -> Iterator[dict]:
    for first in product((False, True), repeat=first_length):
        for second in product((False, True), repeat=second_length):
            yield {"first": first, "second": second, **in_order(first, second)}


def set_order(low: int, high: int, first_length: int, second_length: int) -> Iterator[dict]:
    choices = subsets(range(low, high + 1))
    for first in product(choices, repeat=first_length):
        for second in product(choices, repeat=second_length):
            words = [list(map(sorted, sets)) for sets in (first, second)]
            pairs = list(pairwise(words[0] + words[1]))
            trend = [
                all(a <= b for a, b in pairs),
                all(a < b for a, b in pairs),
                all(a >= b for a, b in pairs),
                all(a > b for a, b in pairs),
            ]
            yield {"first": first, "second": second, **in_order(*words), "trend": trend}


def column_order(rows: int, columns: int, low: int, high: int) -> Iterator[dict]:
    def order(grid: Sequence[Sequence]) -> list[bool]:
        found = [in_order(a, b) for a, b in pairwise(zip(*grid, strict=True))]
        names = ("before", "not_after", "after", "not_before")
        return [all(pair[name] for pair in found) for name in names]

    for grid in product(product(range(low, high + 1), repeat=columns), repeat=rows):
        positive = [[value > 0 for value in row] for row in grid]
        upward, not_down, downward, not_up = order(grid)
        yield {
            "grid": grid,
            "positive": positive,
            "upward": upward,
            "not_down": not_down,
            "downward": downward,
            "not_up": not_up,
            "positive_order": order(positive),
        }


def marked_columns(rows: int, columns: int, rule: int) -> Iterator[dict]:
    allowed = {0: range(columns + 1), 1: (1,), 2: (0, 1)}[rule]
    for grid in product(product((0, 1), repeat=columns), repeat=rows):
        turned = list(zip(*grid, strict=True))
        marks = all(sum(row) in allowed for row in grid)
        yield {
            "grid": grid,
            "upward": marks and turned == sorted(turned),
            "downward": marks and turned == sorted(turned, reverse=True),
        }


def sorted_grid(rows: int, columns: int, low: int, high: int) -> Iterator[dict]:
    for grid in product(product(range(low, high + 1), repeat=columns), repeat=rows):
        turned = list(zip(*grid, strict=True))
        is_sorted = list(grid) == sorted(grid) and turned == sorted(turned)
        all_differ = is_sorted and len(set(grid)) == rows and len(set(turned)) == columns
        yield {"grid": grid, "is_sorted": is_sorted, "all_differ": all_differ}


def square_tiles(colours: int, turns: list[list[int]]) -> Iterator[dict]:
    def least(tile: Sequence[int], moves: Iterable[Sequence[int]]) -> bool:
        return all(tile <= tuple(tile[i] for i in move) for move in moves)

    # The corners 0 1 / 2 3 after turning and flipping.
    turned = [(0, 1, 2, 3), (1, 3, 0, 2), (3, 2, 1, 0), (2, 0, 3, 1)]
    flipped = [(b, a, d, c) for a, b, c, d in turned]
    listed = [[i - 1 for i in turn] for turn in turns]
    tiles = list(product(range(1, colours + 1), repeat=4))
    for tile in tiles:
        if least(tile, turned + flipped):
            for turning_tile in tiles:
                if least(turning_tile, listed):
                    yield {"tile": [tile[:2], tile[2:]], "turning_tile": turning_tile}


def course_plan(semesters: int, courses: int, order: list[int], rule: str) -> Iterator[dict]:
    def precede(plan: Sequence[set[int]], before: int, after: int) -> bool:
        """The first semester with only one of the two courses does not have the later one."""
        only = [before in taken for taken in plan if (before in taken) != (after in taken)]
        return not only or only[0]

    for plan in product(subsets(range(1, courses + 1)), repeat=semesters):
        if rule == "sequence":
            start = [
                next((i for i, taken in enumerate(plan) if course in taken), semesters)
                for course in range(1, courses + 1)
            ]
            right = all(a < b or a == b == semesters for a, b in pairwise(start))
        else:
            pairs = pairwise(order if rule == "chain" else order[:2])
            right = all(precede(plan, a, b) for a, b in pairs)
        if right:
            yield {"plan": plan}


def in_sequence(values: Iterable[int], order: Sequence[int]) -> bool:
    """Each value of the order only appears after the one before it."""
    new = [v for v in dict.fromkeys(values) if v in order]
    return new == list(order[: len(new)])


def guest_numbers(first: int, last: int, low: int, high: int) -> Iterator[dict]:
    for numbers in product(range(low, high + 1), repeat=last - first + 1):
        if in_sequence(numbers, range(1, high + 1)):
            yield {"table_number": numbers}


def optional_guests(
    guests: int, low: int, high: int, order: list[int], whole_order: bool
) -> Iterator[dict]:
    for numbers in product((None, *range(low, high + 1)), repeat=guests):
        if in_sequence(numbers, order if whole_order else order[:2]):
            yield {"table_number": numbers}


def exam_ranking(first: int, last: int, low: int, high: int) -> Iterator[dict]:
    for result in product((None, *range(low, high + 1)), repeat=last - first + 1):
        points = [low - 1 if r is None else r for r in result]
        pairs = list(pairwise(r for r in result if r is not None))
        yield {
            "result": result,
            "points": points,
            "ordered": sorted(points),
            "ranking": [i for _, i in sorted((p, i) for i, p in enumerate(points, start=first))],
            "trend": [
                all(a <= b for a, b in pairs),
                all(a < b for a, b in pairs),
                all(a >= b for a, b in pairs),
                all(a > b for a, b in pairs),
            ],
        }


def sorted_copy(first: int, last: int, low: int, high: int) -> Iterator[dict]:
    values, places = range(low, high + 1), range(first, last + 1)
    for x in product(values, repeat=len(places)):
        ranking = tuple(i for _, i in sorted((v, i) for i, v in enumerate(x, start=first)))
        for y in product(values, repeat=len(places)):
            for place in product(places, repeat=len(places)):
                is_sorted, is_ranking = list(y) == sorted(x), place == ranking
                if is_sorted or is_ranking:
                    yield {
                        "x": x,
                        "y": y,
                        "place": place,
                        "is_sorted": is_sorted,
                        "is_ranking": is_ranking,
                    }


def key_owners(
    first_person: int, last_person: int, first_key: int, last_key: int, high: int
) -> Iterator[dict]:
    people = range(first_person, last_person + 1)
    keys = range(first_key, last_key + 1)
    for key_of in product((None, *range(first_key, high + 1)), repeat=len(people)):
        by_person = {(p, k) for p, k in zip(people, key_of, strict=True) if k is not None}
        for owner_of in product((None, *people), repeat=len(keys)):
            by_key = {(p, k) for p, k in zip(owner_of, keys, strict=True) if p is not None}
            yield {"key_of": key_of, "owner_of": owner_of, "agree": by_person == by_key}


def gift_exchange(first_giver: int, first_getter: int, people: int) -> Iterator[dict]:
    for getters in permutations(range(people)):
        givers = [first_giver + getters.index(getter) for getter in range(people)]
        yield {
            "gives_to": [first_getter + getter for getter in getters],
            "gets_from": givers,
            "wanted": givers[0] < givers[1],
        }


def new_numbers(shift: int, wants: list[set[int]], allows: list[set[int]]) -> Iterator[dict]:
    numbers: range = range(1, len(wants) + 1)
    for guest in permutations(numbers):
        room: list[int] = [guest.index(number) + 1 for number in numbers]
        old_room: list[int] = [number - shift for number in room]
        old_guest: list[int] = [number - shift for number in guest]
        if all(old in wanted for old, wanted in zip(old_room, wants, strict=True)) and all(
            old in allowed for old, allowed in zip(old_guest, allows, strict=True)
        ):
            yield {"room": room, "guest": guest, "old_room": old_room, "old_guest": old_guest}


def pen_pals(first_a: int, last_a: int, first_b: int, last_b: int, margin: int) -> Iterator[dict]:
    club_a, club_b = range(first_a, last_a + 1), range(first_b, last_b + 1)
    to_b = range(first_b - margin, last_b + margin + 1)
    to_a = range(first_a - margin, last_a + margin + 1)
    for writes_to in product(to_b, repeat=len(club_a)):
        letters = {(a, b) for a, b in zip(club_a, writes_to, strict=True) if b in club_b}
        for answers in product(to_a, repeat=len(club_b)):
            replies = {(a, b) for a, b in zip(answers, club_b, strict=True) if a in club_a}
            yield {"writes_to": writes_to, "answers": answers, "polite": letters == replies}


def book_club(
    first_reader: int, last_reader: int, first_book: int, last_book: int, high: int
) -> Iterator[dict]:
    people, books = range(first_reader, last_reader + 1), range(first_book, last_book + 1)
    for reads in product(subsets(range(first_book, high + 1)), repeat=len(people)):
        by_reader = {(p, b) for p, chosen in zip(people, reads, strict=True) for b in chosen}
        for readers in product(subsets(people), repeat=len(books)):
            by_book = {(p, b) for b, chosen in zip(books, readers, strict=True) for p in chosen}
            yield {"reads": reads, "readers": readers, "agree": by_reader == by_book}


def hidden_card(
    first: int, last: int, low: int, high: int, margin: int, price: list[int]
) -> Iterator[dict]:
    places, values = range(first, last + 1), range(low, high + 1)
    for card in product(values, repeat=len(places)):
        for marked in product((False, True), repeat=len(places)):
            for place, guess in product(range(first - margin, last + margin + 1), values):
                there = place in places
                yield {
                    "card": card,
                    "marked": marked,
                    "place": place,
                    "guess": guess,
                    "right": there and card[place - first] == guess,
                    "finds_mark": there and marked[place - first],
                    "cheap": there and price[place - first] <= guess,
                }


def table_seats(
    rows: int, seats: int, price: list[list], window: list[list], languages: list[set[int]]
) -> Iterator[dict]:
    for drinks in product(subsets((1, 2)), repeat=seats):
        for row, seat in product(range(rows), range(seats)):
            yield {
                "drinks": drinks,
                "row": row + 1,
                "seat": seat + 1,
                "total": price[row][seat],
                "view": window[row][seat],
                "spoken": languages[seat],
                "no_drink": not drinks[seat],
            }


def lowest_offer(rows: int, columns: int, low: int, high: int) -> Iterator[dict]:
    for offer in product(product(range(low, high + 1), repeat=columns), repeat=rows):
        offers = [value for row in offer for value in row]
        yield {"offer": offer, "lowest": min(offers), "highest": max(offers)}


def place_of(values: Sequence, wanted: object, first: int = 1) -> int | None:
    return first + values.index(wanted) if wanted in values else None


def first_match(first: int, last: int, low: int, high: int, must_be_there: bool) -> Iterator[dict]:
    values = range(low, high + 1)
    for number in product(values, repeat=last - first + 1):
        answer = [n > 0 for n in number]
        for wanted in values:
            places = {
                "place": place_of(number, wanted, first),
                "first_yes": place_of(answer, True, first),
                "first_no": place_of(answer, False, first),
            }
            if not (must_be_there and None in places.values()):
                yield {"number": number, "answer": answer, "wanted": wanted, **places}


def optional_match(people: int, low: int, high: int, must_be_there: bool) -> Iterator[dict]:
    values = (None, *range(low, high + 1))
    for number in product(values, repeat=people):
        answer = [None if n is None else n > 0 for n in number]
        for wanted, wanted_answer in product(values, (None, False, True)):
            place, answer_place = place_of(number, wanted), place_of(answer, wanted_answer)
            if must_be_there and None in (place, answer_place):
                continue
            yield {
                "number": number,
                "answer": answer,
                "wanted": wanted,
                "wanted_answer": wanted_answer,
                "place": place,
                "answer_place": answer_place,
            }


def long_jump(first: int, last: int, low: int, high: int, somebody_jumps: bool) -> Iterator[dict]:
    def first_place(values: Sequence, choose: Callable) -> int | None:
        there = [value for value in values if value is not None]
        return first + values.index(choose(there)) if there else None

    for jump in product((None, *range(low, high + 1)), repeat=last - first + 1):
        jumped = [length is not None for length in jump]
        good = [None if length is None else length > 0 for length in jump]
        if any(jumped) or not somebody_jumps:
            yield {
                "jump": jump,
                "jumped": jumped,
                "good": good,
                "best": first_place(jump, max),
                "worst": first_place(jump, min),
                "first_good": first_place(good, max),
                "first_other": first_place(good, min),
                "first_jumper": first_place(jumped, max),
                "first_absent": first_place(jumped, min),
            }


def lost_property(rows: int, columns: int, low: int, high: int) -> Iterator[dict]:
    values = range(low, high + 1)
    for found in product(product(values, repeat=columns), repeat=rows):
        heavy = [[value > 0 for value in row] for row in found]
        for lost, lost_heavy in product(values, (False, True)):
            yield {
                "found": found,
                "heavy": heavy,
                "lost": lost,
                "lost_heavy": lost_heavy,
                "is_found": any(lost in row for row in found),
                "weight_fits": any(lost_heavy in row for row in heavy),
            }


def toy_boxes(boxes: int, low: int, high: int) -> Iterator[dict]:
    choices = subsets(range(low, high + 1))
    for box in product(choices, repeat=boxes):
        for wanted, toy in product(choices, range(low - 1, high + 1)):
            yield {
                "box": box,
                "wanted": wanted,
                "toy": toy,
                "has_box": wanted in box,
                "has_toy": toy in wanted,
            }


def boards(first: int, last: int, changes: int, low: int, high: int) -> Iterator[tuple]:
    """All numbers on the board and changes, with the three boards after them, or none."""

    def after(before: Sequence[int], new: Iterable[tuple[int, int]]) -> tuple[int, ...]:
        board = dict(enumerate(before, first))
        board.update(new)
        return tuple(board.values())

    values = range(low, high + 1)
    for before in product(values, repeat=last - first + 1):
        for place in product(range(first, last + 1), repeat=changes):
            for number in product(values, repeat=changes):
                new = list(zip(place, number, strict=True))
                agree = len(set(new)) == len(set(place))
                final = after(before, new)
                states = after(before, new[:1]), final if agree else None, final
                yield {"before": before, "place": place, "number": number}, states


def whiteboard(first: int, last: int, changes: int, low: int, high: int) -> Iterator[dict]:
    for data, boards_after in boards(first, last, changes, low, high):
        for after in product(range(low, high + 1), repeat=last - first + 1):
            first_only, all_at_once, one_by_one = (after == board for board in boards_after)
            yield {
                **data,
                "after": after,
                "first_only": first_only,
                "all_at_once": all_at_once,
                "one_by_one": one_by_one,
            }


def whiteboard_photos(first: int, last: int, changes: int, low: int, high: int) -> Iterator[dict]:
    for data, (first_only, all_at_once, one_by_one) in boards(first, last, changes, low, high):
        if all_at_once:
            yield {
                **data,
                "first_only": first_only,
                "all_at_once": all_at_once,
                "one_by_one": one_by_one,
            }


def mailing_list(first: int, last: int, low: int, high: int, last_club: int) -> Iterator[dict]:
    everybody = range(first, last + 1)
    for club in product(range(low, high + 1), repeat=len(everybody)):
        for people in subsets(everybody):
            for clubs in subsets(range(low, last_club + 1)):
                yield {
                    "club": club,
                    "people": people,
                    "clubs": clubs,
                    "their_clubs": {club[person - first] for person in people},
                    "members": {person for person in everybody if club[person - first] in clubs},
                }


def club_lists(first: int, last: int, low: int, high: int) -> Iterator[dict]:
    everybody = range(first, last + 1)
    for club in product(range(low, high + 1), repeat=len(everybody)):
        for people, clubs in product(subsets(everybody), subsets(range(low, high + 1))):
            yield {
                "club": club,
                "people": people,
                "clubs": clubs,
                "all_their_clubs": clubs == {club[person - first] for person in people},
                "all_members": people == {p for p in everybody if club[p - first] in clubs},
            }


def package_deal(
    item: list[int], price: list[int], package: list[set[int]], low: int, high: int
) -> Iterator[dict]:
    totals = [sum(price[place - 1] for place in places) for places in package]
    for choice, chosen in product(range(len(package) + 2), subsets(set(item))):
        sum_chosen = sum(p for i, p in zip(item, price, strict=True) if i in chosen)
        for package_price, total in product(range(low, high + 1), repeat=2):
            yield {
                "choice": choice,
                "chosen": chosen,
                "package_price": package_price,
                "total": total,
                "right_price": 1 <= choice <= len(package) and totals[choice - 1] == package_price,
                "right_total": sum_chosen == total,
            }


def team_skills(people: int, skills: int) -> Iterator[dict]:
    for skill in product(subsets(range(1, skills + 1)), repeat=people):
        yield {
            "skill": skill,
            "somebody": set.union(*skill),
            "everybody": set.intersection(*skill),
            "numbers": {len(known) for known in skill},
            "all_known": len(set.union(*skill)) == skills,
        }


def colour_count(
    cars: int, low: int, high: int, wanted: set[int], listed: list[int]
) -> Iterator[dict]:
    for colour in product(range(low, high + 1), repeat=cars):
        for number in range(cars + 2):
            yield {
                "colour": colour,
                "number": number,
                "is_number": sum(c in wanted for c in colour) == number,
                "times": [colour.count(c) for c in listed],
            }


def van_loads(
    first_van: int, last_van: int, capacity: int, high: int, limit: list[int], weight: list[int]
) -> Iterator[dict]:
    vans = range(first_van, last_van + 1)
    for van in product(vans, repeat=len(weight)):
        loads = [sum(w for w, v in zip(weight, van, strict=True) if v == n) for n in vans]
        for load in product(range(high + 1), repeat=len(vans)):
            yield {
                "van": van,
                "load": load,
                "same_vans": max(loads) <= capacity,
                "own_limits": all(a <= b for a, b in zip(loads, limit, strict=True)),
                "right_loads": list(load) == loads,
            }


def left_parcels(
    first_van: int, last_van: int, capacity: int, limit: list[int], weight: list[int]
) -> Iterator[dict]:
    vans = range(first_van, last_van + 1)
    for van in product((None, *vans), repeat=len(weight)):
        load = [sum(w for w, v in zip(weight, van, strict=True) if v == n) for n in vans]
        yield {
            "van": van,
            "load": load,
            "same_vans": max(load) <= capacity,
            "own_limits": all(a <= b for a, b in zip(load, limit, strict=True)),
        }


def overlap(a: Iterable[tuple[int, int]], b: Iterable[tuple[int, int]]) -> bool:
    """Two boxes with a position and a size in each dimension. All sizes count, also 0."""
    return all(x < y + dy and y < x + dx for (x, dx), (y, dy) in zip(a, b, strict=True))


def packed(boxes: Iterable[Sequence[tuple[int, int]]]) -> dict[str, bool]:
    boxes = list(boxes)
    solid = [box for box in boxes if all(size for _, size in box)]
    return {
        "strict": not any(overlap(a, b) for a, b in combinations(boxes, 2)),
        "not_strict": not any(overlap(a, b) for a, b in combinations(solid, 2)),
    }


def picture_wall(pictures: int, wall: int, low_size: int, high_size: int) -> Iterator[dict]:
    places = list(product(range(wall + 1), repeat=pictures))
    sizes = list(product(range(low_size, high_size + 1), repeat=pictures))
    for x, y, width, height in product(places, places, sizes, sizes):
        boxes = zip(zip(x, width, strict=True), zip(y, height, strict=True), strict=True)
        yield {"x": x, "y": y, "width": width, "height": height, **packed(boxes)}


def crate_stack(
    crates: int, dimensions: int, space: int, low_size: int, high_size: int
) -> Iterator[dict]:
    places = product(range(space + 1), repeat=dimensions)
    sizes = list(product(range(low_size, high_size + 1), repeat=dimensions))
    for position in product(places, repeat=crates):
        for size in product(sizes, repeat=crates):
            boxes = [list(zip(p, s, strict=True)) for p, s in zip(position, size, strict=True)]
            yield {"position": position, "size": size, **packed(boxes)}


def falling_blocks(
    blocks: int,
    dimensions: int,
    space: int,
    size: list[list[int]],
    offset: list[list[int]],
    shape: list[set[int]],
) -> Iterator[dict]:
    axes = range(dimensions)
    points = list(product(range(space + 1), repeat=dimensions))
    corners = list(product(range(space + 2), repeat=dimensions))
    for position in product(points, repeat=blocks):
        for kind in product(range(1, len(shape) + 1), repeat=blocks):
            placed = [
                [[(p[a] + offset[i - 1][a], size[i - 1][a]) for a in axes] for i in shape[k - 1]]
                for p, k in zip(position, kind, strict=True)
            ]
            no_overlap = not any(
                overlap(r, s) for a, b in combinations(placed, 2) for r, s in product(a, b)
            )
            rectangles = [rectangle for block in placed for rectangle in block]
            least = [min(rectangle[a][0] for rectangle in rectangles) for a in axes]
            most = [max(sum(rectangle[a]) for rectangle in rectangles) for a in axes]
            for low, high in product(corners, repeat=2):
                inside = all(low[a] <= least[a] and most[a] <= high[a] for a in axes)
                if no_overlap:
                    yield {
                        "position": position,
                        "kind": kind,
                        "low": low,
                        "high": high,
                        "no_overlap": True,
                        "inside": inside,
                        "tight": list(low) == least and list(high) == most,
                    }


def shopping_bag(
    weight: list[int], profit: list[int], low: int, high: int, high_total: int
) -> Iterator[dict]:
    totals = range(low, high_total + 1)
    for number in product(range(low, high + 1), repeat=len(weight)):
        weighs, gains = (
            sum(n * v for n, v in zip(number, values, strict=True)) for values in (weight, profit)
        )
        for total_weight, total_profit in product(totals, repeat=2):
            yield {
                "number": number,
                "total_weight": total_weight,
                "total_profit": total_profit,
                "right": min(number) >= 0 and (weighs, gains) == (total_weight, total_profit),
            }


def kitchen(starts: Iterable[Sequence], machines: int, ranges: Sequence[range]) -> Iterator[dict]:
    """The power changes only when a machine starts or stops."""
    durations, powers, capacities = ranges
    needs = list(product(durations, powers))
    for start in starts:
        for need in product(needs, repeat=machines):
            used = [(s, s + d, p) for s, (d, p) in zip(start, need, strict=True) if s is not None]
            peak = max((sum(p for a, b, p in used if a <= s < b) for s, _, _ in used), default=0)
            for capacity in capacities:
                yield {
                    "start": start,
                    "duration": [d for d, _ in need],
                    "power": [p for _, p in need],
                    "capacity": capacity,
                    "enough": peak <= capacity,
                }


def kitchen_power(
    machines: int,
    times: set[int],
    low_duration: int,
    high_duration: int,
    low_power: int,
    high_power: int,
    low_capacity: int,
    high_capacity: int,
) -> Iterator[dict]:
    ranges = (
        range(low_duration, high_duration + 1),
        range(low_power, high_power + 1),
        range(low_capacity, high_capacity + 1),
    )
    return kitchen(product(times, repeat=machines), machines, ranges)


def optional_power(
    machines: int,
    times: set[int],
    low_duration: int,
    high_duration: int,
    low_power: int,
    high_power: int,
    low_capacity: int,
    high_capacity: int,
) -> Iterator[dict]:
    ranges = (
        range(low_duration, high_duration + 1),
        range(low_power, high_power + 1),
        range(low_capacity, high_capacity + 1),
    )
    return kitchen(product((None, *times), repeat=machines), machines, ranges)


def late_orders(
    orders: int,
    last_start: int,
    low_duration: int,
    high_duration: int,
    low_power: int,
    high_power: int,
    low_capacity: int,
    high_capacity: int,
) -> Iterator[dict]:
    ranges: Sequence[range] = (
        range(low_duration, high_duration + 1),
        range(low_power, high_power + 1),
        range(low_capacity, high_capacity + 1),
    )
    solution: dict
    for solution in kitchen([(last_start,) * orders], orders, ranges):
        if solution.pop("enough"):
            yield solution


def power_budget(
    start: list[int], longest: int, power: int, high_budget: int, limit: int
) -> Iterator[dict]:
    if power <= limit <= high_budget:
        ranges: Sequence[range] = (
            range(longest + 1),
            range(power, power + 1),
            range(limit, limit + 1),
        )
        solution: dict
        for solution in kitchen([start], len(start), ranges):
            if solution["enough"]:
                yield {"duration": solution["duration"], "budget": limit}


def cranes(
    starts: Iterable[Sequence],
    first_crane: int,
    last_crane: int,
    durations: range,
    limits: range,
    weight: list[int],
    is_upper: bool,
) -> Iterator[dict]:
    numbers = range(first_crane, last_crane + 1)
    for start, duration in product(starts, product(durations, repeat=len(weight))):
        for crane in product(numbers, repeat=len(weight)):
            tasks = list(zip(start, duration, weight, crane, strict=True))
            busy = {}
            for time, length, load, machine in tasks:
                if time is not None:
                    for hour in range(time, time + length):
                        key = (machine, hour)
                        busy[key] = busy.get(key, 0) + load
            for limit in product(limits, repeat=len(numbers)):
                limit_of = dict(zip(numbers, limit, strict=True))
                yield {
                    "start": start,
                    "duration": duration,
                    "crane": crane,
                    "limit": limit,
                    "safe": all(
                        total <= limit_of[c] if is_upper else total >= limit_of[c]
                        for (c, _), total in busy.items()
                    ),
                }


def crane_work(
    loads: int,
    first_crane: int,
    last_crane: int,
    times: int,
    high_duration: int,
    low_limit: int,
    high_limit: int,
    weight: list[int],
    is_upper: bool,
) -> Iterator[dict]:
    starts = list(product(range(1, times + 1), repeat=loads))
    durations, limits = range(high_duration + 1), range(low_limit, high_limit + 1)
    return cranes(starts, first_crane, last_crane, durations, limits, weight, is_upper)


def optional_cranes(
    loads: int,
    first_crane: int,
    last_crane: int,
    times: int,
    high_duration: int,
    low_limit: int,
    high_limit: int,
    weight: list[int],
    is_upper: bool,
) -> Iterator[dict]:
    starts = list(product((None, *range(1, times + 1)), repeat=loads))
    durations, limits = range(high_duration + 1), range(low_limit, high_limit + 1)
    return cranes(starts, first_crane, last_crane, durations, limits, weight, is_upper)


def meetings_in(starts: Iterable[Sequence], meetings: int, lengths: range) -> Iterator[dict]:
    for start, length_of in product(starts, product(lengths, repeat=meetings)):
        held = [[(s, d)] for s, d in zip(start, length_of, strict=True) if s is not None]
        fits = packed(held)
        yield {
            "start": start,
            "length_of": length_of,
            "possible": fits["not_strict"],
            "strict": fits["strict"],
        }


def meeting_room(
    meetings: int, first_hour: int, last_hour: int, low_length: int, high_length: int
) -> Iterator[dict]:
    starts = product(range(first_hour, last_hour + 1), repeat=meetings)
    return meetings_in(starts, meetings, range(low_length, high_length + 1))


def optional_meetings(
    meetings: int, first_hour: int, last_hour: int, low_length: int, high_length: int
) -> Iterator[dict]:
    starts = product((None, *range(first_hour, last_hour + 1)), repeat=meetings)
    return meetings_in(starts, meetings, range(low_length, high_length + 1))


def project_phase(tasks: int, first_day: int, last_day: int, high_length: int) -> Iterator[dict]:
    days = (None, *range(first_day, last_day + 1))
    lengths = range(high_length + 1)
    for start in product(days, repeat=tasks):
        for length_of in product(lengths, repeat=tasks):
            done = [(s, s + n) for s, n in zip(start, length_of, strict=True) if s is not None]
            first = min((s for s, _ in done), default=None)
            length = max(e for _, e in done) - first if done else 0
            for phase_start in days:
                for phase_length in range(last_day - first_day + high_length + 1):
                    covers = (phase_start, phase_length) == (first, length)
                    yield {
                        "start": start,
                        "length_of": length_of,
                        "phase_start": phase_start,
                        "phase_length": phase_length,
                        "covers": covers,
                        "only_one": covers and len(done) <= 1,
                    }


def round_trips(first: int, last: int) -> Iterator[dict[int, int]]:
    """The next town of each town in a round trip through at least two of them, or through none."""
    towns = range(first, last + 1)
    yield {}
    for size in range(2, len(towns) + 1):
        for start, *others in combinations(towns, size):
            for order in permutations(others):
                yield dict(pairwise((start, *order, start)))


def round_trip(first: int, last: int, low: int, high: int, all_towns: bool) -> Iterator[dict]:
    towns = range(first, last + 1)
    for trip in round_trips(first, last):
        next_town = [trip.get(town, town) for town in towns]
        if (len(trip) == len(towns) or not all_towns) and low <= min(next_town):
            if max(next_town) <= high:
                yield {"next_town": next_town}


def optional_trip(first: int, last: int, high: int) -> Iterator[dict]:
    for trip in round_trips(first, last):
        if all(town <= high for town in trip):
            yield {"next_town": [trip.get(town) for town in range(first, last + 1)]}


def road_trip(
    first: int,
    last: int,
    from_town: list[int],
    to_town: list[int],
    distance: list[int],
    one_way: bool,
    measured: bool,
    with_sizes: bool,
) -> Iterator[dict]:
    def drive(visited: list[int], used: set[int]) -> Iterator[tuple[list[int], set[int]]]:
        yield visited, used
        for road, (a, b) in enumerate(zip(from_town, to_town, strict=True)):
            for here, there in [(a, b)] if one_way else [(a, b), (b, a)]:
                if here == visited[-1] and there not in visited:
                    yield from drive([*visited, there], used | {road})

    for start in range(first, last + 1):
        for visited, used in drive([start], set()):
            yield {
                "start": start,
                "finish": visited[-1],
                "visited": [town in visited for town in range(first, last + 1)],
                "used": [road in used for road in range(len(distance))],
                "total": sum(distance[road] for road in used),
            }


Edge = tuple[int, int]


def subgraphs(nodes: Iterable[int], edges: Sequence[Edge]) -> Iterator[tuple[set[int], set[int]]]:
    """All ways to choose nodes and edges, so that the ends of every edge are chosen too."""
    for chosen in subsets(nodes):
        inside = [i for i, edge in enumerate(edges) if chosen.issuperset(edge)]
        for used in subsets(inside):
            yield chosen, used


def reached(root: int, edges: Iterable[Edge]) -> set[int]:
    """All nodes on a way from the root."""
    edges, found, new = list(edges), {root}, {root}
    while new:
        new = {b for a, b in edges if a in found} - found
        found |= new
    return found


def both_ways(edges: Sequence[Edge]) -> list[Edge]:
    return [*edges, *((b, a) for a, b in edges)]


def water_supply(
    first: int,
    last: int,
    from_house: list[int],
    to_house: list[int],
    one_way: bool,
    no_extra_pipe: bool,
    with_sizes: bool,
) -> Iterator[dict]:
    houses = range(first, last + 1)
    pipes = list(zip(from_house, to_house, strict=True))
    for on_net, used in subgraphs(houses, pipes):
        ways = [pipes[i] for i in used]
        for source in on_net:
            if reached(source, ways if one_way else both_ways(ways)) != on_net:
                continue
            if not no_extra_pipe or len(used) == len(on_net) - 1:
                yield {
                    "source": source,
                    "on_net": [house in on_net for house in houses],
                    "open": [i in used for i in range(len(pipes))],
                }


def island_bridges(
    first: int, last: int, from_island: list[int], to_island: list[int], rule: str
) -> Iterator[dict]:
    islands = range(first, last + 1)
    bridges = list(zip(from_island, to_island, strict=True))
    for chosen, used in subgraphs(islands, bridges):
        ways = [bridges[i] for i in used]
        if rule == "connected":
            right = any(reached(i, both_ways(ways)) == chosen for i in chosen)
        elif rule == "one way":
            right = any(reached(i, ways) == chosen for i in chosen)
        else:
            right = rule != "no circle" or not any(a in reached(b, ways) for a, b in ways)
        if right:
            yield {
                "island": [island in chosen for island in islands],
                "bridge": [i in used for i in range(len(bridges))],
            }


def spanning(
    villages: int, lines: Sequence[Edge], one_way: bool, all_villages: bool
) -> Iterator[tuple[set[int], set[int], set[int]]]:
    """Villages and lines that make a tree, and the villages where it can start."""
    for chosen, used in subgraphs(range(1, villages + 1), lines):
        if len(used) == len(chosen) - 1 and (len(chosen) == villages or not all_villages):
            ways = [lines[i] for i in used]
            ways = ways if one_way else both_ways(ways)
            starts = {village for village in chosen if reached(village, ways) == chosen}
            if starts:
                yield chosen, used, starts


def power_lines(
    villages: int,
    from_village: list[int],
    to_village: list[int],
    cable: list[int],
    all_villages: bool,
    with_sizes: bool,
) -> Iterator[dict]:
    lines = list(zip(from_village, to_village, strict=True))
    for chosen, used, stations in spanning(villages, lines, True, all_villages):
        for station in stations:
            yield {
                "station": station,
                "has_power": [village in chosen for village in range(1, villages + 1)],
                "built": [i in used for i in range(len(lines))],
                "total": sum(cable[i] for i in used),
            }


def phone_lines(
    villages: int,
    from_village: list[int],
    to_village: list[int],
    cable: list[int],
    all_villages: bool,
    with_sizes: bool,
) -> Iterator[dict]:
    lines = list(zip(from_village, to_village, strict=True))
    for chosen, used, _ in spanning(villages, lines, False, all_villages):
        yield {
            "has_phone": [village in chosen for village in range(1, villages + 1)],
            "built": [i in used for i in range(len(lines))],
            "total": sum(cable[i] for i in used),
        }


def freight_flow(
    route: list[list[int]],
    balance: list[int],
    price: list[int],
    low: int,
    high: int,
    high_cost: int,
) -> Iterator[dict]:
    for flow in product(range(low, high + 1), repeat=len(route)):
        sent = [0] * len(balance)
        for (a, b), amount in zip(route, flow, strict=True):
            sent[a - 1] += amount
            sent[b - 1] -= amount
        costs = sum(p * amount for p, amount in zip(price, flow, strict=True))
        for cost in range(high_cost + 1):
            yield {
                "flow": flow,
                "cost": cost,
                "balanced": sent == balance,
                "right_cost": sent == balance and cost == costs,
            }


def ticket_numbers(people: int, exempt: set[int], closed: bool) -> Iterator[dict]:
    for ticket in product(range(int(closed), 3), repeat=people):
        repeated = {v for v in ticket if ticket.count(v) > 1}
        yield {
            "ticket": ticket,
            "ordered": sorted(ticket),
            "frequency": [ticket.count(1), ticket.count(2)],
            "blank": ticket.count(0),
            "twos": ticket.count(2),
            "free": sum(v in exempt for v in ticket),
            "distinct": len(set(ticket)),
            "unique_paid": repeated <= exempt,
            "unique_issued": repeated <= {0},
        }


def code_pair(key: str) -> Iterator[dict]:
    for a, b in product((1, 2), repeat=2):
        opens = a == b or (key == "spare" and a < b)
        if key == "toll" and not opens:
            continue
        cost = {1: -1, 2: 4}[a] if key == "toll" else 0
        yield {"digit": [a, b], "opens": opens, "cost": cost}


def last_shift(days: int, rule: str) -> Iterator[dict]:
    for shift in product((1, 2), repeat=days):
        accepted = shift[-1] == 2
        if accepted or rule == "check":
            pay = days + shift.count(2) if rule == "paid" else days
            yield {"shift": shift, "pay": pay, "accepted": accepted}


def access_cards(doors: int) -> Iterator[dict]:
    for door in product((False, True), repeat=doors):
        if sum(door) == 1:
            for card in [(0, 0), (0, 1), (1, 1)]:
                yield {"door": door, "card": card, "matches": card[0] == int(door[0])}


def switches(active: int) -> Iterator[dict]:
    for a, b, c, enabled in product((False, True), repeat=4):
        allowed = (a, b, c) != (False, True, False)
        if sum([a, b, c]) > active or (enabled and (not allowed or (a and c))):
            continue
        yield {
            "on": [a, b, c],
            "enabled": enabled,
            "odd": sum([a, b, c]) % 2 == 1,
            "allowed": allowed,
            "same": a == b,
        }


def parts_order(target: int) -> Iterator[dict]:
    for units in product(range(-1, 2), repeat=3):
        a, b, c = units
        balance = 2 * a - b + c
        for contract in (False, True):
            if contract and (len(set(units)) < 3 or balance < target):
                continue
            yield {
                "units": units,
                "contract": contract,
                "exact": balance == target,
                "over": balance > target,
                "bill": 3 * a - c if contract else abs(b),
            }


def signed_product(bound: int) -> Iterator[dict]:
    for x, y in product(range(-bound, bound + 1), repeat=2):
        smaller, larger = sorted((x, y))
        yield {
            "x": x,
            "y": y,
            "area": x * y,
            "square": x * x,
            "gap": larger - smaller,
            "smaller": smaller,
            "larger": larger,
            "comparison": [x == y, x != y, x < y, x <= y],
        }


def memberships(people: int) -> Iterator[dict]:
    for a, b in product(subsets(range(1, people + 1)), repeat=2):
        yield {
            "group": [a, b],
            "either": a | b,
            "both": a & b,
            "left": a - b,
            "exclusive": a ^ b,
            "contained": a <= b,
        }


def tariff(rule: str) -> Iterator[dict]:
    prices = {
        "continuous": [0, 2, 4, 5, 6],
        "gap": [0, 1, None, 4, 6],
        "relu": [0, 0, 2, 4, 6],
    }
    for units, cents in enumerate(prices[rule]):
        if cents is not None:
            yield {"units": units, "cents": cents}


def optional_switch(count_on: int) -> Iterator[dict]:
    for permission, lit in product((None, False, True), (False, True)):
        if int(lit) <= count_on and not (permission and lit):
            yield {"permission": permission, "lit": lit}


def price_lookup(prices: list[int], low: int, high: int) -> Iterator[dict]:
    for item, price in enumerate(prices, 1):
        if low <= price <= high:
            yield {"item": item, "price": price}


def excluded_price(fixed: int) -> Iterator[dict]:
    if fixed in (1, 2) and fixed + 1 not in (1, 3):
        yield {"item": fixed}


def bulk_order(quarters: int, budget: int) -> Iterator[dict]:
    # Work in quarter kilograms and half units of money throughout the checks.
    for bags in range(4):
        remainder = quarters - 6 * bags
        if not 0 <= remainder <= 8 or 5 * bags + remainder > 2 * budget:
            continue
        small = remainder <= 2
        for express in (False, True):
            if not express or small:
                yield {"bags": bags, "loose": remainder / 4, "express": express, "small": small}


def price_cap(
    low: int, high: int, min_total: int, rate: float, low_cost: float, high_cost: float
) -> Iterator[dict]:
    values: range = range(low, high + 1)
    for a, b in product(values, repeat=2):
        total: int = a + b
        cost: float = rate * total + 0.0
        if total >= min_total and low_cost <= cost <= high_cost:
            yield {"a": a, "b": b, "cost": cost}


def whole_price(low: int, high: int, low_price: float, high_price: float) -> Iterator[dict]:
    for units in range(low, high + 1):
        if low_price <= units <= high_price:
            yield {"units": units}


def powers(
    low_base: int,
    high_base: int,
    low_exp: int,
    high_exp: int,
    low_value: int,
    high_value: int,
) -> Iterator[dict]:
    bases: range = range(low_base, high_base + 1)
    exponents: range = range(low_exp, high_exp + 1)
    for base, exp in product(bases, exponents):
        value: int = base**exp
        if low_value <= value <= high_value:
            yield {"base": base, "exp": exp, "value": value}


def quotient(
    low_x: int, high_x: int, low_y: int, high_y: int, with_remainder: bool
) -> Iterator[dict]:
    dividends: range = range(low_x, high_x + 1)
    divisors: list[int] = [y for y in range(low_y, high_y + 1) if y != 0]
    for x, y in product(dividends, divisors):
        sign: int = -1 if (x < 0) ^ (y < 0) else 1
        q: int = sign * (abs(x) // abs(y))
        r: int = x - y * q if with_remainder else 0
        yield {"x": x, "y": y, "quotient": q, "remainder": r}


def float_trend(high: int) -> Iterator[dict]:
    values: range = range(high + 1)
    for a, b in product(values, repeat=2):
        yield {
            "units": [a, b],
            "non_decreasing": a <= b,
            "rising": a < b,
            "non_increasing": a >= b,
            "falling": a > b,
        }


def float_ranking(high: int) -> Iterator[dict]:
    values: range = range(high + 1)
    for a, b in product(values, repeat=2):
        score: list[int] = [a, b]
        highest: int = score.index(max(score)) + 1
        lowest: int = score.index(min(score)) + 1
        order: list[int] = [i for _, i in sorted((v, i) for i, v in enumerate(score, start=1))]
        yield {"units": score, "highest": highest, "lowest": lowest, "order": order}


def float_lookup(high: int) -> Iterator[dict]:
    pairs: list[tuple[int, int]] = list(product(range(high + 1), repeat=2))
    for a in pairs:
        for b in pairs:
            for idx in (1, 2):
                picked_units: int = a[idx - 1]
                yield {
                    "a": list(a),
                    "b": list(b),
                    "idx": idx,
                    "picked": picked_units / 2.0,
                    "less": a < b,
                    "lesseq": a <= b,
                    "present": picked_units in b,
                }


def reified_sets(items: int, check_partition: bool) -> Iterator[dict]:
    universe: set[int] = set(range(1, items + 1))
    choices: list[set[int]] = subsets(universe)
    for first, second in product(choices, repeat=2):
        disjoint_all: bool = check_partition and not (first & second)
        is_partition: bool = disjoint_all and (first | second) == universe
        yield {
            "group": [first, second],
            "disjoint_all": disjoint_all,
            "distinct_groups": first != second,
            "equal_groups": first == second,
            "is_partition": is_partition,
        }


def reified_nvalue(size: int, high: int) -> Iterator[dict]:
    values: range = range(1, high + 1)
    for x in product(values, repeat=size):
        distinct: int = len(set(x))
        for count in values:
            yield {"x": list(x), "distinct_count": count, "matches": distinct == count}


def reified_pack(capacity: int, weight: list[int]) -> Iterator[dict]:
    for a, b in product((1, 2), repeat=2):
        if a > b:
            continue
        bins: list[int] = [a, b]
        load: list[int] = [
            sum(w for w, target in zip(weight, bins, strict=True) if target == n) for n in (1, 2)
        ]
        counts: list[int] = [bins.count(1), bins.count(2)]
        fits: bool = max(load) <= capacity
        yield {
            "bin": bins,
            "load": load,
            "counts": counts,
            "all_diff": a != b,
            "diff_nz": a != b,
            "in_table": (a, b) in {(1, 2), (2, 1)},
            "card_ok": True,
            "slide_ok": a + b == 3,
            "reg_ok": (a, b) in {(1, 2), (2, 1)},
            "bp_ok": fits,
            "bp_capa_ok": fits,
            "bp_load_ok": True,
        }


def optional_globals(high: int) -> Iterator[dict]:
    tuples: list[tuple[int | None, int | None]] = [(1, None), (None, 2), (1, 2), (1, 1)]
    domain: tuple[int | None, ...] = (None, *range(1, high + 1))

    def weak_eq(a: int | None, b: int | None) -> bool:
        return a is None or b is None or a == b

    for x in product(domain, repeat=2):
        if not any(weak_eq(x[0], r[0]) and weak_eq(x[1], r[1]) for r in tuples):
            continue
        present: list[int] = [v for v in x if v is not None]
        if 2 in present and (1 not in present or present.index(2) < present.index(1)):
            continue
        counts: list[int] = [present.count(i) for i in range(1, high + 1)]
        for idx in (1, 2):
            yield {
                "x": list(x),
                "counts": counts,
                "ones": present.count(1),
                "idx": idx,
                "picked": x[idx - 1],
                "diff_ok": len(set(present)) == len(present),
                "eq_ok": len(set(present)) <= 1,
                "inc_ok": present == sorted(present),
            }


def search_strategy() -> Iterator[dict]:
    for x in product(range(-1, 3), repeat=3):
        if sum(x) == 1 and x[0] != x[1]:
            yield {
                "x": list(x),
                "b": [x[0] > 0, x[1] > 0],
                "s": [{1} if x[0] > 0 else {2}, {1} if x[1] > 0 else {2}],
            }


def logic_gates(required: int) -> Iterator[dict]:
    for bit in product((False, True), repeat=3):
        a, b, c = bit
        count = sum(bit)
        for enable in (False, True):
            if enable and (a == b or count != required or bit == (False, True, True)):
                continue
            yield {
                "bit": bit,
                "enable": enable,
                "parity": count % 2 == 1,
                "carry": count >= 2,
                "selected": (a and b) or (not a and c),
            }


def box_clearance(fixed_size: list[int], moving_size: list[int]) -> Iterator[dict]:
    fixed: set[tuple[int, ...]] = set(product(*(range(n) for n in fixed_size)))
    for origin in product((-1, 0, 1), repeat=len(fixed_size)):
        axes: list[range] = [range(i, i + n) for i, n in zip(origin, moving_size, strict=True)]
        yield {"origin": origin, "separate": fixed.isdisjoint(product(*axes))}


def optional_totals(low: int) -> Iterator[dict]:
    for a, b in product((None, *range(low, 2)), repeat=2):
        present: list[int] = [v for v in (a, b) if v is not None]
        both: bool = len(present) == 2
        yield {
            "reading": [a, b],
            "total": sum(present),
            "combined": prod(present),
            "least": min(present, default=None),
            "greatest": max(present, default=None),
            "added": sum(present) if both else None,
            "change": present[1] - present[0] if both else None,
            "multiplied": prod(present) if both else None,
            "compatible": len(set(present)) <= 1,
        }


def optional_votes(voters: int, parity: bool) -> Iterator[dict]:
    for vote in product((None, False, True), repeat=voters):
        votes: int = vote.count(True)
        yield {
            "vote": vote,
            "unanimous": False not in vote,
            "supported": votes > 0,
            "odd": parity and (None in vote or votes % 2 == 1),
            "even": parity and (None in vote or votes % 2 == 0),
            "allowed": vote[:2] != (False, True),
            "votes": votes,
        }


def light_parity(lights: int, must_be_odd: bool) -> Iterator[dict]:
    for light in product((False, True), repeat=lights):
        odd: bool = sum(light) % 2 == 1
        if odd or not must_be_odd:
            yield {"light": light, "odd": odd, "even": not odd}


def glove_pairs(swap: bool) -> Iterator[dict]:
    for a, b in product((None, 1, 2), repeat=2):
        if (a is None or b is None or a == b) == swap:
            yield {"glove": [a, b]}


def parcel_price(lightest: int, rejected: set[int]) -> Iterator[dict]:
    for weight in range(lightest, 5):
        # A price that is needed must fit into 0..8. No rule needs one that does not.
        dear: bool = weight + 1 > 3
        rule: list[bool] = [
            weight > 0 and dear,
            weight > 0 and dear,
            0 < weight < 4 and weight + 1 > 2 and 3 - weight < 2,
            0 < weight < 4 and 3 - weight > 0,
            all(weight - i < 3 for i in (1, 2) if weight > i),
            weight <= 0 or dear,
            weight <= 0 or dear,
            weight > 0 and (weight > 3 or 3 - weight > 1),
            weight <= 0 or dear,
            weight <= 0 or not (weight < 4 and 3 - weight > 1),
            weight <= 0 or not (weight > 3 and weight + 1 > 3),
            weight > 0 and dear,
            weight <= 0 or dear,
            weight > 0 and not dear,
            weight <= 0 or not dear,
        ]
        if any(rule[i - 1] for i in rejected):
            continue
        yield {
            "weight": weight,
            "heavy": weight in (3, 4),
            "cheap": weight <= 2,
            "rounded": weight <= 0 or weight == 2,
            "costly": weight in (2, 3, 4),
            "exact": weight in (-2, -1, 0, 1, 3, 4),
            "rule": rule,
        }


def parcel_quote(lightest: int, rejected: set[int]) -> Iterator[dict]:
    for weight in range(lightest, 5):
        price: int = abs(weight) + 1
        rule: list[bool] = [
            weight + price > 3,
            2 * price - weight > 5,
            weight * price * weight > 8,
            price != 2 and int(12 / (price - 2)) > 4,
            sum(abs(weight - i) + 1 for i in (1, 2)) > 6,
            (weight > 0) + price > 3,
        ]
        if not any(rule[i - 1] for i in rejected):
            yield {"weight": weight, "rule": rule}


def parcel_rate(form: str) -> Iterator[dict]:
    weight: int
    charged: bool
    for weight, charged in product(range(1, 5), (False, True)):
        if form == "product":
            # The charge is optional for parcels weighing at least two units.
            if charged and weight < 2:
                continue
        elif charged != (weight >= 3):
            continue
        yield {"weight": weight, "charged": charged}


def medium_parcel(form: int) -> Iterator[dict]:
    # All forms say the same
    for weight, waived in product(range(1, 6), (False, True)):
        medium: bool = 1 < weight <= 3
        if medium and waived:
            yield {"weight": weight, "waived": waived}


def insured_parcel(form: int, lightest: int, unsigned: bool) -> Iterator[dict]:
    for weight, insured, signed in product(range(lightest, 5), (False, True), (False, True)):
        rule: bool = [
            weight + abs(weight) + 1 > 3,
            weight > 0 and weight + 1 > 3,
            weight + abs(weight) + 1 > 3,
            weight + abs(weight) > 2,
            weight + abs(weight) + 1 > 3,
        ][form - 1]
        if (rule or not insured) and (signed or not rule) and not (unsigned and signed):
            yield {"weight": weight, "insured": insured, "signed": signed}


def partial_lookup(price: list[int]) -> Iterator[dict]:
    for item, divisor in product(range(len(price) + 2), range(3)):
        valid: bool = 1 <= item <= len(price)
        yield {
            "item": item,
            "divisor": divisor,
            "affordable": valid and price[item - 1] <= 2,
            "exact": valid and divisor > 0 and price[item - 1] % divisor == 0,
            "discounted": valid and divisor > 0 and price[item - 1] < 2 * divisor,
        }


def badge_grid(width: int) -> Iterator[dict]:
    for top, bottom in product(product((False, True), repeat=width), repeat=2):
        columns: list[tuple[bool, bool]] = list(zip(top, bottom, strict=True))
        yield {
            "mark": [top, bottom],
            "earlier": top < bottom,
            "in_order": top <= bottom,
            "columns": columns == sorted(columns),
        }


def lamp_rows(
    lamps: int, max_power: int, min_light: int, power: list[list[int]], light: list[list[int]]
) -> Iterator[dict]:
    for top, bottom in product(product((False, True), repeat=lamps), repeat=2):
        used: int = sum(sum(compress(p, row)) for p, row in zip(power, (top, bottom), strict=True))
        seen: int = sum(sum(compress(b, row)) for b, row in zip(light, (top, bottom), strict=True))
        if top <= bottom and used <= max_power and seen >= min_light:
            yield {"on": [top, bottom]}


def badge_numbers(people: int) -> Iterator[dict]:
    for badge in product(range(3), repeat=people):
        if 1 <= badge.count(0) <= 2:
            issued: set[int] = set(badge) - {0}
            yield {
                "badge": badge,
                "valid": len(issued) == people - badge.count(0),
                "at_most_one_kind": len(issued) <= 1,
            }


def sparse_search(choices: set[int], target: int) -> Iterator[dict]:
    for x in permutations(choices, 3):
        if sum(x) == target:
            yield {"x": x}


def float_observations(samples: int) -> Iterator[dict]:
    for units in product((None, 1, 2), repeat=samples):
        present: list[int] = [v for v in units if v is not None]
        yield {
            "units": units,
            "lowest": units.index(min(present)) + 1 if present else None,
            "highest": units.index(max(present)) + 1 if present else None,
            "first_half": units.index(1) + 1 if 1 in units else None,
        }


def float_hint(hint: float) -> Iterator[dict]:
    for units in range(3):
        yield {"units": units, "x": units / 2, "y": (2 - units) / 2}


def gecode_factors(bound: int, multiple: bool) -> Iterator[dict]:
    for a, b in product(range(-bound, bound + 1), repeat=2):
        divides: bool = b == 0 if a == 0 else b % a == 0
        if multiple and not divides:
            continue
        common: int = gcd(a, b)
        yield {
            "a": a,
            "b": b,
            "common": common,
            "area": a * b,
            "residue": (a * b) % 3,
            "remainder": (a * b) % (common + 1),
        }


def gecode_roots(degree: int) -> Iterator[dict]:
    for number in range(-9, 10):
        for root in range(-4 if degree % 2 else 0, 5):
            if root**degree <= number < (root + 1) ** degree:
                yield {"number": number, "root": root}


def gecode_large_loads(load: list[float], limit: float, strict: bool) -> Iterator[dict]:
    # The loads are whole numbers, and Python's integers are exact, however large.
    for taken in product(range(2), repeat=len(load)):
        total: int = sum(map(mul, map(int, load), taken))
        yield {"taken": taken, "within": total < limit if strict else total <= limit}


def gecode_ranking(high: int) -> Iterator[dict]:
    for score in product(range(high + 1), repeat=2):
        for rank in permutations((0, 1)):
            if score[rank[0]] > score[rank[1]]:
                continue
            for best, worst in product((1, 2), repeat=2):
                if score[best - 1] == max(score) and score[worst - 1] == min(score):
                    yield {
                        "score": score,
                        "ordered": sorted(score),
                        "rank": rank,
                        "best": best,
                        "worst": worst,
                        "winner": [best == 1, best == 2],
                    }


def gecode_guess(secret: list[int], alternate: bool) -> Iterator[dict]:
    for guess in product((0, 1), repeat=3):
        if len(set(guess)) == 1 or (alternate and any(a == b for a, b in pairwise(guess))):
            continue
        correct: int = sum(a == b for a, b in zip(guess, secret, strict=True))
        if correct in (1, 2):
            yield {"guess": guess, "bit": list(map(bool, guess)), "correct": correct}


def gecode_sites(distances: list[list[int]], restricted: bool) -> Iterator[dict]:
    for a, b, c in product(range(3), repeat=3):
        if restricted and (distances[a][b] < 2 or b == c):
            continue
        yield {
            "site": [a + 1, b + 1, c + 1],
            "closest": min(distances[a][b], distances[b][c], distances[a][c]),
        }


def gecode_spacing(travel: list[int], gap: int) -> Iterator[dict]:
    for departure in product(range(4), repeat=len(travel)):
        arrival: set[int] = {d + t for d, t in zip(departure, travel, strict=True)}
        if len(arrival) == len(travel) and all(
            b - a >= gap for a, b in pairwise(sorted(departure))
        ):
            yield {"departure": departure}


def gecode_tour(price: list[list[int]], itemised: bool) -> Iterator[dict]:
    for successor in ([2, 3, 1], [3, 1, 2]):
        leg: list[int] = [price[i][j - 1] for i, j in enumerate(successor)]
        yield {"successor": successor, "leg": leg if itemised else [0, 0, 0], "total": sum(leg)}


def gecode_shifts(days: int, consecutive: bool) -> Iterator[dict]:
    for first, second in product(subsets(range(1, days + 1)), repeat=2):
        if first and second and max(first) >= min(second):
            continue
        hull: set[int] = set(range(min(first), max(first) + 1)) if first else set()
        if not consecutive or first == hull:
            yield {"shift": [first, second], "worked": first | second, "span_days": hull}


def gecode_pairs(people: int) -> Iterator[dict]:
    for first, second in permutations(combinations(range(1, people + 1), 2), 2):
        yield {"team": [set(first), set(second)], "first_pair": first}


def gecode_rectangles(min_width: int) -> Iterator[dict]:
    for width in range(min_width, 2):
        yield {"x": None, "y": None, "width": width}
        for x, y in product(range(3), range(2)):
            if y == 1 or x == 2 or x + width == 0:
                yield {"x": x, "y": y, "width": width}


def gecode_selection(groups: list[set[int]], rule: str) -> Iterator[dict]:
    for selected in subsets(range(1, len(groups) + 1)):
        if not selected:
            continue
        chosen: list[set[int]] = [groups[i - 1] for i in selected]
        members: set[int]
        if rule == "partition":
            members = set.union(*chosen)
            if len(members) != sum(map(len, chosen)):
                continue
        else:
            members = set.intersection(*chosen)
        yield {"selected": selected, "members": members}


def gecode_jobs(rule: str) -> Iterator[dict]:
    for a, b in product((None, 0, 1, 2), repeat=2):
        if a is None or b is None:
            if rule == "required":
                continue
        elif b in (a, a + 1):
            continue
        yield {"start": [a or 0, b or 0], "active": [a is not None, b is not None]}


def chuffed_priority(latest: int) -> Iterator[dict]:
    for a, b, c in product(range(latest + 1), repeat=3):
        # The second job needs the entire resource for one slot.
        if b not in (a, a + 1, c):
            yield {"start": [a, b, c], "remaining": [1, 1, 1]}


def chuffed_pattern(greedy: bool) -> Iterator[dict]:
    for shift in product((1, 2), repeat=3):
        if (2, 2) not in pairwise(shift):
            yield {"shift": shift}


def chuffed_tree(
    nodes: int, from_node: list[int], to_node: list[int], weight: list[int]
) -> Iterator[dict]:
    trees: list[tuple[int, tuple[int, ...]]] = []
    for chosen in combinations(range(len(weight)), nodes - 1):
        # Without a cycle, each edge joins two parts that were separate until then.
        part: list[int] = list(range(nodes + 1))
        for edge in chosen:
            old: int = part[from_node[edge]]
            new: int = part[to_node[edge]]
            if old == new:
                break
            part = [new if number == old else number for number in part]
        else:
            trees.append((sum(weight[edge] for edge in chosen), chosen))
    lowest: int = min((cost for cost, _ in trees), default=0)
    for cost, chosen in trees:
        if cost == lowest:
            edges: list[bool] = [edge in chosen for edge in range(len(weight))]
            yield {"node": [True] * nodes, "edge": edges, "total": cost}


def chuffed_powers(
    low_base: int,
    high_base: int,
    low_exp: int,
    high_exp: int,
    low_value: int,
    high_value: int,
) -> Iterator[dict]:
    yield from powers(low_base, high_base, low_exp, high_exp, low_value, high_value)


def gecode_defaults(high: int) -> Iterator[dict]:
    for units in range(high + 1):
        yield {"units": units, "value": units / 2}


def gecode_assignment(target: int) -> Iterator[dict]:
    for digit in product((0, 1), repeat=3):
        if sum(digit) == target:
            yield {"digit": digit}


def colour_cycle(size: int) -> Iterator[dict]:
    colours: list[str] = ["red", "green", "blue"]
    if size == len(colours):
        for start in range(size):
            yield {"colour": [{"e": name} for name in colours[start:] + colours[:start]]}


def filtered_items(price: list[int]) -> Iterator[dict]:
    for chosen in subsets(range(1, len(price) + 1)):
        prices: list[int] = [price[i - 1] for i in chosen]
        yield {
            "chosen": chosen,
            "total": sum(prices),
            "scaled": prod(prices),
            "positive": all(p > 0 for p in prices),
            "free": 0 in prices,
        }


def grid_lookup(data: list[list[int]]) -> Iterator[dict]:
    for row, values in enumerate(data):
        for index, value in enumerate(values):
            yield {"row": row, "column": index - 1, "value": value, "diagonal": row == index}


def reused_cost(form: int, highest: int) -> Iterator[dict]:
    solutions: set[tuple[int, bool, bool]] = set()
    for units, limited, cheap in product(range(6), (False, True), (False, True)):
        value: int | None = 10 * units + 3 * (units > 2)
        if form > 1:
            value = 12 // units + (units > 3) if units else None
        if form == 3:
            enough: bool = value is not None and value >= 6
            if (enough or not limited) and cheap == (value is not None and value >= 5):
                solutions.add((0, limited, cheap))
        elif value is not None and (31 if form == 1 else 4) <= value <= highest:
            if not limited and cheap == (value <= (40 if form == 1 else 5)):
                solutions.add((value, limited, cheap))
    for total, limited, cheap in solutions:
        yield {"total": total, "limited": limited, "cheap": cheap}


def crate_order(lightest: int) -> Iterator[dict]:
    for weight, *flags in product(range(lightest, 5), *[(False, True)] * 3):
        stacked, insured, signed = flags
        rule: bool = weight + abs(weight) + 1 > 3
        if (rule or not (stacked or insured)) and (signed or not rule):
            yield {"weight": weight, "stacked": stacked, "insured": insured, "signed": signed}


def shared_choice(parity: int) -> Iterator[dict]:
    x: int
    y: bool
    for x, y in product(range(10, 13), (False, True)):
        if x % 2 == parity and y == (x in (10, 12)):
            yield {"use_choice": True, "selected": [x, y]}


def repeated_sets(use_union: bool, shared: int, size: int) -> Iterator[dict]:
    # Both t union t and t intersect t equal t.
    s: set[int]
    t: set[int]
    for s, t in product(subsets((1, 2)), repeat=2):
        if len(t & s) == shared and len(t) == size:
            yield {"s": s, "t": t}


def optional_branch(fallback: int) -> Iterator[dict]:
    y: int | None
    z: int
    b: bool
    for y, z, b in product((None, 1, 2, 3), (1, 2), (False, True)):
        if z == (fallback if b else y):
            yield {"y": y, "z": z, "b": b}


def optional_division(high: int) -> Iterator[dict]:
    for amount, divisor in product((None, *range(-2, 3)), (None, *range(1, high + 1))):
        share: int | None = None
        leftover: int | None = None
        if amount is not None and divisor is not None:
            share = int(amount / divisor)
            leftover = amount - divisor * share
        yield {
            "amount": amount,
            "divisor": divisor,
            "share": amount if divisor is None else share,
            "strict_share": share,
            "leftover": leftover,
        }


def optional_groups(people: int) -> Iterator[dict]:
    choices: list[set[int] | None] = [None, *subsets(range(1, people + 1))]
    for a, b in product(choices, repeat=2):
        groups: list[set[int]] = [s for s in (a, b) if s is not None]
        yield {
            "group": [a, b],
            "combined": set().union(*groups),
            "exclusive": (a or set()) ^ (b or set()),
            "shared": set.intersection(*groups) if groups else None,
            "remaining": None if a is None else a - (b or set()),
            "size": None if a is None else len(a),
            "contained": a is None or b is None or a <= b,
            "eligible": b is None or 1 in b,
        }


def set_extremes(choices: set[int]) -> Iterator[dict]:
    for chosen in subsets(choices):
        if chosen:
            yield {"chosen": chosen, "first": min(chosen), "last": max(chosen), "size": len(chosen)}


def float_distance(bound: int) -> Iterator[dict]:
    for a, b in product(range(-bound, bound + 1), repeat=2):
        low: int = min(a, b)
        high: int = max(a, b)
        yield {
            "units": [a, b],
            "low": low / 2,
            "high": high / 2,
            "gap": (high - low) / 2,
            "tied": a == b,
        }


def guarded_logic(limit: int) -> Iterator[dict]:
    for a, b, c, enabled in product((False, True), repeat=4):
        clause_ok: bool = (a, b, c) != (False, True, False)
        if enabled and (not clause_ok or (c and not a) or 2 * b - a > limit):
            continue
        yield {
            "bit": [a, b, c],
            "enabled": enabled,
            "clause_ok": clause_ok,
            "all_on": a and b and c,
            "any_on": a or b or c,
        }


def defined_price(special: bool) -> Iterator[dict]:
    for weight, insured, discounted in product(range(-3, 5), (False, True), (False, True)):
        price: int = weight + 1
        unusual: bool = weight in (-1, 0, 1)
        if weight > 3 and not discounted or unusual and not insured or special and not unusual:
            continue
        yield {
            "weight": weight,
            "insured": insured,
            "accepted": [
                weight in (3, 4),  # the price is above 3 and adds 3
                price not in range(4, 9),
                2 * price > 5,
                weight in (1, 2),
                discounted,
                unusual,
            ],
        }


def separate_rooms(
    rooms: list[set[int]], booking: list[int], group: list[set[int]]
) -> Iterator[dict]:
    for room in product(*rooms):
        used: list[list[int]] = [[room[booking[p - 1] - 1] for p in people] for people in group]
        apart: list[bool] = [len(set(numbers)) == len(numbers) for numbers in used]
        for separate in product((False, True), repeat=len(group)):
            if not any(s and not a for s, a in zip(separate, apart, strict=True)):
                yield {"room": room, "separate": separate}


def lift_stops(
    seconds: int, lowest: int, highest: int, least: int, with_rest: bool
) -> Iterator[dict]:
    for floor in range(lowest, highest + 1):
        stops: int = abs(floor) - 1
        if stops == 0:
            continue
        wait: int = seconds // stops if stops > 0 else -(seconds // -stops)
        if wait >= least:
            yield {"floor": floor, "wait": wait, "rest": seconds - stops * wait if with_rest else 0}


def load_alarm(
    high: int, weight: list[float], limit: float, strict: bool, one_way: bool
) -> Iterator[dict]:
    for a, b, alarm in product(range(high + 1), range(high + 1), (False, True)):
        total: float = (weight[0] * a + weight[1] * b) / 2
        met: bool = total < limit if strict else total <= limit
        if alarm == met or one_way and met:
            yield {"units": [a, b], "alarm": alarm}


def load_order(high: int) -> Iterator[dict]:
    for a, b in product(range(high + 1), repeat=2):
        yield {"units": [a, b], "more": a > b, "at_most": a <= b}


def price_alerts(most: int, price: list[float], limit: float, rule: str) -> Iterator[dict]:
    # Exact decimals: Fraction(0.1) would be the binary number next to 0.1.
    exact: list[Fraction] = [Fraction(str(p)) for p in price]
    for count in product(range(most + 1), repeat=len(price)):
        beyond: Fraction = sum(map(mul, exact, count)) - Fraction(str(limit))
        alert: bool = {"at most": beyond <= 0, "below": beyond < 0, "above": beyond > 0}[rule]
        yield {"count": count, "alert": alert}


if __name__ == "__main__":
    for name in INSTANCES:
        store(name)
