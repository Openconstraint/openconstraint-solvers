% A group can ask for separate rooms. People with the same booking share one, so they never have.
include "globals.mzn";
array[int] of set of int: rooms;  % of each booking
array[int] of int: booking;  % of each person
array[int] of set of int: group;  % of people
array[index_set(rooms)] of var int: room;
array[index_set(group)] of var bool: separate;
constraint forall (b in index_set(rooms)) (room[b] in rooms[b]);
constraint forall (g in index_set(group)) (
  separate[g] -> all_different([room[booking[p]] | p in group[g]])
);
solve satisfy;
