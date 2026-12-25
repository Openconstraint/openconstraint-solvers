% Buy units at a price of 1 each, with bounds on the price that need not be whole numbers.
% CP-SAT 9.15 rounds the bounds towards zero: 0.5..3.5 lets in 0 units, and so does 0.5..0.8.
int: low;
int: high;
float: low_price;
float: high_price;
var int: units;
var low_price..high_price: price = int2float(units);
% These come last, so that MiniZinc does not tighten the bounds on the price first.
constraint units >= low;
constraint units <= high;
solve satisfy;
