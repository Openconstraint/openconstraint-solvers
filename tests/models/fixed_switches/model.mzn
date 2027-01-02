% Two numbers, and two switches that depend on them. The rules leave one solution, and Picat SAT
% fixes all variables of a rule before it encodes the rule. It said "unsatisfiable".
int: highest;
var 0..2: x;
var 0..highest: y;
var 0..1: a;
var 0..1: b;
constraint a = bool2int(x = -1);
constraint a = bool2int(y != 2);
constraint b = x;
constraint b = bool2int(x < y);
constraint b = bool2int(y != b);
solve satisfy;
