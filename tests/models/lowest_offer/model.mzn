% Offers in a grid, with the lowest and the highest one.
include "maximum.mzn";
include "minimum.mzn";
int: rows;
int: columns;
int: low;
int: high;
array[1..rows, 1..columns] of var low..high: offer;
var low - 1..high: lowest;
var low..high + 1: highest;
constraint minimum(lowest, offer);
constraint maximum(highest, offer);
solve satisfy;
