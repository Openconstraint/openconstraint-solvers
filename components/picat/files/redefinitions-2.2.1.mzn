% This file is not part of fzn_picat. MiniZinc looks for its name in every solver's library, and
% otherwise takes the file of the same name from its own library, which is included here.
include "../std/redefinitions-2.2.1.mzn";

% The remainder of a negative number was wrong: fzn_picat takes Picat's mod, which rounds down.
% MiniZinc rounds towards zero, and so does int_div in fzn_picat.
predicate int_mod(var int: x, var int: y, var int: z) = z = x - y * (x div y);
