% People swap seats in pairs, or stay where they are. A seat outside the room swaps with nobody.
include "symmetric_all_different.mzn";
int: first;
int: last;
int: low;
int: high;
array[first..last] of var low..high: seat;
var bool: in_pairs;
constraint in_pairs <-> symmetric_all_different(seat);
solve satisfy;
