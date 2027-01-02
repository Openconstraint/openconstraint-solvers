% Stalls stand on a street that runs diagonally, so one number gives both coordinates of a stall.
% Huub 100.1.0 accepted overlapping stalls.
include "diffn.mzn";
int: stalls;
array[1..stalls] of set of int: places;
array[1..stalls] of int: width;
array[1..stalls] of int: depth;
array[1..stalls] of var int: place;
constraint forall(i in 1..stalls)(place[i] in places[i]);
constraint diffn(place, place, width, depth);
solve satisfy;
