% Report the membership of two groups, including the people in exactly one.
int: people;
array[1..2] of var set of 1..people: group;
var set of 1..people: either;
var set of 1..people: both;
var set of 1..people: left;
var set of 1..people: exclusive;
var bool: contained;
constraint either = group[1] union group[2];
constraint both = group[1] intersect group[2];
constraint left = group[1] diff group[2];
constraint exclusive = group[1] symdiff group[2];
constraint contained <-> group[1] subset group[2];
solve satisfy;
