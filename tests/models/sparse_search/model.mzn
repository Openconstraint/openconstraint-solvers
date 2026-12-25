% Splitting a domain with holes must keep values on both sides of zero.
set of int: choices;
int: target;
array[0..2] of var choices: x;
include "all_different.mzn";
constraint all_different(x) :: domain;
constraint sum(x) = target :: bounds;
solve :: seq_search([
  int_search([x[1]], input_order, indomain_split),
  int_search([x[0],x[2]], first_fail, indomain_reverse_split)
]) satisfy;
