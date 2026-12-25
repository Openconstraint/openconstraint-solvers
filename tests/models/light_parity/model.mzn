% Parity of few lights. None is an even number, and one light alone decides.
int: lights;
bool: must_be_odd;
array[1..lights] of var bool: light;
var bool: odd;
var bool: even;
constraint odd <-> xorall(light);
constraint even <-> iffall(light);
constraint must_be_odd -> xorall(light);
solve satisfy;
