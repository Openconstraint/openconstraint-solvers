% Machines in a kitchen share the power. Is there always enough?
include "cumulative.mzn";
int: machines;
set of int: times;
int: low_duration;
int: high_duration;
int: low_power;
int: high_power;
int: low_capacity;
int: high_capacity;
array[1..machines] of var times: start;
array[1..machines] of var low_duration..high_duration: duration;
array[1..machines] of var low_power..high_power: power;
var low_capacity..high_capacity: capacity;
var bool: enough;
constraint enough <-> cumulative(start, duration, power, capacity);
solve satisfy;
