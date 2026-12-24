% Four nurses over five days. Each day needs one nurse off (1), two on days (2), one on nights (3).
include "global_cardinality.mzn";
include "regular.mzn";
array[1..4, 1..5] of var 1..3: shift;
% The first and last days are already assigned. There are 20 ways to fill the gap.
constraint shift[.., 1] = [1, 2, 2, 3];
constraint shift[.., 5] = [1, 2, 3, 2];
constraint forall(d in 1..5)(global_cardinality(shift[.., d], [1, 2, 3], [1, 2, 1]));

% Everyone gets a day off. After a night shift (state 2), a day shift is forbidden.
constraint forall(n in 1..4)(
    count(shift[n, ..], 1) >= 1 /\
    regular(shift[n, ..], 2, 3, [|1, 1, 2 |1, 0, 2|], 1, {1, 2})
);
solve satisfy;
