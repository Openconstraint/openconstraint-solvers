% Assign jobs with fixed times to machines, with limits on the load and the number of jobs of each.
% Order the first two identical jobs by machine.
include "cumulatives.mzn";
include "global_cardinality_closed.mzn";
include "increasing.mzn";
include "int_set_channel.mzn";
array[int] of int: start;
array[index_set(start)] of int: duration;
array[index_set(start)] of int: usage;
array[int] of int: capacity;
int: least;
int: most;
set of int: Machine = index_set(capacity);
array[index_set(start)] of var Machine: machine;
array[Machine] of var set of index_set(start): jobs;
constraint cumulatives(start, duration, usage, machine, upper_bound: capacity);
constraint global_cardinality_closed(
    machine, [m | m in Machine], [least | m in Machine], [most | m in Machine]
);
constraint increasing(machine[1..2]);
constraint int_set_channel(machine, jobs);
solve satisfy;
