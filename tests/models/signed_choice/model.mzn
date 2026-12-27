% Choose one of some values, which can be negative.
% Picat SAT 4.0#1 gave wrong solutions, and 4.0#4 crashed when no better value was left.
array[int] of int: values;
int: step_weight;
int: value_weight;
var -2..length(values) - 3: step;
var min(values)..max(values): value;
constraint value = values[step + 3];
solve maximize step_weight * step + value_weight * value;
