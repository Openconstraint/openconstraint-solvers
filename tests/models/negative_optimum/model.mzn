% The objective is 4 * x if sign is 1, and -4 * x if it is -1, in steps that Picat SAT encodes one by
% one. It stopped at x = 0, and said that this is the optimum.
int: sign;
var -1..1: x;
var -2..2: double;
var -3..3: rest;
constraint double = 2 * x;
constraint rest = sign * (double - x);
solve maximize 2 * rest + sign * double;
