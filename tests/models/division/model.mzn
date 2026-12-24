% Exactly 3 solutions. MiniZinc rounds towards zero: -7 is 3 * -2 - 1.
var -7..-5: x;
var -9..9: quotient;
var -9..9: remainder;
constraint quotient = x div 3 /\ remainder = x mod 3;
solve satisfy;
