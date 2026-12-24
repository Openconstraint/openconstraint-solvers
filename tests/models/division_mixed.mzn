% Exactly 28 solutions. Neither x nor y has a fixed sign, and both include 0.
var -3..3: x;
var -2..2: y;
var -9..9: quotient;
var -9..9: remainder;
constraint quotient = x div y /\ remainder = x mod y;
solve satisfy;
