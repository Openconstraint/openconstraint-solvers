"""Checks that every patch names the conformance tests that notice when it is missing.

The unit tests cannot build a solver, so they only check the names. Before adding a test here, build
the component without the patch and see the test fail for the expected reason.
"""

import subprocess
import sys
from pathlib import Path

ROOT: Path = Path(__file__).parents[2]

# We saw each of these tests fail on 2026-12-25 on a build without the patch, or without one of its
# changes where a comment says so. If a patch has several independent changes, we also removed them
# one at a time. A comment names those that no test of ours can notice.
DETECTED_BY: dict[str, tuple[str, ...]] = {
    # Which of these limits ends during pre-processing depends on the machine and its load, so
    # usually only some of them fail. No test reaches the lines that keep an earlier solution.
    "cbc/patches/time-limit-is-not-infeasible.patch": (
        "test_cbc_stopped_in_preprocessing[0.53]",
        "test_cbc_stopped_in_preprocessing[0.56]",
        "test_cbc_stopped_in_preprocessing[0.6]",
        "test_cbc_stopped_in_preprocessing[0.69]",
    ),
    "chuffed/patches/01-round-division-towards-zero.patch": (
        "test_solution_set[chuffed-quotient/negative_mod.json]",
        "test_negative_division[chuffed-division_neg_divisor-fixed]",
        "test_negative_division[chuffed-division_neg_var_divisor-free]",
        "test_chuffed_zero_divisor[lowest]",
        "test_chuffed_zero_divisor[highest]",
    ),
    "chuffed/patches/02-non-sign-fixed-division.patch": (
        "test_solution_set[chuffed-quotient/mixed_div.json]",
        "test_solution_set[chuffed-optional_division/missing.json]",
        "test_negative_division[chuffed-division_mixed-fixed]",
        "test_negative_division[chuffed-division_mixed-free]",
    ),
    # The change to the element constraint has no effect, because MiniZinc passes the offset 1.
    "chuffed/patches/03-negative-offsets.patch": (
        "test_solution_set[chuffed-first_index/negative.json]",
        "test_solution_set[chuffed-gift_exchange/negative.json]",
        "test_solution_set[chuffed-knight_moves/one_on_3x4.json]",
        "test_solution_set[chuffed-knight_moves/two_on_3x3.json]",
    ),
    "chuffed/patches/04-power-bounds.patch": (
        "test_solution_set[chuffed-chuffed_powers/fixed_base.json]",
        "test_solution_set[chuffed-chuffed_powers/tight_value.json]",
        "test_solution_set[chuffed-chuffed_powers/wide_value.json]",
        "test_solution_set[chuffed-powers/positive.json]",
    ),
    # Without the check for a graph in two parts, Chuffed finds the same answer later. The last two
    # tests need only the check for two edges between the same nodes. Without the whole patch,
    # Chuffed crashes on every graph, which they cannot tell from an error message.
    "chuffed/patches/06-minimum-spanning-tree.patch": (
        "test_solution_set[chuffed-chuffed_tree/equal_costs.json]",
        "test_solution_set[chuffed-chuffed_tree/one_node.json]",
        "test_solution_set[chuffed-chuffed_tree/triangle.json]",
        "test_solution_set[chuffed-chuffed_tree/two_parts_unsat.json]",
        "test_chuffed_tree_refuses[reversed]",
        "test_chuffed_tree_refuses[same]",
    ),
    "gecode/patches/01-channel-set-to-booleans.patch": (
        "test_solution_set[gecode-prize_tour/little_time.json]",
    ),
    "minizinc/patches/condition-decomposed-later.patch": (
        "test_solution_set[chuffed-filtered_items/zero.json]",
        "test_solution_set[highs-filtered_items/zero.json]",
        "test_solution_set[highs-optional_switch/permission.json]",
    ),
    "minizinc/patches/cumulative-zero-duration.patch": (
        "test_solution_set[gecode-kitchen_power/sparse.json]",
        "test_solution_set[gecode-kitchen_power/sparse_overload.json]",
        "test_solution_set[gecode-optional_power/sparse.json]",
        "test_solution_set[gecode-optional_power/sparse_shared.json]",
        "test_solution_set[cbc-late_orders/idle.json]",
        "test_solution_set[highs-late_orders/idle.json]",
    ),
    # No test reaches the line for an empty domain. MiniZinc rejects such a model earlier.
    "minizinc/patches/float-domain-with-gaps.patch": (
        "test_solution_set[gecode-float_observations/halves.json]",
        "test_solution_set[highs-float_observations/halves.json]",
    ),
    "minizinc/patches/intersection-that-never-ends.patch": (
        "test_solution_set[gecode-free_days/three_people.json]",
        "test_solution_set[gecode-free_days/two_people.json]",
    ),
    "minizinc/patches/lex-less-of-prefix.patch": (
        "test_solution_set[highs-signal_order/prefix.json]",
        "test_solution_set[highs-word_order/prefix.json]",
        "test_solution_set[scip-word_order/prefix.json]",
    ),
    "minizinc/patches/linear-chain-alias.patch": (
        "test_solution_set[cbc-repeated_sets/intersect_unsat.json]",
        "test_solution_set[highs-repeated_sets/intersect_unsat.json]",
        "test_solution_set[highs-repeated_sets/union_unsat.json]",
    ),
    "minizinc/patches/negated-exclusive-or.patch": (
        "test_solution_set[chuffed-glove_pairs/different.json]",
        "test_solution_set[gecode-glove_pairs/different.json]",
    ),
    "minizinc/patches/optional-branch.patch": (
        "test_solution_set[gecode-optional_branch/default.json]",
    ),
    "minizinc/patches/reified-iffall.patch": (
        "test_solution_set[gecode-light_parity/none.json]",
        "test_solution_set[gecode-light_parity/one_on.json]",
        "test_solution_set[gecode-light_parity/three.json]",
        "test_solution_set[gecode-optional_votes/tie.json]",
    ),
    # Seen on 2026-12-26. value-only-in-one-context.patch corrects medium_parcel/numbers.json.
    "minizinc/patches/reused-condition.patch": (
        "test_solution_set[chuffed-medium_parcel/total_function.json]",
        "test_solution_set[gecode-medium_parcel/function.json]",
        "test_solution_set[gecode-medium_parcel/total_function.json]",
        "test_solution_set[or-tools-medium_parcel/function.json]",
    ),
    "minizinc/patches/scip-order-of-rows.patch": (
        "test_solution_set[scip-badge_grid/equal_rows.json]",
        "test_solution_set[scip-lamp_rows/four.json]",
        "test_solution_set[scip-lamp_rows/two.json]",
    ),
    # No test reaches the change in eval_set_lit.
    "minizinc/patches/set-operation-on-absent-sets.patch": (
        "test_solution_set[chuffed-optional_groups/both_missing.json]",
        "test_solution_set[gecode-optional_groups/both_missing.json]",
    ),
    "minizinc/patches/span-of-absent-tasks.patch": (
        "test_solution_set[chuffed-project_phase/absent.json]",
        "test_solution_set[chuffed-project_phase/absent_posted.json]",
        "test_solution_set[chuffed-project_phase/not_covered.json]",
        "test_solution_set[chuffed-project_phase/one_day.json]",
    ),
    "minizinc/patches/sum-set-in-condition.patch": (
        "test_solution_set[gecode-package_deal/offset.json]",
        "test_solution_set[gecode-package_deal/signed_items.json]",
        "test_solution_set[gecode-package_deal/wrong_total.json]",
    ),
    # MiniZinc itself also refuses bool2int and equal_arrays. These two fail without the parts of
    # the patch that refuse calls and operators. The parcel_quote tests fail without the part for
    # functions that such a function calls. The forms function and function_bool2int fail if these
    # always keep the promise. We saw both on 2026-12-26.
    "minizinc/patches/value-of-total-function.patch": (
        "test_solution_set[gecode-optional_totals/different.json]",
        "test_solution_set[chuffed-parcel_quote/all_rules.json]",
        "test_solution_set[gecode-parcel_quote/all_rules.json]",
        "test_solution_set[gecode-parcel_quote/rejected.json]",
        "test_solution_set[or-tools-parcel_quote/all_rules.json]",
        "test_solution_set[gecode-parcel_price/refund.json]",
        "test_solution_set[gecode-parcel_price/rejected.json]",
        "test_solution_set[highs-parcel_price/rejected_no_price.json]",
        "test_solution_set[highs-parcel_price/rejected_too_heavy.json]",
        "test_solution_set[or-tools-parcel_price/refund.json]",
        "test_unneeded_local_variable[gecode-bool2int]",
        "test_unneeded_local_variable[gecode-equal_arrays]",
        "test_unneeded_local_variable[gecode-function]",
        "test_unneeded_local_variable[gecode-function_bool2int]",
        "test_unneeded_local_variable[gecode-index]",
        "test_unneeded_local_variable[gecode-nested_local_array]",
        "test_unneeded_local_variable[gecode-tuple]",
    ),
    # Seen on 2026-12-26. Only number.json notices the part for bool2int alone, and operator.json
    # the check for operators of the model. No test reaches that check for operators on numbers.
    "minizinc/patches/value-only-in-one-context.patch": (
        "test_solution_set[chuffed-insured_parcel/total.json]",
        "test_solution_set[gecode-insured_parcel/guarded.json]",
        "test_solution_set[gecode-insured_parcel/number.json]",
        "test_solution_set[gecode-insured_parcel/operator.json]",
        "test_solution_set[gecode-insured_parcel/total.json]",
        "test_solution_set[gecode-insured_parcel/total_number.json]",
        "test_solution_set[gecode-medium_parcel/numbers.json]",
        "test_solution_set[highs-insured_parcel/heavy_unsat.json]",
        "test_solution_set[or-tools-insured_parcel/total.json]",
        "test_reused_local_variable[gecode]",
    ),
    "minizinc/patches/variable-without-occurrences.patch": (
        "test_solution_set[chuffed-parcel_price/light.json]",
        "test_solution_set[chuffed-unit_factor/one.json]",
    ),
    "or-tools/patches/01-inverse.patch": (
        "test_solution_set[or-tools-first_index/negative.json]",
        "test_solution_set[or-tools-gift_exchange/negative.json]",
        "test_solution_set[or-tools-new_numbers/four_rooms.json]",
        "test_solution_set[or-tools-new_numbers/three_rooms.json]",
    ),
    "or-tools/patches/02-float-variables.patch": (
        "test_solution_set[or-tools-price_cap/capped.json]",
        "test_solution_set[or-tools-price_cap/loose.json]",
        "test_solution_set[or-tools-whole_price/between_unsat.json]",
        "test_solution_set[or-tools-whole_price/huge_bounds.json]",
        "test_float_objective[or-tools-upper]",
        "test_float_objective[or-tools-lower]",
        "test_large_float_bound[or-tools-excluding]",
    ),
    "picat/patches/double-in-condition.sed": (
        "test_solution_set[picat-exact_multiple/double.json]",
        "test_solution_set[picat-exact_multiple/negative_double.json]",
        "test_solution_set[picat-parcel_price/refund.json]",
    ),
    "picat/patches/known-sign.sed": (
        "test_negative_optimum[picat-1]",
        "test_negative_optimum[picat--1]",
    ),
    "picat/patches/truncated-division.sed": (
        "test_solution_set[picat-quotient/negative_mod.json]",
        "test_negative_division[picat-division_neg_divisor-fixed]",
        "test_negative_division[picat-division_neg_var_divisor-free]",
    ),
    "picat-cp/patches/all-solutions.patch": (
        "test_solution_set[picat-cp-optional_totals/signed.json]",
        "test_solution_set[picat-cp-sparse_search/gaps.json]",
        "test_all_solutions[picat-cp-free]",
        "test_num_solutions[picat-cp-free]",
    ),
    "picat-cp/patches/ignored-annotations.patch": (
        "test_search_strategy[picat-cp-partial_int]",
        "test_search_strategy[picat-cp-conflicting_hint]",
        "test_search_strategy[picat-cp-restart_luby]",
    ),
    "picat-cp/patches/no-searches.patch": ("test_search_strategy[picat-cp-empty_search]",),
    "picat-cp/patches/output-variables.patch": (
        "test_solution_set[picat-cp-approval_votes/one_on_slate.json]",
        "test_solution_set[picat-cp-book_club/sets.json]",
        "test_solution_set[picat-cp-course_plan/chain.json]",
    ),
    "picat-cp/patches/print-text.patch": (
        "test_solution_set[picat-cp-access_cards/doors.json]",
        "test_solution_set[picat-cp-badge_grid/binary.json]",
    ),
    "picat-cp/patches/remainder.patch": (
        "test_solution_set[picat-cp-quotient/negative_mod.json]",
        "test_solution_set[picat-cp-optional_division/missing.json]",
        "test_negative_division[picat-cp-division-fixed]",
        "test_negative_division[picat-cp-division_mixed-free]",
    ),
    "picat-cp/patches/split.patch": (
        "test_split_annotation[picat-cp]",
        "test_search_strategy[picat-cp-indomain_split]",
        "test_search_strategy[picat-cp-indomain_reverse_split]",
        "test_search_strategy_optimisation[picat-cp-split_search]",
    ),
}


def collected_tests() -> set[str]:
    """The names of all conformance tests, with their solvers and instances."""
    command: list[str] = [sys.executable, "-m", "pytest", "tests/conformance", "--collect-only"]
    done: subprocess.CompletedProcess[str] = subprocess.run(
        [*command, "-q", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return {line.partition("::")[2] for line in done.stdout.splitlines() if "::" in line}


def test_every_patch_names_the_tests_that_need_it():
    components: Path = ROOT / "components"
    patches: set[str] = {
        str(path.relative_to(components)) for path in components.glob("*/patches/*")
    }
    assert patches, "no patches found"
    assert sorted(patches - DETECTED_BY.keys()) == [], "patches without an entry"
    assert sorted(DETECTED_BY.keys() - patches) == [], "entries without a patch"
    assert [patch for patch, tests in DETECTED_BY.items() if not tests] == []


def test_the_tests_that_need_a_patch_exist():
    named: set[str] = {test for tests in DETECTED_BY.values() for test in tests}
    assert sorted(named - collected_tests()) == []
