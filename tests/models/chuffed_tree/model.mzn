% A minimum spanning tree has all nodes, and no other tree costs less. Edges can cost less than
% nothing.
include "chuffed.mzn";
int: nodes;
array[int] of int: from_node;
array[index_set(from_node)] of int: to_node;
array[index_set(from_node)] of int: weight;
array[1..nodes] of var bool: node;
array[index_set(from_node)] of var bool: edge;
var sum(w in weight)(min(w, 0))..sum(w in weight)(max(w, 0)): total;
constraint chuffed_minimal_spanning_tree(nodes, length(weight), from_node, to_node, weight,
                                          node, edge, total);
solve satisfy;
