% One team comes before another one, or is the same. {} < {1} < {1, 2} < {2}.
% Choco 6.0.5 lost teams if it knew a member, but not yet whether someone with a lower number is in.
int: people;
bool: strict;
set of int: known;
var set of 1..people: first;
var set of 1..people: second;
constraint known subset first;
constraint if strict then first < second else first <= second endif;
solve satisfy;
