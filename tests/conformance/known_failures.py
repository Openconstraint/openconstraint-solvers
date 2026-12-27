"""Reproductions on the pinned builds, 2026-12-25. See docs/solver-matrix.md.

Each entry identifies one case, the affected solvers and the observed result.
A case is an instance with data, or the name of a model or of a search strategy.
Check the result before marking the assertion so a crash cannot hide behind a
wrong-answer mark. A fix gives a strict XPASS until the entry is removed.
"""

import pytest

from ocs.runner import Result

ENUMERATING: set[str] = {"chuffed", "gecode", "picat", "picat-cp"}
MIP: set[str] = {"cbc", "highs", "scip"}
ALL: set[str] = ENUMERATING | MIP
# Not in a group: it does not share all their failures, so each entry that it shares names it.
CP_SAT: set[str] = {"or-tools"}

# Case, solvers, reason, and the exit code, status and number of solutions that we observed.
# A wrong set of solutions gives no status from the MIP solvers, which cannot look for all of them.
# Counts include invalid solutions.
KNOWN_FAILURES: tuple[tuple[str, set[str], str, int, str | None, int], ...] = (
    # Wrong sets of solutions.
    ("column_order/binary.json", {"scip"}, "columns out of order", 0, None, 1),
    (
        "island_bridges/no_circle.json",
        {"chuffed"},
        "dag loses disconnected graphs",
        0,
        "ALL_SOLUTIONS",
        10,
    ),
    (
        "island_bridges/no_circle.json",
        {"gecode", "picat", "picat-cp"} | CP_SAT,
        "dag accepts missing edge sources",
        0,
        "ALL_SOLUTIONS",
        26,
    ),
    (
        "mailing_list/outside.json",
        {"gecode"},
        "roots drops values above the image",
        0,
        "ALL_SOLUTIONS",
        4,
    ),
    (
        "marked_columns/one_column.json",
        ENUMERATING | CP_SAT,
        "orbitope ignores an empty row",
        0,
        "ALL_SOLUTIONS",
        1,
    ),
    ("marked_columns/one_column.json", MIP, "orbitope ignores an empty row", 0, None, 1),
    ("phone_lines/steiner.json", {"chuffed"}, "invalid trees and costs", 0, "ALL_SOLUTIONS", 52),
    (
        "round_trip/extra_town_unsat.json",
        {"picat"},
        "subcircuit leaves the graph",
        0,
        "ALL_SOLUTIONS",
        1,
    ),
    ("round_trip/outside_unsat.json", MIP, "subcircuit leaves the graph", 0, None, 1),
    (
        "seat_swap/outside.json",
        ENUMERATING | CP_SAT,
        "symmetric inverse outside the index set",
        0,
        "ALL_SOLUTIONS",
        9,
    ),
    ("set_order/singletons.json", {"gecode"}, "sets compared in bit order", 0, "ALL_SOLUTIONS", 16),
    ("van_loads/zero_based.json", {"picat"}, "loads shifted by one bin", 0, "ALL_SOLUTIONS", 1),
    (
        "water_supply/directed_tree.json",
        {"chuffed"},
        "wrong root of directed tree",
        0,
        "ALL_SOLUTIONS",
        2,
    ),
    # Each of these has at least one solution.
    (
        "code_pair/rejected.json",
        ALL | CP_SAT,
        "negated nondeterministic MDD",
        0,
        "UNSATISFIABLE",
        0,
    ),
    ("guest_numbers/negative.json", {"picat"}, "negative seq_precede_chain", 0, "UNSATISFIABLE", 0),
    (
        "meeting_room/both_empty.json",
        {"chuffed"},
        "strict disjunction of empty tasks",
        0,
        "UNSATISFIABLE",
        0,
    ),
    (
        "optional_trip/two_towns.json",
        {"picat"},
        "optional circuit loses both tours",
        0,
        "UNSATISFIABLE",
        0,
    ),
    # No answer.
    ("division_mixed", CP_SAT, "divisor of mod that can be negative", 0, "UNKNOWN", 0),
    ("division_neg_divisor", CP_SAT, "divisor of mod that can be negative", 0, "UNKNOWN", 0),
    ("division_neg_var_divisor", CP_SAT, "divisor of mod that can be negative", 0, "UNKNOWN", 0),
    (
        "excluded_price/fixed.json",
        {"picat", "picat-cp"},
        "constant set membership",
        0,
        "UNKNOWN",
        0,
    ),
    ("last_shift/guess.json", {"picat"}, "nondeterministic automaton", 0, "UNKNOWN", 0),
    (
        "optional_shirt_order/shortage_unsat.json",
        {"picat"},
        "impossible optional counts",
        0,
        "UNKNOWN",
        0,
    ),
    ("pen_pals/unequal_unsat.json", {"picat"}, "unequal inverse ranges", 0, "UNKNOWN", 0),
    ("powers/positive.json", {"picat-cp"}, "variable exponent in pow", 0, "UNKNOWN", 0),
    ("powers/signed.json", {"picat-cp"}, "variable exponent in pow", 0, "UNKNOWN", 0),
    ("quotient/negative_mod.json", CP_SAT, "divisor of mod that can be negative", 0, "UNKNOWN", 0),
    (
        "round_trip/extra_town_unsat.json",
        CP_SAT,
        "subcircuit without a possible next town",
        0,
        "UNKNOWN",
        0,
    ),
    (
        "round_trip/outside_unsat.json",
        CP_SAT,
        "subcircuit without a possible next town",
        0,
        "UNKNOWN",
        0,
    ),
    ("shirt_order/shortage_unsat.json", {"picat"}, "impossible counts", 0, "UNKNOWN", 0),
    (
        "team_skills/no_skills.json",
        {"picat", "picat-cp"},
        "empty linear sum for card of empty set",
        0,
        "UNKNOWN",
        0,
    ),
    ("powers/positive.json", {"picat"}, "pow writes debug text to stdout", 1, "UNKNOWN", 0),
    ("powers/signed.json", {"picat"}, "pow writes debug text to stdout", 1, "UNKNOWN", 0),
    # Errors.
    (
        "club_quorum/too_many_unsat.json",
        {"chuffed"},
        "count above the array length",
        1,
        "ERROR",
        0,
    ),
    ("excluded_price/fixed.json", {"chuffed"}, "unexpected test in FlatZinc", 1, "ERROR", 0),
    ("first_index/negative.json", {"gecode"}, "negative index in inverse", 1, "ERROR", 0),
    ("first_match/negative.json", {"gecode"}, "negative index in argmax", 1, "ERROR", 0),
    ("gift_exchange/negative.json", {"gecode"}, "negative index in inverse", 1, "ERROR", 0),
    ("last_shift/paid.json", {"chuffed"}, "cost_regular", 1, "ERROR", 0),
    ("long_jump/negative.json", {"gecode"}, "negative index in arg_min/arg_max", 1, "ERROR", 0),
    ("mailing_list/no_club.json", CP_SAT, "set variable without a possible element", 1, "ERROR", 0),
    ("pen_pals/outside.json", CP_SAT, "global_cardinality without values", 1, "ERROR", 0),
    (
        "power_lines/spanning.json",
        {"chuffed"},
        "variable root in directed spanning tree",
        1,
        "ERROR",
        0,
    ),
    (
        "power_lines/steiner.json",
        {"chuffed"},
        "variable root in directed Steiner tree",
        1,
        "ERROR",
        0,
    ),
    (
        "powers/signed.json",
        {"chuffed"},
        "int_pow requires positive base and exponent",
        1,
        "ERROR",
        0,
    ),
    ("price_lookup/gap_unsat.json", {"chuffed"}, "element with no possible value", 1, "ERROR", 0),
    ("road_trip/directed_cost.json", {"chuffed"}, "bounded directed path", 1, "ERROR", 0),
    (
        "search_strategy/bool_search_random",
        {"chuffed"},
        "indomain_random unsupported",
        1,
        "ERROR",
        0,
    ),
    ("search_strategy/indomain_middle", {"chuffed"}, "indomain_middle unsupported", 1, "ERROR", 0),
    ("search_strategy/indomain_random", {"chuffed"}, "indomain_random unsupported", 1, "ERROR", 0),
    ("search_strategy/restart_geometric", CP_SAT, "float literal in annotation", 1, "ERROR", 0),
    ("search_strategy_opt/restart_geometric", CP_SAT, "float literal in annotation", 1, "ERROR", 0),
    # MiniZinc rejects the model during flattening before starting the solver.
    (
        "reified_nvalue/three_items.json",
        CP_SAT,
        "ortools_nvalue has no reified form",
        1,
        None,
        0,
    ),
    (
        "reified_sets/partition.json",
        {"gecode"} | CP_SAT,
        "fzn_disjoint has no reified form",
        1,
        None,
        0,
    ),
    # These print solutions before the error.
    ("first_index/fixed_place.json", CP_SAT, "fixed position in arg_max", 1, "ERROR", 2),
    ("score_ranking/fixed_lowest.json", CP_SAT, "fixed position in arg_min", 1, "ERROR", 2),
    # Restarts.
    (
        "search_strategy/restart_luby",
        {"gecode"},
        "restart loops after first solution under -a",
        0,
        None,
        1,
    ),
    (
        "search_strategy/restart_geometric",
        {"gecode"},
        "restart loops after first solution under -a",
        0,
        None,
        1,
    ),
    (
        "search_strategy/restart_linear",
        {"gecode"},
        "restart loops after first solution under -a",
        0,
        None,
        1,
    ),
    (
        "search_strategy/restart_constant",
        {"gecode"},
        "restart loops after first solution under -a",
        0,
        None,
        1,
    ),
    # CP-SAT 9.15 prints floats with six digits, so this cost of 1000000.5 becomes 1e+06.
    ("large_float_bound/exact", CP_SAT, "prints floats with six digits", 0, None, 1),
)

BY_CASE: dict[tuple[str, str], tuple[str, int, str | None, int]] = {
    (case, solver): (reason, exit_code, status, count)
    for case, solvers, reason, exit_code, status, count in KNOWN_FAILURES
    for solver in solvers
}

# These forms are unsupported in the pinned libraries and must give a clear diagnostic. A test of
# one passes: these are not known failures. Case, solvers, and a part of the only error.
REQUIRED_ERRORS: tuple[tuple[str, set[str], str], ...] = (
    (
        "last_shift/pattern.json",
        ALL | CP_SAT,
        "without built-in Gecode, cannot parse regular expression",
    ),
    ("signal_order/longer.json", MIP, "arrays of different lengths"),
    ("crane_work/reified.json", {"gecode"}, "gecode_cumulatives_flex"),
    ("optional_cranes/reified.json", {"gecode"}, "gecode_cumulatives_flex"),
)


def get_expected_error_message(solver: str, case: str) -> str | None:
    errors: dict[tuple[str, str], str] = {
        (name, affected): text for name, solvers, text in REQUIRED_ERRORS for affected in solvers
    }
    return errors.get((case, solver))


def get_known_failure(solver: str, case: str) -> tuple[str, int, str | None, int] | None:
    """The reason, and the exit code, status and number of solutions that we observed."""
    return BY_CASE.get((case, solver))


def mark_known_failure(
    request: pytest.FixtureRequest,
    solver: str,
    case: str,
    solver_result: Result,
    validation_errors: list[str],
) -> None:
    failure: tuple[str, int, str | None, int] | None = get_known_failure(solver, case)
    if failure is None:
        return
    reason: str
    observed: list[int | str | None]
    reason, *observed = failure
    if solver_result.exit_code or solver_result.errors or validation_errors:
        assert [
            solver_result.exit_code,
            solver_result.status,
            len(solver_result.solutions),
        ] == observed
    request.node.add_marker(pytest.mark.xfail(reason=reason, strict=True))
