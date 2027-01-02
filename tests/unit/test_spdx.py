import pytest

from ocs.internal.sources.spdx import allows

ALLOWED: set[str] = {"MIT", "Apache-2.0", "MPL-2.0", "Zlib", "Unicode-3.0"}


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("MIT OR Apache-2.0", True),
        ("MIT/Apache-2.0", True),  # the old spelling of OR
        ("Unlicense OR MIT", True),
        ("Apache-2.0 WITH LLVM-exception", True),  # an exception only adds permissions
        ("MIT WITH", False),
        ("MIT WITH (", False),
        ("MIT WITH )", False),
        ("MIT WITH AND", False),
        ("MIT WITH OR", False),
        ("MIT WITH WITH", False),
        ("MIT OR (MIT WITH OR)", False),
        ("MIT OR (GPL-3.0-only AND MIT)", True),
        ("GPL-3.0-only AND MIT OR Apache-2.0", True),
        ("(MIT OR Apache-2.0) AND Unicode-3.0", True),
        ("MIT OR Apache-2.0 AND GPL-3.0-only", True),  # AND binds more than OR
        ("(MIT OR Apache-2.0) AND GPL-3.0-only", False),
        ("MIT AND GPL-3.0-only", False),
        ("LGPL-2.1-or-later", False),
        ("", False),
        ("MIT OR", False),
        ("(MIT", False),
        ("MIT Apache-2.0", False),
    ],
)
def test_allows(expression: str, expected: bool) -> None:
    assert allows(expression, ALLOWED) is expected
