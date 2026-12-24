% Check multiplication, a square, and both directions of comparison across zero.
int: bound;
var -bound..bound: x;
var -bound..bound: y;
var int: area;
var int: square;
var int: gap;
var int: smaller;
var int: larger;
array[1..4] of var bool: comparison;
constraint area = x*y;
constraint square = x^2;
constraint gap = abs(x-y);
constraint smaller = min(x,y);
constraint larger = max(x,y);
constraint comparison = [x=y, x!=y, x<y, x<=y];
solve satisfy;
