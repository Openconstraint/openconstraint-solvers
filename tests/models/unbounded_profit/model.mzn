% The objective has no bounds of its own, because MiniZinc reads those of x too late.
% Huub 100.1.0 crashed.
array[1..2] of var int: x;
constraint x[1] in {-2, -1, 1};
constraint x[2] >= 0 /\ x[2] <= 4;
solve minimize x[1] - x[2];
