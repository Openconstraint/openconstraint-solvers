% Exactly 3 solutions. Negative divisor with positive dividend: 5 = -3 * -1 + 2.
var 5..7: x;
var -9..9: quotient;
var -9..9: remainder;
constraint quotient = x div -3 /\ remainder = x mod -3;
solve satisfy;
