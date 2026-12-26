% The automaton rejects adjacent work days. Try both MDD explanation policies.
include "chuffed.mzn";
include "regular.mzn";
bool: greedy;
array[1..3] of var 1..2: shift;
ann: policy = if greedy then mdd([explain_greedy, store_explanations])
              else mdd([explain_minimal, discard_explanations]) endif;
constraint regular(shift, 2, 2, [|1,2|1,0|], 1, {1,2}) :: policy;
solve :: int_search(shift, random_order, indomain_min) satisfy;
