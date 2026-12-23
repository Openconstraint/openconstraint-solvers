import hashlib

import pytest
from support import ARCHIVE, LICENSE, write, write_toolchain


@pytest.fixture
def root(tmp_path, monkeypatch):
    """cbc, minizinc (needs cbc) and an AGPL component. The source is already in the cache."""
    write_toolchain(tmp_path)
    digest = hashlib.sha256(ARCHIVE).hexdigest()
    pins = {"sha256": digest, "license_files": {"LICENSE": hashlib.sha256(LICENSE).hexdigest()}}
    components = tmp_path / "components"
    write(components, "cbc", **pins)
    write(components, "minizinc", needs=["cbc"], solver=False, **pins)
    write(components, "bad", licenses=["AGPL-3.0-only"], **pins)
    for path in components.iterdir():
        (path / "Containerfile").write_text("FROM scratch\n")
    cache = tmp_path / ".ocs" / "sources"
    cache.mkdir(parents=True)
    (cache / digest).write_bytes(ARCHIVE)
    monkeypatch.chdir(tmp_path)
    return tmp_path
