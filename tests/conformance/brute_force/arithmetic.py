"""Integers, division, powers and floats."""

from collections.abc import Callable, Iterator
from fractions import Fraction
from itertools import permutations, product
from math import gcd
from operator import mul


def exact_multiple(factor: int, low: int, high: int) -> Iterator[dict[str, object]]:
    y: int
    x: int
    for x, y in product(range(low, high + 1), repeat=2):
        yield {"x": x, "y": y, "is_multiple": y == factor * x}


def unit_factor(fixed_factor: int, high: int) -> Iterator[dict[str, object]]:
    values: Iterator[tuple[int, int, bool]] = product(
        range(1, high + 1), range(1, 3 * high + 1), (False, True)
    )
    a: bool
    y: int
    x: int
    for x, y, a in values:
        if not a or y == fixed_factor * x:
            b: bool = y == (fixed_factor + 2) * x
            yield {"factor": fixed_factor, "x": x, "y": y, "a": a, "b": b}


def voucher_price(prices: set[int], heaviest: int) -> Iterator[dict[str, object]]:
    weight: int
    for weight in range(heaviest + 1):
        if weight + 1 in prices:
            yield {"price": weight + 1, "weight": weight}


def parts_order(target: int) -> Iterator[dict[str, object]]:
    units: tuple[int, ...]
    for units in product(range(-1, 2), repeat=3):
        c: int
        b: int
        a: int
        a, b, c = units
        balance: int = 2 * a - b + c
        contract: bool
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


def signed_product(bound: int) -> Iterator[dict[str, object]]:
    y: int
    x: int
    for x, y in product(range(-bound, bound + 1), repeat=2):
        larger: int
        smaller: int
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


def tariff(rule: str) -> Iterator[dict[str, object]]:
    prices: dict[str, list[int | None]] = {
        "continuous": [0, 2, 4, 5, 6],
        "gap": [0, 1, None, 4, 6],
        "relu": [0, 0, 2, 4, 6],
    }
    cents: int | None
    units: int
    for units, cents in enumerate(prices[rule]):
        if cents is not None:
            yield {"units": units, "cents": cents}


def bulk_order(quarters: int, budget: int) -> Iterator[dict[str, object]]:
    # Work in quarter kilograms and half units of money throughout the checks.
    bags: int
    for bags in range(4):
        remainder: int = quarters - 6 * bags
        if not 0 <= remainder <= 8 or 5 * bags + remainder > 2 * budget:
            continue
        small: bool = remainder <= 2
        express: bool
        for express in (False, True):
            if not express or small:
                yield {"bags": bags, "loose": remainder / 4, "express": express, "small": small}


def price_cap(
    low: int, high: int, min_total: int, rate: float, low_cost: float, high_cost: float
) -> Iterator[dict[str, object]]:
    values: range = range(low, high + 1)
    b: int
    a: int
    for a, b in product(values, repeat=2):
        total: int = a + b
        cost: float = rate * total + 0.0
        if total >= min_total and low_cost <= cost <= high_cost:
            yield {"a": a, "b": b, "cost": cost}


def whole_price(
    low: int, high: int, low_price: float, high_price: float
) -> Iterator[dict[str, object]]:
    units: int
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
) -> Iterator[dict[str, object]]:
    bases: range = range(low_base, high_base + 1)
    exponents: range = range(low_exp, high_exp + 1)
    exp: int
    base: int
    for base, exp in product(bases, exponents):
        if base == 0 and exp < 0:
            continue
        # 1 / base**-exp, rounded towards zero, is 0 except for 1 and -1.
        value: int = base ** abs(exp) if exp >= 0 or abs(base) == 1 else 0
        if low_value <= value <= high_value:
            yield {"base": base, "exp": exp, "value": value}


def trunc_div_mod(x: int, y: int) -> tuple[int, int]:
    """Integer division and remainder rounded towards zero, matching MiniZinc."""
    sign: int = -1 if (x < 0) ^ (y < 0) else 1
    quotient: int = sign * (abs(x) // abs(y))
    return quotient, x - y * quotient


def quotient(
    low_x: int, high_x: int, low_y: int, high_y: int, with_remainder: bool
) -> Iterator[dict[str, object]]:
    dividends: range = range(low_x, high_x + 1)
    divisors: list[int] = [y for y in range(low_y, high_y + 1) if y != 0]
    y: int
    x: int
    for x, y in product(dividends, divisors):
        q: int
        r: int
        q, r = trunc_div_mod(x, y)
        yield {"x": x, "y": y, "quotient": q, "remainder": r if with_remainder else 0}


def number_rules(
    first_values: set[int], second_values: set[int], rule: str
) -> Iterator[dict[str, object]]:
    rules: dict[str, Callable[[int, int], bool]] = {
        "absolute": lambda x, y: min(x, y) == 1 and abs(x) != x,
        "division": lambda x, y: x != 0 and y == 1,
        "power": lambda x, y: x**y == x,
        "count": lambda x, y: [x, y].count(0) == x,
        "maximum": lambda x, y: max(x, y) == 1,
        "element": lambda x, y: 1 <= x <= 4 and [3, -3, 0, 1][x - 1] <= y,
    }
    y: int
    x: int
    for x, y in product(first_values, second_values):
        if rules[rule](x, y):
            yield {"x": x, "y": y}


def fixed_switches(highest: int) -> Iterator[dict[str, object]]:
    y: int
    x: int
    for x, y in product(range(3), range(highest + 1)):
        a: int = int(x == -1)
        b: int = int(x < y)
        if a == int(y != 2) and b == x and b == int(y != b):
            yield {"x": x, "y": y, "a": a, "b": b}


def unbounded_balance(budget: int, low: int, high: int) -> Iterator[dict[str, object]]:
    spent: int
    for spent in range(low, high + 1):
        yield {"balance": budget - spent, "spent": spent}


def float_trend(high: int) -> Iterator[dict[str, object]]:
    values: range = range(high + 1)
    b: int
    a: int
    for a, b in product(values, repeat=2):
        yield {
            "units": [a, b],
            "non_decreasing": a <= b,
            "rising": a < b,
            "non_increasing": a >= b,
            "falling": a > b,
        }


def float_ranking(high: int) -> Iterator[dict[str, object]]:
    values: range = range(high + 1)
    b: int
    a: int
    for a, b in product(values, repeat=2):
        score: list[int] = [a, b]
        highest: int = score.index(max(score)) + 1
        lowest: int = score.index(min(score)) + 1
        order: list[int] = [i for _, i in sorted((v, i) for i, v in enumerate(score, start=1))]
        yield {"units": score, "highest": highest, "lowest": lowest, "order": order}


def float_lookup(high: int) -> Iterator[dict[str, object]]:
    pairs: list[tuple[int, ...]] = list(product(range(high + 1), repeat=2))
    a: tuple[int, ...]
    for a in pairs:
        b: tuple[int, ...]
        for b in pairs:
            idx: int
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


def search_strategy() -> Iterator[dict[str, object]]:
    x: tuple[int, ...]
    for x in product(range(-1, 3), repeat=3):
        if sum(x) == 1 and x[0] != x[1]:
            yield {
                "x": list(x),
                "b": [x[0] > 0, x[1] > 0],
                "s": [{1} if x[0] > 0 else {2}, {1} if x[1] > 0 else {2}],
            }


def sparse_search(choices: set[int], target: int) -> Iterator[dict[str, object]]:
    x: tuple[int, int, int]
    for x in permutations(choices, 3):
        if sum(x) == target:
            yield {"x": x}


def float_observations(samples: int) -> Iterator[dict[str, object]]:
    units: tuple[int | None, ...]
    for units in product((None, 1, 2), repeat=samples):
        present: list[int] = [v for v in units if v is not None]
        yield {
            "units": units,
            "lowest": units.index(min(present)) + 1 if present else None,
            "highest": units.index(max(present)) + 1 if present else None,
            "first_half": units.index(1) + 1 if 1 in units else None,
        }


def float_hint(hint: float) -> Iterator[dict[str, object]]:
    units: int
    for units in range(3):
        yield {"units": units, "x": units / 2, "y": (2 - units) / 2}


def gecode_factors(bound: int, multiple: bool) -> Iterator[dict[str, object]]:
    b: int
    a: int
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


def gecode_roots(degree: int) -> Iterator[dict[str, object]]:
    number: int
    for number in range(-9, 10):
        root: int
        for root in range(-4 if degree % 2 else 0, 5):
            if root**degree <= number < (root + 1) ** degree:
                yield {"number": number, "root": root}


def gecode_large_loads(
    load: list[float], limit: float, strict: bool
) -> Iterator[dict[str, object]]:
    # The loads are whole numbers, and Python's integers are exact, however large.
    taken: tuple[int, ...]
    for taken in product(range(2), repeat=len(load)):
        total: int = sum(map(mul, map(int, load), taken))
        yield {"taken": taken, "within": total < limit if strict else total <= limit}


def chuffed_powers(
    low_base: int,
    high_base: int,
    low_exp: int,
    high_exp: int,
    low_value: int,
    high_value: int,
) -> Iterator[dict[str, object]]:
    yield from powers(low_base, high_base, low_exp, high_exp, low_value, high_value)


def gecode_defaults(high: int) -> Iterator[dict[str, object]]:
    units: int
    for units in range(high + 1):
        yield {"units": units, "value": units / 2}


def gecode_assignment(target: int) -> Iterator[dict[str, object]]:
    digit: tuple[int, ...]
    for digit in product((0, 1), repeat=3):
        if sum(digit) == target:
            yield {"digit": digit}


def float_distance(bound: int) -> Iterator[dict[str, object]]:
    b: int
    a: int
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


def lift_stops(
    seconds: int, lowest: int, highest: int, least: int, with_rest: bool
) -> Iterator[dict[str, object]]:
    floor: int
    for floor in range(lowest, highest + 1):
        stops: int = abs(floor) - 1
        if stops == 0:
            continue
        wait: int = seconds // stops if stops > 0 else -(seconds // -stops)
        if wait >= least:
            yield {"floor": floor, "wait": wait, "rest": seconds - stops * wait if with_rest else 0}


def load_alarm(
    high: int, weight: list[float], limit: float, strict: bool, one_way: bool
) -> Iterator[dict[str, object]]:
    alarm: bool
    b: int
    a: int
    for a, b, alarm in product(range(high + 1), range(high + 1), (False, True)):
        total: float = (weight[0] * a + weight[1] * b) / 2
        met: bool = total < limit if strict else total <= limit
        if alarm == met or one_way and met:
            yield {"units": [a, b], "alarm": alarm}


def load_order(high: int) -> Iterator[dict[str, object]]:
    b: int
    a: int
    for a, b in product(range(high + 1), repeat=2):
        yield {"units": [a, b], "more": a > b, "at_most": a <= b}


def price_alerts(
    most: int, price: list[float], limit: float, rule: str
) -> Iterator[dict[str, object]]:
    # Exact decimals: Fraction(0.1) would be the binary number next to 0.1.
    exact: list[Fraction] = [Fraction(str(p)) for p in price]
    count: tuple[int, ...]
    for count in product(range(most + 1), repeat=len(price)):
        total: Fraction = sum(map(mul, exact, count), Fraction())
        beyond: Fraction = total - Fraction(str(limit))
        alert: bool = {"at most": beyond <= 0, "below": beyond < 0, "above": beyond > 0}[rule]
        yield {"count": count, "alert": alert}


def quotient_by(low_x: int, high_x: int, y: int) -> Iterator[dict[str, object]]:
    """As quotient, for a divisor that is not a variable."""
    solution: dict[str, object]
    for solution in quotient(low_x, high_x, y, y, with_remainder=True):
        del solution["y"]
        yield solution


def division() -> Iterator[dict[str, object]]:
    return quotient_by(-7, -5, 3)


def division_neg_divisor() -> Iterator[dict[str, object]]:
    return quotient_by(5, 7, -3)


def division_neg_var_divisor() -> Iterator[dict[str, object]]:
    return quotient(5, 7, -3, -1, with_remainder=True)


def division_var_divisor() -> Iterator[dict[str, object]]:
    return quotient(-7, -5, 2, 3, with_remainder=True)


def division_zero() -> Iterator[dict[str, object]]:
    return quotient_by(-4, 0, 3)


def division_zero_quotient() -> Iterator[dict[str, object]]:
    return quotient_by(-2, 0, 3)


def division_mixed() -> Iterator[dict[str, object]]:
    return quotient(-3, 3, -2, 2, with_remainder=True)


def annotation() -> Iterator[dict[str, object]]:
    x: tuple[int, ...]
    for x in product((0, 1), repeat=3):
        if sum(x) == 2:
            yield {"x": x}


def split() -> Iterator[dict[str, object]]:
    x: int
    y: int
    for x, y in permutations((-3, -2, -1), 2):
        yield {"x": x, "y": y}
