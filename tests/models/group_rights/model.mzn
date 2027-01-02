% The admins have every right of the guests. Do the editors have them too?
% Choco 6.0.5 did not know this constraint.
int: rights;
var set of 1..rights: admins;
var set of 1..rights: editors;
var set of 1..rights: guests;
var bool: enough;
constraint admins superset guests;
constraint enough <-> editors superset guests;
solve satisfy;
