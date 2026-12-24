% Parcels in bins of equal capacity. List heavier bins first, allowing ties and empty bins.
include "bin_packing_load.mzn";
include "decreasing.mzn";
include "distribute.mzn";
int: bins;
int: capacity;
array[int] of int: weight;
array[index_set(weight)] of var 1..bins: bin;
array[1..bins] of var 0..capacity: load;
array[1..bins] of var 0..length(weight): parcels;
constraint bin_packing_load(load, bin, weight);
constraint decreasing(load);
constraint distribute(parcels, [i | i in 1..bins], bin);
solve satisfy;
