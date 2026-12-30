from pathlib import Path

import pytest
from support import LICENSE, FakeContainerEngine, add_rust, sha256

from ocs.cli import main
from ocs.internal.engine import EngineError
from ocs.internal.project import BuildError, Project, load_project
from ocs.internal.sources import SourceError
from ocs.manifest import build_order
from ocs.publish import publish


class PublicationEngine(FakeContainerEngine):
    """Match full tags, including the build key, just as a fresh CI runner must."""

    def __init__(self, project: Project) -> None:
        super().__init__()
        order: list[str] = build_order(project.components, project.components)
        self.expected: list[str] = [project.tag(name) for name in order]
        self.local = set(self.expected)
        self.lookups: list[str] = []
        self.uncertain: str | None = None
        self.published_by_other: str | None = None
        self.denied_on_recheck: str | None = None

    def exists(self, tag: str) -> bool:
        return tag in self.local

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
    monkeypatch.setattr("ocs.cli.ContainerEngine", lambda name: engine)
    assert main(["publish", "--engine", "docker"]) == 0
    assert engine.pushed == [tag for tag in engine.expected if tag not in engine.registry]
    assert engine.lookups == engine.expected + engine.pushed
    assert engine.built == engine.pulls == []


def test_skip_a_tag_published_after_the_initial_checks(root: Path) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    engine.published_by_other = engine.expected[0]
    publish(project, engine)
    assert engine.pushed == engine.expected[1:]


def test_stop_publishing_if_a_recheck_is_uncertain(root: Path) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    engine.denied_on_recheck = engine.expected[1]
    with pytest.raises(EngineError, match="403"):
        publish(project, engine)
    assert engine.pushed == engine.expected[:1]
    assert engine.lookups == engine.expected + engine.expected[:2]


def test_missing_last_tag_stops_publication_even_if_published(root: Path) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    last: str = engine.expected[-1]
    engine.local.remove(last)
    engine.local.add(last + "-stale")
    engine.registry.add(last)
    error: pytest.ExceptionInfo[BuildError]
    with pytest.raises(BuildError, match="no local image") as error:
        publish(project, engine)
    assert last in str(error.value)
    assert engine.built == engine.pulls == engine.lookups == engine.pushed == []


def test_uncertain_last_lookup_stops_the_whole_batch(root: Path) -> None:
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    engine.uncertain = engine.expected[-1]
    with pytest.raises(EngineError, match="403"):
        publish(project, engine)
    assert engine.lookups == engine.expected
    assert engine.built == engine.pulls == engine.pushed == []


def test_push_refuses_unlicensed_component(root: Path) -> None:
    path: Path = root / "components/minizinc/component.toml"
    path.write_text(path.read_text().replace("MIT", "AGPL-3.0-only"))
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    with pytest.raises(SourceError, match="AGPL-3.0-only"):
        publish(project, engine)
    assert engine.built == engine.pulls == engine.lookups == engine.pushed == []


def test_publish_checks_dependency_licence_hash_even_for_local_images(root: Path) -> None:
    lock: Path = root / "components/cbc/sources.lock.toml"
    lock.write_text(lock.read_text().replace(sha256(LICENSE), "0" * 64))
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    with pytest.raises(SourceError, match="cbc: licence file LICENSE.*has changed"):
        publish(project, engine)
    assert engine.built == engine.pulls == engine.lookups == engine.pushed == []


def test_publish_refuses_a_forbidden_crate(root: Path) -> None:
    add_rust(root, license="GPL-3.0-only")
    project: Project = load_project(root)
    engine: PublicationEngine = PublicationEngine(project)
    with pytest.raises(SourceError, match="GPL-3.0-only"):
        publish(project, engine)
    assert engine.built == engine.pulls == engine.lookups == engine.pushed == []
