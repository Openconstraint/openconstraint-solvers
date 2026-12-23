"""Checks the checkers, and by brute force the expected values the conformance tests rely on."""

from itertools import combinations, product

import checkers
import pytest


def test_queens():
    assert checkers.queens({"q": [1, 3, 6, 8, 10, 5, 9, 2, 4, 7]})
    assert not checkers.queens({"q": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]})  # one diagonal
    assert not checkers.queens({"q": [1, 1, 6, 8, 10, 5, 9, 2, 4, 7]})  # same row
    assert not checkers.queens({"q": [1, 3, 5, 2, 4]})  # wrong size


def test_knapsack():
    good = {"x": [1, 0, 1, 0, 1, 0, 1, 1]}  # weight 22
    assert checkers.knapsack(good)
    assert checkers.knapsack_value(good) == 12 + 6 + 14 + 9 + 13
    assert not checkers.knapsack({"x": [1] * 8})  # too heavy
    assert not checkers.knapsack({"x": [2, 0, 0, 0, 0, 0, 0, 0]})


def test_knapsack_optimum():
    fitting = [{"x": list(x)} for x in product((0, 1), repeat=8) if checkers.knapsack({"x": x})]
    assert max(map(checkers.knapsack_value, fitting)) == checkers.KNAPSACK_OPTIMUM == 59


def test_enumerate():
    assert checkers.enumerate_({"x": [1, 2, 3]})
    assert not checkers.enumerate_({"x": [2, 1, 3]})
    assert not checkers.enumerate_({"x": [0, 1, 1]})
    count = sum(checkers.enumerate_({"x": list(x)}) for x in product((1, 2, 3), repeat=3))
    assert count == checkers.ENUMERATE_COUNT == 15


def test_sets():
    assert checkers.sets({"s": {4, 5}, "t": {1, 3}})
    assert not checkers.sets({"s": {4, 5}, "t": {4, 1}})  # not disjoint
    assert not checkers.sets({"s": {4, 5}, "t": {1}})
    assert not checkers.sets({"s": {4, 5}, "t": {0, 1}})
    pairs = [set(pair) for pair in combinations(range(1, 6), 2)]
    assert sum(checkers.sets({"s": s, "t": t}) for s in pairs for t in pairs) == 3


def test_floats():
    assert checkers.floats({"x": 6.0, "y": 4.0})
    assert checkers.floats({"x": 6.00001, "y": 4.0})  # within the tolerance
    assert not checkers.floats({"x": 7.0, "y": 4.0})
    assert not checkers.floats({"x": 1.0, "y": 4.0})
    assert checkers.floats_value({"x": 6.0, "y": 4.0}) == pytest.approx(checkers.FLOATS_OPTIMUM)


def test_floats_optimum():
    grid = [i / 10 for i in range(101)]
    points = [{"x": x, "y": y} for x in grid for y in grid]
    assert max(checkers.floats_value(p) for p in points if checkers.floats(p)) == pytest.approx(34)
