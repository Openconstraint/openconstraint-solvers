"""Set variables, and models about sets."""

from collections.abc import Iterator, Sequence
from itertools import combinations, pairwise, permutations, product
from math import prod

from .common import subsets


def free_days(days: int, free: list[set[int]]) -> Iterator[dict[str, object]]:
    day: int
    for day in range(1, days + 1):
        if all(day in person for person in free):
            yield {"day": day}


def fruit_basket(
    kind: list[int], price: list[int], fruits: int, different: int, budget: int
) -> Iterator[dict[str, object]]:
    kind_of: dict[int, int] = dict(enumerate(kind, start=1))
    chosen: tuple[int, ...]
    for chosen in combinations(kind_of, fruits):
        kinds: set[int] = {kind_of[i] for i in chosen}
        cost: int = sum(price[i - 1] for i in chosen)
        if len(kinds) == different and cost <= budget:
            matching: set[int] = {i for i in kind_of if kind_of[i] in kinds}
            yield {"chosen": set(chosen), "kinds": kinds, "matching": matching, "cost": cost}


def shared_toys(children: int, toys: int) -> Iterator[dict[str, object]]:
    choice: tuple[set[int], ...]
    for choice in product(subsets(range(1, toys + 1)), repeat=children):
        taken: list[int] = [toy for chosen in choice for toy in chosen]
        pairs: list[tuple[set[int], set[int]]] = list(combinations(choice, 2))
        yield {
            "choice": choice,
            "no_toy_twice": len(set(taken)) == len(taken),
            "first_two_differ": not choice[0] & choice[1],
            "each_toy_once": sorted(taken) == list(range(1, toys + 1)),
            "one_in_common": all(len(a & b) <= 1 for a, b in pairs),
            "all_unlike": all(a != b for a, b in pairs),
            "all_alike": all(a == b for a, b in pairs),
        }


def course_plan(
    semesters: int, courses: int, order: list[int], rule: str
) -> Iterator[dict[str, object]]:
    def precede(plan: Sequence[set[int]], before: int, after: int) -> bool:
        """The first semester with only one of the two courses does not have the later one."""
        only: list[bool] = [
            before in taken for taken in plan if (before in taken) != (after in taken)
        ]
        return not only or only[0]

    plan: tuple[set[int], ...]
    for plan in product(subsets(range(1, courses + 1)), repeat=semesters):
        if rule == "sequence":
            start: list[int] = [
                next((i for i, taken in enumerate(plan) if course in taken), semesters)
                for course in range(1, courses + 1)
            ]
            right: bool = all(a < b or a == b == semesters for a, b in pairwise(start))
        else:
            pairs: Iterator[tuple[int, int]] = pairwise(order if rule == "chain" else order[:2])
            right = all(precede(plan, a, b) for a, b in pairs)
        if right:
            yield {"plan": plan}


def book_club(
    first_reader: int, last_reader: int, first_book: int, last_book: int, high: int
) -> Iterator[dict[str, object]]:
    books: range
    people: range
    people, books = range(first_reader, last_reader + 1), range(first_book, last_book + 1)
    reads: tuple[set[int], ...]
    for reads in product(subsets(range(first_book, high + 1)), repeat=len(people)):
        by_reader: set[tuple[int, int]] = {
            (p, b) for p, chosen in zip(people, reads, strict=True) for b in chosen
        }
        readers: tuple[set[int], ...]
        for readers in product(subsets(people), repeat=len(books)):
            by_book: set[tuple[int, int]] = {
                (p, b) for b, chosen in zip(books, readers, strict=True) for p in chosen
            }
            yield {"reads": reads, "readers": readers, "agree": by_reader == by_book}


def toy_boxes(boxes: int, low: int, high: int) -> Iterator[dict[str, object]]:
    choices: list[set[int]] = subsets(range(low, high + 1))
    box: tuple[set[int], ...]
    for box in product(choices, repeat=boxes):
        toy: int
        wanted: set[int]
        for wanted, toy in product(choices, range(low - 1, high + 1)):
            yield {
                "box": box,
                "wanted": wanted,
                "toy": toy,
                "has_box": wanted in box,
                "has_toy": toy in wanted,
            }


def mailing_list(
    first: int, last: int, low: int, high: int, last_club: int
) -> Iterator[dict[str, object]]:
    everybody: range = range(first, last + 1)
    club: tuple[int, ...]
    for club in product(range(low, high + 1), repeat=len(everybody)):
        people: set[int]
        for people in subsets(everybody):
            clubs: set[int]
            for clubs in subsets(range(low, last_club + 1)):
                yield {
                    "club": club,
                    "people": people,
                    "clubs": clubs,
                    "their_clubs": {club[person - first] for person in people},
                    "members": {person for person in everybody if club[person - first] in clubs},
                }


def club_lists(first: int, last: int, low: int, high: int) -> Iterator[dict[str, object]]:
    everybody: range = range(first, last + 1)
    club: tuple[int, ...]
    for club in product(range(low, high + 1), repeat=len(everybody)):
        clubs: set[int]
        people: set[int]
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
) -> Iterator[dict[str, object]]:
    totals: list[int] = [sum(price[place - 1] for place in places) for places in package]
    chosen: set[int]
    choice: int
    for choice, chosen in product(range(len(package) + 2), subsets(set(item))):
        sum_chosen: int = sum(p for i, p in zip(item, price, strict=True) if i in chosen)
        total: int
        package_price: int
        for package_price, total in product(range(low, high + 1), repeat=2):
            yield {
                "choice": choice,
                "chosen": chosen,
                "package_price": package_price,
                "total": total,
                "right_price": 1 <= choice <= len(package) and totals[choice - 1] == package_price,
                "right_total": sum_chosen == total,
            }


def team_skills(people: int, skills: int) -> Iterator[dict[str, object]]:
    skill: tuple[set[int], ...]
    for skill in product(subsets(range(1, skills + 1)), repeat=people):
        yield {
            "skill": skill,
            "somebody": set.union(*skill),
            "everybody": set.intersection(*skill),
            "numbers": {len(known) for known in skill},
            "all_known": len(set.union(*skill)) == skills,
        }


def memberships(people: int) -> Iterator[dict[str, object]]:
    b: set[int]
    a: set[int]
    for a, b in product(subsets(range(1, people + 1)), repeat=2):
        yield {
            "group": [a, b],
            "either": a | b,
            "both": a & b,
            "left": a - b,
            "exclusive": a ^ b,
            "contained": a <= b,
        }


def reified_sets(items: int, check_partition: bool) -> Iterator[dict[str, object]]:
    universe: set[int] = set(range(1, items + 1))
    choices: list[set[int]] = subsets(universe)
    second: set[int]
    first: set[int]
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


def gecode_shifts(days: int, consecutive: bool) -> Iterator[dict[str, object]]:
    second: set[int]
    first: set[int]
    for first, second in product(subsets(range(1, days + 1)), repeat=2):
        if first and second and max(first) >= min(second):
            continue
        hull: set[int] = set(range(min(first), max(first) + 1)) if first else set()
        if not consecutive or first == hull:
            yield {"shift": [first, second], "worked": first | second, "span_days": hull}


def gecode_pairs(people: int) -> Iterator[dict[str, object]]:
    second: tuple[int, int]
    first: tuple[int, int]
    for first, second in permutations(combinations(range(1, people + 1), 2), 2):
        yield {"team": [set(first), set(second)], "first_pair": first}


def gecode_selection(groups: list[set[int]], rule: str) -> Iterator[dict[str, object]]:
    selected: set[int]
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


def filtered_items(price: list[int]) -> Iterator[dict[str, object]]:
    chosen: set[int]
    for chosen in subsets(range(1, len(price) + 1)):
        prices: list[int] = [price[i - 1] for i in chosen]
        yield {
            "chosen": chosen,
            "total": sum(prices),
            "scaled": prod(prices),
            "positive": all(p > 0 for p in prices),
            "free": 0 in prices,
        }


def repeated_sets(use_union: bool, shared: int, size: int) -> Iterator[dict[str, object]]:
    # Both t union t and t intersect t equal t.
    s: set[int]
    t: set[int]
    for s, t in product(subsets((1, 2)), repeat=2):
        if len(t & s) == shared and len(t) == size:
            yield {"s": s, "t": t}


def optional_groups(people: int) -> Iterator[dict[str, object]]:
    choices: list[set[int] | None] = [None, *subsets(range(1, people + 1))]
    b: set[int] | None
    a: set[int] | None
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


def set_extremes(choices: set[int]) -> Iterator[dict[str, object]]:
    chosen: set[int]
    for chosen in subsets(choices):
        if chosen:
            yield {"chosen": chosen, "first": min(chosen), "last": max(chosen), "size": len(chosen)}


def pairs() -> Iterator[dict[str, object]]:
    s: tuple[int, int]
    for s in combinations((1, 2, 3), 2):
        yield {"s": set(s)}


def chosen_member(numbers: set[int], members: set[int]) -> Iterator[dict[str, object]]:
    group: set[int]
    chosen: int
    for group in subsets(members):
        for chosen in numbers & group:
            yield {"chosen": chosen, "group": group}


def free_members(people: int) -> Iterator[dict[str, object]]:
    members: set[int]
    for members in subsets(range(1, people + 1)):
        leader: int
        for leader in members:
            yield {"leader": leader, "members": members}


def group_rights(rights: int) -> Iterator[dict[str, object]]:
    guests: set[int]
    editors: set[int]
    admins: set[int]
    for admins, editors, guests in product(subsets(range(1, rights + 1)), repeat=3):
        if guests <= admins:
            yield {
                "admins": admins,
                "editors": editors,
                "guests": guests,
                "enough": guests <= editors,
            }


def earlier_team(people: int, strict: bool, known: set[int]) -> Iterator[dict[str, object]]:
    second: set[int]
    first: set[int]
    for first, second in product(subsets(range(1, people + 1)), repeat=2):
        if known <= first and (sorted(first) < sorted(second) or (first == second and not strict)):
            yield {"first": first, "second": second}
