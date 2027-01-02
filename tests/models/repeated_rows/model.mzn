% A table that lists a pair more than once.
% Choco 6.0.5 accepted pairs that are not in it, and then stopped at its own check.
include "table.mzn";
array[int, 1..2] of int: pair;
set of int: first_values;
set of int: second_values;
var first_values: first;
var second_values: second;
constraint table([first, second], pair);
solve satisfy;
