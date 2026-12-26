% Maximise a float with bounds of its own.
% CP-SAT 9.15 drops the bounds: with a rate of 0.5 and a cost of at most 3.0 it returns 4.5.
float: rate;
float: fee;
float: low_cost;
float: high_cost;
int: most;
var 0..3: a;
var 0..6: b;
var low_cost..high_cost: cost;
constraint cost = rate * int2float(a) + rate * int2float(b) + fee;
constraint a <= most;
solve maximize cost;
