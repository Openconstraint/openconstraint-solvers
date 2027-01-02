% How often does a number occur? The answer is one of the numbers, and occurs several times.
% Choco 6.0.5 did not count it again after it had changed it, and then stopped at its own check.
include "count_eq.mzn";
set of int: answers;
set of int: others;
int: number;
var answers: answer;
var others: other;
constraint count_eq([answer, other, answer, answer], number, answer);
solve satisfy;
