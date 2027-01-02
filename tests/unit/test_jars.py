"""The jars of a Java component: what is downloaded, staged, checked and written as notices."""

from pathlib import Path

import pytest
from support import LICENSE, Server, files_in, jar_pin, write_java, write_toolchain

from ocs.internal.manifest import Component, load_component, load_toolchain
from ocs.internal.sources.download import SourceError
from ocs.internal.sources.strategies.java import Java, check_dependencies, jar_url, text_url

COMMIT: str = "d" * 40


@pytest.fixture
def maven(server: Server, monkeypatch: pytest.MonkeyPatch) -> Server:
    """Maven Central and GitHub, with the jar alpha and its licence file."""
    java: str = "ocs.internal.sources.strategies.java"
    monkeypatch.setattr(f"{java}.MAVEN_CENTRAL", server.url + "/maven2")
    texts: dict[str, str] = {"https://github.com/": server.url + "/{repo}/{commit}/{path}"}
    monkeypatch.setattr(f"{java}.TEXT_URLS", texts)
    server.files["/maven2/org/example/tools/alpha/1.0.0/alpha-1.0.0.jar"] = b"classes"
    server.files[f"/example/alpha/{COMMIT}/LICENSE"] = LICENSE
    return server


def check_jars(tmp_path: Path, cache: Path, *jars: dict[str, object]) -> Java:
    component: Component = load_component(write_java(tmp_path / "components", *jars))
    return check_dependencies(component, load_toolchain(write_toolchain(tmp_path)), cache)


def write_notices(tmp_path: Path, java: Java) -> tuple[Path, str]:
    dest: Path = tmp_path / "licenses"
    dest.mkdir()
    return dest, java.write_notices(dest)


def add_tool(maven: Server) -> dict[str, object]:
    """A jar that only the build needs."""
    maven.files["/maven2/org/example/tools/tool/1.0.0/tool-1.0.0-complete.jar"] = b"tool"
    return jar_pin(b"tool", artifact="tool", classifier="complete", build_only=True)


def test_jars_are_staged_under_their_file_names(tmp_path: Path, cache: Path, maven: Server) -> None:
    vendor: Path = tmp_path / "vendor"
    check_jars(tmp_path, cache, jar_pin(), add_tool(maven)).prepare_dependencies(vendor)
    assert files_in(vendor) == ["alpha-1.0.0.jar", "tool-1.0.0-complete.jar"]
    assert (vendor / "alpha-1.0.0.jar").read_bytes() == b"classes"


def test_wrong_checksum_stops_the_build(tmp_path: Path, cache: Path, maven: Server) -> None:
    with pytest.raises(SourceError, match=r"/alpha/1\.0\.0/alpha-1\.0\.0\.jar: expected"):
        check_jars(tmp_path, cache, jar_pin(b"other classes"))


@pytest.mark.parametrize("build_only", [False, True])
def test_licence_off_the_allowlist_is_refused(
    tmp_path: Path, cache: Path, maven: Server, build_only: bool
) -> None:
    jar: dict[str, object] = jar_pin(license="MIT AND GPL-3.0-only", build_only=build_only)
    message: str = "demo: jar alpha-1.0.0.jar has licence MIT AND GPL-3.0-only"
    with pytest.raises(SourceError, match=message):
        check_jars(tmp_path, cache, jar)
    assert maven.requests == []  # refused before any download


def test_licence_expression_may_offer_a_choice(tmp_path: Path, cache: Path, maven: Server) -> None:
    check_jars(tmp_path, cache, jar_pin(license="GPL-3.0-only OR EPL-2.0"))


def test_changed_licence_file_is_refused(tmp_path: Path, cache: Path, maven: Server) -> None:
    maven.files[f"/example/alpha/{COMMIT}/LICENSE"] = b"Pay me.\n"
    with pytest.raises(SourceError, match="/LICENSE: expected"):
        check_jars(tmp_path, cache, jar_pin())


def test_notices_leave_out_build_only_jars(tmp_path: Path, cache: Path, maven: Server) -> None:
    dest: Path
    statement: str
    dest, statement = write_notices(
        tmp_path, check_jars(tmp_path, cache, jar_pin(), add_tool(maven))
    )
    assert files_in(dest) == ["JARS", "jars/alpha-1.0.0/LICENSE"]
    assert (dest / "JARS").read_text() == "org.example.tools:alpha 1.0.0 MIT\n"
    assert (dest / "jars/alpha-1.0.0/LICENSE").read_bytes() == LICENSE
    assert "tool-1.0.0" not in statement


def test_source_statement_names_source_jar_and_commit(
    tmp_path: Path, cache: Path, maven: Server
) -> None:
    # The LGPL asks for the source code of the library, and we do not build the jars ourselves.
    jar: dict[str, object] = jar_pin(reason="The release has no commit.")
    statement: str = write_notices(tmp_path, check_jars(tmp_path, cache, jar))[1]
    directory: str = f"{maven.url}/maven2/org/example/tools/alpha/1.0.0"
    assert f"{directory}/alpha-1.0.0.jar\n" in statement
    assert f"{directory}/alpha-1.0.0-sources.jar\n" in statement
    assert "https://github.com/example/alpha\n" in statement
    assert COMMIT in statement
    assert "The release has no commit.\n" in statement


@pytest.mark.parametrize(
    ("repo", "url"),
    [
        ("https://github.com/a/b", f"https://raw.githubusercontent.com/a/b/{COMMIT}/doc/LICENSE"),
        ("https://bitbucket.org/a/b", f"https://bitbucket.org/a/b/raw/{COMMIT}/doc/LICENSE"),
    ],
)
def test_addresses(tmp_path: Path, repo: str, url: str) -> None:
    component: Component = load_component(write_java(tmp_path, jar_pin(repo=repo)))
    assert text_url(component.jars[0], "doc/LICENSE") == url
    directory: str = "https://repo1.maven.org/maven2/org/example/tools/alpha/1.0.0"
    assert jar_url(component.jars[0]) == f"{directory}/alpha-1.0.0.jar"
