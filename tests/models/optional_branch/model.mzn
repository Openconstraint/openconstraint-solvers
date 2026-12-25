% Only the else branch requires y to be present.
int: fallback;
var opt 1..3: y;
var 1..2: z;
var bool: b;
constraint if b then z = fallback else z = y endif;
solve satisfy;
