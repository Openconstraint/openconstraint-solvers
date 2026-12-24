% What can somebody in the team do, and what can everybody do?
int: people;
int: skills;
array[1..people] of var set of 1..skills: skill;
var set of 1..skills: somebody;
var set of 1..skills: everybody;
var set of 0..skills: numbers;
var bool: all_known;
constraint somebody = array_union(skill);
constraint everybody = array_intersect(skill);
constraint numbers = array2set([card(skill[p]) | p in 1..people]);
constraint all_known <-> array_union(skill) = 1..skills;
solve satisfy;
