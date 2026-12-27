% Does the total load stay within a limit so large that the next float is 1.0 or more higher? The
% search decides it first. All totals are exact. Gecode 6.6.3 finds no answer for both items
% together, or two. A patch that leaves room for rounding accepted a total that is 1.0 above the
% limit. Loads can also be negative and cancel out, so the total is small. Patches lost the 1.0 in
% 1e16 + 1.0 - 1e16 by rounding too early, or lost a total because the value of an item was one float
% below 1. They also lost small loads beside a large one, because the search decided first, and two
% opposite loads near the largest float. Only for Gecode: such a limit is too large for the
% tolerances of CBC, HiGHS and SCIP.
array[int] of float: load;
float: limit;
bool: strict;
array[index_set(load)] of var 0..1: taken;
var bool: within;
constraint
  if strict then within <-> sum(i in index_set(load))(load[i] * taken[i]) < limit
  else within <-> sum(i in index_set(load))(load[i] * taken[i]) <= limit
  endif;
solve :: seq_search([
  bool_search([within], input_order, indomain_max),
  int_search(taken, input_order, indomain_max)
]) satisfy;
