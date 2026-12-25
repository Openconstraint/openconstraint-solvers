% Every guest gets one room. The hotel gave its guests and rooms new numbers, but what each guest
% wants, and who may stay in each room, is still known by the old ones.
include "inverse.mzn";
int: shift;
array[int] of set of int: wants;
array[int] of set of int: allows;
set of int: Number = index_set(wants);
array[Number] of var Number: room;
array[Number] of var Number: guest;
array[Number] of var min(Number) - shift..max(Number) - shift: old_room;
array[Number] of var min(Number) - shift..max(Number) - shift: old_guest;
constraint inverse(room, guest);
constraint forall(i in Number)(room[i] = old_room[i] + shift /\ guest[i] = old_guest[i] + shift);
constraint forall(i in Number)(old_room[i] in wants[i] /\ old_guest[i] in allows[i]);
solve satisfy;
