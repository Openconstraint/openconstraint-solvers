% Both subscripts are decisions, one zero-based, the other negative.
array[int,int] of int: data;
array[0..1,-1..1] of int: grid = array2d(0..1,-1..1,array1d(data));
var 0..1: row;
var -1..1: column;
var -3..3: value;
var bool: diagonal;
constraint value = grid[row,column];
constraint diagonal <-> row = column + 1;
solve satisfy;
