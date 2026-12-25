% Compare guesses position by position, and reject two forbidden patterns.
include "gecode.mzn";
array[1..3] of int: secret;
bool: alternate;
array[1..3] of var 0..1: guess;
array[1..3] of var bool: bit;
var 0..3: correct;
constraint forall(i in 1..3)(bit[i] <-> guess[i] = 1);
constraint gecode_array_ne(guess, [0,0,0]);
constraint gecode_array_ne(bit, [true,true,true]);
constraint gecode_count_matches(correct, guess, secret);
constraint gecode_count_matches_at_least(1, guess, secret);
constraint gecode_count_matches_at_most(2, guess, secret);
constraint alternate -> among_seq(guess, {1}, 2, 0, 1);
constraint alternate -> among_seq(bit, false, 2, 0, 1);
solve :: bool_default_search(input_order, indomain_max) satisfy;
