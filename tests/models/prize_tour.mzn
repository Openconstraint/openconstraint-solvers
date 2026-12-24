% Start at node 1 and collect enough points in time. Skipped nodes point to themselves.
include "subcircuit.mzn";
include "link_set_to_booleans.mzn";
include "knapsack.mzn";
array[int] of int: time;
array[index_set(time)] of int: points;
int: time_limit;
int: least_points;
set of int: Node = index_set(time);
array[Node] of var Node: successor;
var set of Node: visited;
var 0..time_limit: time_spent;
var least_points..sum(points): prize;
constraint subcircuit(successor);
constraint 1 in visited;
constraint link_set_to_booleans(visited, [successor[i] != i | i in Node]);
constraint knapsack(time, points, [bool2int(i in visited) | i in Node], time_spent, prize);
solve satisfy;
