% The chosen number must be in the group, but can also have values that no group contains.
% Huub 100.1.0 ignored the constraint for these.
set of int: numbers;
set of int: members;
var numbers: chosen;
var set of min(members)..max(members): group;
constraint chosen in group;
constraint group subset members;
solve satisfy;
