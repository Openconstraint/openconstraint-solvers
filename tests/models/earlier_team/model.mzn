% One team comes before another one, or is the same. {} < {1} < {1, 2} < {2}.
int: people;
bool: strict;
var set of 1..people: first;
var set of 1..people: second;
constraint if strict then first < second else first <= second endif;
solve satisfy;
