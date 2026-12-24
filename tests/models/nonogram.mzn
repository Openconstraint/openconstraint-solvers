% Each row and column has a single run of filled cells (2). Empty cells are 1.
include "regular.mzn";
array[int] of int: row_runs;
array[int] of int: column_runs;
array[index_set(row_runs), index_set(column_runs)] of var 1..2: grid;

% States 1, 2 and 3 mean before, inside and after the run.
predicate run(array[int] of var int: line, int: size) =
    regular(line, 3, 2, [|1, 2 |3, 2 |3, 0|], 1, {2, 3}) /\
    count(line, 2) = size;

constraint forall(i in index_set(row_runs))(run(grid[i, ..], row_runs[i]));
constraint forall(j in index_set(column_runs))(run(grid[.., j], column_runs[j]));
solve satisfy;
