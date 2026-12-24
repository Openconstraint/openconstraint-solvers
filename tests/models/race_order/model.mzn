% Finishing orders in which one runner beats another and a third one does not win.
include "inverse.mzn";
int: runners;
int: faster;
int: slower;
int: not_winner;
array[1..runners] of var 1..runners: runner;
array[1..runners] of var 1..runners: place;
constraint inverse(runner, place);
constraint place[faster] < place[slower];
constraint runner[1] != not_winner;
solve satisfy;
