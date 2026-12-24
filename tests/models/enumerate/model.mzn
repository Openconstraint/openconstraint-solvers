% Exactly 15 solutions.
array[1..3] of var 1..3: x;
constraint x[1] < x[2] \/ x[3] = 1;
solve satisfy;
