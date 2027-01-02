% The objective and the search annotation name only the leader. The solver must still choose the
% members.
% Choco 6.0.5 stopped with an error when it printed the set.
var 1..3: leader;
var set of 1..3: members;
constraint leader in members;
solve :: int_search([leader], input_order, indomain_min) maximize leader;
