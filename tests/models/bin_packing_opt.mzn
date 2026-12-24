% Pack seven items into the fewest bins of capacity 10. Three full bins suffice.
include "bin_packing.mzn";
array[1..7] of var 1..5: bin;
constraint bin_packing(10, bin, [7, 6, 5, 4, 3, 3, 2]);
solve minimize max(bin);
