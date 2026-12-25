% Reified nvalue: count how many distinct values appear in a short array.
% CP-SAT 9.15 fails to flatten this because ortools_nvalue has no reified form.
include "nvalue.mzn";
int: size;
int: high;
array[1..size] of var 1..high: x;
var 1..high: distinct_count;
var bool: matches;
constraint matches <-> nvalue(distinct_count, x);
solve satisfy;
