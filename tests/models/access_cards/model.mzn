% A missing card in the table matches either value. Only one door can open.
int: doors;
include "table.mzn";
array[1..doors] of var bool: door;
array[1..2] of var 0..1: card;
var bool: matches;
constraint table(door, [|true,false|false,true|]);
constraint table(card, [|<>,1|0,<>|]);
constraint matches <-> table([bool2int(door[1]), card[1]], [|0,0|1,1|]);
solve satisfy;
