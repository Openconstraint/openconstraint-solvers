% Two arrays that are each other's inverse, and the place of the place number in the first one.
% The indexes start at any number.
include "arg_max.mzn";
include "inverse.mzn";
int: first;
int: size;
set of int: I = first..first+size-1;
array[I] of var I: x;
array[I] of var I: y;
var I: place;
constraint inverse(x, y);
constraint place = arg_max(x);
solve satisfy;
