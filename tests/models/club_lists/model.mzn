% Every person is in one club. Are these the clubs of some people, and the people of some clubs?
include "range.mzn";
include "roots.mzn";
int: first;
int: last;
int: low;
int: high;
array[first..last] of var low..high: club;
var set of first..last: people;
var set of low..high: clubs;
var bool: all_their_clubs;
var bool: all_members;
constraint all_their_clubs <-> range(club, people, clubs);
constraint all_members <-> roots(club, people, clubs);
solve satisfy;
