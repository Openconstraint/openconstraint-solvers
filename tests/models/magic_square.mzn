% The numbers from 1 to n*n with equal sums of all rows, columns and both diagonals.
include "all_different.mzn";
int: n;
int: total = n * (n * n + 1) div 2;
set of int: I = 1..n;
array[I, I] of var 1..n*n: square;
constraint all_different(array1d(square));
constraint forall(i in I)(sum(square[i, ..]) = total /\ sum(square[.., i]) = total);
constraint sum(i in I)(square[i, i]) = total;
constraint sum(i in I)(square[i, n+1-i]) = total;
solve satisfy;
