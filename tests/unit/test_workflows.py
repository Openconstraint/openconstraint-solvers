"""Security rules for the GitHub workflows. GitHub itself does not enforce any of them."""

import re
from pathlib import Path

import pytest
import yaml

from ocs.manifest import load_components

DIRECTORY = Path(__file__).parents[2] / ".github" / "workflows"
WORKFLOWS = {path.name: yaml.safe_load(path.read_text()) for path in DIRECTORY.glob("*.yml")}


def used_actions(workflow: dict) -> list[str]:
    jobs = workflow["jobs"].values()
    steps = [step for job in jobs for step in job.get("steps", [])]
    return [item["uses"] for item in [*jobs, *steps] if "uses" in item]


def inputs_of(job: dict, action: str) -> list[dict]:
    """The `with` tables of the steps that use the action."""
    steps = [s for s in job["steps"] if s.get("uses", "").startswith(f"{action}@")]
    return [step["with"] for step in steps]


def test_workflows_are_there():
    assert set(WORKFLOWS) == {
        "base-image.yml",
        "build-test.yml",
        "full-tests.yml",
        "master.yml",
        "merge-queue.yml",
        "pull-request.yml",
    }


@pytest.mark.parametrize("name", WORKFLOWS)
def test_actions_are_pinned_to_a_commit(name):
    # A tag can be moved to other code, which would then run with our token.
    actions = [action for action in used_actions(WORKFLOWS[name]) if not action.startswith("./")]
    assert [a for a in actions if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", a)] == []


@pytest.mark.parametrize("name", WORKFLOWS)
def test_no_workflow_runs_foreign_code_with_our_token(name):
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
def test_branches_cannot_write(name, permissions):
    workflow: dict = WORKFLOWS[name]
    # Without this block GitHub uses the repository's default, which may include writing.
    assert workflow["permissions"] == permissions
    assert [job for job in workflow["jobs"].values() if "permissions" in job] == []


def test_only_pull_requests_skip_the_builds_and_the_conformance_tests():
    full: dict[str, bool] = {
        name: workflow["jobs"]["build-test"]["with"]["full"]
        for name, workflow in WORKFLOWS.items()
        if name not in ("base-image.yml", "build-test.yml")
    }
    assert full.pop("pull-request.yml") is False
    assert set(full.values()) == {True}
    # GitHub skips `test` when it skips `component`, which it needs.
    jobs: dict = WORKFLOWS["build-test.yml"]["jobs"]
    assert jobs["component"]["if"] == "inputs.full"
    assert jobs["test"]["needs"] == "component"
    assert "if" not in jobs["test"]


def test_each_workflow_has_its_own_trigger():
    # YAML 1.1 reads the key `on` as True.
    assert WORKFLOWS["pull-request.yml"][True] == {"pull_request": None}
    assert WORKFLOWS["merge-queue.yml"][True] == {"merge_group": None}
    assert WORKFLOWS["full-tests.yml"][True] == {"workflow_dispatch": None}


def test_the_base_image_is_updated_on_sundays_through_a_pull_request():
    workflow: dict = WORKFLOWS["base-image.yml"]
    schedule: list[dict[str, str]] = workflow[True]["schedule"]
    assert [entry["cron"].split()[2:] for entry in schedule] == [["*", "*", "0"]]
    assert set(workflow[True]) == {"schedule", "workflow_dispatch"}
    # Only this job may write, and only when it runs the code on `master`.
    assert workflow["permissions"] == {}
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


def test_the_base_image_is_pulled_with_a_login():
    # Without it our copy cannot be read, and `ocs assemble` uses the upstream registry.
    steps: list[dict] = WORKFLOWS["build-test.yml"]["jobs"]["test"]["steps"]
    commands: list[str] = [str(step.get("run")) for step in steps]
    (login,) = [i for i, command in enumerate(commands) if " login ghcr.io " in command]
    assert login < commands.index("uv run ocs assemble --no-build")
    assert steps[login]["continue-on-error"] is True


def test_the_required_checks_stand_for_all_tests():
    # The rules for `master` require `package (docker)` and `package (podman)`. GitHub counts a
    # skipped job as passed, so `package` has to run and fail if a build or a test did.
    package: dict = WORKFLOWS["build-test.yml"]["jobs"]["package"]
    assert package["needs"] == "test"
    assert package["if"] == "${{ !cancelled() }}"
    assert package["strategy"]["matrix"]["engine"] == ["docker", "podman"]
    gate: dict
    note: dict
    gate, note = package["steps"]
    assert gate == {"if": "inputs.full", "run": 'test "${{ needs.test.result }}" = success'}
    # A pull request can enter the queue only if they pass there too, but nothing is tested then.
    assert note["if"] == "${{ !inputs.full }}"
    assert note["run"].startswith("echo ")


def test_shared_workflow_leaves_permissions_to_its_caller():
    # Asking for more than a pull request has would make every pull request fail.
    shared = WORKFLOWS["build-test.yml"]
    assert "permissions" not in shared
    assert [job for job in shared["jobs"].values() if "permissions" in job] == []


def test_only_the_publish_job_on_master_can_write():
    workflow = WORKFLOWS["master.yml"]
    assert workflow[True] == {"push": {"branches": ["master"]}}
    assert workflow["permissions"] == {"contents": "read", "packages": "read"}
    permissions = {n: j["permissions"] for n, j in workflow["jobs"].items() if "permissions" in j}
    assert permissions == {"publish": {"contents": "read", "packages": "write"}}


def test_nothing_is_published_before_every_check_has_passed():
    # A published image is never replaced, so a bad one would stay.
    workflow = WORKFLOWS["master.yml"]
    assert workflow["jobs"]["publish"]["needs"] == "build-test"
    assert "if" not in workflow["jobs"]["publish"]  # `if: always()` would undo `needs`
    commands = [
        str(s.get("run")) for j in WORKFLOWS["build-test.yml"]["jobs"].values() for s in j["steps"]
    ]
    assert "uv run ocs build ${{ matrix.group.components }}" in commands
    assert not [command for command in commands if "--push" in command]


def test_what_is_published_is_what_was_tested():
    shared = WORKFLOWS["build-test.yml"]["jobs"]
    (built,) = inputs_of(shared["component"], "actions/upload-artifact")
    (tested,) = inputs_of(shared["test"], "actions/download-artifact")
    publish = WORKFLOWS["master.yml"]["jobs"]["publish"]
    (published,) = inputs_of(publish, "actions/download-artifact")
    assert built["name"] == "component-images-${{ matrix.engine }}-${{ matrix.group.name }}"
    assert built["if-no-files-found"] == "error"
    assert tested["pattern"] == "component-images-${{ env.OCS_ENGINE }}-*"
    assert published["pattern"] == "component-images-docker-*"
    # All artifacts are unpacked into one directory, where equal names would replace each other.
    assert tested["merge-multiple"] is published["merge-multiple"] is True
    assert "${{ matrix.group.name }}" in built["path"]


def test_every_component_is_built_by_exactly_one_group():
    groups = WORKFLOWS["build-test.yml"]["jobs"]["component"]["strategy"]["matrix"]["group"]
    built = [name for group in groups for name in group["components"].split()]
    assert sorted(built) == sorted(load_components(DIRECTORY.parents[1] / "components"))


def test_published_components_are_not_built_again():
    # The images cannot be read without a login. If it fails, `ocs build` builds them.
    steps = WORKFLOWS["build-test.yml"]["jobs"]["component"]["steps"]
    commands = [str(step.get("run")) for step in steps]
    (login,) = [i for i, command in enumerate(commands) if " login ghcr.io " in command]
    assert login < commands.index("uv run ocs build ${{ matrix.group.components }}")
    assert steps[login]["continue-on-error"] is True


def test_every_target_is_tested():
    test = WORKFLOWS["build-test.yml"]["jobs"]["test"]
    assert test["strategy"]["matrix"]["target"] == ["docker", "podman", "archive"]
    assert "uv run ocs test --target ${{ matrix.target }}" in [s.get("run") for s in test["steps"]]


def test_only_built_images_are_tested():
    runs = [str(s.get("run")) for s in WORKFLOWS["build-test.yml"]["jobs"]["test"]["steps"]]
    assert "uv run ocs assemble --no-build" in runs
    assert not [run for run in runs if "ocs build" in run]
