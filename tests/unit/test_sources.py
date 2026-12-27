import hashlib
import io
import tarfile
import threading
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import TextIOWrapper
from pathlib import Path
from typing import Unpack

import pytest
from support import Changes, write, write_toolchain

from ocs.cli import main
from ocs.manifest import (
    Component,
    Source,
    Toolchain,
    load_component,
    load_toolchain,
)
from ocs.sources import (
    SourceError,
    extract_licenses,
    fetch,
    license_problems,
    source_statement,
)

LICENSE: bytes = b"Do what you like.\n"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def archive(files: dict[str, bytes]) -> bytes:
    buffer: io.BytesIO = io.BytesIO()
    tar: tarfile.TarFile
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        name: str
        data: bytes
        for name, data in files.items():
            info: tarfile.TarInfo = tarfile.TarInfo(f"demo-1.2.3/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


ARCHIVE: bytes = archive(
    {"LICENSE": LICENSE, "third party/x/COPYING": b"Fine.\n", "main.c": b"int x;"}
)


class Server:
    """Serves the bytes in `files`, and remembers which paths were asked for."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.promised_length: int | None = None
        self.requests: list[str] = []
        server: Server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                server.requests.append(self.path)
                body: bytes | None = server.files.get(self.path)
                self.send_response(200 if body is not None else 404)
                self.send_header("Content-Length", str(server.promised_length or len(body or b"")))
                self.end_headers()
                self.wfile.write(body or b"")

            def log_message(self, format: str, *args: object) -> None:
                pass

        self.http: ThreadingHTTPServer = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url: str = f"http://127.0.0.1:{self.http.server_port}"


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[Server]:
    monkeypatch.setattr("ocs.sources._require_https", lambda url: None)
    server: Server = Server()
    server.files["/demo.tar.gz"] = ARCHIVE
    thread: threading.Thread = threading.Thread(target=server.http.serve_forever, args=(0.01,))
    thread.start()
    yield server
    server.http.shutdown()
    server.http.server_close()
    thread.join()


@pytest.fixture
def cache(tmp_path: Path) -> Path:
    path: Path = tmp_path / "cache"
    path.mkdir()
    return path


def component(
    tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch, **changes: Unpack[Changes]
) -> Component:
    """A component whose one source is the test archive on the local server."""
    changes = {"sha256": sha256(ARCHIVE), "license_files": {"LICENSE": sha256(LICENSE)}} | changes
    loaded: Component = load_component(write(tmp_path / "components", **changes))
    # The loader insists on https, which the local server does not speak.
    object.__setattr__(loaded.sources[0], "url", f"{server.url}/demo.tar.gz")
    return loaded


def add_unlicensed_source(path: Path, exception: str | None = None) -> Path:
    """Give the component at path a second source, which has no licence file."""
    text: str = f"""
[[source]]
name = "extra"
repo = "https://example.org/extra"
ref = "main"
commit = "{"d" * 40}"
url = "https://example.org/extra.tar.gz"
sha256 = "{"e" * 64}"
"""
    if exception:
        text += f'license_exception = "{exception}"\n'
    manifest: TextIOWrapper
    with (path / "component.toml").open("a") as manifest:
        manifest.write(text)
    return path


def test_https_is_required(cache: Path, tmp_path: Path) -> None:
    source: Source = load_component(write(tmp_path)).sources[0]
    object.__setattr__(source, "url", "http://127.0.0.1:1/demo.tar.gz")
    with pytest.raises(SourceError, match="https"):
        fetch(source, cache)


def test_fetch_verifies_and_caches(
    tmp_path: Path, server: Server, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source: Source = component(tmp_path, server, monkeypatch).sources[0]
    first: Path = fetch(source, cache)
    assert first == cache / sha256(ARCHIVE)
    assert first.read_bytes() == ARCHIVE
    assert fetch(source, cache) == first
    assert server.requests == ["/demo.tar.gz"]


def test_fetch_creates_the_cache_directory(
    tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    source: Source = component(tmp_path, server, monkeypatch).sources[0]
    assert fetch(source, tmp_path / "new" / "cache").read_bytes() == ARCHIVE


def test_truncated_cache_file_is_fetched_again(
    tmp_path: Path, server: Server, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source: Source = component(tmp_path, server, monkeypatch).sources[0]
    path: Path = fetch(source, cache)
    path.write_bytes(path.read_bytes()[:10])
    assert fetch(source, cache).read_bytes() == ARCHIVE


def test_wrong_download_is_rejected_and_not_cached(
    tmp_path: Path, server: Server, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source: Source = component(tmp_path, server, monkeypatch, sha256="0" * 64).sources[0]
    with pytest.raises(SourceError, match=f"expected {'0' * 64}.* got {sha256(ARCHIVE)}"):
        fetch(source, cache)
    assert not any(cache.iterdir())


def test_interrupted_download_is_reported_and_not_cached(
    tmp_path: Path, server: Server, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    server.files["/demo.tar.gz"] = ARCHIVE[:50]
    server.promised_length = len(ARCHIVE)
    source: Source = component(tmp_path, server, monkeypatch).sources[0]
    with pytest.raises(SourceError, match="demo.tar.gz"):
        fetch(source, cache)
    assert not any(cache.iterdir())


def test_missing_download_is_reported(
    tmp_path: Path, server: Server, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    server.files.clear()
    source: Source = component(tmp_path, server, monkeypatch).sources[0]
    with pytest.raises(SourceError, match="404"):
        fetch(source, cache)
    assert not any(cache.iterdir())


def test_licence_files_are_extracted(
    tmp_path: Path, server: Server, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files: dict[str, str] = {
        "LICENSE": sha256(LICENSE),
        "third party/x/COPYING": sha256(b"Fine.\n"),
    }
    demo: Component = component(tmp_path, server, monkeypatch, license_files=files)
    (demo.dir / "NOTICE").write_text("Thanks.\n")
    extract_licenses(demo, cache, tmp_path / "licenses")
    found: dict[str, bytes] = {p.relative_to(tmp_path / "licenses").as_posix(): p.read_bytes()
             for p in (tmp_path / "licenses").rglob("*") if p.is_file()}  # fmt: skip
    source: str = found.pop("demo/SOURCE").decode()
    assert found == {
        "demo/NOTICE": b"Thanks.\n",
        "demo/demo/LICENSE": LICENSE,
        "demo/demo/third party__x__COPYING": b"Fine.\n",
    }
    assert "demo 1.2.3" in source


def test_source_statement_says_where_the_source_is(tmp_path: Path) -> None:
    # EPL-2.0 section 3.1 and MPL-2.0 section 3.2 ask for this next to a binary.
    demo: Component = load_component(write(tmp_path, licenses=["EPL-2.0", "MIT"]))
    expected: str = f"""\
demo 1.2.3 was built from the source code listed here. The source code is available
under the same licences: EPL-2.0, MIT. Their texts are next to this file.

demo v1.2.3
  project: https://example.org/demo
  commit:  {"a" * 40}
  archive: https://example.org/demo.tar.gz
  sha256:  {"b" * 64}
"""
    assert source_statement(demo) == expected


def test_source_statement_names_the_exception(tmp_path: Path) -> None:
    demo: Component = load_component(add_unlicensed_source(write(tmp_path), "nobody answered"))
    expected: str = f"""\
demo 1.2.3 was built from the source code listed here. The source code is available
under the same licences: MIT. Their texts are next to this file.
This does not apply to sources marked "licence: none".

demo v1.2.3
  project: https://example.org/demo
  commit:  {"a" * 40}
  archive: https://example.org/demo.tar.gz
  sha256:  {"b" * 64}

extra main
  project: https://example.org/extra
  commit:  {"d" * 40}
  archive: https://example.org/extra.tar.gz
  sha256:  {"e" * 64}
  licence: none (nobody answered)
"""
    assert source_statement(demo) == expected


def test_changed_licence_file_is_reported(
    tmp_path: Path, server: Server, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    demo: Component = component(tmp_path, server, monkeypatch, license_files={"LICENSE": "0" * 64})
    caught: pytest.ExceptionInfo[SourceError]
    with pytest.raises(SourceError) as caught:
        extract_licenses(demo, cache, tmp_path / "licenses")
    part: str
    for part in ("demo", "LICENSE", "0" * 64, sha256(LICENSE)):
        assert part in str(caught.value)


def test_missing_licence_file_is_reported(
    tmp_path: Path, server: Server, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    demo: Component = component(
        tmp_path, server, monkeypatch, license_files={"COPYING.txt": "0" * 64}
    )
    with pytest.raises(SourceError, match=r"COPYING\.txt.*not in the archive"):
        extract_licenses(demo, cache, tmp_path / "licenses")


def test_license_problems(tmp_path: Path) -> None:
    toolchain: Toolchain = load_toolchain(write_toolchain(tmp_path))
    good: Component = load_component(write(tmp_path, "good"))
    agpl: Component = load_component(write(tmp_path, "agpl", licenses=["MIT", "AGPL-3.0-only"]))
    unlicensed: Component = load_component(write(tmp_path, "unlicensed", license_files={}))
    assert license_problems(good, toolchain) == []
    assert len(license_problems(agpl, toolchain)) == 1
    assert "AGPL-3.0-only" in license_problems(agpl, toolchain)[0]
    assert "no licence file" in license_problems(unlicensed, toolchain)[0]


def test_exception_replaces_a_licence_file(tmp_path: Path) -> None:
    toolchain: Toolchain = load_toolchain(write_toolchain(tmp_path))
    demo: Component = load_component(add_unlicensed_source(write(tmp_path), "nobody answered"))
    assert license_problems(demo, toolchain) == []


def test_other_sources_still_need_a_licence_file(tmp_path: Path) -> None:
    toolchain: Toolchain = load_toolchain(write_toolchain(tmp_path))
    path: Path = write(tmp_path, license_files={}, license_exception="nobody answered")
    demo: Component = load_component(add_unlicensed_source(path))
    assert license_problems(demo, toolchain) == ["demo: source extra has no licence file"]


@pytest.fixture
def project(tmp_path: Path, server: Server, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project in the current directory, whose downloads come from the local server."""
    write_toolchain(tmp_path)
    real: Callable[[Source, Path], Path] = fetch

    def local_fetch(source: Source, cache: Path) -> Path:
        object.__setattr__(source, "url", f"{server.url}/demo.tar.gz")
        return real(source, cache)

    monkeypatch.setattr("ocs.sources.fetch", local_fetch)
    monkeypatch.chdir(tmp_path)
    return tmp_path / "components"


def add(project: Path, directory: str, **changes: Unpack[Changes]) -> None:
    good: Changes = {
        "sha256": sha256(ARCHIVE),
        "license_files": {"LICENSE": sha256(LICENSE)},
    }
    write(project, directory, **(good | changes))


def test_licenses_command_lists_licences(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    add(project, "alpha", licenses=["MIT", "EPL-2.0"])
    assert main(["licenses"]) == 0
    assert "alpha 1.2.3: MIT, EPL-2.0" in capsys.readouterr().out


def test_licenses_command_reports_every_problem(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    add(project, "alpha", licenses=["AGPL-3.0-only"])
    add(project, "beta", license_files={"LICENSE": "0" * 64})
    assert main(["licenses"]) == 1
    errors: str = capsys.readouterr().err
    assert "alpha" in errors and "AGPL-3.0-only" in errors
    assert "beta" in errors and "0" * 64 in errors


def test_command_outside_a_project_fails_clearly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["licenses"]) == 1
    assert "toolchains.toml" in capsys.readouterr().err
