% Buy items at a fractional unit price within a float cost range.
% CP-SAT 9.15 takes a single float variable with one linear equation for the objective, drops its
% bounds, and returns invalid answers instead of refusing the model.
int: low;
int: high;
int: min_total;
float: rate;
float: low_cost;
float: high_cost;
var low..high: a;
var low..high: b;
var low_cost..high_cost: cost;
constraint a + b >= min_total;
constraint cost = rate * int2float(a) + rate * int2float(b);
solve satisfy;
