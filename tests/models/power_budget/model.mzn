% Machines that all need the same power. MiniZinc learns the budget only after the constraint.
include "cumulative.mzn";
array[int] of int: start;
int: longest;
int: power;
int: high_budget;
int: limit;
array[index_set(start)] of var 0..longest: duration;
var power..high_budget: budget;
constraint cumulative(start, duration, [power | machine in start], budget);
constraint budget = limit;
solve satisfy;
