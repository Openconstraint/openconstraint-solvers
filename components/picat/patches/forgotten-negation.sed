# With sat, a condition was forgotten if it says that one 0/1 variable is the negation of another.
# For X from 0 to 1, B #<=> (X #= 0) and B #= X have no solution, but Picat 4.0#4 found two.
#
# The error is in the predicate sat_break_reif_arith_constr, whose source is not in Picat's archive.
# picat_bc.h holds its bytecode, all on one line, so this is a sed script and not a patch. For
# B #<=> (X #= 0), and for the same with 1 - X, the predicate only notes in B and X that one is the
# negation of the other, and drops the condition. Nothing looks at the note if B and X are the same
# variable, or if a later step of the search for an optimum fixes them both. So keep the condition
# as well: replace
#     Constraints = Rest  by  Constraints = [Condition|Rest]
# The cases X #= 0 and a condition that is false call the same predicate. They now share one call,
# which makes room, so the length of the code does not change, and no other address in it moves. The
# next line of picat_bc.h marks the operands that are constants, and two of them have moved.
s/,142,-12,1,38512,176,-10,-17,26,993,18,120,38530,142,-12,0,38524,176,-10,-17,26,1120,18,120,38530,177,-10,0,26,993,18,8,2,1,5,/,142,-12,1,38509,176,-10,-17,120,38527,142,-12,0,38524,176,-10,-17,26,1120,18,260,2,13,5,5,177,-10,0,26,993,18,8,2,1,5,/
s/,142,-12,-1,38561,176,-10,-17,26,993,18,120,38579,142,-12,0,38573,176,-10,-17,26,1120,18,120,38579,177,-10,0,26,993,18,8,2,1,5,/,142,-12,-1,38558,176,-10,-17,120,38576,142,-12,0,38573,176,-10,-17,26,1120,18,260,2,13,5,5,177,-10,0,26,993,18,8,2,1,5,/
/^BYTE bc_optags/{
n
s/[01],/1,/38512
s/[01],/1,/38561
}
