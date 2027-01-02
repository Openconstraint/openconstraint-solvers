"""Paths, tours, trees and flows."""

from collections.abc import Iterable, Iterator, Sequence
from itertools import combinations, pairwise, permutations, product

from .common import subsets


def knight_moves(columns: int, rows: int, moves: int) -> Iterator[dict[str, object]]:
    squares: Iterator[tuple[int, int]] = product(range(1, columns + 1), range(1, rows + 1))
    path: tuple[tuple[int, int], ...]
    for path in product(squares, repeat=moves + 1):
        jumps: bool = all((a - c) ** 2 + (b - d) ** 2 == 5 for (a, b), (c, d) in pairwise(path))
        if jumps and path[0] != path[-1]:
            yield {"x": [x for x, _ in path], "y": [y for _, y in path]}


def prize_tour(
    time: list[int], points: list[int], time_limit: int, least_points: int
) -> Iterator[dict[str, object]]:
    nodes: range = range(1, len(time) + 1)
    successor: tuple[int, ...]
    for successor in product(nodes, repeat=len(time)):
        node: int
        visited: set[int]
        visited, node = set(), 1
        while node not in visited:
            visited.add(node)
            node = successor[node - 1]
        # A tour must return to node 1 and go somewhere else. All other nodes stay out of it.
        if node != 1 or len(visited) == 1:
            continue
        if any(successor[i - 1] != i for i in nodes if i not in visited):
            continue
        time_spent: int = sum(time[i - 1] for i in visited)
        prize: int = sum(points[i - 1] for i in visited)
        if time_spent <= time_limit and prize >= least_points:
            yield {
                "successor": successor,
                "visited": visited,
                "time_spent": time_spent,
                "prize": prize,
            }


def delivery_flow(
    arcs: list[list[int]], balance: list[int], unit_cost: list[int], capacity: int, budget: int
) -> Iterator[dict[str, object]]:
    flow: tuple[int, ...]
    for flow in product(range(capacity + 1), repeat=len(arcs)):
        net: list[int] = [0] * len(balance)
        target: int
        source: int
        units: int
        for (source, target), units in zip(arcs, flow, strict=True):
            net[source - 1] += units
            net[target - 1] -= units
        cost: int = sum(units * price for units, price in zip(flow, unit_cost, strict=True))
        if net == balance and cost <= budget:
            yield {"flow": flow, "cost": cost, "peak": max(flow)}


def round_trips(first: int, last: int) -> Iterator[dict[int, int]]:
    """The next town of each town in a round trip through at least two of them, or through none."""
    towns: range = range(first, last + 1)
    yield {}
    size: int
    for size in range(2, len(towns) + 1):
        others: list[int]
        start: int
        for start, *others in combinations(towns, size):
            order: tuple[int, ...]
            for order in permutations(others):
                yield dict(pairwise((start, *order, start)))


def round_trip(
    first: int, last: int, low: int, high: int, all_towns: bool
) -> Iterator[dict[str, object]]:
    towns: range = range(first, last + 1)
    trip: dict[int, int]
    for trip in round_trips(first, last):
        next_town: list[int] = [trip.get(town, town) for town in towns]
        in_range: bool = low <= min(next_town) and max(next_town) <= high
        if in_range and (len(trip) == len(towns) or not all_towns):
            yield {"next_town": next_town}


def optional_trip(first: int, last: int, high: int) -> Iterator[dict[str, object]]:
    trip: dict[int, int]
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
) -> Iterator[dict[str, object]]:
    def drive(visited: list[int], used: set[int]) -> Iterator[tuple[list[int], set[int]]]:
        yield visited, used
        b: int
        a: int
        road: int
        for road, (a, b) in enumerate(zip(from_town, to_town, strict=True)):
            there: int
            here: int
            for here, there in [(a, b)] if one_way else [(a, b), (b, a)]:
                if here == visited[-1] and there not in visited:
                    yield from drive([*visited, there], used | {road})

    start: int
    for start in range(first, last + 1):
        used: set[int]
        visited: list[int]
        for visited, used in drive([start], set()):
            yield {
                "start": start,
                "finish": visited[-1],
                "visited": [town in visited for town in range(first, last + 1)],
                "used": [road in used for road in range(len(distance))],
                "total": sum(distance[road] for road in used),
            }


type Edge = tuple[int, int]


def subgraphs(nodes: Iterable[int], edges: Sequence[Edge]) -> Iterator[tuple[set[int], set[int]]]:
    """All ways to choose nodes and edges, so that the ends of every edge are chosen too."""
    chosen: set[int]
    for chosen in subsets(nodes):
        inside: list[int] = [i for i, edge in enumerate(edges) if chosen.issuperset(edge)]
        used: set[int]
        for used in subsets(inside):
            yield chosen, used


def reached(root: int, edges: Iterable[Edge]) -> set[int]:
    """All nodes on a way from the root."""
    new: set[int]
    found: set[int]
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
) -> Iterator[dict[str, object]]:
    houses: range = range(first, last + 1)
    pipes: list[tuple[int, int]] = list(zip(from_house, to_house, strict=True))
    used: set[int]
    on_net: set[int]
    for on_net, used in subgraphs(houses, pipes):
        ways: list[tuple[int, int]] = [pipes[i] for i in used]
        source: int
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
) -> Iterator[dict[str, object]]:
    islands: range = range(first, last + 1)
    bridges: list[tuple[int, int]] = list(zip(from_island, to_island, strict=True))
    used: set[int]
    chosen: set[int]
    for chosen, used in subgraphs(islands, bridges):
        ways: list[tuple[int, int]] = [bridges[i] for i in used]
        if rule == "connected":
            right: bool = any(reached(i, both_ways(ways)) == chosen for i in chosen)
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
    used: set[int]
    chosen: set[int]
    for chosen, used in subgraphs(range(1, villages + 1), lines):
        if len(used) == len(chosen) - 1 and (len(chosen) == villages or not all_villages):
            ways: list[tuple[int, int]] = [lines[i] for i in used]
            ways = ways if one_way else both_ways(ways)
            starts: set[int] = {village for village in chosen if reached(village, ways) == chosen}
            if starts:
                yield chosen, used, starts


def power_lines(
    villages: int,
    from_village: list[int],
    to_village: list[int],
    cable: list[int],
    all_villages: bool,
    with_sizes: bool,
) -> Iterator[dict[str, object]]:
    lines: list[tuple[int, int]] = list(zip(from_village, to_village, strict=True))
    stations: set[int]
    used: set[int]
    chosen: set[int]
    for chosen, used, stations in spanning(villages, lines, True, all_villages):
        station: int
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
) -> Iterator[dict[str, object]]:
    lines: list[tuple[int, int]] = list(zip(from_village, to_village, strict=True))
    used: set[int]
    chosen: set[int]
    _: set[int]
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
) -> Iterator[dict[str, object]]:
    flow: tuple[int, ...]
    for flow in product(range(low, high + 1), repeat=len(route)):
        sent: list[int] = [0] * len(balance)
        b: int
        a: int
        amount: int
        for (a, b), amount in zip(route, flow, strict=True):
            sent[a - 1] += amount
            sent[b - 1] -= amount
        costs: int = sum(p * amount for p, amount in zip(price, flow, strict=True))
        cost: int
        for cost in range(high_cost + 1):
            yield {
                "flow": flow,
                "cost": cost,
                "balanced": sent == balance,
                "right_cost": sent == balance and cost == costs,
            }


def gecode_sites(distances: list[list[int]], restricted: bool) -> Iterator[dict[str, object]]:
    c: int
    b: int
    a: int
    for a, b, c in product(range(3), repeat=3):
        if restricted and (distances[a][b] < 2 or b == c):
            continue
        yield {
            "site": [a + 1, b + 1, c + 1],
            "closest": min(distances[a][b], distances[b][c], distances[a][c]),
        }


def gecode_tour(price: list[list[int]], itemised: bool) -> Iterator[dict[str, object]]:
    successor: list[int]
    for successor in ([2, 3, 1], [3, 1, 2]):
        leg: list[int] = [price[i][j - 1] for i, j in enumerate(successor)]
        yield {"successor": successor, "leg": leg if itemised else [0, 0, 0], "total": sum(leg)}


def chuffed_tree(
    nodes: int, from_node: list[int], to_node: list[int], weight: list[int]
) -> Iterator[dict[str, object]]:
    trees: list[tuple[int, tuple[int, ...]]] = []
    chosen: tuple[int, ...]
    for chosen in combinations(range(len(weight)), nodes - 1):
        # Without a cycle, each edge joins two parts that were separate until then.
        part: list[int] = list(range(nodes + 1))
        edge: int
        for edge in chosen:
            old: int = part[from_node[edge]]
            new: int = part[to_node[edge]]
            if old == new:
                break
            part = [new if number == old else number for number in part]
        else:
            trees.append((sum(weight[edge] for edge in chosen), chosen))
    lowest: int = min((cost for cost, _ in trees), default=0)
    cost: int
    for cost, chosen in trees:
        if cost == lowest:
            edges: list[bool] = [edge in chosen for edge in range(len(weight))]
            yield {"node": [True] * nodes, "edge": edges, "total": cost}


def colour_cycle(size: int) -> Iterator[dict[str, object]]:
    colours: list[str] = ["red", "green", "blue"]
    if size == len(colours):
        start: int
        for start in range(size):
            yield {"colour": [{"e": name} for name in colours[start:] + colours[:start]]}


def mail_route(
    first_office: int,
    route: list[list[int]],
    surplus: list[int],
    price: list[int],
    priced: bool,
) -> Iterator[dict[str, object]]:
    bags: tuple[int, ...]
    for bags in product(range(3), repeat=len(route)):
        sent: list[int] = [
            sum(n * ((a == office) - (b == office)) for n, (a, b) in zip(bags, route, strict=True))
            for office in range(first_office, first_office + len(surplus))
        ]
        cost: int = sum(p * n for p, n in zip(price, bags, strict=True)) if priced else 0
        if sent == surplus and cost <= 6:
            yield {"bags": bags, "cost": cost}
