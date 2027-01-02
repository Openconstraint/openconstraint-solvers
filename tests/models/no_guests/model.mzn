% Constraints on the numbers of guests, of whom there can be none.
% Choco 6.0.5 stopped with an error.
include "decreasing.mzn";
include "increasing.mzn";
include "sort.mzn";
include "value_precede.mzn";
include "value_precede_chain.mzn";
int: guests;
array[1..guests] of var 0..2: number;
array[1..guests] of var 0..2: sorted;
array[1..guests] of var bool: late;
var 0..1: table_number;
constraint sort(number, sorted);
constraint increasing(sorted);
constraint increasing(late);
constraint decreasing(number);
constraint value_precede(2, 1, number);
constraint value_precede_chain([2, 1, 0], number);
solve satisfy;
