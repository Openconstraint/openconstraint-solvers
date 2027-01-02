% Sort the rows and the columns of a grid in which one variable is in two cells.
% Choco 6.0.5 accepted grids that are not sorted, and then stopped at its own check.
include "strict_lex2.mzn";
set of int: above;
set of int: below;
int: corner;
var above: shared;
var below: single;
constraint strict_lex2([|shared, shared|single, corner|]);
solve satisfy;
