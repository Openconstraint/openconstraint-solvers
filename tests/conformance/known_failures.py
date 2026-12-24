"""Reproductions on the pinned builds, 2026-12-24. See docs/solver-matrix.md.

Each entry identifies one instance, the affected solvers and the observed result.
Check the result before marking the assertion so a crash cannot hide behind a
wrong-answer mark. A fix gives a strict XPASS until the entry is removed.
"""

import pytest

from ocs.runner import Result

ENUMERATING = {"chuffed", "gecode", "picat", "picat-cp"}
MIP = {"cbc", "highs", "scip"}
ALL = ENUMERATING | MIP

# These runs finish normally but return the wrong set. Counts include invalid solutions.
WRONG_ANSWERS = {
    "column_order/binary.json": ({"scip"}, 1, "columns out of order"),
    "kitchen_power/sparse.json": (ALL, 16, "zero duration counted against capacity"),
    "mailing_list/outside.json": ({"gecode"}, 4, "roots drops values above the image"),
    "marked_columns/one_column.json": (ALL, 1, "orbitope ignores an empty row"),
    "package_deal/offset.json": (ENUMERATING | {"scip"}, 4, "sum_set uses positions as IDs"),
    "phone_lines/steiner.json": ({"chuffed"}, 52, "invalid trees and costs"),
    "project_phase/absent.json": (ALL, 2, "span and alternative reject all tasks absent"),
    "round_trip/extra_town_unsat.json": ({"picat"}, 1, "subcircuit leaves the graph"),
    "round_trip/outside_unsat.json": (MIP, 1, "subcircuit leaves the graph"),
    "seat_swap/outside.json": (ENUMERATING, 9, "symmetric inverse outside the index set"),
    "set_order/singletons.json": ({"gecode"}, 16, "sets compared in bit order"),
    "van_loads/zero_based.json": ({"picat"}, 1, "loads shifted by one bin"),
    "water_supply/directed_tree.json": ({"chuffed"}, 2, "wrong root of directed tree"),
}

# Each of these has at least one solution.
FALSE_UNSAT = {
    "code_pair/rejected.json": (ALL, "negated nondeterministic MDD"),
    "guest_numbers/negative.json": ({"picat"}, "negative seq_precede_chain"),
    "kitchen_power/zero_duration.json": ({"picat"}, "zero duration consumes power"),
    "meeting_room/both_empty.json": ({"chuffed"}, "strict disjunction of empty tasks"),
    "optional_power/zero_duration.json": (ALL, "zero duration consumes power"),
    "optional_trip/two_towns.json": ({"picat"}, "optional circuit loses both tours"),
    "word_order/prefix.json": (MIP, "lex_less rejects a proper prefix"),
}

UNKNOWN = {
    "excluded_price/fixed.json": ({"picat", "picat-cp"}, "constant set membership"),
    "last_shift/guess.json": ({"picat"}, "nondeterministic automaton"),
    "optional_shirt_order/shortage_unsat.json": ({"picat"}, "impossible optional counts"),
    "pen_pals/unequal_unsat.json": ({"picat"}, "unequal inverse ranges"),
    "shirt_order/shortage_unsat.json": ({"picat"}, "impossible counts"),
}

ERRORS = {
    "club_quorum/too_many_unsat.json": ({"chuffed"}, "count above the array length"),
    "excluded_price/fixed.json": ({"chuffed"}, "unexpected test in FlatZinc"),
    "first_match/negative.json": ({"gecode"}, "negative index in argmax"),
    "last_shift/paid.json": ({"chuffed"}, "cost_regular"),
    "parts_order/signed.json": ({"chuffed"}, "conditional order with signed quantities"),
    "power_lines/spanning.json": ({"chuffed"}, "variable root in directed spanning tree"),
    "power_lines/steiner.json": ({"chuffed"}, "variable root in directed Steiner tree"),
    "price_lookup/gap_unsat.json": ({"chuffed"}, "element with no possible value"),
    "road_trip/directed_cost.json": ({"chuffed"}, "bounded directed path"),
}


def known_failure(solver: str, instance: str) -> tuple[str, int, str | None, int] | None:
    """The reason, and the exit code, status and number of solutions that we observed."""
    if instance == "optional_switch/permission.json" and solver in MIP:
        return "MiniZinc aborts flattening an optional implication", 134, None, 0
    if instance == "island_bridges/no_circle.json" and solver in ENUMERATING:
        if solver == "chuffed":
            return "dag loses disconnected graphs", 0, "ALL_SOLUTIONS", 10
        return "dag accepts missing edge sources", 0, "ALL_SOLUTIONS", 26
    if instance in WRONG_ANSWERS:
        affected, count, reason = WRONG_ANSWERS[instance]
        if solver in affected:
            return (reason, 0, None, 1) if solver in MIP else (reason, 0, "ALL_SOLUTIONS", count)
    for cases, exit_code, status in (
        (FALSE_UNSAT, 0, "UNSATISFIABLE"),
        (UNKNOWN, 0, "UNKNOWN"),
        (ERRORS, 1, "ERROR"),
    ):
        if instance in cases:
            affected, reason = cases[instance]
            if solver in affected:
                return reason, exit_code, status, 0
    return None


def mark_known_failure(request, solver: str, instance: str, result: Result, problems: list[str]):
    failure = known_failure(solver, instance)
    if failure is None:
        return
    reason, *observed = failure
    if result.exit_code or problems:
        assert [result.exit_code, result.status, len(result.solutions)] == observed
    request.node.add_marker(pytest.mark.xfail(reason=reason, strict=True))
