% Integer division rounded towards zero, with or without the remainder.
% CP-SAT 9.15 handles negative divisors in `div`, but returns UNKNOWN for `mod`.
int: low_x;
int: high_x;
int: low_y;
int: high_y;
bool: with_remainder;
var low_x..high_x: x;
var low_y..high_y: y;
var min(-abs(low_x), -abs(high_x))..max(abs(low_x), abs(high_x)): quotient;
var min(-abs(low_x), -abs(high_x))..max(abs(low_x), abs(high_x)): remainder;
constraint quotient = x div y;
constraint if with_remainder then remainder = x mod y else remainder = 0 endif;
solve satisfy;
