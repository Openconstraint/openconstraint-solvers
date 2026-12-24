% Is there a box with exactly these toys? And is the toy among them?
include "member.mzn";
int: boxes;
int: low;
int: high;
array[1..boxes] of var set of low..high: box;
var set of low..high: wanted;
var low - 1..high: toy;
var bool: has_box;
var bool: has_toy;
constraint has_box <-> member(box, wanted);
constraint has_toy <-> member(wanted, toy);
solve satisfy;
