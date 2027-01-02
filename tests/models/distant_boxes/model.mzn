% Two small boxes on a wide floor: the area of the floor does not fit into 32 bits.
% Choco 6.0.5 found no solution.
include "diffn.mzn";
int: far;
array[1..2] of var {0, far}: x;
array[1..2] of var {0, far}: y;
constraint diffn(x, y, [1, 1], [1, 1]);
solve satisfy;
