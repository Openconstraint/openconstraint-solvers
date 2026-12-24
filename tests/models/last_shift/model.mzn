% A roster ends in shift 2. The paid version charges one extra unit for each such shift.
include "regular.mzn";
include "regular_nfa.mzn";
include "regular_regexp.mzn";
include "cost_regular.mzn";
int: days;
string: rule;
array[1..days] of var 1..2: shift;
var days..2*days: pay;
var bool: accepted;
constraint if rule = "paid" then
    accepted /\ cost_regular(shift, 2, 2, [|1,2|1,2|], 1, {2}, [|1,2|1,2|], pay)
  else
    pay = days /\
    if rule = "pattern" then accepted /\ regular(shift, "(1|2)* 2")
    elseif rule = "guess" then
      accepted /\ regular_nfa(shift, 2, 2, [|{1},{1,2}|{},{}|], 1, {2})
    else accepted <-> regular(shift, 2, {1,2}, [|1,2|1,2|], 1, {2}) endif
  endif;
solve satisfy;
