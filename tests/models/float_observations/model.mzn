% Two optional readings on a half-unit grid. Equal readings use the first index.
include "arg_min.mzn";
include "arg_max.mzn";
include "arg_val.mzn";
int: samples;
array[1..samples] of var opt 1..2: units;
array[1..samples] of var opt 0.5..1.0: reading =
  [if occurs(u) then int2float(deopt(u)) / 2.0 else <> endif | u in units];
var opt 1..samples: lowest;
var opt 1..samples: highest;
var opt 1..samples: first_half;
constraint lowest = arg_min_weak(reading);
constraint highest = arg_max_weak(reading);
constraint first_half = arg_val_weak(reading, 0.5);
solve :: float_search(reading, 0.25, input_order, indomain_split, complete) satisfy;
