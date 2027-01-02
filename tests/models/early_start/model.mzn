% An early start on day 1 costs extra. The best profit is -1, on day 2. Picat SAT found it, and then
% printed a worse solution as the optimum.
var 1..2: day;
var 0..2: helpers;
var 1..4: hours;
var 0..1: bonus;
var 0..1: early;
var 0..1: late;
constraint early = bool2int(day = 1);
solve maximize -day - 2 * helpers - hours + 2 * bonus - 2 * early - late;
