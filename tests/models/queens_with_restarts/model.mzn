% The search for all ways to place five queens often fails, and so it restarts often.
% Choco 6.0.5 printed the first ways again and again.
include "alldifferent.mzn";
string: restart;
array[1..5] of var 1..5: queen;
constraint alldifferent(queen);
constraint alldifferent(i in 1..5)(queen[i] + i);
constraint alldifferent(i in 1..5)(queen[i] - i);
ann: restarts = if restart = "luby" then restart_luby(1) else restart_constant(1) endif;
solve :: int_search(queen, input_order, indomain_min) :: restarts satisfy;
