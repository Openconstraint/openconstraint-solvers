import hashlib
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import NoReturn

import pytest
from support import ARCHIVE, LICENSE, Pins, Server, write, write_toolchain


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[Server]:
    """A local web server, which speaks no https."""
    monkeypatch.setattr("ocs.internal.sources.download._require_https", lambda url: None)
    server: Server = Server()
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


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """cbc, minizinc (needs cbc) and alpha. The source is already in the cache."""
    write_toolchain(tmp_path)
    digest: str = hashlib.sha256(ARCHIVE).hexdigest()
    pins: Pins = {
        "sha256": digest,
        "license_files": {"LICENSE": hashlib.sha256(LICENSE).hexdigest()},
    }
    components: Path = tmp_path / "components"
    write(components, "cbc", **pins)
    write(components, "minizinc", needs=["cbc"], solver=False, **pins)
    write(components, "alpha", **pins)
    (tmp_path / "dist").mkdir()
    path: Path
    for path in (tmp_path / "dist", *components.iterdir()):
        (path / "Containerfile").write_text("FROM scratch\n")
    cache: Path = tmp_path / ".ocs" / "sources"
    cache.mkdir(parents=True)
    (cache / digest).write_bytes(ARCHIVE)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def no_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail if the command creates a container engine."""

    def forbid_engine(name: str) -> NoReturn:
        raise AssertionError(f"engine {name!r} must not be instantiated")

    monkeypatch.setattr("ocs.internal.engine.ContainerEngine", forbid_engine)
