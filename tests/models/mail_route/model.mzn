% Send mail between offices, whose numbers need not start at 1.
% Choco 6.0.5 stopped with an error.
include "network_flow.mzn";
int: first_office;
array[int, 1..2] of int: route;
array[int] of int: surplus;
array[int] of int: price;
bool: priced;
array[index_set_1of2(route)] of var 0..2: bags;
var 0..6: cost;
array[int] of int: balance =
  array1d(first_office..first_office + length(surplus) - 1, surplus);
constraint if priced then network_flow_cost(route, balance, price, bags, cost)
  else network_flow(route, balance, bags) /\ cost = 0 endif;
solve satisfy;
