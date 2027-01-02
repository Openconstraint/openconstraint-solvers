"""Reads SPDX license expressions."""

import re
from collections.abc import Collection


def allows(expression: str, allowed: Collection[str]) -> bool:
    """Whether the SPDX expression can be met with allowed licences only."""
    # Cargo once wrote "/" for OR. Read from the end so pop() takes the next token.
    tokens: list[str] = re.findall(r"[()]|[^\s()]+", expression.replace("/", " OR "))[::-1]

    def accept(token: str) -> bool:
        if tokens and tokens[-1] == token:
            tokens.pop()
            return True
        return False

    def identifier() -> str:
        if not tokens or tokens[-1] in {"(", ")", "AND", "OR", "WITH"}:
            raise ValueError
        return tokens.pop()

    def parse_term() -> bool:
        if accept("("):
            inner: bool = parse_or()
            if not accept(")"):
                raise ValueError
            return inner
        license_id: str = identifier()
        if accept("WITH"):
            identifier()  # An exception needs a name, even for an allowed licence.
        return license_id in allowed

    def parse_and() -> bool:
        result: bool = parse_term()
        while accept("AND"):
            operand: bool = parse_term()
            result = result and operand
        return result

    def parse_or() -> bool:
        result: bool = parse_and()
        while accept("OR"):
            operand: bool = parse_and()
            result = result or operand
        return result

    try:
        return parse_or() and not tokens
    except ValueError:
        return False
