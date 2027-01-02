# With sat, a step of the search for an optimum could fail without a reason, so a wrong optimum was
# reported. For 0/1 variables and count(1, [X, X, B], #=, C), Picat 4.0#4 said that the largest
# value of X - B - 2 * C is -3. It is 0.
#
# The error is in the predicates gcb_bit_nums and gcb, whose source is not in Picat's archive.
# picat_bc.h holds its bytecode, all on one line, so this is a sed script and not a patch. They
# write the decision diagram of a small sum as clauses, and need the number of each of its
# variables. If a later constraint had fixed such a variable, it had no number, and the predicate
# failed. Other predicates use t and f as the numbers of 1 and 0, so replace
#     get_attr(Var, number)  by  the built-in that the others use, sat_retrieve_bnum(Var)
#     -Number                by  sat_negate_bnum(Number), which knows t and f
# This does not change the length of the code, so no address in it moves.
s/,352,165,30572,-15,2234,-20,337,4,1,-4,/,352,315,30572,-15,-20,0,337,4,1,-4,/
s/,337,5,-6,-6,326,0,-6,-7,312,-8,-7,320,5,-7,312,-9,-7,167,6,-4,-5,167,-6,-8,-9,167,4,3,2,/,337,5,-6,-6,166,-6,-7,26,1846,8,0,320,5,-8,312,-9,-8,167,6,-4,-5,167,-6,-7,-9,167,4,3,2,/
