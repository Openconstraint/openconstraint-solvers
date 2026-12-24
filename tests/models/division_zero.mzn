% Exactly 5 solutions. Zero in the range of x, negative and zero quotients.
var -4..0: x;
var -9..9: quotient;
var -9..9: remainder;
constraint quotient = x div 3 /\ remainder = x mod 3;
solve satisfy;
