% As picture_wall, for crates with any number of dimensions.
include "diffn_k.mzn";
include "diffn_nonstrict_k.mzn";
int: crates;
int: dimensions;
int: space;
int: low_size;
int: high_size;
array[1..crates, 1..dimensions] of var 0..space: position;
array[1..crates, 1..dimensions] of var low_size..high_size: size;
var bool: strict;
var bool: not_strict;
constraint strict <-> diffn_k(position, size);
constraint not_strict <-> diffn_nonstrict_k(position, size);
solve satisfy;
