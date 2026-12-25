% Integer powers with a variable exponent, which the Picat front ends do not support.
int: low_base;
int: high_base;
int: low_exp;
int: high_exp;
int: low_value;
int: high_value;
var low_base..high_base: base;
var low_exp..high_exp: exp;
var low_value..high_value: value;
constraint value = pow(base, exp);
solve satisfy;
