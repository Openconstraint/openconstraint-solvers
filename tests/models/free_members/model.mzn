% The search annotation names only the leader. The solver must still choose the members.
% Choco 6.0.5 stopped with an error when it printed the set.
int: people;
var 1..people: leader;
var set of 1..people: members;
constraint leader in members;
solve :: int_search([leader], input_order, indomain_min) satisfy;
