% Every person has at most one key, and every key at most one owner. Do the two lists agree?
include "inverse.mzn";
int: first_person;
int: last_person;
int: first_key;
int: last_key;
int: high;
array[first_person..last_person] of var opt first_key..high: key_of;
array[first_key..last_key] of var opt first_person..last_person: owner_of;
var bool: agree;
constraint agree <-> inverse(key_of, owner_of);
solve satisfy;
