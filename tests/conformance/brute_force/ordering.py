"""Sorting, lexicographic order, inverse arrays and lookups."""

from collections.abc import Callable, Iterable, Iterator, Sequence
from itertools import compress, pairwise, permutations, product

from .common import subsets


def first_index(first: int, size: int) -> Iterator[dict[str, object]]:
    indexes: range = range(first, first + size)
    x: tuple[int, ...]
    for x in permutations(indexes):
        y: list[int] = [first + x.index(i) for i in indexes]
        yield {"x": x, "y": y, "place": first + x.index(max(x))}


def reused_inverse(guarded: bool) -> Iterator[dict[str, object]]:
    x: tuple[int, ...]
    b: bool
    for x, b in product(permutations(range(1, 4)), (False, True)):
        if guarded and x != (3, 1, 2):
            continue
        if ((guarded and not b) or x[1] == 1) and b == (x[2] == 2):
            yield {"x": x, "b": b}


def queens_with_restarts(restart: str) -> Iterator[dict[str, object]]:
    # Restarts may not change the solutions.
    queen: tuple[int, ...]
    for queen in permutations(range(1, 6)):
        rising: set[int] = {row - column for column, row in enumerate(queen)}
        falling: set[int] = {row + column for column, row in enumerate(queen)}
        if len(rising) == len(falling) == 5:
            yield {"queen": queen}


def race_order(
    runners: int, faster: int, slower: int, not_winner: int
) -> Iterator[dict[str, object]]:
    runner: tuple[int, ...]
    for runner in permutations(range(1, runners + 1)):
        place: list[int] = [runner.index(r) + 1 for r in range(1, runners + 1)]
        if runner[0] != not_winner and runner.index(faster) < runner.index(slower):
            yield {"runner": runner, "place": place}


def score_ranking(
    scores: int, low: int, high: int, largest_sum: int
) -> Iterator[dict[str, object]]:
    score: tuple[int, ...]
    for score in product(range(low, high + 1), repeat=scores):
        if abs(sum(score)) <= largest_sum:
            yield {
                "score": score,
                "ordered": sorted(score),
                "ranking": [i for _, i in sorted((s, i) for i, s in enumerate(score, start=1))],
                "lowest": score.index(min(score)) + 1,
                "highest": score.index(max(score)) + 1,
            }


def weighted_scores(factor: list[int], low: int, high: int) -> Iterator[dict[str, object]]:
    score: tuple[int, ...]
    for score in product(range(low, high + 1), repeat=len(factor)):
        weighted: list[int] = [f * s for f, s in zip(factor, score, strict=True)]
        yield {"score": score, "winner": weighted.index(max(weighted)) + 1}


def balanced_grid(rows: int, columns: int) -> Iterator[dict[str, object]]:
    grid: tuple[tuple[int, ...], ...]
    for grid in product(product((0, 1), repeat=columns), repeat=rows):
        turned: list[tuple[int, ...]] = list(zip(*grid, strict=True))
        if (
            len({sum(row) for row in grid}) == 1
            and set(grid[0]) == {0, 1}
            and list(grid) == sorted(grid)
            and turned == sorted(turned)
        ):
            yield {"grid": grid}


def stable_marriage(
    n: int, men_rank: list[list[int]], women_rank: list[list[int]]
) -> Iterator[dict[str, object]]:
    wife: tuple[int, ...]
    for wife in permutations(range(n)):
        husband: list[int] = [wife.index(w) for w in range(n)]
        unstable: bool = any(
            men_rank[m][w] < men_rank[m][wife[m]] and women_rank[w][m] < women_rank[w][husband[w]]
            for m, w in product(range(n), repeat=2)
        )
        if not unstable:
            yield {"wife": [w + 1 for w in wife], "husband": [m + 1 for m in husband]}


def seat_swap(first: int, last: int, low: int, high: int) -> Iterator[dict[str, object]]:
    people: range = range(first, last + 1)
    seat: tuple[int, ...]
    for seat in product(range(low, high + 1), repeat=len(people)):
        seat_of: dict[int, int] = dict(zip(people, seat, strict=True))
        in_pairs: bool = all(seat_of.get(seat_of[person]) == person for person in people)
        yield {"seat": seat, "in_pairs": in_pairs}


def trend_of[Value: (int, list[int])](values: Iterable[Value]) -> list[bool]:
    """Whether the values never fall, always rise, never rise, and always fall."""
    pairs: list[tuple[Value, Value]] = list(pairwise(values))
    return [
        all(a <= b for a, b in pairs),
        all(a < b for a, b in pairs),
        all(a >= b for a, b in pairs),
        all(a > b for a, b in pairs),
    ]


def weather_trend(first: int, last: int, low: int, high: int) -> Iterator[dict[str, object]]:
    def trend(values: Sequence[int]) -> list[bool]:
        return [*trend_of(values), len(set(values)) == 1]

    temperature: tuple[int, ...]
    for temperature in product(range(low, high + 1), repeat=last - first + 1):
        frost: list[bool] = [degrees < 0 for degrees in temperature]
        yield {
            "temperature": temperature,
            "frost": frost,
            "trend": [*trend(temperature), len(set(temperature)) == len(temperature)],
            "frost_trend": trend(frost),
        }


def in_order[Word: (tuple[int, ...], list[list[int]])](
    first: Word, second: Word
) -> dict[str, bool]:
    """Python compares sequences like a dictionary compares words."""
    return {
        "before": first < second,
        "not_after": first <= second,
        "after": first > second,
        "not_before": first >= second,
    }


def word_order(
    low: int, high: int, first_length: int, second_length: int
) -> Iterator[dict[str, object]]:
    letters: range = range(low, high + 1)
    first: tuple[int, ...]
    for first in product(letters, repeat=first_length):
        second: tuple[int, ...]
        for second in product(letters, repeat=second_length):
            yield {"first": first, "second": second, **in_order(first, second)}


def signal_order(first_length: int, second_length: int) -> Iterator[dict[str, object]]:
    first: tuple[bool, ...]
    for first in product((False, True), repeat=first_length):
        second: tuple[bool, ...]
        for second in product((False, True), repeat=second_length):
            yield {"first": first, "second": second, **in_order(first, second)}


def set_order(
    low: int, high: int, first_length: int, second_length: int
) -> Iterator[dict[str, object]]:
    choices: list[set[int]] = subsets(range(low, high + 1))
    first: tuple[set[int], ...]
    for first in product(choices, repeat=first_length):
        second: tuple[set[int], ...]
        for second in product(choices, repeat=second_length):
            words: list[list[list[int]]] = [list(map(sorted, sets)) for sets in (first, second)]
            trend: list[bool] = trend_of(words[0] + words[1])
            yield {"first": first, "second": second, **in_order(*words), "trend": trend}


def column_order(rows: int, columns: int, low: int, high: int) -> Iterator[dict[str, object]]:
    def order(grid: Sequence[Sequence[int]]) -> list[bool]:
        found: list[dict[str, bool]] = [
            in_order(a, b) for a, b in pairwise(zip(*grid, strict=True))
        ]
        names: tuple[str, str, str, str] = ("before", "not_after", "after", "not_before")
        return [all(pair[name] for pair in found) for name in names]

    grid: tuple[tuple[int, ...], ...]
    for grid in product(product(range(low, high + 1), repeat=columns), repeat=rows):
        positive: list[list[bool]] = [[value > 0 for value in row] for row in grid]
        not_up: bool
        downward: bool
        not_down: bool
        upward: bool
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


def marked_columns(rows: int, columns: int, rule: int) -> Iterator[dict[str, object]]:
    allowed: Sequence[int] = {0: range(columns + 1), 1: (1,), 2: (0, 1)}[rule]
    grid: tuple[tuple[int, ...], ...]
    for grid in product(product((0, 1), repeat=columns), repeat=rows):
        turned: list[tuple[int, ...]] = list(zip(*grid, strict=True))
        marks: bool = all(sum(row) in allowed for row in grid)
        yield {
            "grid": grid,
            "upward": marks and turned == sorted(turned),
            "downward": marks and turned == sorted(turned, reverse=True),
        }


def sorted_grid(rows: int, columns: int, low: int, high: int) -> Iterator[dict[str, object]]:
    grid: tuple[tuple[int, ...], ...]
    for grid in product(product(range(low, high + 1), repeat=columns), repeat=rows):
        turned: list[tuple[int, ...]] = list(zip(*grid, strict=True))
        is_sorted: bool = list(grid) == sorted(grid) and turned == sorted(turned)
        all_differ: bool = is_sorted and len(set(grid)) == rows and len(set(turned)) == columns
        yield {"grid": grid, "is_sorted": is_sorted, "all_differ": all_differ}


def square_tiles(colours: int, turns: list[list[int]]) -> Iterator[dict[str, object]]:
    def least(tile: tuple[int, ...], moves: Iterable[Sequence[int]]) -> bool:
        return all(tile <= tuple(tile[i] for i in move) for move in moves)

    # The corners 0 1 / 2 3 after turning and flipping.
    turned: list[tuple[int, int, int, int]] = [
        (0, 1, 2, 3),
        (1, 3, 0, 2),
        (3, 2, 1, 0),
        (2, 0, 3, 1),
    ]
    flipped: list[tuple[int, int, int, int]] = [(b, a, d, c) for a, b, c, d in turned]
    listed: list[list[int]] = [[i - 1 for i in turn] for turn in turns]
    tiles: list[tuple[int, ...]] = list(product(range(1, colours + 1), repeat=4))
    tile: tuple[int, ...]
    for tile in tiles:
        if least(tile, turned + flipped):
            turning_tile: tuple[int, ...]
            for turning_tile in tiles:
                if least(turning_tile, listed):
                    yield {"tile": [tile[:2], tile[2:]], "turning_tile": turning_tile}


def in_sequence(values: Iterable[int | None], order: Sequence[int]) -> bool:
    """Each value of the order only appears after the one before it."""
    new: list[int] = [v for v in dict.fromkeys(values) if v is not None and v in order]
    return new == list(order[: len(new)])


def guest_numbers(first: int, last: int, low: int, high: int) -> Iterator[dict[str, object]]:
    numbers: tuple[int, ...]
    for numbers in product(range(low, high + 1), repeat=last - first + 1):
        if in_sequence(numbers, range(1, high + 1)):
            yield {"table_number": numbers}


def optional_guests(
    guests: int, low: int, high: int, order: list[int], whole_order: bool
) -> Iterator[dict[str, object]]:
    numbers: tuple[int | None, ...]
    for numbers in product((None, *range(low, high + 1)), repeat=guests):
        if in_sequence(numbers, order if whole_order else order[:2]):
            yield {"table_number": numbers}


def exam_ranking(first: int, last: int, low: int, high: int) -> Iterator[dict[str, object]]:
    result: tuple[int | None, ...]
    for result in product((None, *range(low, high + 1)), repeat=last - first + 1):
        points: list[int] = [low - 1 if r is None else r for r in result]
        yield {
            "result": result,
            "points": points,
            "ordered": sorted(points),
            "ranking": [i for _, i in sorted((p, i) for i, p in enumerate(points, start=first))],
            "trend": trend_of(r for r in result if r is not None),
        }


def sorted_copy(first: int, last: int, low: int, high: int) -> Iterator[dict[str, object]]:
    places: range
    values: range
    values, places = range(low, high + 1), range(first, last + 1)
    x: tuple[int, ...]
    for x in product(values, repeat=len(places)):
        ranking: tuple[int, ...] = tuple(
            i for _, i in sorted((v, i) for i, v in enumerate(x, start=first))
        )
        y: tuple[int, ...]
        for y in product(values, repeat=len(places)):
            place: tuple[int, ...]
            for place in product(places, repeat=len(places)):
                is_ranking: bool
                is_sorted: bool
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
) -> Iterator[dict[str, object]]:
    people: range = range(first_person, last_person + 1)
    keys: range = range(first_key, last_key + 1)
    key_of: tuple[int | None, ...]
    for key_of in product((None, *range(first_key, high + 1)), repeat=len(people)):
        by_person: set[tuple[int, int]] = {
            (p, k) for p, k in zip(people, key_of, strict=True) if k is not None
        }
        owner_of: tuple[int | None, ...]
        for owner_of in product((None, *people), repeat=len(keys)):
            by_key: set[tuple[int, int]] = {
                (p, k) for p, k in zip(owner_of, keys, strict=True) if p is not None
            }
            yield {"key_of": key_of, "owner_of": owner_of, "agree": by_person == by_key}


def gift_exchange(first_giver: int, first_getter: int, people: int) -> Iterator[dict[str, object]]:
    getters: tuple[int, ...]
    for getters in permutations(range(people)):
        givers: list[int] = [first_giver + getters.index(getter) for getter in range(people)]
        yield {
            "gives_to": [first_getter + getter for getter in getters],
            "gets_from": givers,
            "wanted": givers[0] < givers[1],
        }


def new_numbers(
    shift: int, wants: list[set[int]], allows: list[set[int]]
) -> Iterator[dict[str, object]]:
    numbers: range = range(1, len(wants) + 1)
    guest: tuple[int, ...]
    for guest in permutations(numbers):
        room: list[int] = [guest.index(number) + 1 for number in numbers]
        old_room: list[int] = [number - shift for number in room]
        old_guest: list[int] = [number - shift for number in guest]
        if all(old in wanted for old, wanted in zip(old_room, wants, strict=True)) and all(
            old in allowed for old, allowed in zip(old_guest, allows, strict=True)
        ):
            yield {"room": room, "guest": guest, "old_room": old_room, "old_guest": old_guest}


def pen_pals(
    first_a: int, last_a: int, first_b: int, last_b: int, margin: int
) -> Iterator[dict[str, object]]:
    club_b: range
    club_a: range
    club_a, club_b = range(first_a, last_a + 1), range(first_b, last_b + 1)
    to_b: range = range(first_b - margin, last_b + margin + 1)
    to_a: range = range(first_a - margin, last_a + margin + 1)
    writes_to: tuple[int, ...]
    for writes_to in product(to_b, repeat=len(club_a)):
        letters: set[tuple[int, int]] = {
            (a, b) for a, b in zip(club_a, writes_to, strict=True) if b in club_b
        }
        answers: tuple[int, ...]
        for answers in product(to_a, repeat=len(club_b)):
            replies: set[tuple[int, int]] = {
                (a, b) for a, b in zip(answers, club_b, strict=True) if a in club_a
            }
            yield {"writes_to": writes_to, "answers": answers, "polite": letters == replies}


def hidden_card(
    first: int, last: int, low: int, high: int, margin: int, price: list[int]
) -> Iterator[dict[str, object]]:
    values: range
    places: range
    places, values = range(first, last + 1), range(low, high + 1)
    card: tuple[int, ...]
    for card in product(values, repeat=len(places)):
        marked: tuple[bool, ...]
        for marked in product((False, True), repeat=len(places)):
            guess: int
            place: int
            for place, guess in product(range(first - margin, last + margin + 1), values):
                there: bool = place in places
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
    rows: int,
    seats: int,
    price: list[list[int]],
    window: list[list[bool]],
    languages: list[set[int]],
) -> Iterator[dict[str, object]]:
    drinks: tuple[set[int], ...]
    for drinks in product(subsets((1, 2)), repeat=seats):
        seat: int
        row: int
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


def lowest_offer(rows: int, columns: int, low: int, high: int) -> Iterator[dict[str, object]]:
    offer: tuple[tuple[int, ...], ...]
    for offer in product(product(range(low, high + 1), repeat=columns), repeat=rows):
        offers: list[int] = [value for row in offer for value in row]
        yield {"offer": offer, "lowest": min(offers), "highest": max(offers)}


def place_of(values: Sequence[object], wanted: object, first: int = 1) -> int | None:
    return first + values.index(wanted) if wanted in values else None


def first_match(
    first: int, last: int, low: int, high: int, must_be_there: bool
) -> Iterator[dict[str, object]]:
    values: range = range(low, high + 1)
    number: tuple[int, ...]
    for number in product(values, repeat=last - first + 1):
        answer: list[bool] = [n > 0 for n in number]
        wanted: int
        for wanted in values:
            places: dict[str, int | None] = {
                "place": place_of(number, wanted, first),
                "first_yes": place_of(answer, True, first),
                "first_no": place_of(answer, False, first),
            }
            if not (must_be_there and None in places.values()):
                yield {"number": number, "answer": answer, "wanted": wanted, **places}


def optional_match(
    people: int, low: int, high: int, must_be_there: bool
) -> Iterator[dict[str, object]]:
    values: tuple[int | None, ...] = (None, *range(low, high + 1))
    number: tuple[int | None, ...]
    for number in product(values, repeat=people):
        answer: list[bool | None] = [None if n is None else n > 0 for n in number]
        wanted_answer: bool | None
        wanted: int | None
        for wanted, wanted_answer in product(values, (None, False, True)):
            answer_place: int | None
            place: int | None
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


def long_jump(
    first: int, last: int, low: int, high: int, somebody_jumps: bool
) -> Iterator[dict[str, object]]:
    def first_place(
        values: Sequence[int | None], choose: Callable[[Iterable[int]], int]
    ) -> int | None:
        there: list[int] = [value for value in values if value is not None]
        return first + values.index(choose(there)) if there else None

    jump: tuple[int | None, ...]
    for jump in product((None, *range(low, high + 1)), repeat=last - first + 1):
        jumped: list[bool] = [length is not None for length in jump]
        good: list[bool | None] = [None if length is None else length > 0 for length in jump]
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


def lost_property(rows: int, columns: int, low: int, high: int) -> Iterator[dict[str, object]]:
    values: range = range(low, high + 1)
    found: tuple[tuple[int, ...], ...]
    for found in product(product(values, repeat=columns), repeat=rows):
        heavy: list[list[bool]] = [[value > 0 for value in row] for row in found]
        lost_heavy: bool
        lost: int
        for lost, lost_heavy in product(values, (False, True)):
            yield {
                "found": found,
                "heavy": heavy,
                "lost": lost,
                "lost_heavy": lost_heavy,
                "is_found": any(lost in row for row in found),
                "weight_fits": any(lost_heavy in row for row in heavy),
            }


type BoardsAfter = tuple[tuple[int, ...], tuple[int, ...] | None, tuple[int, ...]]


def boards(
    first: int, last: int, changes: int, low: int, high: int
) -> Iterator[tuple[dict[str, tuple[int, ...]], BoardsAfter]]:
    """All numbers on the board and changes, with the three boards after them, or none."""

    def after(before: Sequence[int], new: Iterable[tuple[int, int]]) -> tuple[int, ...]:
        board: dict[int, int] = dict(enumerate(before, first))
        board.update(new)
        return tuple(board.values())

    values: range = range(low, high + 1)
    before: tuple[int, ...]
    for before in product(values, repeat=last - first + 1):
        place: tuple[int, ...]
        for place in product(range(first, last + 1), repeat=changes):
            number: tuple[int, ...]
            for number in product(values, repeat=changes):
                new: list[tuple[int, int]] = list(zip(place, number, strict=True))
                agree: bool = len(set(new)) == len(set(place))
                final: tuple[int, ...] = after(before, new)
                states: BoardsAfter = (
                    after(before, new[:1]),
                    final if agree else None,
                    final,
                )
                yield {"before": before, "place": place, "number": number}, states


def whiteboard(
    first: int, last: int, changes: int, low: int, high: int
) -> Iterator[dict[str, object]]:
    boards_after: BoardsAfter
    data: dict[str, tuple[int, ...]]
    for data, boards_after in boards(first, last, changes, low, high):
        after: tuple[int, ...]
        for after in product(range(low, high + 1), repeat=last - first + 1):
            one_by_one: bool
            all_at_once: bool
            first_only: bool
            first_only, all_at_once, one_by_one = (after == board for board in boards_after)
            yield {
                **data,
                "after": after,
                "first_only": first_only,
                "all_at_once": all_at_once,
                "one_by_one": one_by_one,
            }


def whiteboard_photos(
    first: int, last: int, changes: int, low: int, high: int
) -> Iterator[dict[str, object]]:
    one_by_one: tuple[int, ...]
    all_at_once: tuple[int, ...] | None
    first_only: tuple[int, ...]
    data: dict[str, tuple[int, ...]]
    for data, (first_only, all_at_once, one_by_one) in boards(first, last, changes, low, high):
        if all_at_once:
            yield {
                **data,
                "first_only": first_only,
                "all_at_once": all_at_once,
                "one_by_one": one_by_one,
            }


def price_lookup(prices: list[int], low: int, high: int) -> Iterator[dict[str, object]]:
    price: int
    item: int
    for item, price in enumerate(prices, 1):
        if low <= price <= high:
            yield {"item": item, "price": price}


def excluded_price(fixed: int) -> Iterator[dict[str, object]]:
    if fixed in (1, 2) and fixed + 1 not in (1, 3):
        yield {"item": fixed}


def badge_grid(width: int) -> Iterator[dict[str, object]]:
    bottom: tuple[bool, ...]
    top: tuple[bool, ...]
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
) -> Iterator[dict[str, object]]:
    bottom: tuple[bool, ...]
    top: tuple[bool, ...]
    for top, bottom in product(product((False, True), repeat=lamps), repeat=2):
        used: int = sum(sum(compress(p, row)) for p, row in zip(power, (top, bottom), strict=True))
        seen: int = sum(sum(compress(b, row)) for b, row in zip(light, (top, bottom), strict=True))
        if top <= bottom and used <= max_power and seen >= min_light:
            yield {"on": [top, bottom]}


def gecode_ranking(high: int) -> Iterator[dict[str, object]]:
    score: tuple[int, ...]
    for score in product(range(high + 1), repeat=2):
        rank: tuple[int, ...]
        for rank in permutations((0, 1)):
            if score[rank[0]] > score[rank[1]]:
                continue
            worst: int
            best: int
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


def grid_lookup(data: list[list[int]]) -> Iterator[dict[str, object]]:
    values: list[int]
    row: int
    for row, values in enumerate(data):
        value: int
        index: int
        for index, value in enumerate(values):
            yield {"row": row, "column": index - 1, "value": value, "diagonal": row == index}


def repeated_cell(above: set[int], below: set[int], corner: int) -> Iterator[dict[str, object]]:
    single: int
    shared: int
    for shared, single in product(above, below):
        rows: list[list[int]] = [[shared, shared], [single, corner]]
        columns: list[list[int]] = [[shared, single], [shared, corner]]
        if rows[0] < rows[1] and columns[0] < columns[1]:
            yield {"shared": shared, "single": single}


def no_guests(guests: int) -> Iterator[dict[str, object]]:
    number: tuple[int, ...]
    for number in product(range(3), repeat=guests):
        # Two comes before one, and one before zero, which also makes the numbers decrease.
        if not all(
            high in number[:i] for i, low in enumerate(number) for high in range(low + 1, 3)
        ):
            continue
        late: tuple[bool, ...]
        table_number: int
        for late, table_number in product(product((False, True), repeat=guests), range(2)):
            if trend_of(late)[0]:
                yield {
                    "number": number,
                    "sorted": sorted(number),
                    "late": late,
                    "table_number": table_number,
                }
