% Two ordered sets of days, with an optional gap inside the first shift.
include "gecode.mzn";
int: days;
bool: consecutive;
array[1..2] of var set of 1..days: shift;
var set of 1..days: worked;
var set of 1..days: span_days;
constraint gecode_convex(shift[1], span_days);
constraint if consecutive then
    gecode_convex(shift[1]) /\ gecode_set_sequence(shift) /\ worked = array_union(shift)
  else gecode_set_sequence(shift, worked) endif;
solve :: set_default_search(input_order, indomain_min) satisfy;
