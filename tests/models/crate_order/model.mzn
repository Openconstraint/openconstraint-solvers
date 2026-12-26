% The operator is used on its own first, and then inside a rule. The rule is as one-sided as the
% operator, so MiniZinc must not reuse it as a condition.
int: lightest;
var lightest..4: weight;
var bool: stacked;
var bool: insured;
var bool: signed;
type Crate = tuple(var int);
tuple(var int): crate :: no_output = (weight,);
function var bool: '<'(Crate: a, Crate: b) =
  a.1 + (let { var 0..8: price; constraint price = abs(b.1) + 1; } in price) > 3;
function var bool: costly(var int: w) = w > -9 /\ crate < crate;
constraint stacked -> crate < crate;
constraint insured -> costly(weight);
constraint costly(weight) -> signed;
solve satisfy;
