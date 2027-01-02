% Every night needs a guard who has not left yet. Two guards may both still be there, and then MiniZinc
% leaves helper variables free.
% Choco 6.0.5 printed the same solution for each of their values.
int: nights;
array[1..2] of var 0..nights + 2: last_night;
constraint forall(night in 1..nights)(exists(guard in 1..2)(last_night[guard] >= night));
solve satisfy;
