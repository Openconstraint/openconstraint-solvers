% Choose how long the first repair takes. A second repair has a fixed duration. An instant
% inspection can coincide with a repair boundary but cannot interrupt a repair.
include "alternative.mzn";
include "disjunctive_strict.mzn";
include "span.mzn";
array[int] of int: options;
int: second;
int: latest_repair;
int: latest_inspection;
int: longest;
array[index_set(options)] of var opt 0..latest_repair: option_start;
array[1..3] of var 0..latest_inspection: start;
var min(options)..max(options): duration;
var 0..latest_repair: opening;
var 1..longest: elapsed;
constraint start[2] <= latest_repair;
constraint alternative(start[1], duration, option_start, options);
constraint disjunctive_strict(start, [duration, second, 0]);
constraint span(opening, elapsed, start, [duration, second, 0]);
solve satisfy;
