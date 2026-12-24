% How many cars have one of the wanted colours, and how often is every colour of the list there?
include "among.mzn";
include "distribute_fn.mzn";
int: cars;
int: low;
int: high;
set of int: wanted;
array[int] of int: listed;
array[1..cars] of var low..high: colour;
var 0..cars + 1: number;
var bool: is_number;
array[index_set(listed)] of var 0..cars: times;
constraint is_number <-> among(number, colour, wanted);
constraint times = distribute(listed, colour);
solve satisfy;
