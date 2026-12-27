% This file is not part of fzn_picat. MiniZinc looks for its name in every solver's library, and
% otherwise takes the file of the same name from its own library, which is included here.
include "../std/redefinitions-2.2.1.mzn";

% The remainder of a negative number was wrong: fzn_picat takes Picat's mod, which rounds down.
% MiniZinc rounds towards zero, and so does int_div in fzn_picat.
predicate int_mod(var int: x, var int: y, var int: z) = z = x - y * (x div y);

% fzn_picat did not check the last windows: its loop ends at the number of windows instead of at the
% last element.
predicate picat_sliding_sum(int: low, int: up, int: seq, array[int] of var int: vs) =
    forall(i in index_set(vs) where i + seq - 1 in index_set(vs))(
        sum(j in i..i + seq - 1)(vs[j]) in low..up
    );

% fzn_picat counts from 1, also if the indexes of the array start at another number. On a tie the
% first element wins. As best is the maximum, x[i] >= best means x[i] = best, but it is right even
% without our fix for equations in a condition, double-in-condition.sed.
predicate picat_argmax(array[int] of var int: x, var int: z) =
    let { var int: best = max(x) } in
        z in index_set(x) /\
        forall(i in index_set(x))((z = i -> x[i] >= best) /\ (z > i -> x[i] < best));

% fzn_picat stops at a sequence of no searches. It ignores every search annotation anyway.
annotation seq_search(array[int] of ann: s) = empty_annotation;

% Nor can its parser read these two: a list of annotations with arguments, and a float. MiniZinc's
% nosets.mzn turns warm_start for sets into warm_start_array.
annotation warm_start_array(array[int] of ann: w) = empty_annotation;
annotation restart_geometric(float: base, int: scale) = empty_annotation;

% Picat found no solution for the exclusive or of a single variable. For two or more, the
% conditional constraint with a true condition is the same constraint.
predicate array_bool_xor(array[int] of var bool: xs) =
  if length(xs) = 0 then false
  elseif length(xs) = 1 then xs[min(index_set(xs))]
  else array_bool_xor_imp(xs, true) endif;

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

% fzn_picat stops at a sum of nothing, which MiniZinc makes of the size of an empty set.
predicate bool_lin_eq(array[int] of int: c, array[int] of var bool: x, var int: y) =
  if length(x) = 0 then y = 0 else sum(i in index_set(x))(c[i] * bool2int(x[i])) = y endif;
