% A Sudoku with square blocks. Empty cells of the puzzle are 0.
include "all_different.mzn";
int: block;
set of int: I = 1..block*block;
array[I, I] of int: clues;
array[I, I] of var I: grid;
constraint forall(i, j in I where clues[i, j] != 0)(grid[i, j] = clues[i, j]);
constraint forall(i in I)(all_different(grid[i, ..]) /\ all_different(grid[.., i]));
constraint forall(r, c in {1 + block * i | i in 0..block-1})(
    all_different([grid[i, j] | i in r..r+block-1, j in c..c+block-1])
);
solve satisfy;
