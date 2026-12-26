% Is the first machine loaded more than the second, or at most as much? The loads are in half units,
% so they are exact in binary. Gecode 6.6.3 gives two equal loads a wrong answer, and so does a patch
% that puts a bound one float too far.
int: high;
array[1..2] of var 0..high: units;
array[1..2] of var 0.0..int2float(high) / 2.0: load =
  [int2float(units[i]) / 2.0 | i in 1..2];
var bool: more;
var bool: at_most;
constraint more <-> load[1] > load[2];
constraint at_most <-> load[1] <= load[2];
solve satisfy;
