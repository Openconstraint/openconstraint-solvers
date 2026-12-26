% The first lookup requires the inverse unless it is guarded by b.
include "inverse_fn.mzn";
bool: guarded;
array[1..3] of var 1..3: x;
var bool: b;
constraint guarded -> x = [3, 1, 2];
constraint if guarded then b -> inverse(x)[1] = 2 else inverse(x)[1] = 2 endif;
constraint b <-> inverse(x)[2] = 3;
solve satisfy;
