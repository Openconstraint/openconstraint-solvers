"""Reproductions on the pinned builds, 2026-12-25. See docs/solver-matrix.md.

Each entry identifies one instance, the affected solvers and the observed result.
A model without data files has only its name.
Check the result before marking the assertion so a crash cannot hide behind a
wrong-answer mark. A fix gives a strict XPASS until the entry is removed.
"""

import pytest

from ocs.runner import Result

ENUMERATING = {"chuffed", "gecode", "picat", "picat-cp"}
MIP = {"cbc", "highs", "scip"}
ALL = ENUMERATING | MIP
# Not in a group: it does not share all their failures, so each entry that it shares names it.
CP_SAT = {"or-tools"}

# These runs finish normally but return the wrong set. Counts include invalid solutions.
WRONG_ANSWERS = {
    "column_order/binary.json": ({"scip"}, 1, "columns out of order"),
    "float_ranking/two_scores.json": ({"gecode"}, 18, "reified float bound accepts ties"),
    "float_trend/half_units.json": ({"gecode"}, 54, "reified float bound accepts ties"),
    "kitchen_power/sparse.json": (ALL | CP_SAT, 16, "zero duration counted against capacity"),
    "mailing_list/outside.json": ({"gecode"}, 4, "roots drops values above the image"),
    "marked_columns/one_column.json": (ALL | CP_SAT, 1, "orbitope ignores an empty row"),
    "package_deal/offset.json": (
        ENUMERATING | CP_SAT | {"scip"},
        4,
        "sum_set uses positions as IDs",
    ),
    "phone_lines/steiner.json": ({"chuffed"}, 52, "invalid trees and costs"),
    "powers/positive.json": ({"chuffed"}, 8, "int_pow clamps base instead of exponent"),
    "price_cap/capped.json": (CP_SAT, 1, "float variable taken for the objective"),
    "price_cap/over_budget_unsat.json": (CP_SAT, 2, "float variable taken for the objective"),
    "price_cap/signed.json": (CP_SAT, 1, "float variable taken for the objective"),
    "project_phase/absent.json": (ALL | CP_SAT, 2, "span and alternative reject all tasks absent"),
    "round_trip/extra_town_unsat.json": ({"picat"}, 1, "subcircuit leaves the graph"),
    "round_trip/outside_unsat.json": (MIP, 1, "subcircuit leaves the graph"),
    "seat_swap/outside.json": (ENUMERATING | CP_SAT, 9, "symmetric inverse outside the index set"),
    "set_order/singletons.json": ({"gecode"}, 16, "sets compared in bit order"),
    "tariff/zero_units.json": (CP_SAT, 1, "float variable taken for the objective"),
    "van_loads/zero_based.json": ({"picat"}, 1, "loads shifted by one bin"),
    "water_supply/directed_tree.json": ({"chuffed"}, 2, "wrong root of directed tree"),
}

# Each of these has at least one solution.
FALSE_UNSAT = {
    "code_pair/rejected.json": (ALL | CP_SAT, "negated nondeterministic MDD"),
    "guest_numbers/negative.json": ({"picat"}, "negative seq_precede_chain"),
    "kitchen_power/zero_duration.json": ({"picat"}, "zero duration consumes power"),
    "meeting_room/both_empty.json": ({"chuffed"}, "strict disjunction of empty tasks"),
    "optional_power/zero_duration.json": (ALL, "zero duration consumes power"),
    "optional_trip/two_towns.json": ({"picat"}, "optional circuit loses both tours"),
    "search_strategy/relax_and_reconstruct": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy/restart_constant": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy/restart_linear": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy/restart_luby": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy/restart_none": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy/warm_start": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy_opt/relax_and_reconstruct": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy_opt/restart_luby": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy_opt/restart_none": ({"picat-cp"}, "unsupported solve annotation"),
    "search_strategy_opt/warm_start": ({"picat-cp"}, "unsupported solve annotation"),
    "word_order/prefix.json": (MIP, "lex_less rejects a proper prefix"),
}

UNKNOWN = {
    "division_mixed": (CP_SAT, "divisor of mod that can be negative"),
    "division_neg_divisor": (CP_SAT, "divisor of mod that can be negative"),
    "division_neg_var_divisor": (CP_SAT, "divisor of mod that can be negative"),
    "excluded_price/fixed.json": ({"picat", "picat-cp"}, "constant set membership"),
    "last_shift/guess.json": ({"picat"}, "nondeterministic automaton"),
    "optional_shirt_order/shortage_unsat.json": ({"picat"}, "impossible optional counts"),
    "pen_pals/unequal_unsat.json": ({"picat"}, "unequal inverse ranges"),
    "powers/positive.json": ({"picat-cp"}, "variable exponent in pow"),
    "powers/signed.json": ({"picat-cp"}, "variable exponent in pow"),
    "quotient/negative_mod.json": (CP_SAT, "divisor of mod that can be negative"),
    "round_trip/extra_town_unsat.json": (CP_SAT, "subcircuit without a possible next town"),
    "round_trip/outside_unsat.json": (CP_SAT, "subcircuit without a possible next town"),
    "search_strategy/restart_geometric": ({"picat", "picat-cp"}, "float literal in annotation"),
    "search_strategy/warm_start_array": ({"picat", "picat-cp"}, "warm_start_array annotation"),
    "search_strategy_opt/restart_geometric": ({"picat", "picat-cp"}, "float literal in annotation"),
    "shirt_order/shortage_unsat.json": ({"picat"}, "impossible counts"),
    "team_skills/no_skills.json": ({"picat", "picat-cp"}, "empty linear sum for card of empty set"),
}

ERRORS = {
    "club_quorum/too_many_unsat.json": ({"chuffed"}, "count above the array length"),
    "excluded_price/fixed.json": ({"chuffed"}, "unexpected test in FlatZinc"),
    "first_index/negative.json": ({"gecode"}, "negative index in inverse"),
    "first_match/negative.json": ({"gecode"}, "negative index in argmax"),
    "gift_exchange/negative.json": ({"gecode"}, "negative index in inverse"),
    "last_shift/paid.json": ({"chuffed"}, "cost_regular"),
    "long_jump/negative.json": ({"gecode"}, "negative index in arg_min/arg_max"),
    "mailing_list/no_club.json": (CP_SAT, "set variable without a possible element"),
    "parts_order/signed.json": ({"chuffed"}, "conditional order with signed quantities"),
    "pen_pals/outside.json": (CP_SAT, "global_cardinality without values"),
    "power_lines/spanning.json": ({"chuffed"}, "variable root in directed spanning tree"),
    "power_lines/steiner.json": ({"chuffed"}, "variable root in directed Steiner tree"),
    "powers/signed.json": ({"chuffed"}, "int_pow requires positive base and exponent"),
    "price_lookup/gap_unsat.json": ({"chuffed"}, "element with no possible value"),
    "road_trip/directed_cost.json": ({"chuffed"}, "bounded directed path"),
    "search_strategy/bool_search_random": ({"chuffed"}, "indomain_random unsupported"),
    "search_strategy/indomain_middle": ({"chuffed"}, "indomain_middle unsupported"),
    "search_strategy/indomain_random": ({"chuffed"}, "indomain_random unsupported"),
    "search_strategy/restart_geometric": (CP_SAT, "float literal in annotation"),
    "search_strategy_opt/restart_geometric": (CP_SAT, "float literal in annotation"),
}

# MiniZinc rejects the model during flattening before starting the solver.
FLATTEN_ERRORS: dict[str, tuple[set[str], str]] = {
    "reified_nvalue/three_items.json": (CP_SAT, "ortools_nvalue has no reified form"),
    "reified_sets/partition.json": ({"gecode"} | CP_SAT, "fzn_disjoint has no reified form"),
}

# These print solutions before the error. Counts include invalid solutions.
LATE_ERRORS = {
    "first_index/fixed_place.json": (CP_SAT, 2, "fixed position in arg_max"),
    "score_ranking/fixed_lowest.json": (CP_SAT, 2, "fixed position in arg_min"),
}


def known_failure(solver: str, instance: str) -> tuple[str, int, str | None, int] | None:
    """The reason, and the exit code, status and number of solutions that we observed."""
    if instance == "optional_switch/permission.json" and solver in MIP:
        return "MiniZinc aborts flattening an optional implication", 134, None, 0
    if instance == "float_bound_opt" and solver in CP_SAT:
        return "float variable taken for the objective", 0, None, 1
    if instance in {"powers/positive.json", "powers/signed.json"} and solver == "picat":
        return "pow writes debug text to stdout", 1, "UNKNOWN", 0
    if (
        instance
        in {
            "search_strategy/restart_luby",
            "search_strategy/restart_geometric",
            "search_strategy/restart_linear",
            "search_strategy/restart_constant",
        }
        and solver == "gecode"
    ):
        return "restart loops after first solution under -a", 0, None, 1
    if instance == "island_bridges/no_circle.json" and solver in ENUMERATING | CP_SAT:
        if solver == "chuffed":
            return "dag loses disconnected graphs", 0, "ALL_SOLUTIONS", 10
        return "dag accepts missing edge sources", 0, "ALL_SOLUTIONS", 26
    if instance in WRONG_ANSWERS:
        affected, count, reason = WRONG_ANSWERS[instance]
        if solver in affected:
            return (reason, 0, None, 1) if solver in MIP else (reason, 0, "ALL_SOLUTIONS", count)
    if instance in LATE_ERRORS:
        affected, count, reason = LATE_ERRORS[instance]
        if solver in affected:
            return reason, 1, "ERROR", count
    for cases, exit_code, status in (
        (FALSE_UNSAT, 0, "UNSATISFIABLE"),
        (UNKNOWN, 0, "UNKNOWN"),
        (ERRORS, 1, "ERROR"),
        (FLATTEN_ERRORS, 1, None),
    ):
        if instance in cases:
            affected, reason = cases[instance]
            if solver in affected:
                return reason, exit_code, status, 0
    return None


def mark_known_failure(request, solver: str, instance: str, result: Result, problems: list[str]):
    failure: tuple[str, int, str | None, int] | None = known_failure(solver, instance)
    if failure is None:
        return
    reason: str
    observed: list[object]
    reason, *observed = failure
    if result.exit_code or result.errors or problems:
        assert [result.exit_code, result.status, len(result.solutions)] == observed
    request.node.add_marker(pytest.mark.xfail(reason=reason, strict=True))
