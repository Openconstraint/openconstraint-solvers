% Guess a card in a row of cards. The guess can also be a place outside the row.
include "element.mzn";
int: first;
int: last;
int: low;
int: high;
int: margin;
array[first..last] of int: price;
array[first..last] of var low..high: card;
array[first..last] of var bool: marked;
var first - margin..last + margin: place;
var low..high: guess;
var bool: right;
var bool: finds_mark;
var bool: cheap;
constraint right <-> element(place, card, guess);
constraint finds_mark <-> marked[place];
constraint cheap <-> price[place] <= guess;
solve satisfy;
