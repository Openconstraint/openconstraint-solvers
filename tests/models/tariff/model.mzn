% Sample the tariff in half units so that the answers are exact integers.
include "piecewise_linear.mzn";
include "piecewise_linear_non_continuous.mzn";
include "neural_net.mzn";
string: rule;
var 0..4: units;
var 0..8: cents;
var 0.0..2.0: x = int2float(units) / 2.0;
var 0.0..4.0: y = int2float(cents) / 2.0;
constraint if rule = "gap" then
    piecewise_linear(x, y, [0.0,1.5], [0.5,2.0], [0.0,2.0], [0.5,3.0])
  elseif rule = "relu" then
    neural_net([x], [1], [y], [2], [0.0,-1.0], [2.0], [1], [1,1], NT_RELU)
  else piecewise_linear(x, y, [0.0,1.0,2.0], [0.0,2.0,3.0]) endif;
solve satisfy;
