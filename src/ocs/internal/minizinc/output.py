"""Decode MiniZinc JSON streams and set values."""

import json
from typing import NamedTuple, cast


class ParsedOutput(NamedTuple):
    """What MiniZinc wrote to its standard output."""

    solutions: list[dict[str, object]]
    status: str | None
    errors: list[str]
    bad_lines: list[str]


def decode_minizinc_value(value: object) -> object:
    """Turn MiniZinc's {"set": [[4, 5], 7]} into {4, 5, 7}, at any depth.

    An enum value such as {"e": "A"} stays a dict, but in a set it becomes its JSON text.
    """
    if isinstance(value, list):
        return [decode_minizinc_value(item) for item in value]
    if not isinstance(value, dict):
        return value
    if value.keys() != {"set"}:
        return {key: decode_minizinc_value(item) for key, item in value.items()}
    members: set[int | str] = set()
    item: int | list[int] | dict[str, object]
    low: int
    high: int
    for item in value["set"]:
        if isinstance(item, list):
            low, high = item  # a range: anything but a pair raises ValueError
            members.update(range(low, high + 1))
        elif isinstance(item, dict):
            members.add(json.dumps(item, sort_keys=True))
        else:
            members.add(item)
    return members


def parse_minizinc_output(stdout: bytes) -> ParsedOutput:
    """Return the solutions, the status, the errors, and the lines that should not be there.

    A line that is not valid UTF-8 should not be there either, even if the rest of it is JSON.
    """
    solutions: list[dict[str, object]] = []
    status: str | None = None
    errors: list[str] = []
    bad_lines: list[str] = []
    line: bytes
    for line in stdout.split(b"\n"):
        if not line.strip():
            continue
        try:
            message: dict[str, object] = json.loads(line.decode())
            kind: object = message["type"]
            if kind == "solution":
                output: dict[str, object] = cast(dict[str, object], message["output"])
                solution: object = decode_minizinc_value(output["json"])
                solutions.append(cast(dict[str, object], solution))
            elif kind == "status":
                status = cast(str, message["status"])
            elif kind == "error":
                what: str = cast(str, message["what"])
                text: str = cast(str, message.get("message", ""))
                errors.append(f"{what}: {text}")
        except (ValueError, KeyError, TypeError):
            bad_lines.append(line.decode(errors="backslashreplace"))
    return ParsedOutput(solutions, status, errors, bad_lines)
