% A permutation of 0..n-1 with adjacent distances 1..n-1 in any order.
include "all_different.mzn";
int: n;
array[1..n] of var 0..n-1: series;
constraint all_different(series);
constraint all_different([abs(series[i+1] - series[i]) | i in 1..n-1]);
solve satisfy;
