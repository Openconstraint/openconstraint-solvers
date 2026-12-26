% Assign the first digit after the other two have determined it.
include "gecode.mzn";
int: target;
array[1..3] of var 0..1: digit;
constraint sum(digit) = target :: gecode_basic_propagation;
solve :: seq_search([int_search(digit[2..3], first_fail, indomain_max),
                     int_assign([digit[1]], indomain_min)]) satisfy;
