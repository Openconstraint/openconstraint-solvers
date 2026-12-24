% Exactly 3 solutions. Zero in the range of x, and the quotient is always 0.
var -2..0: x;
var -9..9: quotient;
var -9..9: remainder;
constraint quotient = x div 3 /\ remainder = x mod 3;
solve satisfy;
