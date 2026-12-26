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
