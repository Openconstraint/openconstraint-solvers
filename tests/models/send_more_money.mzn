% SEND + MORE = MONEY. Each letter stands for a different digit.
include "all_different.mzn";
var 1..9: S;
var 0..9: E;
var 0..9: N;
var 0..9: D;
var 1..9: M;
var 0..9: O;
var 0..9: R;
var 0..9: Y;
constraint all_different([S, E, N, D, M, O, R, Y]);
constraint let {
    array[1..3] of var 0..1: carry;
} in
    D + E = Y + 10 * carry[1] /\
    N + R + carry[1] = E + 10 * carry[2] /\
    E + O + carry[2] = N + 10 * carry[3] /\
    S + M + carry[3] = O + 10 * M;
solve satisfy;
