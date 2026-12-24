% Choose islands and bridges. A bridge needs both islands. All islands must be connected, or there
% may be no way to drive in a circle.
include "connected.mzn";
include "dag.mzn";
include "subgraph.mzn";
int: first;
int: last;
array[int] of int: from_island;
array[int] of int: to_island;
string: rule;
array[first..last] of var bool: island;
array[index_set(from_island)] of var bool: bridge;
constraint if rule = "connected" then exists(island) /\ connected(from_island, to_island, island, bridge)
    elseif rule = "one way" then exists(island) /\ dconnected(from_island, to_island, island, bridge)
    elseif rule = "no circle" then dag(from_island, to_island, island, bridge)
    else subgraph(from_island, to_island, island, bridge) endif;
solve satisfy;
