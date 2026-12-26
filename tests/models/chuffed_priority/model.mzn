% Each job delegates its search to its start time. A fixed start has range size one.
include "chuffed.mzn";
include "cumulative.mzn";
int: latest;
array[1..3] of var 0..latest: start;
array[1..3] of var 1..latest+1: remaining;
constraint forall(i in 1..3)(remaining[i] = range_size(start[i]));
constraint cumulative(start, [2,1,1], [1,2,1], 2)
  :: tt_filt(true) :: ttef_check(true) :: ttef_filt(true);
solve :: priority_search(start, [
  int_search([start[1]], smallest_largest, indomain_min),
  int_search([start[2]], largest_smallest, indomain_max),
  int_search([start[3]], random_order, indomain_min)
], first_fail, complete) satisfy;
