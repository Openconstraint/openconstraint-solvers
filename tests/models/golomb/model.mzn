% The shortest Golomb ruler with 14 marks. Far too hard for the time limits in the tests.
include "alldifferent.mzn";
int: n = 14;
array[1..n] of var 0..n * n: mark;
constraint mark[1] = 0;
constraint forall(i in 1..n - 1)(mark[i] < mark[i + 1]);
constraint alldifferent(i, j in 1..n where i < j)(mark[j] - mark[i]);
solve minimize mark[n];
