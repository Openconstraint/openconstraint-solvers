% Blocks are made of rectangles, and every block has one of a few shapes. They may not overlap, must
% be inside a box, and the box may not be too large.
include "geost.mzn";
int: blocks;
int: dimensions;
int: space;
array[int, int] of int: size;
array[int, int] of int: offset;
array[int] of set of int: shape;
array[1..blocks, 1..dimensions] of var 0..space: position;
array[1..blocks] of var index_set(shape): kind;
array[1..dimensions] of var 0..space + 1: low;
array[1..dimensions] of var 0..space + 1: high;
var bool: no_overlap;
var bool: inside;
var bool: tight;
constraint no_overlap <-> geost(dimensions, size, offset, shape, position, kind);
constraint inside <-> geost_bb(dimensions, size, offset, shape, position, kind, low, high);
constraint tight <-> geost_smallest_bb(dimensions, size, offset, shape, position, kind, low, high);
constraint no_overlap \/ inside \/ tight;
solve satisfy;
