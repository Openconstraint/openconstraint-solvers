% A second box can touch any face of the first, or intersect it.
include "geost.mzn";
array[int] of int: fixed_size;
array[index_set(fixed_size)] of int: moving_size;
array[index_set(fixed_size)] of var -1..1: origin;
var bool: separate;
constraint separate <-> geost_nonoverlap_k(
    [0 | i in index_set(fixed_size)], fixed_size, origin, moving_size);
solve satisfy;
