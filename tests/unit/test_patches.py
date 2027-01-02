"""Checks that every patch names the conformance tests that notice when it is missing.

The unit tests cannot build a solver, so they only check the names. Before adding a test here, build
the component without the patch and see the test fail for the expected reason.
"""

import subprocess
import sys
from pathlib import Path

ROOT: Path = Path(__file__).parents[2]

# We saw each of these tests fail on a build without the patch, or without one of its changes where
# a comment says so: on 2027-01-02 for Choco, bounds-in-a-gap, fixed-variable-in-diagram,
# forgotten-negation, open-sign-of-sum and the second test of espresso-without-bits, on 2027-01-01
# for Huub, Pumpkin, SCIP, Chuffed 10 to 12 and the two scip-cumulative patches, and on 2026-12-25
# or 2026-12-26 for the others.
DETECTED_BY: dict[str, tuple[str, ...]] = {
    # Which of these limits ends during pre-processing depends on the machine and its load, so
    # usually only some of them fail. No test reaches the lines that keep an earlier solution.
    "cbc/patches/time-limit-is-not-infeasible.patch": (
        "test_cbc_stopped_in_preprocessing[0.53]",
        "test_cbc_stopped_in_preprocessing[0.56]",
        "test_cbc_stopped_in_preprocessing[0.6]",
        "test_cbc_stopped_in_preprocessing[0.69]",
    ),
    # Choco does not compile without it, so this stands for every test.
    "choco/patches/01-without-unshipped-parts.patch": ("test_satisfaction[choco]",),
    "choco/patches/02-all-solutions-status.patch": (
        "test_all_solutions[choco-enumerate-fixed]",
        "test_all_solutions[choco-enumerate-free]",
        "test_choco_finds_all_solutions_with_every_option[-a -p 4]",
    ),
    "choco/patches/03-count-different-solutions.patch": (
        # Only the counting was left out, as patch 32 changes the lines next to it.
        "test_choco_counts_a_repeated_solution_once[fixed]",
        "test_choco_counts_a_repeated_solution_once[free]",
    ),
    "choco/patches/04-arg-min-max.patch": (
        "test_solution_set[choco-first_index/four.json]",
        "test_solution_set[choco-first_index/negative.json]",
        "test_solution_set[choco-first_index/zero.json]",
        "test_solution_set[choco-first_match/both.json]",
        "test_solution_set[choco-first_match/negative.json]",
        "test_solution_set[choco-long_jump/negative.json]",
        "test_solution_set[choco-long_jump/offset.json]",
    ),
    "choco/patches/05-bin-packing.patch": (
        # Only the library files were left out, as patch 26 changes the same lines of Java.
        "test_solution_set[choco-van_loads/zero_based.json]",
        "test_solution_set[choco-van_loads/zero_based_limits.json]",
    ),
    "choco/patches/06-strict-disjunctive.patch": (
        "test_solution_set[choco-interview_slots/strict_empty.json]",
    ),
    "choco/patches/07-order-of-sets.patch": ("test_solution_set[choco-earlier_team/strict.json]",),
    "choco/patches/08-among.patch": (
        "test_solution_set[choco-colour_count/duplicates.json]",
        "test_solution_set[choco-ticket_numbers/closed.json]",
        "test_solution_set[choco-ticket_numbers/issued.json]",
        "test_solution_set[choco-ticket_numbers/no_repeats_unsat.json]",
        "test_solution_set[choco-ticket_numbers/open.json]",
    ),
    "choco/patches/09-order-of-sets-in-condition.patch": (
        "test_solution_set[choco-set_order/singletons.json]",
    ),
    "choco/patches/10-regular-without-accepted-word.patch": (
        "test_solution_set[choco-last_shift/no_days_unsat.json]",
        "test_solution_set[choco-nurse_rostering/day_after_night_unsat.json]",
    ),
    "choco/patches/11-lex-of-different-lengths.patch": (
        "test_solution_set[choco-signal_order/longer.json]",
        "test_solution_set[choco-signal_order/prefix.json]",
        "test_solution_set[choco-word_order/longer_first.json]",
        "test_solution_set[choco-word_order/longer_unsat.json]",
        "test_solution_set[choco-word_order/prefix.json]",
    ),
    "choco/patches/12-lex2-in-condition.patch": (
        "test_solution_set[choco-balanced_grid/2x4.json]",
        "test_solution_set[choco-balanced_grid/3x3.json]",
        "test_solution_set[choco-balanced_grid/one_column_unsat.json]",
        "test_solution_set[choco-sorted_grid/binary.json]",
        "test_solution_set[choco-sorted_grid/tall_strict.json]",
        "test_solution_set[choco-sorted_grid/wide.json]",
    ),
    "choco/patches/13-search-without-strategy.patch": (
        "test_search_strategy[choco-empty_search]",
        "test_search_strategy[choco-empty_array]",
        "test_search_strategy[choco-nested_empty_search]",
        "test_search_strategy[choco-nested_warm_start]",
    ),
    "choco/patches/14-more-search-annotations.patch": (
        "test_search_strategy[choco-impact]",
        "test_search_strategy[choco-indomain_split_random]",
        "test_search_strategy[choco-outdomain_min]",
        "test_search_strategy[choco-outdomain_max]",
        "test_search_strategy[choco-outdomain_median]",
        "test_search_strategy[choco-outdomain_random]",
        "test_search_strategy[choco-set_search_outdomain]",
    ),
    "choco/patches/15-lex2.patch": (
        "test_solution_set[choco-balanced_grid/2x4.json]",
        "test_solution_set[choco-balanced_grid/3x3.json]",
        "test_solution_set[choco-repeated_cell/negative.json]",
        "test_solution_set[choco-sorted_grid/tall_strict.json]",
        "test_solution_set[choco-sorted_grid/wide.json]",
    ),
    "choco/patches/16-areas-in-diffn.patch": ("test_solution_set[choco-distant_boxes/wide.json]",),
    "choco/patches/17-tasks-without-duration.patch": ("test_optimum[choco-short_visit]",),
    "choco/patches/18-if-then-else.patch": (
        "test_solution_set[choco-limited_price/impossible.json]",
    ),
    "choco/patches/19-cumulative-overflow.patch": (
        "test_solution_set[choco-distant_boxes/wide.json]",
        "test_solution_set[choco-distant_tasks/wide.json]",
    ),
    "choco/patches/20-table-with-repeated-rows.patch": (
        "test_solution_set[choco-repeated_rows/three_times.json]",
    ),
    "choco/patches/21-network-flow.patch": (
        "test_solution_set[choco-mail_route/from_zero.json]",
        "test_solution_set[choco-mail_route/from_zero_without_price.json]",
        "test_solution_set[choco-mail_route/without_price.json]",
    ),
    "choco/patches/22-counts-out-of-range.patch": (
        "test_solution_set[choco-club_quorum/fewer_than_none_unsat.json]",
        "test_solution_set[choco-club_quorum/more_than_all_unsat.json]",
        "test_solution_set[choco-club_quorum/more_than_voters_unsat.json]",
        "test_solution_set[choco-club_quorum/negative_limit_unsat.json]",
        "test_solution_set[choco-vote_count/fewer_than_none_unsat.json]",
        "test_solution_set[choco-vote_count/large_quorum_unsat.json]",
    ),
    "choco/patches/23-superset.patch": ("test_solution_set[choco-group_rights/two.json]",),
    "choco/patches/24-power-with-negative-exponent.patch": (
        "test_solution_set[choco-powers/negative_exponent.json]",
    ),
    "choco/patches/25-search-without-sets.patch": ("test_optimum[choco-free_members_opt]",),
    "choco/patches/26-packing-of-nothing.patch": (
        "test_solution_set[choco-van_loads/no_parcels.json]",
    ),
    "choco/patches/27-empty-arrays.patch": ("test_solution_set[choco-no_guests/none.json]",),
    "choco/patches/28-load-of-unreachable-bin.patch": (
        "test_solution_set[choco-unused_van/one_parcel.json]",
        "test_solution_set[choco-unused_van/two_parcels.json]",
    ),
    "choco/patches/29-equality-of-mixed-domains.patch": (
        "test_solution_set[choco-round_price/expensive.json]",
        "test_solution_set[choco-round_price/total_first.json]",
    ),
    "choco/patches/30-repeated-variables.patch": (
        "test_solution_set[choco-own_count/four_unsat.json]",
        "test_solution_set[choco-repeated_cell/positive.json]",
        "test_solution_set[choco-whole_crew/one_more_unsat.json]",
    ),
    "choco/patches/31-restarts-for-all-solutions.patch": (
        # Only its statement was left out, as patch 32 changes the lines next to it.
        "test_solution_set[choco-queens_with_restarts/constant.json]",
        "test_solution_set[choco-queens_with_restarts/luby.json]",
    ),
    "choco/patches/32-repeated-solutions.patch": (
        "test_choco_finds_each_solution_once[3-fixed]",
        "test_choco_finds_each_solution_once[3-free]",
        "test_choco_finds_each_solution_once[20-fixed]",
        "test_choco_finds_each_solution_once[20-free]",
    ),
    "choco/patches/33-large-exponents.patch": (
        "test_solution_set[choco-powers/large_exponents.json]",
    ),
    "chuffed/patches/01-round-division-towards-zero.patch": (
        "test_solution_set[chuffed-quotient/negative_mod.json]",
        "test_all_solutions[chuffed-division_neg_divisor-fixed]",
        "test_all_solutions[chuffed-division_neg_var_divisor-free]",
        "test_zero_divisor[chuffed-lowest]",
        "test_zero_divisor[chuffed-highest]",
    ),
    "chuffed/patches/02-non-sign-fixed-division.patch": (
        "test_solution_set[chuffed-quotient/mixed_div.json]",
        "test_solution_set[chuffed-optional_division/missing.json]",
        "test_all_solutions[chuffed-division_mixed-fixed]",
        "test_all_solutions[chuffed-division_mixed-free]",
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
    "chuffed/patches/05-value-choice-is-a-hint.patch": (
        "test_search_strategy[chuffed-indomain_middle]",
        "test_search_strategy[chuffed-indomain_random]",
        "test_search_strategy[chuffed-bool_search_random]",
    ),
    "chuffed/patches/06-minimum-spanning-tree.patch": (
        "test_solution_set[chuffed-chuffed_tree/equal_costs.json]",
        "test_solution_set[chuffed-chuffed_tree/one_node.json]",
        "test_solution_set[chuffed-chuffed_tree/triangle.json]",
        "test_solution_set[chuffed-chuffed_tree/two_parts_unsat.json]",
        "test_chuffed_tree_refuses[reversed]",
        "test_chuffed_tree_refuses[same]",
    ),
    # one_group detects the upper-bound fix, shared_booking the repeated variable and nobody
    # the empty array. The explanation test detects writes when --lazy is off.
    "chuffed/patches/07-implied-all-different.patch": (
        "test_solution_set[chuffed-parts_order/signed.json]",
        "test_solution_set[chuffed-separate_rooms/nobody.json]",
        "test_solution_set[chuffed-separate_rooms/one_group.json]",
        "test_solution_set[chuffed-separate_rooms/shared_booking.json]",
        "test_solution_set[chuffed-separate_rooms/two_groups.json]",
        "test_chuffed_without_explanations",
    ),
    "chuffed/patches/08-int-pow-signs.patch": (
        "test_solution_set[chuffed-powers/signed.json]",
        "test_solution_set[chuffed-chuffed_powers/large_bound.json]",
        "test_solution_set[chuffed-chuffed_powers/wrapped_bound.json]",
    ),
    "chuffed/patches/09-integer-range.patch": ("test_chuffed_refuses_large_integers",),
    "chuffed/patches/10-element-without-values.patch": (
        "test_solution_set[chuffed-price_lookup/gap_unsat.json]",
        "test_solution_set[chuffed-number_rules/element_unsat.json]",
    ),
    "chuffed/patches/11-regular-short-arrays.patch": (
        "test_solution_set[chuffed-last_shift/one_day.json]",
        "test_solution_set[chuffed-last_shift/no_days.json]",
    ),
    "chuffed/patches/12-strict-disjunctive-empty-tasks.patch": (
        "test_solution_set[chuffed-interview_slots/strict_empty.json]",
        "test_solution_set[chuffed-interview_slots/strict_one_empty.json]",
        "test_solution_set[chuffed-meeting_room/both_empty.json]",
    ),
    "gecode/patches/01-channel-set-to-booleans.patch": (
        "test_solution_set[gecode-prize_tour/little_time.json]",
    ),
    # above_rounded also fails if the bounds leave no room for rounding. The other instances of
    # price_alerts and gecode_large_loads also fail if the patch keeps the variable for the sum and
    # puts its bound at the limit. gecode_large_loads and test_gecode_bound_that_leaves_one_value
    # fail if that bound is 1e-9 beyond the limit. The last one passes without the patch, and fails
    # without the rule for small terms. gecode_large_loads/cancelled also passes without the patch,
    # and fails if the patch rounds the sum after every step. one_float does too, and fails if a
    # bound leaves two neighbouring floats. largest and lowest pass without the patch as well, and
    # fail without the check for the largest float. small_loads fails without the rule for small
    # terms, and also if each small term is rounded up on its own. Gecode without the patch refuses
    # opposite_loads. It fails if a large negative sum turns into -inf. The price_first cases of
    # test_gecode_neighbouring_floats fail without the patch, and if it compares the float that
    # is not printed. The condition_first cases pass without the patch. below_zero fails if a
    # bound keeps no extra float.
    "gecode/patches/02-strict-float-bounds.patch": (
        "test_solution_set[gecode-float_ranking/two_scores.json]",
        "test_solution_set[gecode-float_trend/half_units.json]",
        "test_solution_set[gecode-gecode_large_loads/at_most.json]",
        "test_solution_set[gecode-gecode_large_loads/below.json]",
        "test_solution_set[gecode-gecode_large_loads/largest.json]",
        "test_solution_set[gecode-gecode_large_loads/lowest.json]",
        "test_solution_set[gecode-gecode_large_loads/opposite_loads.json]",
        "test_solution_set[gecode-gecode_large_loads/small_loads.json]",
        "test_solution_set[gecode-load_alarm/at_most_other.json]",
        "test_solution_set[gecode-load_alarm/below_other.json]",
        "test_solution_set[gecode-load_alarm/below_other_if_on.json]",
        "test_solution_set[gecode-load_alarm/first_at_most.json]",
        "test_solution_set[gecode-load_alarm/first_below.json]",
        "test_solution_set[gecode-load_alarm/total_at_most.json]",
        "test_solution_set[gecode-load_alarm/total_below.json]",
        "test_solution_set[gecode-load_order/two.json]",
        "test_solution_set[gecode-price_alerts/above.json]",
        "test_solution_set[gecode-price_alerts/above_rounded.json]",
        "test_solution_set[gecode-price_alerts/at_most.json]",
        "test_solution_set[gecode-price_alerts/below.json]",
        "test_gecode_bound_that_leaves_one_value",
        "test_gecode_neighbouring_floats[above_zero-price_first]",
        "test_gecode_neighbouring_floats[below_zero-price_first]",
    ),
    "gecode/patches/03-no-restarts-for-all-solutions.patch": (
        "test_search_strategy[gecode-restart_luby]",
        "test_search_strategy[gecode-restart_geometric]",
        "test_search_strategy[gecode-restart_linear]",
        "test_search_strategy[gecode-restart_constant]",
    ),
    # MiniZinc crashed with every solver.
    "minizinc/patches/bounds-in-a-gap.patch": (
        "test_solution_set[gecode-voucher_price/gap_unsat.json]",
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
    "minizinc/patches/reified-all-disjoint.patch": (
        "test_solution_set[gecode-reified_sets/partition.json]",
        "test_solution_set[or-tools-reified_sets/partition.json]",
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
    # Without the patch, SCIP answers all of these wrongly.
    "minizinc/patches/scip-cumulative-before-zero.patch": (
        "test_solution_set[scip-team_starts/early_unsat.json]",
        "test_solution_set[scip-team_starts/no_staff_unsat.json]",
        "test_optimum[scip-night_shifts]",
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
    # bool2int and equal_arrays fail when the checks for calls and operators are removed,
    # respectively. With variable-defined-by-constraint in place, parcel_quote passes even if
    # nctx.promised = ctx.needed is removed. function and function_bool2int fail if the line is
    # removed (inheriting ctx.promised) or if the promise is always kept.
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
    # number.json, total_number.json and medium_parcel/numbers.json notice the bool2int change.
    # operator.json was the only failure when both operator reuse checks were removed.
    # reused_inverse and reused_pair failed before the patch kept the call's definedness.
    # The exact cases also failed when the call was flattened in root context.
    # The other reused_cost cases pass without the patch. On builds that flattened a call again and
    # did not require equal results, low_unsat and price failed. share failed if the second call was
    # not in root context, and price if only the values had to be equal, not the definedness.
    # crate_order also failed if a reused operator did not mark the function around it.
    # shared_choice failed when every free variable in a positive context forced a fresh call.
    "minizinc/patches/value-only-in-one-context.patch": (
        "test_solution_set[chuffed-insured_parcel/total.json]",
        "test_solution_set[gecode-crate_order/signed.json]",
        "test_solution_set[gecode-insured_parcel/guarded.json]",
        "test_solution_set[gecode-insured_parcel/number.json]",
        "test_solution_set[gecode-insured_parcel/operator.json]",
        "test_solution_set[gecode-insured_parcel/total.json]",
        "test_solution_set[gecode-insured_parcel/total_number.json]",
        "test_solution_set[gecode-medium_parcel/numbers.json]",
        "test_solution_set[gecode-reused_cost/cost.json]",
        "test_solution_set[gecode-reused_inverse/required.json]",
        "test_solution_set[gecode-reused_pair/array.json]",
        "test_solution_set[gecode-reused_pair/array_exact.json]",
        "test_solution_set[gecode-reused_pair/tuple.json]",
        "test_solution_set[gecode-reused_pair/tuple_exact.json]",
        "test_solution_set[gecode-shared_choice/odd.json]",
        "test_solution_set[highs-insured_parcel/heavy_unsat.json]",
        "test_solution_set[or-tools-insured_parcel/total.json]",
        "test_reused_local_variable[gecode]",
    ),
    # Both cases need declaration ordering and the reversed equality. every_weight also needs
    # mixed integer context, and special needs the definition to be flattened without deferral.
    "minizinc/patches/variable-defined-by-constraint.patch": (
        "test_solution_set[gecode-defined_price/every_weight.json]",
        "test_solution_set[gecode-defined_price/special.json]",
    ),
    "minizinc/patches/variable-without-occurrences.patch": (
        "test_solution_set[chuffed-parcel_price/light.json]",
        "test_solution_set[chuffed-unit_factor/one.json]",
    ),
    "pumpkin/patches/01-set-in-constant.patch": (
        "test_solution_set[pumpkin-chosen_member/outside_unsat.json]",
    ),
    # Without the patch, SCIP never ends on the oversized task and the test harness kills it.
    "scip/patches/01-cumulative-no-dual-presolve.patch": (
        "test_optimum[scip-loading_dock]",
        "test_solution_set[scip-team_starts/oversized_unsat.json]",
        "test_solution_set[scip-team_starts/understaffed_unsat.json]",
        "test_solution_set[scip-team_starts/repeated_team.json]",
    ),
    # Without the patch, SCIP never ends and the test harness kills it.
    "scip/patches/02-cumulative-time-table-position.patch": (
        "test_solution_set[scip-follow_up/busy_delivery.json]",
    ),
    # We saw these fail on 2027-01-01. Without any patch, the test of 03 passes: only 05 needs it.
    "huub/patches/01-no-overlap.patch": ("test_solution_set[huub-picture_wall/line.json]",),
    "huub/patches/02-disjunctive.patch": (
        "test_solution_set[huub-interview_slots/gap_unsat.json]",
        "test_solution_set[huub-interview_slots/strict_empty.json]",
        "test_solution_set[huub-meeting_room/both_empty.json]",
    ),
    "huub/patches/03-integer-comparisons.patch": (
        "test_solution_set[huub-absent_number/three_players.json]",
    ),
    "huub/patches/04-unification-and-element-index.patch": (
        "test_solution_set[huub-chosen_member/outside_unsat.json]",
        "test_solution_set[huub-number_rules/element_unsat.json]",
    ),
    "huub/patches/05-linear-without-terms.patch": (
        "test_solution_set[huub-number_rules/absolute_unsat.json]",
    ),
    "huub/patches/06-all-different.patch": (
        "test_solution_set[huub-locker_numbers/six.json]",
        "test_solution_set[huub-locker_numbers/seven_by_domain.json]",
    ),
    "huub/patches/07-precede-chains.patch": (
        "test_solution_set[huub-guest_numbers/mixed.json]",
        "test_solution_set[huub-team_partition/five_in_three.json]",
    ),
    "huub/patches/08-minimum-over-a-gap.patch": (
        "test_solution_set[huub-number_rules/maximum_unsat.json]",
    ),
    "huub/patches/09-cumulative-before-time-zero.patch": (
        "test_solution_set[huub-kitchen_power/before_midnight.json]",
    ),
    "huub/patches/10-regular-with-one-variable.patch": (
        "test_solution_set[huub-last_shift/one_day.json]",
    ),
    "huub/patches/11-linear-limits.patch": (
        "test_solution_set[huub-unbounded_balance/negative.json]",
        "test_optimum[huub-unbounded_profit]",
    ),
    "huub/patches/12-alias-of-itself.patch": (
        "test_solution_set[huub-number_rules/count_unsat.json]",
    ),
    "huub/patches/13-division-and-power.patch": (
        "test_solution_set[huub-number_rules/division_unsat.json]",
        "test_solution_set[huub-number_rules/power_unsat.json]",
    ),
    "huub/patches/14-eager-reasons.patch": (
        "test_solution_set[huub-ticket_numbers/no_repeats_unsat.json]",
    ),
    "huub/patches/15-cumulative-and-no-overlap.patch": (
        "test_solution_set[huub-diagonal_stalls/crowded_unsat.json]",
        "test_solution_set[huub-team_starts/understaffed_unsat.json]",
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
        "test_optimum[or-tools-float_objective/upper]",
        "test_optimum[or-tools-float_objective/lower]",
        "test_optimum[or-tools-large_float_bound/excluding]",
    ),
    # always needs the fixed-zero check. The other cases need zero removed from a variable domain.
    "or-tools/patches/03-divisor-domain.patch": (
        "test_solution_set[or-tools-lift_stops/long_stops.json]",
        "test_solution_set[or-tools-lift_stops/negative.json]",
        "test_solution_set[or-tools-lift_stops/with_rest.json]",
        "test_zero_divisor[or-tools-lowest]",
        "test_zero_divisor[or-tools-highest]",
        "test_zero_divisor[or-tools-always]",
    ),
    "or-tools/patches/04-reified-nvalue.patch": (
        "test_solution_set[or-tools-reified_nvalue/three_items.json]",
    ),
    "or-tools/patches/05-number-in-annotation.patch": (
        "test_search_strategy[or-tools-restart_geometric]",
        "test_search_strategy_optimisation[or-tools-restart_geometric]",
    ),
    "or-tools/patches/06-fixed-position-in-arg-max.patch": (
        "test_solution_set[or-tools-first_index/fixed_place.json]",
        "test_solution_set[or-tools-score_ranking/fixed_lowest.json]",
    ),
    "picat/patches/double-in-condition.sed": (
        "test_solution_set[picat-exact_multiple/double.json]",
        "test_solution_set[picat-exact_multiple/negative_double.json]",
        "test_solution_set[picat-parcel_price/refund.json]",
    ),
    # The second test notices a patch that fails on an empty table instead of returning a clause.
    "picat/patches/espresso-without-bits.patch": (
        "test_optimum[picat-signed_choice/five]",
        "test_solution_set[picat-fixed_switches/three.json]",
    ),
    "picat/patches/fixed-variable-in-diagram.sed": ("test_optimum[picat-empty_seats]",),
    "picat/patches/forgotten-negation.sed": (
        "test_solution_set[picat-number_rules/count_unsat.json]",
    ),
    "picat/patches/known-sign.sed": (
        "test_optimum[picat-negative_optimum/1]",
        "test_optimum[picat-negative_optimum/-1]",
    ),
    "picat/patches/open-sign-of-sum.sed": ("test_optimum[picat-early_start]",),
    "picat-cp/patches/all-solutions.patch": (
        "test_solution_set[picat-cp-optional_totals/signed.json]",
        "test_solution_set[picat-cp-sparse_search/gaps.json]",
        "test_all_solutions[picat-cp-enumerate-free]",
        "test_num_solutions[picat-cp-free]",
    ),
    "picat-cp/patches/empty-sum.patch": ("test_solution_set[picat-cp-team_skills/no_skills.json]",),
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
        "test_all_solutions[picat-cp-division-fixed]",
        "test_all_solutions[picat-cp-division_mixed-free]",
    ),
    "picat-cp/patches/split.patch": (
        "test_solution_set[picat-cp-split]",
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


def test_every_patch_names_the_tests_that_need_it() -> None:
    components: Path = ROOT / "components"
    patches: set[str] = {
        str(path.relative_to(components)) for path in components.glob("*/patches/*")
    }
    assert patches, "no patches found"
    assert sorted(patches - DETECTED_BY.keys()) == [], "patches without an entry"
    assert sorted(DETECTED_BY.keys() - patches) == [], "entries without a patch"
    assert [patch for patch, tests in DETECTED_BY.items() if not tests] == []


def test_the_tests_that_need_a_patch_exist() -> None:
    named: set[str] = {test for tests in DETECTED_BY.values() for test in tests}
    assert sorted(named - collected_tests()) == []
