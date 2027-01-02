"""Security rules for the GitHub workflows. GitHub itself does not enforce any of them."""

import re
from collections.abc import ValuesView
from pathlib import Path
from typing import Literal, Protocol, TypedDict, overload

import pytest
import yaml

from ocs.internal.manifest import load_components

# The parts of a workflow that these tests read. yaml.safe_load() checks none of them.
With = TypedDict(
    "With",
    {
        "full": bool,
        "name": str,
        "path": str,
        "pattern": str,
        "merge-multiple": bool,
        "if-no-files-found": str,
    },
    total=False,
)
Step = TypedDict(
    "Step",
    {"name": str, "if": str, "uses": str, "run": str, "with": With, "continue-on-error": bool},
    total=False,
)


class Matrix(TypedDict, total=False):
    engine: list[str]
    group: list[dict[str, str]]
    include: list[dict[str, str]]


Job = TypedDict(
    "Job",
    {
        "uses": str,
        "if": str,
        "needs": str,
        "with": With,
        "permissions": dict[str, str],
        "concurrency": dict[str, str | bool],
        "env": dict[str, str],
        "strategy": dict[str, Matrix],
        "steps": list[Step],
    },
    total=False,
)


class Triggers(TypedDict, total=False):
    pull_request: None
    merge_group: None
    workflow_dispatch: None
    push: dict[str, list[str]]
    schedule: list[dict[str, str]]


class Workflow(Protocol):
    """A dict with the keys "jobs" and "permissions", and True for `on`, as YAML 1.1 reads it."""

    @overload
    def __getitem__(self, key: Literal["jobs"]) -> dict[str, Job]: ...
    @overload
    def __getitem__(self, key: Literal["permissions"]) -> dict[str, object]: ...
    @overload
    def __getitem__(self, key: Literal[True]) -> Triggers: ...
    def __contains__(self, key: object) -> bool: ...


DIRECTORY: Path = Path(__file__).parents[2] / ".github" / "workflows"
WORKFLOWS: dict[str, Workflow] = {
    path.name: yaml.safe_load(path.read_text()) for path in DIRECTORY.glob("*.yml")
}


def used_actions(workflow: Workflow) -> list[str]:
    jobs: ValuesView[Job] = workflow["jobs"].values()
    steps: list[Step] = [step for job in jobs for step in job.get("steps", [])]
    return [item["uses"] for item in [*jobs, *steps] if "uses" in item]


def inputs_of(job: Job, action: str) -> list[With]:
    """The `with` tables of the steps that use the action."""
    steps: list[Step] = [s for s in job["steps"] if s.get("uses", "").startswith(f"{action}@")]
    return [step["with"] for step in steps]


def test_workflows_are_there() -> None:
    assert set(WORKFLOWS) == {
        "base-image.yml",
        "build-test.yml",
        "full-tests.yml",
        "master.yml",
        "merge-queue.yml",
        "pull-request.yml",
    }


@pytest.mark.parametrize("name", WORKFLOWS)
def test_actions_are_pinned_to_a_commit(name: str) -> None:
    # A tag can be moved to other code, which would then run with our token.
    actions: list[str] = [
        action for action in used_actions(WORKFLOWS[name]) if not action.startswith("./")
    ]
    assert [a for a in actions if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", a)] == []


@pytest.mark.parametrize("name", WORKFLOWS)
def test_no_workflow_runs_foreign_code_with_our_token(name: str) -> None:
    # YAML 1.1 reads the key `on` as True.
    assert "pull_request_target" not in WORKFLOWS[name][True]


@pytest.mark.parametrize(
    ("name", "permissions"),
    [
        ("pull-request.yml", {"contents": "read"}),
        ("full-tests.yml", {"contents": "read", "packages": "read"}),
        ("merge-queue.yml", {"contents": "read", "packages": "read"}),
    ],
)
def test_branches_cannot_write(name: str, permissions: dict[str, str]) -> None:
    workflow: Workflow = WORKFLOWS[name]
    # Without this block GitHub uses the repository's default, which may include writing.
    assert workflow["permissions"] == permissions
    assert [job for job in workflow["jobs"].values() if "permissions" in job] == []


def test_only_pull_requests_skip_the_builds_and_the_conformance_tests() -> None:
    full: dict[str, bool] = {
        name: workflow["jobs"]["build-test"]["with"]["full"]
        for name, workflow in WORKFLOWS.items()
        if name not in ("base-image.yml", "build-test.yml")
    }
    assert full.pop("pull-request.yml") is False
    assert set(full.values()) == {True}
    # GitHub skips `test` when it skips `component`, which it needs.
    jobs: dict[str, Job] = WORKFLOWS["build-test.yml"]["jobs"]
    assert jobs["component"]["if"] == "inputs.full"
    assert jobs["test"]["needs"] == "component"
    assert "if" not in jobs["test"]


def test_each_workflow_has_its_own_trigger() -> None:
    # YAML 1.1 reads the key `on` as True.
    assert WORKFLOWS["pull-request.yml"][True] == {"pull_request": None}
    assert WORKFLOWS["merge-queue.yml"][True] == {"merge_group": None}
    assert WORKFLOWS["full-tests.yml"][True] == {"workflow_dispatch": None}


def test_the_base_image_is_updated_every_day_through_a_pull_request() -> None:
    workflow: Workflow = WORKFLOWS["base-image.yml"]
    schedule: list[dict[str, str]] = workflow[True]["schedule"]
    assert schedule == [{"cron": "43 10 * * *", "timezone": "Europe/Berlin"}]
    assert set(workflow[True]) == {"schedule", "workflow_dispatch"}
    # Only this job may write, and only when it runs the code on `master`.
    assert workflow["permissions"] == {}
    job: Job
    (job,) = workflow["jobs"].values()
    assert job["if"] == "github.ref == 'refs/heads/master'"
    assert job["permissions"] == {
        "contents": "write",
        "packages": "write",
        "pull-requests": "write",
    }
    runs: str = "\n".join(str(step.get("run")) for step in job["steps"])
    assert "uv run ocs update-base-image" in runs
    assert "gh pr create" in runs
    assert "gh pr merge" not in runs


def test_the_base_image_is_pulled_with_a_login() -> None:
    # Without it our copy cannot be read, and `ocs assemble` uses the upstream registry.
    steps: list[Step] = WORKFLOWS["build-test.yml"]["jobs"]["test"]["steps"]
    commands: list[str] = [str(step.get("run")) for step in steps]
    login: int
    (login,) = [i for i, command in enumerate(commands) if " login ghcr.io " in command]
    assert login < commands.index("uv run ocs assemble")
    assert steps[login]["continue-on-error"] is True


def test_the_required_checks_stand_for_all_tests() -> None:
    # The rules for `master` require `package (docker)` and `package (podman)`. GitHub counts a
    # skipped job as passed, so `package` has to run and fail if a build or a test did.
    package: Job = WORKFLOWS["build-test.yml"]["jobs"]["package"]
    assert package["needs"] == "test"
    assert package["if"] == "${{ !cancelled() }}"
    assert package["strategy"]["matrix"]["engine"] == ["docker", "podman"]
    gate: Step
    note: Step
    gate, note = package["steps"]
    assert gate == {"if": "inputs.full", "run": 'test "${{ needs.test.result }}" = success'}
    # A pull request can enter the queue only if they pass there too, but nothing is tested then.
    assert note["if"] == "${{ !inputs.full }}"
    assert note["run"].startswith("echo ")


def test_shared_workflow_leaves_permissions_to_its_caller() -> None:
    # Asking for more than a pull request has would make every pull request fail.
    shared: Workflow = WORKFLOWS["build-test.yml"]
    assert "permissions" not in shared
    assert [job for job in shared["jobs"].values() if "permissions" in job] == []


def test_only_the_publish_job_on_master_can_write() -> None:
    workflow: Workflow = WORKFLOWS["master.yml"]
    assert workflow[True] == {"push": {"branches": ["master"]}}
    assert workflow["permissions"] == {"contents": "read", "packages": "read"}
    permissions: dict[str, dict[str, str]] = {
        n: j["permissions"] for n, j in workflow["jobs"].items() if "permissions" in j
    }
    assert permissions == {"publish": {"contents": "read", "packages": "write"}}


def test_queue_master_publications_without_cancelling_other_runs() -> None:
    publish: Job = WORKFLOWS["master.yml"]["jobs"]["publish"]
    assert publish["concurrency"] == {"group": "publish-components", "queue": "max"}


def test_nothing_is_published_before_every_check_has_passed() -> None:
    # A published image is never replaced, so a bad one would stay.
    workflow: Workflow = WORKFLOWS["master.yml"]
    assert workflow["jobs"]["publish"]["needs"] == "build-test"
    assert "if" not in workflow["jobs"]["publish"]  # `if: always()` would undo `needs`
    commands: list[str] = [
        str(s.get("run")) for j in WORKFLOWS["build-test.yml"]["jobs"].values() for s in j["steps"]
    ]
    assert "uv run ocs build ${{ matrix.group.components }}" in commands
    assert not [command for command in commands if "ocs publish" in command or "--push" in command]


def test_what_is_published_is_what_was_tested() -> None:
    shared: dict[str, Job] = WORKFLOWS["build-test.yml"]["jobs"]
    built: With
    (built,) = inputs_of(shared["component"], "actions/upload-artifact")
    tested: With
    (tested,) = inputs_of(shared["test"], "actions/download-artifact")
    publish: Job = WORKFLOWS["master.yml"]["jobs"]["publish"]
    published: With
    (published,) = inputs_of(publish, "actions/download-artifact")
    assert built["name"] == "component-images-${{ matrix.engine }}-${{ matrix.group.name }}"
    assert built["if-no-files-found"] == "error"
    assert tested["pattern"] == "component-images-${{ env.OCS_ENGINE }}-*"
    assert published["pattern"] == "component-images-docker-*"
    # All artifacts are unpacked into one directory, where equal names would replace each other.
    assert tested["merge-multiple"] is published["merge-multiple"] is True
    assert "${{ matrix.group.name }}" in built["path"]
    commands: list[str] = [step["run"] for step in publish["steps"] if "run" in step]
    assert commands == [
        'for file in component-images/*.tar; do docker load --input "$file"; done',
        "uv run ocs publish --engine docker",
    ]


def test_every_component_is_built_by_exactly_one_group() -> None:
    groups: list[dict[str, str]] = WORKFLOWS["build-test.yml"]["jobs"]["component"]["strategy"][
        "matrix"
    ]["group"]
    built: list[str] = [name for group in groups for name in group["components"].split()]
    assert sorted(built) == sorted(load_components(DIRECTORY.parents[1] / "components"))


def test_published_components_are_not_built_again() -> None:
    # The images cannot be read without a login. If it fails, `ocs build` builds them.
    steps: list[Step] = WORKFLOWS["build-test.yml"]["jobs"]["component"]["steps"]
    commands: list[str] = [str(step.get("run")) for step in steps]
    login: int
    (login,) = [i for i, command in enumerate(commands) if " login ghcr.io " in command]
    assert login < commands.index("uv run ocs build ${{ matrix.group.components }}")
    assert steps[login]["continue-on-error"] is True


def test_every_target_is_tested_with_only_built_images() -> None:
    test: Job = WORKFLOWS["build-test.yml"]["jobs"]["test"]
    assert test["strategy"]["matrix"]["include"] == [
        {"engine": "docker", "target": "image"},
        {"engine": "podman", "target": "image"},
        {"engine": "docker", "target": "archive"},
    ]
    # With a fixed engine, the job for the other one would test the wrong images and still pass.
    assert test["env"] == {"OCS_ENGINE": "${{ matrix.engine }}"}
    runs: list[str] = [str(s.get("run")) for s in test["steps"]]
    load: int = runs.index(
        'for file in component-images/*.tar; do "$OCS_ENGINE" load --input "$file"; done'
    )
    assemble: int = runs.index("uv run ocs assemble")
    assert load < assemble < runs.index("uv run ocs test --target ${{ matrix.target }}")
    assert not [run for run in runs if "ocs build" in run]
