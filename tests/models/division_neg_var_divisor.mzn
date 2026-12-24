% Exactly 9 solutions. The divisor is a variable and always negative: 5 = -2 * -2 + 1.
var 5..7: x;
var -3..-1: y;
var -9..9: quotient;
var -9..9: remainder;
constraint quotient = x div y /\ remainder = x mod y;
solve satisfy;
