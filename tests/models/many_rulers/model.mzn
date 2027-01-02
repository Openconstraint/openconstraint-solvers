% All Golomb rulers with 11 marks up to a length of 100. Far too many for the time limits in the tests.
include "alldifferent.mzn";
int: n = 11;
array[1..n] of var 0..100: mark;
constraint mark[1] = 0;
constraint forall(i in 1..n - 1)(mark[i] < mark[i + 1]);
constraint alldifferent(i, j in 1..n where i < j)(mark[j] - mark[i]);
solve satisfy;
