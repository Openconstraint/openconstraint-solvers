% Two jobs share a machine or a capacity-limited resource.
include "gecode.mzn";
string: rule;
array[1..2] of var 0..2: start;
array[1..2] of var bool: active;
constraint if rule = "required" then
    forall(active) /\ gecode_schedule_unary(start, [2,1])
  elseif rule = "optional" then gecode_schedule_unary_optional(start, [2,1], active)
  else gecode_schedule_cumulative_optional(start, [2,1], [1,2], active, 2) endif;
constraint forall(i in 1..2)(not active[i] -> start[i] = 0);
solve :: int_search(start, random, indomain_min) satisfy;
