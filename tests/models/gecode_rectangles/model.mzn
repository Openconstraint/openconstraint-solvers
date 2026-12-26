% An optional rectangle next to a fixed two-by-one rectangle.
include "gecode.mzn";
int: min_width;
var opt 0..2: x;
var opt 0..1: y;
var min_width..1: width;
constraint gecode_nooverlap([0,x], [2,width], [0,y], [1,1]);
solve :: int_search([x,y], action_size_max, indomain_min) satisfy;
