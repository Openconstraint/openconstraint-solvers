% Everything else is decomposed by MiniZinc: Picat's own versions of all_different and cumulative
% were not faster.
include "nosets.mzn";

% The front end's parser cannot read these two: a list of annotations with arguments, and a float.
% nosets.mzn turns warm_start for sets into warm_start_array. The front end does not use either.
annotation warm_start_array(array[int] of ann: w) = empty_annotation;
annotation restart_geometric(float: base, int: scale) = empty_annotation;
