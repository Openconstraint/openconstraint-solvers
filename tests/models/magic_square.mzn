% All eight rotations and reflections of the order-three magic square.
include "all_different.mzn";
set of int: I = 1..3;
array[I, I] of var 1..9: square;
constraint all_different(array1d(square));
constraint forall(i in I)(sum(square[i, ..]) = 15 /\ sum(square[.., i]) = 15);
constraint sum(i in I)(square[i, i]) = 15;
constraint sum(i in I)(square[i, 4-i]) = 15;
solve satisfy;
