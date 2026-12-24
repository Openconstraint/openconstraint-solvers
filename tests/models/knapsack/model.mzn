% The best value that fits is 59.
array[1..8] of int: weight = [5, 8, 3, 11, 7, 9, 4, 6];
array[1..8] of int: value = [12, 17, 6, 25, 14, 19, 9, 13];
array[1..8] of var 0..1: x;
constraint sum(i in 1..8)(weight[i] * x[i]) <= 26;
solve maximize sum(i in 1..8)(value[i] * x[i]);
