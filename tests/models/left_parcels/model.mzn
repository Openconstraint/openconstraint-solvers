% As van_loads, but parcels can also stay where they are.
include "bin_packing.mzn";
include "bin_packing_capa.mzn";
include "bin_packing_load_fn.mzn";
int: first_van;
int: last_van;
int: capacity;
array[int] of int: limit;
array[int] of int: weight;
set of int: Van = first_van..last_van;
array[index_set(weight)] of var opt Van: van;
array[Van] of var 0..sum(weight): load;
var bool: same_vans;
var bool: own_limits;
constraint same_vans <-> bin_packing(capacity, van, weight);
constraint own_limits <-> bin_packing_capa(array1d(Van, limit), van, weight);
constraint load = bin_packing_load(van, weight);
solve satisfy;
