% A phase lasts from the start of its first task to the end of its last one. Not all tasks are done.
% Or exactly one of the tasks is done, and the phase is this task.
include "alternative.mzn";
include "span.mzn";
int: tasks;
int: first_day;
int: last_day;
int: high_length;
array[1..tasks] of var opt first_day..last_day: start;
array[1..tasks] of var 0..high_length: length_of;
var opt first_day..last_day: phase_start;
var 0..last_day - first_day + high_length: phase_length;
var bool: covers;
var bool: only_one;
constraint covers <-> span(phase_start, phase_length, start, length_of);
constraint only_one <-> alternative(phase_start, phase_length, start, length_of);
solve satisfy;
