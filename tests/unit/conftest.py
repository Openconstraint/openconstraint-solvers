import hashlib
from pathlib import Path

import pytest
from support import ARCHIVE, LICENSE, write, write_toolchain


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """cbc, minizinc (needs cbc) and an AGPL component. The source is already in the cache."""
    write_toolchain(tmp_path)
    digest: str = hashlib.sha256(ARCHIVE).hexdigest()
    pins: dict[str, str | dict[str, str]] = {
        "sha256": digest,
        "license_files": {"LICENSE": hashlib.sha256(LICENSE).hexdigest()},
    }
    components: Path = tmp_path / "components"
    write(components, "cbc", **pins)
    write(components, "minizinc", needs=["cbc"], solver=False, **pins)
    write(components, "bad", licenses=["AGPL-3.0-only"], **pins)
    path: Path
    for path in components.iterdir():
        (path / "Containerfile").write_text("FROM scratch\n")
    cache: Path = tmp_path / ".ocs" / "sources"
    cache.mkdir(parents=True)
    (cache / digest).write_bytes(ARCHIVE)
    monkeypatch.chdir(tmp_path)
    return tmp_path
