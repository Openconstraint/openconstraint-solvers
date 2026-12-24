% Water comes from one house and must reach all houses that are on the net. A tree has no pipe too
% many.
include "reachable.mzn";
include "tree.mzn";
int: first;
int: last;
array[int] of int: from_house;
array[int] of int: to_house;
bool: one_way;
bool: no_extra_pipe;
bool: with_sizes;
int: houses = last;
int: pipes = length(from_house);
var first..last: source;
array[first..last] of var bool: on_net;
array[1..pipes] of var bool: open;
constraint if no_extra_pipe then
      if with_sizes then
        if one_way then dtree(houses, pipes, from_house, to_house, source, on_net, open)
        else tree(houses, pipes, from_house, to_house, source, on_net, open) endif
      elseif one_way then dtree(from_house, to_house, source, on_net, open)
      else tree(from_house, to_house, source, on_net, open) endif
    elseif with_sizes then
      if one_way then dreachable(houses, pipes, from_house, to_house, source, on_net, open)
      else reachable(houses, pipes, from_house, to_house, source, on_net, open) endif
    elseif one_way then dreachable(from_house, to_house, source, on_net, open)
    else reachable(from_house, to_house, source, on_net, open) endif;
solve satisfy;
