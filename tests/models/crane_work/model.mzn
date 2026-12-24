% Every load is moved by one crane. While a crane works, its loads together must not be too heavy,
% or not too light. Some loads pull the crane up.
include "cumulatives.mzn";
int: loads;
int: first_crane;
int: last_crane;
int: times;
int: high_duration;
int: low_limit;
int: high_limit;
array[1..loads] of int: weight;
bool: is_upper;
array[1..loads] of var 1..times: start;
array[1..loads] of var 0..high_duration: duration;
array[1..loads] of var first_crane..last_crane: crane;
array[first_crane..last_crane] of var low_limit..high_limit: limit;
var bool: safe;
constraint safe <-> cumulatives(start, duration, weight, crane, limit, is_upper);
solve satisfy;
