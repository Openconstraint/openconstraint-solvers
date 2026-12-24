% A permutation of 0..5 with adjacent distances 1..5 in any order. All 24 solutions count.
include "all_different.mzn";
array[1..6] of var 0..5: series;
constraint all_different(series);
constraint all_different([abs(series[i+1] - series[i]) | i in 1..5]);
solve satisfy;
