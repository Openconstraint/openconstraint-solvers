% Is this the weight and the value of the shopping?
include "knapsack.mzn";
array[int] of int: weight;
array[int] of int: profit;
int: low;
int: high;
int: high_total;
array[index_set(weight)] of var low..high: number;
var low..high_total: total_weight;
var low..high_total: total_profit;
var bool: right;
constraint right <-> knapsack(weight, profit, number, total_weight, total_profit);
solve satisfy;
