"""Checks the stored solutions that the conformance tests rely on."""

import pytest
import reference

# Numbers that we know from elsewhere, or confirmed separately when the models were added.
COUNTS = {
    "all_interval_series/six.json": 24,
    "balanced_grid/3x3.json": 8,
    "concert_program/two_acts_in_five_slots.json": 18,
    "delivery_flow/three_units.json": 7,
    "domino_packing/two_on_4x2.json": 11,
    "fruit_basket/two_kinds.json": 5,
    "knight_moves/two_on_3x3.json": 16,
    "machine_assignment/five_jobs.json": 5,
    "magic_square/order_3.json": 8,
    "nonogram/diamond.json": 1,
    "nurse_rostering/five_days.json": 20,
    "parcel_loads/four_in_three_bins.json": 14,
    "prize_tour/four_nodes.json": 13,
    "race_order/four_runners.json": 9,
    "repair_schedule/short_or_long.json": 16,
    "score_ranking/around_zero.json": 19,
    "send_more_money/base_10.json": 1,
    "shift_pattern/three_of_six_days.json": 14,
    "stable_marriage/ten_matchings.json": 10,
    "stable_marriage/three_couples.json": 1,
    "sudoku/diagonal_clues.json": 2,
    "sudoku/first_row.json": 12,
    "team_partition/five_in_three.json": 25,  # Stirling numbers of the second kind
    "team_partition/four_in_two.json": 7,
}


@pytest.mark.parametrize("instance", reference.INSTANCES)
def test_stored_solutions(instance):
    stored = reference.stored(instance)
    assert stored == reference.find(instance)
    assert len(set(stored)) == len(stored)
    assert (stored == []) == instance.endswith("_unsat.json")


@pytest.mark.parametrize("instance", COUNTS)
def test_known_count(instance):
    assert len(reference.stored(instance)) == COUNTS[instance]


def test_every_stored_file_has_an_instance():
    files = reference.SOLUTIONS.glob("**/*.json")
    assert sorted(str(f.relative_to(reference.SOLUTIONS)) for f in files) == reference.INSTANCES


def test_equal_sets_have_one_text_but_true_is_not_1():
    assert reference.canonical({"b": {3, 1}, "a": 1}) == '{"a": 1, "b": {"set": [1, 3]}}'
    assert reference.canonical({"a": True}) != reference.canonical({"a": 1})
