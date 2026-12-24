# With sat, solutions were lost if the sign of a variable was known, but its domain still had values
# with the other sign. For X from -1 to 1, Q #= 2*X and R #= X-Q, Picat 4.0#1 said that the largest
# value of 2*R-Q is 0. It is 4.
#
# The error is in the predicate sat_add_encoded_neq_lits, whose source is not in Picat's archive.
# picat_bc.h holds its bytecode, all on one line, so this is a sed script and not a patch. For a
# value V, it adds "X is not V" to a clause: the sign of X differs, or one of its other bits. If the
# sign was known, it left the sign out without comparing it with that of V. So "X is not -1" became
# "X is not 1". The code for an unknown sign is right for a known one too, so always go there. That
# code follows a test whether the sign is an integer. Test the other bits instead, a structure, so
# replace
#     integer(Sign)  by  integer(Bits)
# This does not change the length of the code, so no address in it moves.
s/,344,-5,-6,155,-4,72059,355,414769,1736,/,344,-5,-6,155,-5,72059,355,414769,1736,/
