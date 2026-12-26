% Signed half units allow exact checks of float extrema, absolute differences and ties.
int: bound;
array[1..2] of var -bound..bound: units;
array[1..2] of var -1.0..1.0: value = [int2float(i) / 2.0 | i in units];
var -1.0..1.0: low;
var -1.0..1.0: high;
var 0.0..2.0: gap;
var bool: tied;
constraint low = min(value);
constraint high = max(value);
constraint gap = abs(value[1] - value[2]);
constraint tied <-> value[1] = value[2];
solve satisfy;
