% Maximise a large float with a bound that is only just too low for the largest x.
% The first version of our patch for CP-SAT 9.15 dropped the bound: it returned x = 1000000.
float: high_cost;
var 0..1000000: x;
var 0.0..high_cost: cost;
constraint cost = int2float(x) + 0.5;
solve maximize cost;
