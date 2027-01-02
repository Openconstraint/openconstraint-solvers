"""Boolean logic, optional values, automata and local variables."""

from collections.abc import Iterator
from itertools import pairwise, product
from math import prod


def reused_pair(as_array: bool, exact: bool) -> Iterator[dict[str, object]]:
    x: int
    b: bool
    for x, b in product(range(1, 4), (False, True)):
        if (x == 2 if exact else x <= 2) and b == (x + 1 == 3):
            yield {"x": x, "b": b}


def nonogram(row_runs: list[int], column_runs: list[int]) -> Iterator[dict[str, object]]:
    def lines(run: int, length: int) -> list[tuple[int, ...]]:
        starts: range = range(length - run + 1)
        return [tuple(2 if s <= i < s + run else 1 for i in range(length)) for s in starts]

    columns: list[list[tuple[int, ...]]] = [lines(run, len(row_runs)) for run in column_runs]
    grid: tuple[tuple[int, ...], ...]
    for grid in product(*(lines(run, len(column_runs)) for run in row_runs)):
        turned: Iterator[tuple[int, ...]] = zip(*grid, strict=True)
        if all(column in allowed for column, allowed in zip(turned, columns, strict=True)):
            yield {"grid": grid}


def code_pair(key: str) -> Iterator[dict[str, object]]:
    b: int
    a: int
    for a, b in product((1, 2), repeat=2):
        opens: bool = a == b or (key == "spare" and a < b)
        if key == "toll" and not opens:
            continue
        cost: int = {1: -1, 2: 4}[a] if key == "toll" else 0
        yield {"digit": [a, b], "opens": opens, "cost": cost}


def last_shift(days: int, rule: str) -> Iterator[dict[str, object]]:
    shift: tuple[int, ...]
    for shift in product((1, 2), repeat=days):
        accepted: bool = shift[-1:] == (2,)
        if accepted or rule == "check":
            pay: int = days + shift.count(2) if rule == "paid" else days
            yield {"shift": shift, "pay": pay, "accepted": accepted}


def access_cards(doors: int) -> Iterator[dict[str, object]]:
    door: tuple[bool, ...]
    for door in product((False, True), repeat=doors):
        if sum(door) == 1:
            card: tuple[int, int]
            for card in [(0, 0), (0, 1), (1, 1)]:
                yield {"door": door, "card": card, "matches": card[0] == int(door[0])}


def switches(active: int) -> Iterator[dict[str, object]]:
    enabled: bool
    c: bool
    b: bool
    a: bool
    for a, b, c, enabled in product((False, True), repeat=4):
        allowed: bool = (a, b, c) != (False, True, False)
        if sum([a, b, c]) > active or (enabled and (not allowed or (a and c))):
            continue
        yield {
            "on": [a, b, c],
            "enabled": enabled,
            "odd": sum([a, b, c]) % 2 == 1,
            "allowed": allowed,
            "same": a == b,
        }


def optional_switch(count_on: int) -> Iterator[dict[str, object]]:
    lit: bool
    permission: bool | None
    for permission, lit in product((None, False, True), (False, True)):
        if int(lit) <= count_on and not (permission and lit):
            yield {"permission": permission, "lit": lit}


def optional_globals(high: int) -> Iterator[dict[str, object]]:
    tuples: list[tuple[int | None, int | None]] = [(1, None), (None, 2), (1, 2), (1, 1)]
    domain: tuple[int | None, ...] = (None, *range(1, high + 1))

    def weak_eq(a: int | None, b: int | None) -> bool:
        return a is None or b is None or a == b

    x: tuple[int | None, ...]
    for x in product(domain, repeat=2):
        if not any(weak_eq(x[0], r[0]) and weak_eq(x[1], r[1]) for r in tuples):
            continue
        present: list[int] = [v for v in x if v is not None]
        if 2 in present and (1 not in present or present.index(2) < present.index(1)):
            continue
        counts: list[int] = [present.count(i) for i in range(1, high + 1)]
        idx: int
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


def logic_gates(required: int) -> Iterator[dict[str, object]]:
    bit: tuple[bool, ...]
    for bit in product((False, True), repeat=3):
        c: bool
        b: bool
        a: bool
        a, b, c = bit
        count: int = sum(bit)
        enable: bool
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


def optional_totals(low: int) -> Iterator[dict[str, object]]:
    b: int | None
    a: int | None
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


def night_guards(nights: int) -> Iterator[dict[str, object]]:
    last_night: tuple[int, ...]
    for last_night in product(range(nights + 3), repeat=2):
        if max(last_night) >= nights:
            yield {"last_night": last_night}


def optional_votes(voters: int, parity: bool) -> Iterator[dict[str, object]]:
    vote: tuple[bool | None, ...]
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


def light_parity(lights: int, must_be_odd: bool) -> Iterator[dict[str, object]]:
    light: tuple[bool, ...]
    for light in product((False, True), repeat=lights):
        odd: bool = sum(light) % 2 == 1
        if odd or not must_be_odd:
            yield {"light": light, "odd": odd, "even": not odd}


def glove_pairs(swap: bool) -> Iterator[dict[str, object]]:
    b: int | None
    a: int | None
    for a, b in product((None, 1, 2), repeat=2):
        if (a is None or b is None or a == b) == swap:
            yield {"glove": [a, b]}


def parcel_price(lightest: int, rejected: set[int]) -> Iterator[dict[str, object]]:
    weight: int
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


def parcel_quote(lightest: int, rejected: set[int]) -> Iterator[dict[str, object]]:
    weight: int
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


def parcel_rate(form: str) -> Iterator[dict[str, object]]:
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


def medium_parcel(form: int) -> Iterator[dict[str, object]]:
    # All forms say the same
    waived: bool
    weight: int
    for weight, waived in product(range(1, 6), (False, True)):
        medium: bool = 1 < weight <= 3
        if medium and waived:
            yield {"weight": weight, "waived": waived}


def insured_parcel(form: int, lightest: int, unsigned: bool) -> Iterator[dict[str, object]]:
    signed: bool
    insured: bool
    weight: int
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


def partial_lookup(price: list[int]) -> Iterator[dict[str, object]]:
    divisor: int
    item: int
    for item, divisor in product(range(len(price) + 2), range(3)):
        valid: bool = 1 <= item <= len(price)
        yield {
            "item": item,
            "divisor": divisor,
            "affordable": valid and price[item - 1] <= 2,
            "exact": valid and divisor > 0 and price[item - 1] % divisor == 0,
            "discounted": valid and divisor > 0 and price[item - 1] < 2 * divisor,
        }


def gecode_guess(secret: list[int], alternate: bool) -> Iterator[dict[str, object]]:
    guess: tuple[int, ...]
    for guess in product((0, 1), repeat=3):
        if len(set(guess)) == 1 or (alternate and any(a == b for a, b in pairwise(guess))):
            continue
        correct: int = sum(a == b for a, b in zip(guess, secret, strict=True))
        if correct in (1, 2):
            yield {"guess": guess, "bit": list(map(bool, guess)), "correct": correct}


def chuffed_pattern(greedy: bool) -> Iterator[dict[str, object]]:
    shift: tuple[int, ...]
    for shift in product((1, 2), repeat=3):
        if (2, 2) not in pairwise(shift):
            yield {"shift": shift}


def reused_cost(form: int, highest: int) -> Iterator[dict[str, object]]:
    solutions: set[tuple[int, bool, bool]] = set()
    cheap: bool
    limited: bool
    units: int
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
    total: int
    for total, limited, cheap in solutions:
        yield {"total": total, "limited": limited, "cheap": cheap}


def crate_order(lightest: int) -> Iterator[dict[str, object]]:
    flags: list[bool]
    weight: int
    for weight, *flags in product(range(lightest, 5), (False, True), (False, True), (False, True)):
        signed: bool
        insured: bool
        stacked: bool
        stacked, insured, signed = flags
        rule: bool = weight + abs(weight) + 1 > 3
        if (rule or not (stacked or insured)) and (signed or not rule):
            yield {"weight": weight, "stacked": stacked, "insured": insured, "signed": signed}


def shared_choice(parity: int) -> Iterator[dict[str, object]]:
    x: int
    y: bool
    for x, y in product(range(10, 13), (False, True)):
        if x % 2 == parity and y == (x in (10, 12)):
            yield {"use_choice": True, "selected": [x, y]}


def optional_branch(fallback: int) -> Iterator[dict[str, object]]:
    y: int | None
    z: int
    b: bool
    for y, z, b in product((None, 1, 2, 3), (1, 2), (False, True)):
        if z == (fallback if b else y):
            yield {"y": y, "z": z, "b": b}


def optional_division(high: int) -> Iterator[dict[str, object]]:
    divisor: int | None
    amount: int | None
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


def guarded_logic(limit: int) -> Iterator[dict[str, object]]:
    enabled: bool
    c: bool
    b: bool
    a: bool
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


def defined_price(special: bool) -> Iterator[dict[str, object]]:
    discounted: bool
    insured: bool
    weight: int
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
) -> Iterator[dict[str, object]]:
    room: tuple[int, ...]
    for room in product(*rooms):
        used: list[list[int]] = [[room[booking[p - 1] - 1] for p in people] for people in group]
        apart: list[bool] = [len(set(numbers)) == len(numbers) for numbers in used]
        separate: tuple[bool, ...]
        for separate in product((False, True), repeat=len(group)):
            if not any(s and not a for s, a in zip(separate, apart, strict=True)):
                yield {"room": room, "separate": separate}


# Named after its model, so it hides the builtin in this module.
def enumerate() -> Iterator[dict[str, object]]:
    a: int
    b: int
    c: int
    for a, b, c in product((1, 2, 3), repeat=3):
        if a < b or c == 1:
            yield {"x": [a, b, c]}


def second_guest() -> Iterator[dict[str, object]]:
    second: int
    for second in range(4):
        if any(first != second for first in (1, 2)):
            yield {"second": second}


def limited_price(rule_price: list[int], possible: set[int]) -> Iterator[dict[str, object]]:
    applies: tuple[bool, ...]
    for applies in product((False, True), repeat=2):
        price: int = next(p for p, a in zip(rule_price, (*applies, True), strict=True) if a)
        if price in possible:
            yield {"applies": applies, "price": price}


def repeated_rows(
    pair: list[list[int]], first_values: set[int], second_values: set[int]
) -> Iterator[dict[str, object]]:
    second: int
    first: int
    for first, second in product(first_values, second_values):
        if [first, second] in pair:
            yield {"first": first, "second": second}


def round_price(
    pack_price: int, most_packs: int, fee: int, total_first: bool, prices: set[int]
) -> Iterator[dict[str, object]]:
    price: int
    fast: bool
    packs: int
    for packs, fast, price in product(range(most_packs + 1), (False, True), prices):
        total: int = pack_price * packs + fee * fast
        yield {"packs": packs, "fast": fast, "total": total, "price": price, "same": price == total}
