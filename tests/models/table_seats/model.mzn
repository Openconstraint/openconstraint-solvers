% Choose a row and a seat. The plans have a price, a window and the languages of every seat.
include "element.mzn";
int: rows;
int: seats;
array[1..rows, 1..seats] of int: price;
array[1..rows, 1..seats] of bool: window;
array[1..seats] of set of int: languages;
array[1..seats] of var set of 1..2: drinks;
var 0..rows: row;
var 0..seats + 1: seat;
var int: total;
var bool: view;
var set of 1..3: spoken;
var bool: no_drink;
constraint total = price[row, seat];
constraint view = window[row, seat];
constraint element(seat, languages, spoken);
constraint no_drink <-> element(seat, drinks, {});
solve satisfy;
