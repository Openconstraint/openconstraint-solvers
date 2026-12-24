% Sort the rows and the columns of a grid, with or without equal neighbours.
include "lex2.mzn";
include "lex2_strict.mzn";
include "strict_lex2.mzn";
int: rows;
int: columns;
int: low;
int: high;
array[1..rows, 1..columns] of var low..high: grid;
var bool: is_sorted;
var bool: all_differ;
constraint is_sorted <-> lex2(grid);
constraint all_differ <-> lex2_strict(grid);
constraint all_differ <-> strict_lex2(grid);
solve satisfy;
