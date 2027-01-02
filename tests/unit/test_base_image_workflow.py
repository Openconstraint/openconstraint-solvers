"""The step of the base image workflow that opens a pull request, run with git and a fake gh."""

import json
import os
import subprocess
from pathlib import Path
from typing import TypedDict

import pytest
import yaml

WORKFLOW: Path = Path(__file__).parents[2] / ".github" / "workflows" / "base-image.yml"


class Step(TypedDict):
    name: str
    env: dict[str, str | int | float]
    run: str


class PullRequestFields(TypedDict, total=False):
    base: str
    fork: bool


STEP: Step
(STEP,) = [
    step
    for step in yaml.safe_load(WORKFLOW.read_text())["jobs"]["update"]["steps"]
    if step.get("name") == "Open a pull request if there is a newer image"
]

PINNED: str = "sha256:" + "2" * 64
NEW: str = "sha256:" + "3" * 64
NEWER: str = "sha256:" + "4" * 64
NEW_BRANCH: str = "update/base-image-" + "3" * 12
NEWER_BRANCH: str = "update/base-image-" + "4" * 12

# Records each call. `pr list` filters the file of pull requests as gh does: by the name of the
# head branch, also in forks, by the base branch if one is given, and by the state, which is "open"
# unless `--state` says otherwise. It then applies the `--jq` expression, which sees only the fields
# that `--json` names. If GH_LIST_STATUS is not 0, it fails with that status instead.
FAKE_GH: str = """#!/bin/sh
echo "$*" >> "$GH_CALLS"
[ "$1 $2" = "pr list" ] || exit 0
[ "$GH_LIST_STATUS" = 0 ] || exit "$GH_LIST_STATUS"
head="" base="" state="open" fields="" filter="."
while [ "$#" -gt 0 ]; do
    case "$1" in
        --head) head="$2" ;;
        --base) base="$2" ;;
        --state) state="$2" ;;
        --json) fields="$2" ;;
        --jq) filter="$2" ;;
    esac
    shift
done
jq --slurp --arg head "$head" --arg base "$base" --arg state "$state" --arg fields "$fields" '
    map(select(
        .headRefName == $head
        and ($base == "" or .baseRefName == $base)
        and ($state == "all" or .state == $state)
    ) | with_entries(select(.key | IN($fields | split(",")[]))))
' "$GH_PRS" | jq --raw-output "$filter"
"""


def toolchains(digest: str) -> str:
    return (
        f'build_image  = "quay.io/example/build@sha256:{"1" * 64}"\n'
        f'base_image   = "public.ecr.aws/docker/library/debian@{digest}"\n'
    )


class Repository:
    """An `origin` with `master`, and a fresh clone of it for each run of the step."""

    def __init__(self, root: Path) -> None:
        self.root: Path = root
        self.origin: Path = root / "origin.git"
        self.prs: Path = root / "prs"
        self.calls: Path = root / "calls"
        self.runs: int = 0
        gh: Path = root / "bin" / "gh"
        gh.parent.mkdir()
        gh.write_text(FAKE_GH)
        gh.chmod(0o755)
        self.prs.touch()
        self.calls.touch()
        self.env: dict[str, str] = {
            **{name: str(value) for name, value in STEP["env"].items()},
            "PATH": f"{gh.parent}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(root),
            # The developer's git settings, such as commit signing, must not matter.
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GH_CALLS": str(self.calls),
            "GH_PRS": str(self.prs),
        }
        self.git(root, "init", "--quiet", "--bare", "--initial-branch=master", str(self.origin))
        seed: Path = self.clone()
        (seed / "toolchains.toml").write_text(toolchains(PINNED))
        self.git(seed, "add", "toolchains.toml")
        author: tuple[str, ...] = ("-c", "user.name=test", "-c", "user.email=test@example.com")
        self.git(seed, *author, "commit", "--quiet", "-m", "pin")
        self.git(seed, "push", "--quiet", "origin", "HEAD:master")

    def git(self, directory: Path, *arguments: str) -> str:
        done: subprocess.CompletedProcess[str] = subprocess.run(
            ["git", *arguments],
            cwd=directory,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    def clone(self) -> Path:
        directory: Path = self.root / f"clone-{len(list(self.root.glob('clone-*')))}"
        self.git(self.root, "clone", "--quiet", str(self.origin), str(directory))
        return directory

    def add_pull_request(
        self, branch: str, state: str, base: str = "master", fork: bool = False
    ) -> None:
        pull_request: dict[str, object] = {
            "number": 7,
            "headRefName": branch,
            "baseRefName": base,
            "state": state,
            "isCrossRepository": fork,
        }
        self.prs.write_text(self.prs.read_text() + json.dumps(pull_request) + "\n")

    def run(self, found: str, list_status: int = 0) -> None:
        """Run the step after `ocs update-base-image` has pinned the digest `found`.

        `gh pr list` exits with `list_status`, and the step must then do the same.
        """
        directory: Path = self.clone()
        (directory / "toolchains.toml").write_text(toolchains(found))
        # Each run is on another day, so a commit made again is another commit.
        self.runs += 1
        date: str = f"@{1_800_000_000 + self.runs * 86_400} +0000"
        done: subprocess.CompletedProcess[str] = subprocess.run(
            ["bash", "-e", "-c", STEP["run"]],
            cwd=directory,
            env={
                **self.env,
                "GIT_AUTHOR_DATE": date,
                "GIT_COMMITTER_DATE": date,
                "GH_LIST_STATUS": str(list_status),
            },
            capture_output=True,
            text=True,
        )
        assert done.returncode == list_status, done.stderr

    def branches(self) -> dict[str, str]:
        """The branches on `origin`, with their commits."""
        lines: str = self.git(
            self.origin, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads"
        )
        return dict(line.split() for line in lines.splitlines())

    def created(self) -> list[str]:
        """The branches that the step opened a pull request for."""
        calls: list[list[str]] = [line.split() for line in self.calls.read_text().splitlines()]
        return [call[call.index("--head") + 1] for call in calls if call[:2] == ["pr", "create"]]


@pytest.fixture
def repository(tmp_path: Path) -> Repository:
    return Repository(tmp_path)


def test_without_a_new_image_nothing_happens(repository: Repository) -> None:
    repository.run(PINNED)
    assert set(repository.branches()) == {"master"}
    assert repository.calls.read_text() == ""


def test_a_new_image_gets_its_own_branch_and_pull_request(repository: Repository) -> None:
    repository.run(NEW)
    assert set(repository.branches()) == {"master", NEW_BRANCH}
    assert repository.created() == [NEW_BRANCH]


def test_an_open_pull_request_is_never_pushed_to(repository: Repository) -> None:
    repository.run(NEW)
    before: dict[str, str] = repository.branches()
    repository.add_pull_request(NEW_BRANCH, "open")
    repository.run(NEW)
    assert repository.branches() == before
    assert repository.created() == [NEW_BRANCH]


def test_a_closed_pull_request_is_not_opened_again(repository: Repository) -> None:
    repository.add_pull_request(NEW_BRANCH, "closed")
    repository.run(NEW)
    assert set(repository.branches()) == {"master"}
    assert repository.created() == []


def test_a_failed_search_for_pull_requests_stops_the_step(repository: Repository) -> None:
    repository.add_pull_request(NEW_BRANCH, "closed")
    repository.run(NEW, list_status=4)
    assert set(repository.branches()) == {"master"}
    assert repository.created() == []


@pytest.mark.parametrize("other", [{"fork": True}, {"base": "release"}], ids=["fork", "base"])
def test_an_unrelated_pull_request_does_not_block_the_update(
    repository: Repository, other: PullRequestFields
) -> None:
    repository.add_pull_request(NEW_BRANCH, "closed", **other)
    repository.run(NEW)
    assert set(repository.branches()) == {"master", NEW_BRANCH}
    assert repository.created() == [NEW_BRANCH]


def test_a_branch_without_a_pull_request_gets_one_and_is_not_pushed_again(
    repository: Repository,
) -> None:
    repository.run(NEW)
    before: dict[str, str] = repository.branches()
    repository.run(NEW)  # as if creating the pull request had failed the first time
    assert repository.branches() == before
    assert repository.created() == [NEW_BRANCH, NEW_BRANCH]


def test_a_branch_whose_name_only_ends_the_same_does_not_count(repository: Repository) -> None:
    other: str = f"backup/{NEW_BRANCH}"
    repository.git(repository.origin, "branch", other, "master")
    repository.run(NEW)
    assert set(repository.branches()) == {"master", other, NEW_BRANCH}
    assert repository.created() == [NEW_BRANCH]


def test_a_newer_image_leaves_the_older_branch_alone(repository: Repository) -> None:
    repository.run(NEW)
    before: dict[str, str] = repository.branches()
    repository.add_pull_request(NEW_BRANCH, "open")
    repository.run(NEWER)
    assert repository.branches()[NEW_BRANCH] == before[NEW_BRANCH]
    assert set(repository.branches()) == {"master", NEW_BRANCH, NEWER_BRANCH}
    assert repository.created() == [NEW_BRANCH, NEWER_BRANCH]
