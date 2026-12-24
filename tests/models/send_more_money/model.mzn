% SEND + MORE = MONEY in a number system. Each letter stands for a different digit.
include "all_different.mzn";
int: base;
var 1..base-1: S;
var 0..base-1: E;
var 0..base-1: N;
var 0..base-1: D;
var 1..base-1: M;
var 0..base-1: O;
var 0..base-1: R;
var 0..base-1: Y;
constraint all_different([S, E, N, D, M, O, R, Y]);
constraint let {
    array[1..3] of var 0..1: carry;
} in
    D + E = Y + base * carry[1] /\
    N + R + carry[1] = E + base * carry[2] /\
    E + O + carry[2] = N + base * carry[3] /\
    S + M + carry[3] = O + base * M;
solve satisfy;
