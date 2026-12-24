% An absent permission places no restriction on the output.
int: count_on;
var opt bool: permission;
var bool: lit;
constraint permission -> not lit;
constraint bool2int(lit) <= count_on;
solve satisfy;
