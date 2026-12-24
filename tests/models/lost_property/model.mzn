% Is the lost number among the ones that were found? The same for yes and no.
include "member.mzn";
int: rows;
int: columns;
int: low;
int: high;
array[1..rows, 1..columns] of var low..high: found;
array[1..rows, 1..columns] of var bool: heavy;
var low..high: lost;
var bool: lost_heavy;
var bool: is_found;
var bool: weight_fits;
constraint forall(r in 1..rows, c in 1..columns)(heavy[r, c] <-> found[r, c] > 0);
constraint is_found <-> member(found, lost);
constraint weight_fits <-> member(heavy, lost_heavy);
solve satisfy;
