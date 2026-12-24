% Drive from one town to another and never visit a town twice. How far is it?
include "bounded_path.mzn";
include "path.mzn";
int: first;
int: last;
array[int] of int: from_town;
array[int] of int: to_town;
array[int] of int: distance;
bool: one_way;
bool: measured;
bool: with_sizes;
int: towns = last;
int: roads = length(from_town);
var first..last: start;
var first..last: finish;
array[first..last] of var bool: visited;
array[1..roads] of var bool: used;
var min(0, sum(distance))..sum([abs(d) | d in distance]): total;
constraint if measured then
      if with_sizes then
        if one_way then
          bounded_dpath(towns, roads, from_town, to_town, distance, start, finish, visited, used, total)
        else bounded_path(towns, roads, from_town, to_town, distance, start, finish, visited, used, total) endif
      elseif one_way then bounded_dpath(from_town, to_town, distance, start, finish, visited, used, total)
      else bounded_path(from_town, to_town, distance, start, finish, visited, used, total) endif
    else
      total = sum(r in 1..roads)(distance[r] * used[r]) /\
      if with_sizes then
        if one_way then dpath(towns, roads, from_town, to_town, start, finish, visited, used)
        else path(towns, roads, from_town, to_town, start, finish, visited, used) endif
      elseif one_way then dpath(from_town, to_town, start, finish, visited, used)
      else path(from_town, to_town, start, finish, visited, used) endif
    endif;
solve satisfy;
