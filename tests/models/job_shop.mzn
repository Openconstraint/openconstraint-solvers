% Three jobs with two operations each. The second machine needs at least seven time units.
include "disjunctive.mzn";
array[1..6] of int: duration = [3, 1, 4, 2, 1, 2];
array[1..6] of var 0..sum(duration): start;
constraint forall(i in {1, 3, 5})(start[i] + duration[i] <= start[i+1]);
constraint forall(machine in [{1, 4, 5}, {2, 3, 6}])(
    disjunctive([start[i] | i in machine], [duration[i] | i in machine])
);
solve minimize max(i in {2, 4, 6})(start[i] + duration[i]);
