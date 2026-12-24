% Send units through a network within a budget. Report the busiest arc's load.
include "network_flow.mzn";
include "maximum.mzn";
array[int, 1..2] of int: arcs;
array[int] of int: balance;
array[index_set_1of2(arcs)] of int: unit_cost;
int: capacity;
int: budget;
array[index_set_1of2(arcs)] of var 0..capacity: flow;
var 0..budget: cost;
var 0..capacity: peak;
constraint network_flow_cost(arcs, balance, unit_cost, flow, cost);
constraint maximum(peak, flow);
solve satisfy;
