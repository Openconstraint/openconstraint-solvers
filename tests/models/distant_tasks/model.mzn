% Two short tasks, and a capacity whose product with the time does not fit into 32 bits.
% Choco 6.0.5 found no solution.
include "cumulative.mzn";
int: far;
int: more;
array[1..2] of var bool: late;
var bool: extended;
constraint cumulative([far * late[i] | i in 1..2], [1, 1], [1, 1], 1 + more * extended);
solve satisfy;
