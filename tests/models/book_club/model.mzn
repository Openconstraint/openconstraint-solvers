% One list has the books of every reader, the other one the readers of every book.
include "inverse_set.mzn";
int: first_reader;
int: last_reader;
int: first_book;
int: last_book;
int: high;
array[first_reader..last_reader] of var set of first_book..high: reads;
array[first_book..last_book] of var set of first_reader..last_reader: readers;
var bool: agree;
constraint agree <-> inverse_set(reads, readers);
solve satisfy;
