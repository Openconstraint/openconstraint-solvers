from pathlib import Path

import pytest
from support import LICENSE, ExactTagEngine, add_rust, sha256, use_engine

from ocs.cli import main
from ocs.internal.engine import EngineError
from ocs.internal.manifest import build_order
from ocs.internal.project import BuildError, Project, load_project
from ocs.internal.sources.download import SourceError
from ocs.publish import publish


class PublicationEngine(ExactTagEngine):
    """All components are local. The registry can change or refuse access between lookups."""

    def __init__(self, project: Project) -> None:
        order: list[str] = build_order(project.components, project.components)
        self.expected: list[str] = [project.tag(name) for name in order]
        super().__init__(local=self.expected)
        self.lookups: list[str] = []
        self.uncertain: str | None = None
        self.published_by_other: str | None = None
        self.denied_on_recheck: str | None = None

    def remote_exists(self, tag: str) -> bool:
        if len(self.lookups) == len(self.expected):
            if self.published_by_other is not None:
                self.registry.add(self.published_by_other)
            self.uncertain = self.denied_on_recheck
        self.lookups.append(tag)
        if tag == self.uncertain:
            raise EngineError(f"403 Forbidden: {tag}")
        return tag in self.registry

    def push(self, tag: str) -> None:
        assert self.lookups[: len(self.expected)] == self.expected
        assert self.lookups[-1] == tag
        assert tag not in self.registry
        assert tag in self.local
        super().push(tag)


def test_publish_pushes_only_confirmed_missing_tags(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    engine.registry.add(project.tag("cbc"))
    engine.local.add("unrelated:1")
    use_engine(monkeypatch, engine)
    assert main(["publish", "--engine", "docker"]) == 0
    assert engine.pushed == [tag for tag in engine.expected if tag not in engine.registry]
    assert engine.lookups == engine.expected + engine.pushed
    assert engine.built == engine.pulls == []


def test_skip_a_tag_published_after_the_initial_checks(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    engine.published_by_other = engine.expected[0]
    use_engine(monkeypatch, engine)
    publish(project, "podman")
    assert engine.pushed == engine.expected[1:]


def test_stop_publishing_if_a_recheck_is_uncertain(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    engine.denied_on_recheck = engine.expected[1]
    use_engine(monkeypatch, engine)
    with pytest.raises(EngineError, match="403"):
        publish(project, "podman")
    assert engine.pushed == engine.expected[:1]
    assert engine.lookups == engine.expected + engine.expected[:2]


def test_missing_last_tag_stops_publication_even_if_published(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    last: str = engine.expected[-1]
    engine.local.remove(last)
    engine.local.add(last + "-stale")
    engine.registry.add(last)
    error: pytest.ExceptionInfo[BuildError]
    use_engine(monkeypatch, engine)
    with pytest.raises(BuildError, match="no local image") as error:
        publish(project, "podman")
    assert last in str(error.value)
    assert engine.built == engine.pulls == engine.lookups == engine.pushed == []


def test_uncertain_last_lookup_stops_the_whole_batch(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    engine.uncertain = engine.expected[-1]
    use_engine(monkeypatch, engine)
    with pytest.raises(EngineError, match="403"):
        publish(project, "podman")
    assert engine.lookups == engine.expected
    assert engine.built == engine.pulls == engine.pushed == []


def test_push_refuses_unlicensed_component(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path: Path = root / "components/minizinc/component.toml"
    path.write_text(path.read_text().replace("MIT", "AGPL-3.0-only"))
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    use_engine(monkeypatch, engine)
    with pytest.raises(SourceError, match="AGPL-3.0-only"):
        publish(project, "podman")
    assert engine.built == engine.pulls == engine.lookups == engine.pushed == []


def test_publish_checks_dependency_licence_hash_even_for_local_images(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lock: Path = root / "components/cbc/sources.lock.toml"
    lock.write_text(lock.read_text().replace(sha256(LICENSE), "0" * 64))
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    use_engine(monkeypatch, engine)
    with pytest.raises(SourceError, match="cbc: licence file LICENSE.*has changed"):
        publish(project, "podman")
    assert engine.built == engine.pulls == engine.lookups == engine.pushed == []


def test_publish_refuses_a_forbidden_crate(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    add_rust(root, license="GPL-3.0-only")
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    use_engine(monkeypatch, engine)
    with pytest.raises(SourceError, match="GPL-3.0-only"):
        publish(project, "podman")
    assert engine.built == engine.pulls == engine.lookups == engine.pushed == []
