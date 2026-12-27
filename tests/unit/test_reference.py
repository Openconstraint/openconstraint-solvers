"""Checks the brute force that the conformance tests rely on."""

from collections.abc import Iterator, Mapping
from itertools import product
from pathlib import Path

import brute_force
import checkers
import pytest
from brute_force.arithmetic import trunc_div_mod

CONFORMANCE: Path = Path(__file__).parents[1] / "conformance"

# Numbers that we know from elsewhere, or confirmed separately when the models were added.
COUNTS: dict[str, int] = {
    "access_cards/doors.json": 6,  # two doors and three distinct pairs, despite overlapping rows
    "all_interval_series/six.json": 24,
    "badge_grid/equal_rows.json": 4,
    "badge_numbers/duplicate.json": 6,
    "balanced_grid/3x3.json": 8,
    "box_clearance/solid.json": 27,
    "bulk_order/alternatives.json": 3,
    "chuffed_pattern/minimal.json": 5,
    "chuffed_powers/base_one.json": 3,
    "chuffed_powers/base_zero.json": 3,
    "chuffed_powers/between_unsat.json": 0,
    "chuffed_powers/fixed_base.json": 2,
    "chuffed_powers/large_bound.json": 74,
    "chuffed_powers/tight_value.json": 7,
    "chuffed_powers/wide_value.json": 1,
    "chuffed_powers/wrapped_bound.json": 73,
    "chuffed_priority/three.json": 8,
    "chuffed_tree/equal_costs.json": 3,  # the cheapest edge and two of three equal ones
    "chuffed_tree/one_node.json": 1,
    "chuffed_tree/triangle.json": 1,
    "club_quorum/majority.json": 4,
    "code_pair/rejected.json": 1,
    "colour_cycle/three.json": 3,
    "concert_program/two_acts_in_five_slots.json": 18,
    "crate_order/signed.json": 22,  # 5 light crates * 2, 3 heavy ones * 4
    "defined_price/every_weight.json": 24,
    "defined_price/special.json": 6,
    "delivery_flow/three_units.json": 7,
    "domino_packing/two_on_4x2.json": 11,
    "filtered_items/zero.json": 8,
    "float_distance/signed.json": 9,
    "float_hint/partial.json": 3,
    "float_lookup/halves.json": 32,
    "float_observations/halves.json": 9,
    "float_ranking/two_scores.json": 9,
    "float_trend/half_units.json": 9,
    "free_days/three_people.json": 1,
    "free_days/two_people.json": 2,
    "fruit_basket/two_kinds.json": 5,
    "gecode_assignment/two.json": 3,
    "gecode_defaults/halves.json": 3,
    "gecode_factors/multiples.json": 17,
    "gecode_guess/alternating.json": 2,
    "gecode_jobs/optional.json": 11,
    "gecode_large_loads/at_most.json": 4,  # one answer for each choice of the two items
    "gecode_large_loads/below.json": 4,
    "gecode_large_loads/cancelled.json": 32,
    "gecode_large_loads/largest.json": 2,
    "gecode_large_loads/lowest.json": 2,
    "gecode_large_loads/one_float.json": 8,
    "gecode_large_loads/opposite_loads.json": 4,
    "gecode_large_loads/small_loads.json": 16,
    "gecode_pairs/three.json": 6,
    "gecode_ranking/ties.json": 18,  # eight ways per tie and two unequal scores
    "gecode_rectangles/flexible.json": 11,
    "gecode_roots/square.json": 10,
    "gecode_selection/partition.json": 5,
    "gecode_shifts/gaps.json": 20,
    "gecode_sites/limits.json": 8,
    "gecode_spacing/staggered.json": 12,
    "gecode_tour/legs.json": 2,
    "glove_pairs/different.json": 2,
    "glove_pairs/fitting.json": 7,
    "grid_lookup/repeated.json": 6,
    "guarded_logic/signed.json": 11,
    "guest_numbers/tables.json": 15,  # partitions of four guests
    "insured_parcel/guarded.json": 16,
    "insured_parcel/heavy_unsat.json": 0,
    "island_bridges/no_circle.json": 17,  # 8 edgeless, 6 with one edge, 3 with two
    "knight_moves/two_on_3x3.json": 16,
    "lamp_rows/two.json": 1,  # only the first lamp of each row
    "lift_stops/long_stops.json": 6,
    "lift_stops/negative.json": 7,
    "lift_stops/with_rest.json": 4,
    "light_parity/none.json": 1,
    "light_parity/one_on.json": 1,
    "light_parity/three.json": 8,
    "load_alarm/at_most_other.json": 9,  # one alarm for each pair of loads
    "load_alarm/below_other.json": 9,
    "load_alarm/below_other_if_on.json": 12,  # 9 with the alarm off, 3 with it on
    "load_alarm/first_at_most.json": 9,
    "load_alarm/first_below.json": 9,
    "load_alarm/total_at_most.json": 9,
    "load_alarm/total_below.json": 9,
    "load_order/two.json": 9,  # one answer for each pair of loads
    "logic_gates/enabled.json": 1,
    "long_jump/negative.json": 8,
    "machine_assignment/five_jobs.json": 5,
    "magic_square/order_3.json": 8,
    "medium_parcel/numbers.json": 2,
    "memberships/two.json": 16,
    "nonogram/diamond.json": 1,
    "nurse_rostering/five_days.json": 20,
    "optional_branch/default.json": 6,
    "optional_division/missing.json": 18,
    "optional_globals/small.json": 10,
    "optional_groups/singleton.json": 9,
    "optional_switch/permission.json": 5,
    "optional_totals/different.json": 6,
    "optional_trip/two_towns.json": 2,
    "optional_votes/abstentions.json": 9,
    "parcel_loads/four_in_three_bins.json": 14,
    "parcel_quote/all_rules.json": 8,
    "partial_lookup/outside.json": 12,
    "phone_lines/spanning.json": 3,
    "powers/fixed_exponent.json": 3,
    "powers/fixed_exponent_unsat.json": 0,
    "powers/many_exponents.json": 1,
    "powers/positive.json": 9,
    "powers/signed.json": 20,
    "price_alerts/above.json": 9,  # one alert for each pair of counts
    "price_alerts/above_rounded.json": 9,
    "price_alerts/at_most.json": 9,
    "price_alerts/below.json": 9,
    "price_cap/capped.json": 7,
    "price_cap/loose.json": 3,
    "price_cap/signed.json": 7,
    "prize_tour/four_nodes.json": 13,
    "quotient/mixed_div.json": 28,
    "quotient/negative_mod.json": 6,
    "race_order/four_runners.json": 9,
    "reified_nvalue/three_items.json": 16,
    "reified_pack/two_bins.json": 3,
    "reified_sets/basic.json": 16,
    "reified_sets/partition.json": 16,
    "repair_schedule/short_or_long.json": 16,
    "repeated_sets/intersect_unsat.json": 0,
    "repeated_sets/singleton.json": 4,
    "repeated_sets/union_unsat.json": 0,
    "reused_cost/cost.json": 3,  # 3, 4 or 5 units
    "reused_cost/low_unsat.json": 0,
    "reused_cost/price.json": 3,  # limited implies cheap
    "reused_cost/share.json": 3,  # 12, 6 or 4
    "reused_inverse/required.json": 2,  # 1 is second, so 2 and 3 can swap places
    "reused_pair/array.json": 2,
    "reused_pair/array_exact.json": 1,
    "reused_pair/tuple.json": 2,
    "reused_pair/tuple_exact.json": 1,
    "round_trip/circuit.json": 6,  # fix one town, permute the other three
    "score_ranking/around_zero.json": 19,
    "score_ranking/fixed_lowest.json": 2,
    "send_more_money/base_10.json": 1,
    "separate_rooms/nobody.json": 8,
    "separate_rooms/one_group.json": 25,
    "separate_rooms/shared_booking.json": 4,
    "separate_rooms/two_groups.json": 26,
    "set_extremes/signed.json": 7,
    "shared_choice/even.json": 2,
    "shared_choice/odd.json": 1,
    "shift_pattern/three_of_six_days.json": 14,
    "signed_product/negative.json": 4,
    "sparse_search/gaps.json": 6,
    "stable_marriage/ten_matchings.json": 10,
    "stable_marriage/three_couples.json": 1,
    "sudoku/diagonal_clues.json": 2,
    "sudoku/first_row.json": 12,
    "switches/truth_table.json": 13,  # eight disabled, five enabled
    "tariff/gap.json": 4,
    "team_partition/five_in_three.json": 25,  # Stirling numbers of the second kind
    "team_partition/four_in_two.json": 7,
    "team_skills/no_skills.json": 1,
    "ticket_numbers/closed.json": 8,
    "van_loads/zero_based.json": 4,
    "whole_price/exact.json": 5,
    "whole_price/huge_bounds.json": 4,
    "whole_price/negative.json": 3,
    "whole_price/positive.json": 3,
    "word_order/prefix.json": 1,
}


def texts(*solutions: Mapping[str, object]) -> set[str]:
    return set(map(brute_force.normalize_solution, solutions))


@pytest.mark.parametrize("case", brute_force.CASES)
def test_solutions(case: str) -> None:
    """solutions() itself fails if it finds one twice."""
    unsatisfiable: bool = case.endswith("_unsat.json") or case == "pigeonhole"
    assert (not brute_force.find_solutions_by_brute_force(case)) == unsatisfiable


def test_a_solution_found_twice_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A set would hide this mistake of the brute force."""

    def twice() -> Iterator[dict[str, object]]:
        yield {"x": 1}
        yield {"x": 1}

    monkeypatch.setitem(brute_force.FUNCTIONS, "twice", twice)
    with pytest.raises(ValueError, match="twice"):
        brute_force.find_solutions_by_brute_force("twice")


@pytest.mark.parametrize("case", COUNTS)
def test_known_count(case: str) -> None:
    assert len(brute_force.find_solutions_by_brute_force(case)) == COUNTS[case]


# No solver confirms the next five sets, so they are stated here.


def test_code_pair_rejected() -> None:
    only: dict[str, object] = {"digit": [2, 1], "opens": False, "cost": 0}
    assert brute_force.find_solutions_by_brute_force("code_pair/rejected.json") == texts(only)


def test_last_shift_pattern() -> None:
    """Three days that end in shift 2."""
    shifts: list[list[int]] = [[1, 1, 2], [1, 2, 2], [2, 1, 2], [2, 2, 2]]
    expected: set[str] = texts(*({"shift": s, "pay": 3, "accepted": True} for s in shifts))
    assert brute_force.find_solutions_by_brute_force("last_shift/pattern.json") == expected


def test_marked_columns_one_column() -> None:
    """The grid is fixed and its first row has no mark, so it is in neither order."""
    only: dict[str, object] = {"grid": [[0], [1]], "upward": False, "downward": False}
    assert brute_force.find_solutions_by_brute_force("marked_columns/one_column.json") == texts(
        only
    )


def test_seat_swap_outside() -> None:
    """All seatings of two people on seats 0 to 2. Only two are in pairs."""
    expected: set[str] = texts(
        *(
            {"seat": list(seat), "in_pairs": seat in ((1, 2), (2, 1))}
            for seat in product(range(3), repeat=2)
        )
    )
    assert len(expected) == 9
    assert brute_force.find_solutions_by_brute_force("seat_swap/outside.json") == expected


def test_island_bridges_no_circle() -> None:
    """Any bridges except all three, which make a circle, each with both its islands."""
    ends: list[tuple[int, int]] = [(0, 1), (1, 2), (2, 0)]
    expected: set[str] = texts(
        *(
            {"island": list(island), "bridge": list(bridge)}
            for island in product((False, True), repeat=3)
            for bridge in product((False, True), repeat=3)
            if not all(bridge)
            and all(
                island[a] and island[b] for (a, b), used in zip(ends, bridge, strict=True) if used
            )
        )
    )
    assert len(expected) == 8 + 3 * 2 + 3
    assert brute_force.find_solutions_by_brute_force("island_bridges/no_circle.json") == expected


def test_division() -> None:
    """MiniZinc rounds division and remainder towards zero."""
    assert trunc_div_mod(-7, 3) == (-2, -1)
    assert trunc_div_mod(-5, 3) == (-1, -2)
    assert trunc_div_mod(5, -3) == (-1, 2)
    assert trunc_div_mod(-5, -3) == (1, -2)
    assert trunc_div_mod(0, -3) == (0, 0)
    negative: list[tuple[int, int, int]] = [(-7, -2, -1), (-6, -2, 0), (-5, -1, -2)]
    expected: set[str] = texts(*({"x": x, "quotient": q, "remainder": r} for x, q, r in negative))
    assert brute_force.find_solutions_by_brute_force("division") == expected
    assert len(brute_force.find_solutions_by_brute_force("division_mixed")) == 28


def test_cumulative() -> None:
    """B = 1 would need 4 of the 2 units in tasks 1 and 4."""
    assert brute_force.find_solutions_by_brute_force("cumulative01") == texts({"B": 0})


def test_every_model_belongs_to_a_test() -> None:
    """A model whose function or case is missing would otherwise not be tested at all."""
    cases: set[str] = {case.partition("/")[0] for case in [*brute_force.CASES, *checkers.OPTIMA]}
    sources: str = "".join(path.read_text() for path in CONFORMANCE.glob("test_*.py"))
    models: set[str] = {path.name for path in brute_force.MODELS.iterdir()}
    assert sorted(model for model in models - cases if f'"{model}/' not in sources) == []


def test_equal_sets_have_one_text_but_true_is_not_1() -> None:
    assert brute_force.normalize_solution({"b": {3, 1}, "a": 1}) == '{"a": 1, "b": {"set": [1, 3]}}'
    assert brute_force.normalize_solution({"a": True}) != brute_force.normalize_solution({"a": 1})


def test_float_noise_on_quarter_units() -> None:
    expected: str = brute_force.normalize_solution({"loose": 1.75})
    assert brute_force.normalize_solution({"loose": 1.7500000000000002}) == expected
    assert brute_force.normalize_solution({"loose": 1.76}) != expected


def test_negative_zero_is_zero() -> None:
    """HiGHS and Gecode can print -0.0."""
    assert brute_force.normalize_solution({"loose": -0.0}) == brute_force.normalize_solution(
        {"loose": 0.0}
    )


def test_search_strategy_reference() -> None:
    assert len(brute_force.find_solutions_by_brute_force("search_strategy")) == 10
