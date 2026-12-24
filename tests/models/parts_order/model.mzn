% An optional contract fixes a minimum balance. Negative quantities are returns.
include "all_different.mzn";
int: target;
array[1..3] of var -1..1: units;
var bool: contract;
var bool: exact;
var bool: over;
var -4..4: bill;
constraint contract -> all_different(units);
constraint contract -> 2*units[1] - units[2] + units[3] >= target;
constraint exact <-> 2*units[1] - units[2] + units[3] = target;
constraint over <-> 2*units[1] - units[2] + units[3] > target;
constraint bill = if contract then 3*units[1] - units[3] else abs(units[2]) endif;
solve satisfy;
