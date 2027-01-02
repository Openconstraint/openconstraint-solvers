% The balance has no bounds of its own. Huub 100.1.0 computed them with an overflow and answered
% "unsatisfiable". It needs the name of the unbounded variable to come first in the alphabet.
int: budget;
int: low;
int: high;
var int: balance;
var low..high: spent;
constraint balance + spent = budget;
solve satisfy;
