% Every person is in one club. Which clubs do some people come from, and who is in some clubs?
include "range_fn.mzn";
include "roots_fn.mzn";
int: first;
int: last;
int: low;
int: high;
int: last_club;
array[first..last] of var low..high: club;
var set of first..last: people;
var set of low..last_club: clubs;
var set of low..high: their_clubs;
var set of first..last: members;
constraint their_clubs = range(club, people);
constraint members = roots(club, clubs);
solve satisfy;
