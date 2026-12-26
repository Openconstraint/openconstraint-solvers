% A lift shares its waiting time between the stops on the way to a floor. For the floors 1 and -1
% there are none. MiniZinc says so in the domain of abs(floor), but not in that of the divisor.
int: seconds;
int: lowest;
int: highest;
int: least;  % seconds at each stop
bool: with_rest;
var lowest..highest: floor;
var -seconds..seconds: wait;
var 0..seconds: rest;
constraint wait = seconds div (abs(floor) - 1);
constraint rest = if with_rest then seconds mod (abs(floor) - 1) else 0 endif;
constraint wait >= least;
solve satisfy;
