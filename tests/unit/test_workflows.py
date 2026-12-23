"""Security rules for the GitHub workflows. GitHub itself does not enforce any of them."""

import re
from pathlib import Path

import pytest
import yaml

DIRECTORY = Path(__file__).parents[2] / ".github" / "workflows"
WORKFLOWS = {path.name: yaml.safe_load(path.read_text()) for path in DIRECTORY.glob("*.yml")}


def used_actions(workflow: dict) -> list[str]:
    jobs = workflow["jobs"].values()
    steps = [step for job in jobs for step in job.get("steps", [])]
    return [item["uses"] for item in [*jobs, *steps] if "uses" in item]


def test_workflows_are_there():
    assert set(WORKFLOWS) == {"build-test.yml", "pull-request.yml", "master.yml"}


@pytest.mark.parametrize("name", WORKFLOWS)
def test_actions_are_pinned_to_a_commit(name):
    # A tag can be moved to other code, which would then run with our token.
    actions = [action for action in used_actions(WORKFLOWS[name]) if not action.startswith("./")]
    assert [a for a in actions if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", a)] == []


@pytest.mark.parametrize("name", WORKFLOWS)
def test_no_workflow_runs_foreign_code_with_our_token(name):
    # YAML 1.1 reads the key `on` as True.
    assert "pull_request_target" not in WORKFLOWS[name][True]


def test_pull_requests_cannot_write():
    workflow = WORKFLOWS["pull-request.yml"]
    # Without this block GitHub uses the repository's default, which may include writing.
    assert workflow["permissions"] == {"contents": "read"}
    assert [job for job in workflow["jobs"].values() if "permissions" in job] == []
    assert workflow["jobs"]["build-test"]["with"] == {"push": False}


def test_shared_workflow_leaves_permissions_to_its_caller():
    # Asking for more than a pull request has would make every pull request fail.
    shared = WORKFLOWS["build-test.yml"]
    assert "permissions" not in shared
    assert [job for job in shared["jobs"].values() if "permissions" in job] == []


def test_only_the_publish_job_on_master_can_write():
    workflow = WORKFLOWS["master.yml"]
    assert workflow[True] == {"push": {"branches": ["master"]}}
    assert workflow["permissions"] == {"contents": "read"}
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
    assert "uv run ocs build" in commands
    assert not [command for command in commands if "--push" in command]


def test_what_is_published_is_what_was_tested():
    save = [s for s in WORKFLOWS["build-test.yml"]["jobs"]["package"]["steps"] if "with" in s]
    load = [s for s in WORKFLOWS["master.yml"]["jobs"]["publish"]["steps"] if "with" in s]
    uploaded = [s["with"]["name"] for s in save if "upload-artifact" in s["uses"]]
    downloaded = [s["with"]["name"] for s in load if "download-artifact" in s["uses"]]
    assert uploaded == downloaded == ["component-images"]
