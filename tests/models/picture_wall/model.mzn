% Hang pictures on a wall. They may not overlap. A picture without width or height is only a point
% or a line: it cannot be inside another picture, or it does not matter where it is.
include "diffn.mzn";
include "diffn_nonstrict.mzn";
int: pictures;
int: wall;
int: low_size;
int: high_size;
array[1..pictures] of var 0..wall: x;
array[1..pictures] of var 0..wall: y;
array[1..pictures] of var low_size..high_size: width;
array[1..pictures] of var low_size..high_size: height;
var bool: strict;
var bool: not_strict;
constraint strict <-> diffn(x, y, width, height);
constraint not_strict <-> diffn_nonstrict(x, y, width, height);
solve satisfy;
