% The largest product does not fit into an int. Chuffed read it as a smaller number and called b = 18
% optimal, although b can be 102.
var 0..102261127: a;
var 0..102: b;
var int: z = a * b;
constraint a = 102261127 \/ a <= 3;
solve maximize z;
