% Mark cells of a grid and sort its columns. The rule limits the marks in each row: 1 for exactly
% one mark, 2 for at most one, 0 for any number.
include "lex_chain_greatereq_orbitope.mzn";
include "lex_chain_lesseq_orbitope.mzn";
int: rows;
int: columns;
int: rule;
array[1..rows, 1..columns] of var 0..1: grid;
var bool: upward;
var bool: downward;
constraint upward <-> lex_chain_lesseq_orbitope(grid, rule);
constraint downward <-> lex_chain_greatereq_orbitope(grid, rule);
solve satisfy;
