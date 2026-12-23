% s must be {4, 5}. That leaves three choices for t.
var set of 1..5: s;
var set of 1..5: t;
constraint card(s) = 2 /\ card(t) = 2;
constraint s intersect t = {};
constraint sum(i in s)(i) = 9;
solve satisfy;
