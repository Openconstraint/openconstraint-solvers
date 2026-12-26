% This file is not part of fzn_picat. It replaces the file of the same name there, which passes the
% arguments to the engine unchanged.
%
% The engine's constraint is wrong if a duration is a variable and can be 0. It never lets a task
% need more than the capacity, even with a duration of 0. And if all tasks need the same and no two
% of them fit together, it does not let one with a duration of 0 start while another one runs.
% A task without a duration consumes nothing, so give the engine a resource of 0 for it.
predicate picat_cumulative(array[int] of var int: s, array[int] of var int: d,
                           array[int] of var int: r, var int: b);

predicate fzn_cumulative(array[int] of var int: s, array[int] of var int: d,
                         array[int] of var int: r, var int: b) =
    picat_cumulative(s, d,
        [if lb(d[i]) > 0 then r[i] else r[i] * bool2int(d[i] > 0) endif | i in index_set(r)], b);
