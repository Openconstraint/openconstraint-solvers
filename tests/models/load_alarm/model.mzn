% An alarm for the weighted loads of two machines, in half units. The search decides it first.
% Without our patch, Gecode 6.6.3 accepts a sum equal to the limit that must be above or below it.
int: high;
array[1..2] of float: weight;
float: limit;
bool: strict;
bool: one_way;  % the alarm requires the condition, but not the other way round
array[1..2] of var 0..high: units;
array[1..2] of var 0.0..int2float(high) / 2.0: load =
  [int2float(units[i]) / 2.0 | i in 1..2];
var bool: alarm;
constraint
  if one_way /\ strict then alarm -> sum(i in 1..2)(weight[i] * load[i]) < limit
  elseif one_way then alarm -> sum(i in 1..2)(weight[i] * load[i]) <= limit
  elseif strict then alarm <-> sum(i in 1..2)(weight[i] * load[i]) < limit
  else alarm <-> sum(i in 1..2)(weight[i] * load[i]) <= limit
  endif;
solve :: seq_search([
  bool_search([alarm], input_order, indomain_min),
  int_search(units, input_order, indomain_min)
]) satisfy;
