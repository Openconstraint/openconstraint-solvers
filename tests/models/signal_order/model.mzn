% As word_order, for two arrays of Booleans.
include "lex_greater.mzn";
include "lex_greatereq.mzn";
include "lex_less.mzn";
include "lex_lesseq.mzn";
int: first_length;
int: second_length;
array[1..first_length] of var bool: first;
array[1..second_length] of var bool: second;
var bool: before;
var bool: not_after;
var bool: after;
var bool: not_before;
constraint before <-> lex_less(first, second);
constraint not_after <-> lex_lesseq(first, second);
constraint after <-> lex_greater(first, second);
constraint not_before <-> lex_greatereq(first, second);
solve satisfy;
