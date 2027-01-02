"""Reproductions on the pinned builds, 2026-12-25, Pumpkin's on 2026-12-28,
Huub's on 2027-01-01, Choco's and those of the cases that came with it on 2027-01-02.
See docs/solver-matrix.md.

Each entry identifies one case, the affected solvers and the observed result.
A case is an instance with data, or the name of a model, of a search strategy or of a test.
Check the result before marking the assertion so a crash cannot hide behind a
wrong-answer mark. A fix gives a strict XPASS until the entry is removed.
"""

import pytest

from ocs.internal.minizinc.runner import Result

ENUMERATING: set[str] = {"chuffed", "gecode", "picat", "picat-cp", "pumpkin"}
MIP: set[str] = {"cbc", "highs", "scip"}
ALL: set[str] = ENUMERATING | MIP
# Not in a group: it does not share all their failures, so each entry that it shares names it.
CP_SAT: set[str] = {"or-tools"}
# Like CP_SAT, for the entries of its own.
PUMPKIN: set[str] = {"pumpkin"}
HUUB: set[str] = {"huub"}
CHOCO: set[str] = {"choco"}

# Case, solvers, reason, and the exit code, status and number of solutions that we observed.
# A wrong set of solutions gives no status from the MIP solvers, which cannot look for all of them.
# Counts include invalid solutions.
KNOWN_FAILURES: tuple[tuple[str, set[str], str, int, str | None, int], ...] = (
    # Wrong sets of solutions.
    ("column_order/binary.json", {"scip"}, "columns out of order", 0, None, 1),
    ("earlier_team/same.json", {"gecode"}, "sets compared in bit order", 0, "ALL_SOLUTIONS", 36),
    ("earlier_team/strict.json", {"gecode"}, "sets compared in bit order", 0, "ALL_SOLUTIONS", 10),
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
        {"gecode", "picat", "picat-cp"} | CP_SAT | PUMPKIN | HUUB | CHOCO,
        "dag accepts missing edge sources",
        0,
        "ALL_SOLUTIONS",
        26,
    ),
    (
        "kitchen_power/sparse_shared.json",
        PUMPKIN,
        "cumulative rejects a task without a duration",
        0,
        "ALL_SOLUTIONS",
        46,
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
        ENUMERATING | CP_SAT | HUUB | CHOCO,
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
        ENUMERATING | CP_SAT | HUUB | CHOCO,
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
        ALL | CP_SAT | HUUB | CHOCO,
        "negated nondeterministic MDD",
        0,
        "UNSATISFIABLE",
        0,
    ),
    ("guest_numbers/negative.json", {"picat"}, "negative seq_precede_chain", 0, "UNSATISFIABLE", 0),
    (
        "kitchen_power/zero_duration.json",
        PUMPKIN,
        "cumulative rejects a task without a duration",
        0,
        "UNSATISFIABLE",
        0,
    ),
    ("mail_route/from_zero.json", {"picat"}, "network flow from node 0", 0, "UNSATISFIABLE", 0),
    (
        "optional_trip/two_towns.json",
        {"picat"},
        "optional circuit loses both tours",
        0,
        "UNSATISFIABLE",
        0,
    ),
    ("powers/negative_exponent.json", MIP, "constant negative exponent", 0, "UNSATISFIABLE", 0),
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
    ("last_shift/no_days_unsat.json", {"picat"}, "regular without a variable", 0, "UNKNOWN", 0),
    (
        "optional_shirt_order/shortage_unsat.json",
        {"picat"},
        "impossible optional counts",
        0,
        "UNKNOWN",
        0,
    ),
    # Pumpkin finds 10 of the 16 solutions, and prints those again and again until the time limit.
    (
        "optional_totals/signed.json",
        PUMPKIN,
        "a solution repeats for each value of the hidden variables",
        0,
        None,
        10,
    ),
    ("pen_pals/unequal_unsat.json", {"picat"}, "unequal inverse ranges", 0, "UNKNOWN", 0),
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
    ("van_loads/no_parcels.json", {"picat"}, "bin packing without items", 0, "UNKNOWN", 0),
    # Errors.
    (
        "club_quorum/too_many_unsat.json",
        {"chuffed"},
        "count above the array length",
        1,
        "ERROR",
        0,
    ),
    (
        "excluded_price/fixed.json",
        {"chuffed"} | PUMPKIN,
        "unexpected test in FlatZinc",
        1,
        "ERROR",
        0,
    ),
    ("first_index/negative.json", {"gecode"}, "negative index in inverse", 1, "ERROR", 0),
    ("first_match/negative.json", {"gecode"}, "negative index in argmax", 1, "ERROR", 0),
    ("gift_exchange/negative.json", {"gecode"}, "negative index in inverse", 1, "ERROR", 0),
    ("last_shift/no_days_unsat.json", HUUB, "regular without a variable", 1, "ERROR", 0),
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
        "powers/large_exponents.json",
        {"gecode"} | PUMPKIN,
        "a number in FlatZinc that does not fit into 32 bits",
        1,
        "ERROR",
        0,
    ),
    ("road_trip/directed_cost.json", {"chuffed"}, "bounded directed path", 1, "ERROR", 0),
    ("van_loads/no_parcels.json", {"gecode"}, "bin packing without items", 1, None, 0),
    ("van_loads/no_parcels.json", CP_SAT, "bin packing without items", 1, "ERROR", 0),
    ("division_mixed", PUMPKIN, "panic in the multiplication propagator", 1, "ERROR", 18),
    *(
        (f"lift_stops/{name}.json", PUMPKIN, "panic if a divisor can be 0", 1, "ERROR", 0)
        for name in ("long_stops", "negative", "with_rest")
    ),
    ("team_skills/no_skills.json", PUMPKIN, "empty array in FlatZinc", 1, "ERROR", 0),
    *(
        (f"search_strategy/{name}", PUMPKIN, "variable selection not implemented", 1, "ERROR", 0)
        for name in ("dom_w_deg", "empty_array", "impact", "most_constrained", "occurrence")
    ),
    # Pumpkin reads only the first solve annotation. MiniZinc may put a restart there.
    *(
        (case, PUMPKIN, "panic on a restart annotation", 1, "ERROR", 0)
        for case in (
            "queens_with_restarts/constant.json",
            "queens_with_restarts/luby.json",
            "search_strategy/restart_constant",
            "search_strategy/restart_geometric",
            "search_strategy/restart_linear",
            "search_strategy/restart_luby",
            "search_strategy/restart_none",
            "search_strategy/relax_and_reconstruct",
            "search_strategy_opt/relax_and_reconstruct",
        )
    ),
    ("search_strategy/empty_search", PUMPKIN, "panic on an empty seq_search", 1, "ERROR", 0),
    (
        "search_strategy/nested_empty_search",
        PUMPKIN,
        "panic on an empty seq_search",
        1,
        "ERROR",
        0,
    ),
    (
        "search_strategy/indomain_split_random",
        PUMPKIN,
        "panic in indomain_split_random",
        1,
        "ERROR",
        0,
    ),
    # MiniZinc aborts on a statistic whose name starts with a digit.
    ("verbose_statistics", PUMPKIN, "MiniZinc cannot read -s -v statistics", 134, "UNKNOWN", 0),
    # CP-SAT 9.15 prints floats with six digits, so this cost of 1000000.5 becomes 1e+06.
    ("large_float_bound/exact", CP_SAT, "prints floats with six digits", 0, None, 1),
)

# These fail only with the model's own search: with `-f` they must pass. Case and solver.
ONLY_WITHOUT_FREE_SEARCH: set[tuple[str, str]] = {("division_mixed", "pumpkin")}

# By case and solver: the reason, and the exit code, status and number of solutions.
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
        ALL | CP_SAT | HUUB | CHOCO,
        "without built-in Gecode, cannot parse regular expression",
    ),
    ("signal_order/longer.json", MIP, "arrays of different lengths"),
    ("word_order/longer_first.json", MIP, "arrays of different lengths"),
    ("crane_work/reified.json", {"gecode"}, "gecode_cumulatives_flex"),
    ("optional_cranes/reified.json", {"gecode"}, "gecode_cumulatives_flex"),
)


def get_expected_error_message(solver: str, case: str) -> str | None:
    return next(
        (text for name, solvers, text in REQUIRED_ERRORS if name == case and solver in solvers),
        None,
    )


def mark_known_failure(
    request: pytest.FixtureRequest,
    solver: str,
    case: str,
    solver_result: Result,
    validation_errors: list[str],
    free_search: bool = False,
) -> None:
    """Expect the test to fail from here on, if this is a known failure with the known result."""
    failure: tuple[str, int, str | None, int] | None = BY_CASE.get((case, solver))
    if failure is None or (free_search and (case, solver) in ONLY_WITHOUT_FREE_SEARCH):
        return
    reason: str
    known: list[int | str | None]
    reason, *known = failure
    if solver_result.exit_code or solver_result.errors or validation_errors:
        found: list[int | str | None] = [
            solver_result.exit_code,
            solver_result.status,
            len(solver_result.solutions),
        ]
        # pytest shows the values of an assertion only in test files and conftest.py.
        assert found == known, f"{found} instead of {known}, the known failure: {reason}"
    request.node.add_marker(pytest.mark.xfail(reason=reason, strict=True))
