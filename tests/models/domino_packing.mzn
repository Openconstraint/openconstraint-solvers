% Identical horizontal dominoes on a board, listed from left to right.
include "diffn.mzn";
include "lex_less.mzn";
int: columns;
int: rows;
int: dominoes;
array[1..dominoes] of var 0..columns-2: x;
array[1..dominoes] of var 0..rows-1: y;
constraint diffn(x, y, [2 | i in 1..dominoes], [1 | i in 1..dominoes]);
constraint forall(i in 1..dominoes-1)(lex_less([x[i], y[i]], [x[i+1], y[i+1]]));
solve satisfy;
