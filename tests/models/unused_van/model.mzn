% No parcel can go into some of the vans, so their loads are 0, although the limits allow others.
% Choco 6.0.5 accepted loads that only add up to the right sum, and then stopped at its own check.
include "bin_packing_load.mzn";
array[int] of int: weight;
int: used_vans;
int: vans;
int: lowest;
int: highest;
array[index_set(weight)] of var 1..used_vans: van;
array[1..vans] of var lowest..highest: load;
constraint bin_packing_load(load, van, weight);
solve satisfy;
