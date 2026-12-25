% Maximise or minimise an integer variable bounded only through a float variable.
% With cost = 0.5 * x: for cost in 0.0..3.0 the largest x is 6; for cost in 2.0..5.0 the smallest
% x is 4. CP-SAT 9.15 drops the bounds on cost and returns x = 10.
int: sign;
float: low_cost;
float: high_cost;
var 0..10: x;
var low_cost..high_cost: cost;
constraint cost = 0.5 * int2float(x);
solve maximize sign * x;
