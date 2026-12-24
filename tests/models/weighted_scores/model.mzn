% The player with the highest score wins, after each score is multiplied by the player's factor.
% On a tie the first player wins.
include "arg_max.mzn";
array[int] of int: factor;
int: low;
int: high;
array[index_set(factor)] of var low..high: score;
var index_set(factor): winner;
constraint winner = arg_max([factor[i] * score[i] | i in index_set(factor)]);
solve satisfy;
