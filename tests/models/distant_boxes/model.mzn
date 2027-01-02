% Two small boxes on a wide floor: the area of the floor does not fit into 32 bits.
% Choco 6.0.5 found no solution.
include "diffn.mzn";
int: far;
array[1..2] of var bool: right;
array[1..2] of var bool: up;
constraint diffn([far * right[i] | i in 1..2], [far * up[i] | i in 1..2], [1, 1], [1, 1]);
solve satisfy;
