% Search defaults must preserve the discrete choices on a half-unit grid.
include "gecode.mzn";
int: high;
var 0..high: units;
var 0.0..int2float(high)/2.0: value;
constraint 2.0 * value = int2float(units);
solve :: int_default_search(input_order, indomain_min)
      :: float_default_search(first_fail, indomain_split) satisfy;
