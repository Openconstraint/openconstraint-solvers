% The optimum is 34, at x = 6 and y = 4.
var 0.0..10.0: x;
var 0.0..10.0: y;
constraint x + 2.0 * y <= 14.0;
constraint 3.0 * x - y >= 0.0;
constraint x - y <= 2.0;
solve maximize 3.0 * x + 4.0 * y;
