% Five pigeons, four holes: no solution.
include "alldifferent.mzn";
array[1..5] of var 1..4: hole;
constraint alldifferent(hole);
solve satisfy;
