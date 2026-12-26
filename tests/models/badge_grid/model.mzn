% Older spellings of the lexicographic constraints compare rows and columns.
include "lex_less.mzn";
include "lex_lesseq.mzn";
include "lex_chain_lesseq.mzn";
int: width;
array[1..2, 1..width] of var bool: mark;
var bool: earlier;
var bool: in_order;
var bool: columns;
constraint earlier <-> lex_lt(mark[1,..], mark[2,..]);
constraint in_order <-> lex_leq(mark[1,..], mark[2,..]);
constraint columns <-> lex_chain(mark);
solve :: bool_search(mark, input_order, indomain_min) satisfy;
