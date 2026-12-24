% Each row has both colours and the same number of black cells (1).
% The rows and the columns are ordered lexicographically.
include "all_equal.mzn";
include "lex2.mzn";
include "member.mzn";
int: rows;
int: columns;
array[1..rows, 1..columns] of var 0..1: grid;
constraint member(grid[1, ..], 0) /\ member(grid[1, ..], 1);
constraint all_equal([sum(grid[i, ..]) | i in 1..rows]);
constraint lex2(grid);
solve satisfy;
