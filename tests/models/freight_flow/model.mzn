% Every depot must send or get a fixed amount. Is that right, and is this the cost?
include "network_flow.mzn";
array[int, 1..2] of int: route;
array[int] of int: balance;
array[int] of int: price;
int: low;
int: high;
int: high_cost;
array[index_set_1of2(route)] of var low..high: flow;
var 0..high_cost: cost;
var bool: balanced;
var bool: right_cost;
constraint balanced <-> network_flow(route, balance, flow);
constraint right_cost <-> network_flow_cost(route, balance, price, flow, cost);
solve satisfy;
