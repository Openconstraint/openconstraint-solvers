% Knight moves on a small board that do not end where they started.
include "table.mzn";
int: columns;
int: rows;
int: moves;
array[1..8, 1..2] of int: jumps =
    [| 1,  2 | 1, -2 | -1,  2 | -1, -2
     | 2,  1 | 2, -1 | -2,  1 | -2, -1 |];
array[1..moves+1] of var 1..columns: x;
array[1..moves+1] of var 1..rows: y;
constraint forall(i in 1..moves)(table([x[i+1] - x[i], y[i+1] - y[i]], jumps));
constraint x[1] != x[moves+1] \/ y[1] != y[moves+1];
solve satisfy;
