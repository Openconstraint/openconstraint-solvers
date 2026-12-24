% Exactly 6 solutions. Sign-fixed variable divisor with negative dividend.
var -7..-5: x;
var 2..3: y;
var -9..9: quotient;
var -9..9: remainder;
constraint quotient = x div y /\ remainder = x mod y;
solve satisfy;
