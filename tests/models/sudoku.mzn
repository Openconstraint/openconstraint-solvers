% A 4 by 4 Sudoku with two solutions.
include "all_different.mzn";
set of int: I = 1..4;
array[I, I] of var I: grid;
constraint grid[1, 1] = 1 /\ grid[2, 2] = 4 /\ grid[3, 3] = 4 /\ grid[4, 4] = 1;
constraint forall(i in I)(all_different(grid[i, ..]) /\ all_different(grid[.., i]));
constraint forall(r, c in {1, 3})(
    all_different([grid[i, j] | i in r..r+1, j in c..c+1])
);
solve satisfy;
