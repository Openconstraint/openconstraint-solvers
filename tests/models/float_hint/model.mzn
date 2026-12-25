% Discrete half units keep the hinted and unhinted values exactly representable.
float: hint;
var 0.0..1.0: x;
var 0.0..1.0: y;
var 0..2: units;
constraint x = int2float(units) / 2.0;
constraint x + y = 1.0;
solve :: warm_start([x, y], [<>, hint]) satisfy;
