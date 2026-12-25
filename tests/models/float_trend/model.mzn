% Check monotone trends on half-unit float measurements.
% Gecode 6.6.3 accepts wrong solutions when equal floats satisfy the negated reified bound.
include "decreasing.mzn";
include "increasing.mzn";
include "strictly_decreasing.mzn";
include "strictly_increasing.mzn";
int: high;
array[1..2] of var 0..high: units;
array[1..2] of var 0.0..int2float(high) / 2.0: reading =
  [int2float(units[i]) / 2.0 | i in 1..2];
var bool: non_decreasing;
var bool: rising;
var bool: non_increasing;
var bool: falling;
constraint non_decreasing <-> increasing(reading);
constraint rising <-> strictly_increasing(reading);
constraint non_increasing <-> decreasing(reading);
constraint falling <-> strictly_decreasing(reading);
solve satisfy;
