% A triangle with distinct weights has exactly one minimum spanning tree.
include "chuffed.mzn";
array[1..3] of int: weight;
array[1..3] of var bool: edge;
var 0..sum(weight): total;
constraint chuffed_minimal_spanning_tree(3, 3, [1,2,1], [2,3,3], weight,
                                          [true,true,true], edge, total);
solve satisfy;
