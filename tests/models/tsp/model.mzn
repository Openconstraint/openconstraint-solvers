% Visit all five cities in one tour. The shortest tour has length 15.
include "circuit.mzn";
set of int: City = 1..5;
array[City, City] of int: distance =
    [|0, 2, 7, 5, 4
     |2, 0, 3, 1, 8
     |7, 3, 0, 4, 6
     |5, 1, 4, 0, 2
     |4, 8, 6, 2, 0|];
array[City] of var City: successor;
constraint circuit(successor);
solve minimize sum(i in City)(distance[i, successor[i]]);
