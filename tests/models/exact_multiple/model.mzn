% A condition with an equation whose variables have different factors. The Boolean variable may be
% true or false. Picat SAT took 2 * x for 3 * x here.
int: factor;
int: low;
int: high;
var low..high: x;
var low..high: y;
var bool: is_multiple;
constraint is_multiple <-> (y = factor * x);
solve satisfy;
