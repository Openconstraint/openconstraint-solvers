% A missing group and a present empty group have different intersections and sizes.
int: people;
array[1..2] of var opt set of 1..people: group;
var set of 1..people: combined;
var set of 1..people: exclusive;
var opt set of 1..people: shared;
var opt set of 1..people: remaining;
var opt 0..people: size;
var bool: contained;
var bool: eligible;
constraint combined = array_union(group);
constraint exclusive = group[1] symdiff group[2];
constraint shared = array_intersect(group);
constraint remaining = group[1] diff group[2];
constraint size = card(group[1]);
constraint contained <-> group[1] subset group[2];
constraint eligible <-> 1 in group[2];
solve satisfy;
