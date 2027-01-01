"""The README states versions by hand. These tests keep them equal to the manifests."""

from pathlib import Path

from ocs.internal.manifest import Component, load_components

ROOT: Path = Path(__file__).parents[2]
README: str = (ROOT / "README.md").read_text(encoding="utf-8")
COMPONENTS: dict[str, Component] = load_components(ROOT / "components")


def solver_table() -> dict[str, dict[str, str]]:
    """The rows of the table under "## Solvers", by the solver's name."""
    lines: list[str] = README.partition("\n## Solvers\n")[2].partition("\n## ")[0].splitlines()
    cells: list[list[str]] = [
        [c.strip() for c in line.strip("|").split("|")] for line in lines if line[:1] == "|"
    ]
    header: list[str]
    _: list[str]
    rows: list[list[str]]
    header, _, *rows = cells
    return {row[0]: dict(zip(header, row, strict=True)) for row in rows}


def component_in(name: str) -> str | None:
    """The component with the longest name that fits: Picat CP is picat-cp, Picat SAT is picat."""
    fits: list[str] = [
        component for component in COMPONENTS if component in name.lower().replace(" ", "-")
    ]
    return max(fits, key=len, default=None)


def test_table_has_the_version_of_every_solver_we_build() -> None:
    table: dict[str, dict[str, str]] = solver_table()
    component: Component
    for component in COMPONENTS.values():
        if component.solver:
            row: dict[str, str]
            (row,) = [r for name, r in table.items() if component_in(name) == component.name]
            # Picat calls its version 4.0#4, which cannot be part of an image tag.
            assert row["Version"].replace("#", ".") == component.version, component.name
            assert row["Status"] == "Works", component.name


def test_table_does_not_claim_solvers_we_do_not_build() -> None:
    working: list[str] = [name for name, row in solver_table().items() if row["Status"] == "Works"]
    assert len(working) == len([c for c in COMPONENTS.values() if c.solver])


def test_table_names_the_language_of_every_solver() -> None:
    assert [name for name, row in solver_table().items() if not row["Language"]] == []


def test_table_is_sorted_by_main_language_and_name() -> None:
    table: dict[str, dict[str, str]] = solver_table()
    order: list[tuple[str, str]] = [
        (row["Language"].partition(",")[0], name.lower()) for name, row in table.items()
    ]
    assert order == sorted(order)


def test_minizinc_version() -> None:
    assert f"MiniZinc {COMPONENTS['minizinc'].version}" in README
