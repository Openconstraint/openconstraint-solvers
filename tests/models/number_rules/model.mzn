% Two numbers with gaps in their domains, and one rule. In some rules a number depends on itself.
% Huub 100.1.0 gave wrong solutions for the first three rules, and crashed on the others.
include "count_fn.mzn";
set of int: first_values;
set of int: second_values;
string: rule;
var first_values: x;
var second_values: y;
constraint if rule = "absolute" then min([x, y]) = 1 /\ abs(x) != x
  elseif rule = "division" then x div x = y
  elseif rule = "power" then pow(x, y) = x
  elseif rule = "count" then count([x, y], 0) = x
  elseif rule = "maximum" then max([x, y]) = 1
  else [3, -3, 0, 1][x] <= y endif;
solve satisfy;
