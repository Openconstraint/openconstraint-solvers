% Each row and column has a single run of filled cells (2). Empty cells are 1.
include "regular.mzn";
set of int: I = 1..5;
array[I] of int: clues = [1, 3, 5, 3, 1];
array[I, I] of var 1..2: grid;

% States 1, 2 and 3 mean before, inside and after the run.
predicate run(array[int] of var int: line, int: size) =
    regular(line, 3, 2, [|1, 2 |3, 2 |3, 0|], 1, {2, 3}) /\
    count(line, 2) = size;

constraint forall(i in I)(run(grid[i, ..], clues[i]) /\ run(grid[.., i], clues[i]));
solve satisfy;
