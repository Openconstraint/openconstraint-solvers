% Fill a roster with days off (1), day shifts (2) and night shifts (3), whose daily numbers are given.
% The first and last days are already assigned.
include "global_cardinality.mzn";
include "regular.mzn";
int: days;
array[int] of int: first;
array[index_set(first)] of int: last;
array[1..3] of int: demand;
array[index_set(first), 1..days] of var 1..3: shift;
constraint shift[.., 1] = first;
constraint shift[.., days] = last;
constraint forall(d in 1..days)(global_cardinality(shift[.., d], [1, 2, 3], demand));

% Everyone gets a day off. After a night shift (state 2), a day shift is forbidden.
constraint forall(n in index_set(first))(
    count(shift[n, ..], 1) >= 1 /\
    regular(shift[n, ..], 2, 3, [|1, 1, 2 |1, 0, 2|], 1, {1, 2})
);
solve satisfy;
