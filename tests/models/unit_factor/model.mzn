% A product in two conditions. Its factor is a variable that gets its only value after them. If
% that is 1, MiniZinc 2.11.1 crashed while it simplified the second condition.
int: fixed_factor;
int: high;
var 1..2: factor;
var 1..high: x;
var 1..3 * high: y;
var bool: a;
var bool: b;
constraint a -> (y = factor * x);
constraint b <-> (factor * x + 2 * x = y);
constraint factor = fixed_factor;
solve satisfy;
