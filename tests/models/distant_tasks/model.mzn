% Two short tasks, and a capacity whose product with the time does not fit into 32 bits.
% Choco 6.0.5 found no solution.
include "cumulative.mzn";
int: late;
int: high;
array[1..2] of var {0, late}: start;
var {1, high}: capacity;
constraint cumulative(start, [1, 1], [1, 1], capacity);
solve satisfy;
