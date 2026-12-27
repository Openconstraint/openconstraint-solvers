% Everything else is decomposed by MiniZinc: Picat's own versions of all_different and cumulative
% were not faster.
include "nosets.mzn";

% The front end's parser cannot read these two: a list of annotations with arguments, and a float.
% nosets.mzn turns warm_start for sets into warm_start_array. The front end does not use either.
annotation warm_start_array(array[int] of ann: w) = empty_annotation;
annotation restart_geometric(float: base, int: scale) = empty_annotation;

% pow with a variable exponent. For small domains take the values from a table, whose other entries
% are a number that z cannot have. MiniZinc itself excludes a negative exponent of 0. Like MiniZinc,
% leave out powers that do not fit into 64 bits.
test picat_pow_fits(int: a, int: b) =
  if b < 0 then a != 0 else abs(a) <= 1 \/ b * log(2.0, abs(a)) < 63.0 endif;
predicate int_pow(var int: x, var int: y, var int: z) =
  if has_bounds(x) /\ has_bounds(y) /\ (ub(x) - lb(x) + 1) * (ub(y) - lb(y) + 1) <= 10000 then
    let {
      set of int: values = {pow(a, b) | a in dom(x), b in dom(y) where picat_pow_fits(a, b)};
    } in
      if values = {} then false
      else
        z <= max(values) /\
        z = [
          if a in dom(x) /\ b in dom(y) /\ picat_pow_fits(a, b) then pow(a, b)
          else max(values) + 1 endif
          | a in lb(x)..ub(x), b in lb(y)..ub(y)
        ][(x - lb(x)) * (ub(y) - lb(y) + 1) + y - lb(y) + 1]
      endif
  else
    let {
      array[lb(y)..ub(y)] of var int: power = array1d(lb(y)..ub(y), [
        if i in dom(y) then pow(x, i) default lb(z) else lb(z) endif | i in lb(y)..ub(y)
      ]);
    } in z = power[y]
  endif;
