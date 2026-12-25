% As kitchen_power, with many possible start times. All orders start at the last one.
% The linear library uses another translation if there are more than 2000 times and tasks.
include "cumulative.mzn";
int: orders;
int: last_start;
int: low_duration;
int: high_duration;
int: low_power;
int: high_power;
int: low_capacity;
int: high_capacity;
array[1..orders] of var 0..last_start: start;
array[1..orders] of var low_duration..high_duration: duration;
array[1..orders] of var low_power..high_power: power;
var low_capacity..high_capacity: capacity;
constraint cumulative(start, duration, power, capacity);
constraint sum(start) = orders * last_start;
solve satisfy;
