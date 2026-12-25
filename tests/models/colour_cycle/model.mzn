% Enumerated decision variables index an enum array with a cyclic successor.
include "all_different.mzn";
enum Colour = {red, green, blue};
array[Colour] of Colour: following = [green,blue,red];
int: size;
array[1..size] of var Colour: colour;
constraint all_different(colour) :: value_propagation;
constraint forall(i in 1..size-1)(following[colour[i]] = colour[i+1]);
constraint following[colour[size]] = colour[1];
solve :: int_search(colour, first_fail, indomain_min, complete) satisfy;
