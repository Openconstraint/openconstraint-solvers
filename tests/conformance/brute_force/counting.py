"""Counting how often values occur, and puzzles with all-different values."""

from collections.abc import Iterable, Iterator
from itertools import pairwise, permutations, product

from .common import subsets


def shift_pattern(
    days: int, workdays: int, window: int, least: int, most: int
) -> Iterator[dict[str, object]]:
    work: tuple[int, ...]
    for work in product((0, 1), repeat=days):
        windows: list[tuple[int, ...]] = [work[i : i + window] for i in range(days - window + 1)]
        if sum(work) == workdays and all(least <= sum(w) <= most for w in windows):
            yield {"work": work}


def team_partition(people: int, teams: int) -> Iterator[dict[str, object]]:
    numbers: list[int] = list(range(1, teams + 1))
    team: tuple[int, ...]
    for team in product(numbers, repeat=people):
        if list(dict.fromkeys(team)) == numbers:  # in order of first appearance
            yield {"team": team}


def concert_program(
    slots: int, acts: int, booked: int, window: int, most: int
) -> Iterator[dict[str, object]]:
    slot: tuple[int, ...]
    for slot in product(range(acts + 1), repeat=slots):
        program: list[int] = [act for act in slot if act]
        if len(program) != booked or len(set(program)) != booked:
            continue
        if 2 in program and 1 not in program[: program.index(2)]:
            continue
        windows: list[tuple[int, ...]] = [slot[i : i + window] for i in range(slots - window + 1)]
        if all(sum(act != 0 for act in w) <= most for w in windows):
            yield {"slot": slot}


def sudoku(block: int, clues: list[list[int]]) -> Iterator[dict[str, object]]:
    size: int = block * block
    corners: list[tuple[int, ...]] = list(product(range(0, size, block), repeat=2))

    def rows(given: list[int]) -> list[tuple[int, ...]]:
        lines: Iterator[tuple[int, ...]] = permutations(range(1, size + 1))
        return [r for r in lines if all(g in (0, v) for g, v in zip(given, r, strict=True))]

    grid: tuple[tuple[int, ...], ...]
    for grid in product(*map(rows, clues)):
        blocks: list[set[int]] = [
            {v for row in grid[r : r + block] for v in row[c : c + block]} for r, c in corners
        ]
        if all(len(set(line)) == size for line in (*zip(*grid, strict=True), *blocks)):
            yield {"grid": grid}


def magic_square(n: int) -> Iterator[dict[str, object]]:
    cells: tuple[int, ...]
    for cells in permutations(range(1, n * n + 1)):
        square: list[tuple[int, ...]] = [cells[i : i + n] for i in range(0, n * n, n)]
        diagonals: list[list[int]] = [
            [square[i][i] for i in range(n)],
            [square[i][-1 - i] for i in range(n)],
        ]
        if len({sum(line) for line in (*square, *zip(*square, strict=True), *diagonals)}) == 1:
            yield {"square": square}


def all_interval_series(n: int) -> Iterator[dict[str, object]]:
    series: tuple[int, ...]
    for series in permutations(range(n)):
        if sorted(abs(a - b) for a, b in pairwise(series)) == list(range(1, n)):
            yield {"series": series}


def send_more_money(base: int) -> Iterator[dict[str, object]]:
    def number(*digits: int) -> int:
        return sum(digit * base**i for i, digit in enumerate(reversed(digits)))

    digits: tuple[int, ...]
    for digits in permutations(range(base), 8):
        y: int
        r: int
        o: int
        m: int
        d: int
        n: int
        e: int
        s: int
        s, e, n, d, m, o, r, y = digits
        # Most digits fail in the last column, which is quick to check.
        if s and m and (d + e - y) % base == 0:
            if number(s, e, n, d) + number(m, o, r, e) == number(m, o, n, e, y):
                yield dict(zip("SENDMORY", digits, strict=True))


def nurse_rostering(
    days: int, first: list[int], last: list[int], demand: list[int]
) -> Iterator[dict[str, object]]:
    staffed: list[tuple[int, ...]] = [
        day
        for day in product((1, 2, 3), repeat=len(first))
        if [day.count(shift) for shift in (1, 2, 3)] == demand
    ]
    roster: tuple[tuple[int, ...], ...]
    for roster in product(staffed, repeat=days):
        shift: list[tuple[int, ...]] = list(zip(*roster, strict=True))
        if (
            list(roster[0]) == first
            and list(roster[-1]) == last
            and all(1 in nurse and (3, 2) not in pairwise(nurse) for nurse in shift)
        ):
            yield {"shift": shift}


def locker_choice(people: int, low: int, high: int) -> Iterator[dict[str, object]]:
    locker: tuple[int | None, ...]
    for locker in product((None, *range(low, high + 1)), repeat=people):
        taken: list[int] = [number for number in locker if number is not None]
        used: int = len(set(taken))
        yield {
            "locker": locker,
            "used": used,
            "nobody_shares": used == len(taken),
            "all_share": used <= 1,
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
) -> Iterator[dict[str, object]]:
    values: range = range(low, high + 1)
    vote: tuple[int, ...]
    for vote in product(values, repeat=voters):
        count: int = vote.count(favourite)
        met: list[bool] = [count >= quorum, count <= quorum, count == quorum]
        number: int
        candidate: int
        for candidate, number in product(values, range(biggest + 1)):
            holds: dict[str, bool] = compare(vote.count(candidate), number)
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
) -> Iterator[dict[str, object]]:
    vote: tuple[int, ...]
    for vote in product(range(low, high + 1), repeat=voters):
        if compare(vote.count(favourite), number)[rule]:
            yield {"vote": vote}


def yes_votes(voters: int, guests: int) -> Iterator[dict[str, object]]:
    yes_or_no: tuple[bool, bool] = (False, True)
    answer: bool
    vote: tuple[bool, ...]
    for vote, answer in product(product(yes_or_no, repeat=voters), yes_or_no):
        guest_vote: tuple[bool | None, ...]
        for guest_vote in product((None, *yes_or_no), repeat=guests):
            guest_number: int = guest_vote.count(answer)
            tests: dict[str, bool] = compare(vote.count(answer), guest_number)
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
) -> Iterator[dict[str, object]]:
    vote: tuple[set[int], ...]
    for vote in product(subsets(range(1, candidates + 1)), repeat=voters):
        slate_count: dict[str, bool] = compare(vote.count(slate), slate_number)
        number: int
        choice: set[int]
        for choice, number in product(subsets(slate), range(voters + 1)):
            tests: dict[str, bool] = compare(vote.count(choice), number)
            yield {
                "vote": vote,
                "choice": choice,
                "number": number,
                "compared": [tests[op] for op in ("=", "!=", "<", "<=", ">", ">=")],
                "slate_votes": [slate_count[op] for op in ("at least", "at most", "exactly")],
            }


def shirt_orders(
    ordered: Iterable[tuple[int | set[int] | None, ...]],
    name: str,
    listed: list[int],
    least: list[int],
    most: list[int],
) -> Iterator[dict[str, object]]:
    """The same checks for one size, one size or none, and any number of sizes per person."""
    sizes: tuple[int | set[int] | None, ...]
    for sizes in ordered:
        chosen: list[set[int]] = [s if isinstance(s, set) else {s} for s in sizes if s is not None]
        orders: list[int] = [sum(size in some for some in chosen) for size in listed]
        all_listed: bool = set().union(*chosen) <= set(listed)
        within: bool = all(a <= n <= b for a, n, b in zip(least, orders, most, strict=True))
        yield {
            name: sizes,
            "orders": orders,
            "all_listed": all_listed,
            "within_limits": within,
            "accepted": all_listed and within,
        }


def shirt_order(
    people: int, low: int, high: int, listed: list[int], least: list[int], most: list[int]
) -> Iterator[dict[str, object]]:
    ordered: Iterator[tuple[int, ...]] = product(range(low, high + 1), repeat=people)
    return shirt_orders(ordered, "size", listed, least, most)


def optional_shirt_order(
    people: int, low: int, high: int, listed: list[int], least: list[int], most: list[int]
) -> Iterator[dict[str, object]]:
    ordered: Iterator[tuple[int | None, ...]] = product(
        (None, *range(low, high + 1)), repeat=people
    )
    return shirt_orders(ordered, "size", listed, least, most)


def team_shirts(
    people: int, low: int, high: int, listed: list[int], least: list[int], most: list[int]
) -> Iterator[dict[str, object]]:
    ordered: Iterator[tuple[set[int], ...]] = product(subsets(range(low, high + 1)), repeat=people)
    return shirt_orders(ordered, "sizes", listed, least, most)


def colour_count(
    cars: int, low: int, high: int, wanted: set[int], listed: list[int]
) -> Iterator[dict[str, object]]:
    colour: tuple[int, ...]
    for colour in product(range(low, high + 1), repeat=cars):
        number: int
        for number in range(cars + 2):
            yield {
                "colour": colour,
                "number": number,
                "is_number": sum(c in wanted for c in colour) == number,
                "times": [colour.count(c) for c in listed],
            }


def ticket_numbers(people: int, exempt: set[int], closed: bool) -> Iterator[dict[str, object]]:
    ticket: tuple[int, ...]
    for ticket in product(range(int(closed), 3), repeat=people):
        repeated: set[int] = {v for v in ticket if ticket.count(v) > 1}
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


def reified_nvalue(size: int, high: int) -> Iterator[dict[str, object]]:
    values: range = range(1, high + 1)
    x: tuple[int, ...]
    for x in product(values, repeat=size):
        distinct: int = len(set(x))
        count: int
        for count in values:
            yield {"x": list(x), "distinct_count": count, "matches": distinct == count}


def badge_numbers(people: int) -> Iterator[dict[str, object]]:
    badge: tuple[int, ...]
    for badge in product(range(3), repeat=people):
        if 1 <= badge.count(0) <= 2:
            issued: set[int] = set(badge) - {0}
            yield {
                "badge": badge,
                "valid": len(issued) == people - badge.count(0),
                "at_most_one_kind": len(issued) <= 1,
            }


def absent_number(
    players: int, numbers: set[int], limits: set[int], absent: int
) -> Iterator[dict[str, object]]:
    limit: int
    picks: tuple[int, ...]
    for limit in limits:
        for picks in product(numbers, repeat=players):
            if (*picks, limit).count(absent) <= limit:
                yield {"picks": list(picks), "limit": limit}


def locker_numbers(
    people: int, liked: list[set[int]], by_domain: bool
) -> Iterator[dict[str, object]]:
    """by_domain only chooses how to propagate."""
    locker: tuple[int, ...]
    for locker in product(*liked):
        if len(set(locker)) == people:
            yield {"locker": locker}


def pigeonhole() -> Iterator[dict[str, object]]:
    hole: tuple[int, ...]
    for hole in product(range(1, 5), repeat=5):
        if len(set(hole)) == 5:
            yield {"hole": hole}


def own_count(answers: set[int], others: set[int], number: int) -> Iterator[dict[str, object]]:
    other: int
    answer: int
    for answer, other in product(answers, others):
        if [answer, other, answer, answer].count(number) == answer:
            yield {"answer": answer, "other": other}
