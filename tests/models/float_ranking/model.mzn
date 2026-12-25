% Rank half-unit float scores with arg_max, arg_min and arg_sort.
% Gecode 6.6.3 accepts wrong tie-breaking answers because of its reified float bound propagator.
include "arg_max.mzn";
include "arg_min.mzn";
include "arg_sort.mzn";
int: high;
array[1..2] of var 0..high: units;
array[1..2] of var 0.0..int2float(high) / 2.0: score =
  [int2float(units[i]) / 2.0 | i in 1..2];
var 1..2: highest;
var 1..2: lowest;
array[1..2] of var 1..2: order;
constraint highest = arg_max(score);
constraint lowest = arg_min(score);
constraint order = arg_sort(score);
solve satisfy;
