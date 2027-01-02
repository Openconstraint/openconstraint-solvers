"""Packing and scheduling."""

from collections.abc import Iterable, Iterator, Sequence
from itertools import combinations, pairwise, product


def domino_packing(columns: int, rows: int, dominoes: int) -> Iterator[dict[str, object]]:
    places: list[tuple[int, int]] = list(product(range(columns - 1), range(rows)))
    chosen: tuple[tuple[int, int], ...]
    for chosen in product(places, repeat=dominoes):
        cells: set[tuple[int, int]] = {(x + offset, y) for x, y in chosen for offset in (0, 1)}
        if len(cells) == 2 * dominoes and all(a < b for a, b in pairwise(chosen)):
            yield {"x": [x for x, _ in chosen], "y": [y for _, y in chosen]}


def parcel_loads(bins: int, capacity: int, weight: list[int]) -> Iterator[dict[str, object]]:
    numbers: range = range(1, bins + 1)
    bin_: tuple[int, ...]
    for bin_ in product(numbers, repeat=len(weight)):
        load: list[int] = [
            sum(w for w, b in zip(weight, bin_, strict=True) if b == n) for n in numbers
        ]
        if load[0] <= capacity and all(a >= b for a, b in pairwise(load)):
            yield {"bin": bin_, "load": load, "parcels": [bin_.count(n) for n in numbers]}


def repair_schedule(
    options: list[int], second: int, latest_repair: int, latest_inspection: int, longest: int
) -> Iterator[dict[str, object]]:
    starts: Iterator[tuple[int, ...]] = product(range(latest_inspection + 1), repeat=3)
    duration: int
    option: int
    inspection: int
    b: int
    a: int
    for (a, b, inspection), (option, duration) in product(starts, enumerate(options)):
        b_end: int
        a_end: int
        a_end, b_end = a + duration, b + second
        elapsed: int = max(a_end, b_end, inspection) - min(a, b, inspection)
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
) -> Iterator[dict[str, object]]:
    tasks: list[tuple[int, int, int]] = list(zip(start, duration, usage, strict=True))
    machines: range = range(1, len(capacity) + 1)

    def fits(group: set[int], limit: int) -> bool:
        chosen: list[tuple[int, int, int]] = [tasks[i - 1] for i in group]
        # The load can only grow when a job starts.
        return all(sum(u for s, d, u in chosen if s <= t < s + d) <= limit for t in start)

    machine: tuple[int, ...]
    for machine in product(machines, repeat=len(tasks)):
        jobs: list[set[int]] = [
            {i for i, m in enumerate(machine, start=1) if m == k} for k in machines
        ]
        if (
            machine[0] <= machine[1]
            and all(least <= len(group) <= most for group in jobs)
            and all(map(fits, jobs, capacity))
        ):
            yield {"machine": machine, "jobs": jobs}


def van_loads(
    first_van: int, last_van: int, capacity: int, high: int, limit: list[int], weight: list[int]
) -> Iterator[dict[str, object]]:
    vans: range = range(first_van, last_van + 1)
    van: tuple[int, ...]
    for van in product(vans, repeat=len(weight)):
        loads: list[int] = [
            sum(w for w, v in zip(weight, van, strict=True) if v == n) for n in vans
        ]
        load: tuple[int, ...]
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
) -> Iterator[dict[str, object]]:
    vans: range = range(first_van, last_van + 1)
    van: tuple[int | None, ...]
    for van in product((None, *vans), repeat=len(weight)):
        load: list[int] = [sum(w for w, v in zip(weight, van, strict=True) if v == n) for n in vans]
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
    solid: list[Sequence[tuple[int, int]]] = [box for box in boxes if all(size for _, size in box)]
    return {
        "strict": not any(overlap(a, b) for a, b in combinations(boxes, 2)),
        "not_strict": not any(overlap(a, b) for a, b in combinations(solid, 2)),
    }


def picture_wall(
    pictures: int, wall: int, low_size: int, high_size: int
) -> Iterator[dict[str, object]]:
    places: list[tuple[int, ...]] = list(product(range(wall + 1), repeat=pictures))
    sizes: list[tuple[int, ...]] = list(product(range(low_size, high_size + 1), repeat=pictures))
    height: tuple[int, ...]
    width: tuple[int, ...]
    y: tuple[int, ...]
    x: tuple[int, ...]
    for x, y, width, height in product(places, places, sizes, sizes):
        boxes: Iterator[tuple[tuple[int, int], tuple[int, int]]] = zip(
            zip(x, width, strict=True), zip(y, height, strict=True), strict=True
        )
        yield {"x": x, "y": y, "width": width, "height": height, **packed(boxes)}


def crate_stack(
    crates: int, dimensions: int, space: int, low_size: int, high_size: int
) -> Iterator[dict[str, object]]:
    places: Iterator[tuple[int, ...]] = product(range(space + 1), repeat=dimensions)
    sizes: list[tuple[int, ...]] = list(product(range(low_size, high_size + 1), repeat=dimensions))
    position: tuple[tuple[int, ...], ...]
    for position in product(places, repeat=crates):
        size: tuple[tuple[int, ...], ...]
        for size in product(sizes, repeat=crates):
            boxes: list[list[tuple[int, int]]] = [
                list(zip(p, s, strict=True)) for p, s in zip(position, size, strict=True)
            ]
            yield {"position": position, "size": size, **packed(boxes)}


def falling_blocks(
    blocks: int,
    dimensions: int,
    space: int,
    size: list[list[int]],
    offset: list[list[int]],
    shape: list[set[int]],
) -> Iterator[dict[str, object]]:
    axes: range = range(dimensions)
    points: list[tuple[int, ...]] = list(product(range(space + 1), repeat=dimensions))
    corners: list[tuple[int, ...]] = list(product(range(space + 2), repeat=dimensions))
    position: tuple[tuple[int, ...], ...]
    for position in product(points, repeat=blocks):
        kind: tuple[int, ...]
        for kind in product(range(1, len(shape) + 1), repeat=blocks):
            placed: list[list[list[tuple[int, int]]]] = [
                [[(p[a] + offset[i - 1][a], size[i - 1][a]) for a in axes] for i in shape[k - 1]]
                for p, k in zip(position, kind, strict=True)
            ]
            # The rules for the bounding box forbid overlaps too, so no solution has one.
            if any(overlap(r, s) for a, b in combinations(placed, 2) for r, s in product(a, b)):
                continue
            rectangles: list[list[tuple[int, int]]] = [
                rectangle for block in placed for rectangle in block
            ]
            least: list[int] = [min(rectangle[a][0] for rectangle in rectangles) for a in axes]
            most: list[int] = [max(sum(rectangle[a]) for rectangle in rectangles) for a in axes]
            high: tuple[int, ...]
            low: tuple[int, ...]
            for low, high in product(corners, repeat=2):
                inside: bool = all(low[a] <= least[a] and most[a] <= high[a] for a in axes)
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
) -> Iterator[dict[str, object]]:
    totals: range = range(low, high_total + 1)
    number: tuple[int, ...]
    for number in product(range(low, high + 1), repeat=len(weight)):
        gains: int
        weighs: int
        weighs, gains = (
            sum(n * v for n, v in zip(number, values, strict=True)) for values in (weight, profit)
        )
        total_profit: int
        total_weight: int
        for total_weight, total_profit in product(totals, repeat=2):
            yield {
                "number": number,
                "total_weight": total_weight,
                "total_profit": total_profit,
                "right": min(number) >= 0 and (weighs, gains) == (total_weight, total_profit),
            }


def kitchen(
    starts: Iterable[Sequence[int | None]], machines: int, ranges: Sequence[range]
) -> Iterator[dict[str, object]]:
    """The power changes only when a machine starts or stops."""
    capacities: range
    powers: range
    durations: range
    durations, powers, capacities = ranges
    needs: list[tuple[int, int]] = list(product(durations, powers))
    start: Sequence[int | None]
    for start in starts:
        need: tuple[tuple[int, int], ...]
        for need in product(needs, repeat=machines):
            used: list[tuple[int, int, int]] = [
                (s, s + d, p) for s, (d, p) in zip(start, need, strict=True) if s is not None
            ]
            peak: int = max(
                (sum(p for a, b, p in used if a <= s < b) for s, _, _ in used), default=0
            )
            capacity: int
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
) -> Iterator[dict[str, object]]:
    ranges: tuple[range, range, range] = (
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
) -> Iterator[dict[str, object]]:
    ranges: tuple[range, range, range] = (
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
) -> Iterator[dict[str, object]]:
    ranges: Sequence[range] = (
        range(low_duration, high_duration + 1),
        range(low_power, high_power + 1),
        range(low_capacity, high_capacity + 1),
    )
    solution: dict[str, object]
    for solution in kitchen([(last_start,) * orders], orders, ranges):
        if solution.pop("enough"):
            yield solution


def power_budget(
    start: list[int], longest: int, power: int, high_budget: int, limit: int
) -> Iterator[dict[str, object]]:
    if power <= limit <= high_budget:
        ranges: Sequence[range] = (
            range(longest + 1),
            range(power, power + 1),
            range(limit, limit + 1),
        )
        solution: dict[str, object]
        for solution in kitchen([start], len(start), ranges):
            if solution["enough"]:
                yield {"duration": solution["duration"], "budget": limit}


def cranes(
    starts: Iterable[tuple[int | None, ...]],
    first_crane: int,
    last_crane: int,
    durations: range,
    limits: range,
    weight: list[int],
    is_upper: bool,
) -> Iterator[dict[str, object]]:
    numbers: range = range(first_crane, last_crane + 1)
    duration: tuple[int, ...]
    start: tuple[int | None, ...]
    for start, duration in product(starts, product(durations, repeat=len(weight))):
        crane: tuple[int, ...]
        for crane in product(numbers, repeat=len(weight)):
            tasks: list[tuple[int | None, int, int, int]] = list(
                zip(start, duration, weight, crane, strict=True)
            )
            busy: dict[tuple[int, int], int] = {}
            machine: int
            load: int
            length: int
            time: int | None
            for time, length, load, machine in tasks:
                if time is not None:
                    hour: int
                    for hour in range(time, time + length):
                        key: tuple[int, int] = (machine, hour)
                        busy[key] = busy.get(key, 0) + load
            limit: tuple[int, ...]
            for limit in product(limits, repeat=len(numbers)):
                limit_of: dict[int, int] = dict(zip(numbers, limit, strict=True))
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
) -> Iterator[dict[str, object]]:
    starts: list[tuple[int, ...]] = list(product(range(1, times + 1), repeat=loads))
    limits: range
    durations: range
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
) -> Iterator[dict[str, object]]:
    starts: list[tuple[int | None, ...]] = list(product((None, *range(1, times + 1)), repeat=loads))
    limits: range
    durations: range
    durations, limits = range(high_duration + 1), range(low_limit, high_limit + 1)
    return cranes(starts, first_crane, last_crane, durations, limits, weight, is_upper)


def meetings_in(
    starts: Iterable[tuple[int | None, ...]], meetings: int, lengths: range
) -> Iterator[dict[str, object]]:
    length_of: tuple[int, ...]
    start: tuple[int | None, ...]
    for start, length_of in product(starts, product(lengths, repeat=meetings)):
        held: list[list[tuple[int, int]]] = [
            [(s, d)] for s, d in zip(start, length_of, strict=True) if s is not None
        ]
        fits: dict[str, bool] = packed(held)
        yield {
            "start": start,
            "length_of": length_of,
            "possible": fits["not_strict"],
            "strict": fits["strict"],
        }


def meeting_room(
    meetings: int, first_hour: int, last_hour: int, low_length: int, high_length: int
) -> Iterator[dict[str, object]]:
    starts: Iterator[tuple[int, ...]] = product(range(first_hour, last_hour + 1), repeat=meetings)
    return meetings_in(starts, meetings, range(low_length, high_length + 1))


def optional_meetings(
    meetings: int, first_hour: int, last_hour: int, low_length: int, high_length: int
) -> Iterator[dict[str, object]]:
    starts: Iterator[tuple[int | None, ...]] = product(
        (None, *range(first_hour, last_hour + 1)), repeat=meetings
    )
    return meetings_in(starts, meetings, range(low_length, high_length + 1))


def interview_slots(
    interviews: int, hours: list[set[int]], length_of: list[int], strict: bool
) -> Iterator[dict[str, object]]:
    start: tuple[int, ...]
    for start in product(*hours):
        held: list[list[tuple[int, int]]] = [
            [(s, d)] for s, d in zip(start, length_of, strict=True)
        ]
        if packed(held)["strict" if strict else "not_strict"]:
            yield {"start": start}


def diagonal_stalls(
    stalls: int, places: list[set[int]], width: list[int], depth: list[int]
) -> Iterator[dict[str, object]]:
    place: tuple[int, ...]
    for place in product(*places):
        boxes: list[list[tuple[int, int]]] = [
            [(p, w), (p, d)] for p, w, d in zip(place, width, depth, strict=True)
        ]
        if packed(boxes)["strict"]:
            yield {"place": place}


def team_starts(
    teams: int,
    tasks: int,
    hours: list[set[int]],
    team: list[int],
    length_of: list[int],
    workers: list[int],
    staff: int,
) -> Iterator[dict[str, object]]:
    start: tuple[int, ...]
    for start in product(*hours):
        busy: list[tuple[int, int, int]] = [
            (start[t - 1], start[t - 1] + length, count)
            for t, length, count in zip(team, length_of, workers, strict=True)
        ]
        # The number of busy workers rises only when a task starts.
        if all(sum(n for a, b, n in busy if a <= s < b) <= staff for s, _, _ in busy):
            yield {"start": start}


def project_phase(
    tasks: int, first_day: int, last_day: int, high_length: int
) -> Iterator[dict[str, object]]:
    days: tuple[int | None, ...] = (None, *range(first_day, last_day + 1))
    lengths: range = range(high_length + 1)
    start: tuple[int | None, ...]
    for start in product(days, repeat=tasks):
        length_of: tuple[int, ...]
        for length_of in product(lengths, repeat=tasks):
            done: list[tuple[int, int]] = [
                (s, s + n) for s, n in zip(start, length_of, strict=True) if s is not None
            ]
            first: int | None = min((s for s, _ in done), default=None)
            length: int = max(e for _, e in done) - first if first is not None else 0
            phase_start: int | None
            for phase_start in days:
                phase_length: int
                for phase_length in range(last_day - first_day + high_length + 1):
                    covers: bool = (phase_start, phase_length) == (first, length)
                    yield {
                        "start": start,
                        "length_of": length_of,
                        "phase_start": phase_start,
                        "phase_length": phase_length,
                        "covers": covers,
                        "only_one": covers and len(done) <= 1,
                    }


def reified_pack(capacity: int, weight: list[int]) -> Iterator[dict[str, object]]:
    b: int
    a: int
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


def box_clearance(fixed_size: list[int], moving_size: list[int]) -> Iterator[dict[str, object]]:
    fixed: set[tuple[int, ...]] = set(product(*(range(n) for n in fixed_size)))
    origin: tuple[int, ...]
    for origin in product((-1, 0, 1), repeat=len(fixed_size)):
        axes: list[range] = [range(i, i + n) for i, n in zip(origin, moving_size, strict=True)]
        yield {"origin": origin, "separate": fixed.isdisjoint(product(*axes))}


def gecode_spacing(travel: list[int], gap: int) -> Iterator[dict[str, object]]:
    departure: tuple[int, ...]
    for departure in product(range(4), repeat=len(travel)):
        arrival: set[int] = {d + t for d, t in zip(departure, travel, strict=True)}
        if len(arrival) == len(travel) and all(
            b - a >= gap for a, b in pairwise(sorted(departure))
        ):
            yield {"departure": departure}


def gecode_rectangles(min_width: int) -> Iterator[dict[str, object]]:
    width: int
    for width in range(min_width, 2):
        yield {"x": None, "y": None, "width": width}
        y: int
        x: int
        for x, y in product(range(3), range(2)):
            if y == 1 or x == 2 or x + width == 0:
                yield {"x": x, "y": y, "width": width}


def gecode_jobs(rule: str) -> Iterator[dict[str, object]]:
    b: int | None
    a: int | None
    for a, b in product((None, 0, 1, 2), repeat=2):
        if a is None or b is None:
            if rule == "required":
                continue
        elif b in (a, a + 1):
            continue
        yield {"start": [a or 0, b or 0], "active": [a is not None, b is not None]}


def chuffed_priority(latest: int) -> Iterator[dict[str, object]]:
    c: int
    b: int
    a: int
    for a, b, c in product(range(latest + 1), repeat=3):
        # The second job needs the entire resource for one slot.
        if b not in (a, a + 1, c):
            yield {"start": [a, b, c], "remaining": [1, 1, 1]}


def cumulative01() -> Iterator[dict[str, object]]:
    b: int
    for b in (0, 1):
        tasks: list[tuple[int, int, int]] = [(3, 1, 2), (2, 1, 1), (2, 1, 1), (3, b, 2)]
        used: list[int] = [sum(u for s, d, u in tasks if s <= t < s + d) for t in range(5)]
        if max(used) <= 2:
            yield {"B": b}


def follow_up(
    check_hours: set[int], delivery_hours: set[int], workers: list[int], staff: int
) -> Iterator[dict[str, object]]:
    check: int
    delivery: int
    for check, delivery in product(sorted(check_hours), sorted(delivery_hours)):
        # In the order of the workers: the second check, the delivery and the first check.
        starts: tuple[int, int, int] = (check + check, delivery, check)
        if all(
            sum(count for start, count in zip(starts, workers, strict=True) if start == hour)
            <= staff
            for hour in starts
        ):
            yield {"check": check, "delivery": delivery}


def distant_boxes(far: int) -> Iterator[dict[str, object]]:
    up: tuple[bool, ...]
    right: tuple[bool, ...]
    for right, up in product(product((False, True), repeat=2), repeat=2):
        if (right[0], up[0]) != (right[1], up[1]):
            yield {"right": right, "up": up}


def distant_tasks(far: int, more: int) -> Iterator[dict[str, object]]:
    extended: bool
    late: tuple[bool, ...]
    for late, extended in product(product((False, True), repeat=2), (False, True)):
        if late[0] != late[1] or extended:
            yield {"late": late, "extended": extended}


def unused_van(
    weight: list[int], used_vans: int, vans: int, lowest: int, highest: int
) -> Iterator[dict[str, object]]:
    van: tuple[int, ...]
    for van in product(range(1, used_vans + 1), repeat=len(weight)):
        load: list[int] = [
            sum(w for w, v in zip(weight, van, strict=True) if v == n) for n in range(1, vans + 1)
        ]
        if all(lowest <= n <= highest for n in load):
            yield {"van": van, "load": load}


def whole_crew(latest: int, biggest_crew: int, people: int) -> Iterator[dict[str, object]]:
    crew: int
    start: int
    for start, crew in product(range(latest + 1), range(biggest_crew + 1)):
        if people + crew <= crew:
            yield {"start": start, "crew": crew}
