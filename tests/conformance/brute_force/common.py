"""Helpers that more than one module uses."""

from collections.abc import Iterable
from itertools import combinations


def subsets(values: Iterable[int]) -> list[set[int]]:
    values = list(values)
    return [set(chosen) for size in range(len(values) + 1) for chosen in combinations(values, size)]
