"""The step of the base image workflow that opens a pull request, run with git and a fake gh."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW: Path = Path(__file__).parents[2] / ".github" / "workflows" / "base-image.yml"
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

# Records each call. `pr list` names a pull request if the file of pull requests has one for the
# branch in the state asked for, which is "open" unless `--state` says otherwise, as with gh.
FAKE_GH: str = """#!/bin/sh
echo "$*" >> "$GH_CALLS"
[ "$1 $2" = "pr list" ] || exit 0
head="" state="open"
while [ "$#" -gt 0 ]; do
    case "$1" in
        --head) head="$2" ;;
        --state) state="$2" ;;
    esac
    shift
done
while read -r branch is; do
    if [ "$branch" = "$head" ] && { [ "$state" = all ] || [ "$state" = "$is" ]; }; then
        echo 7
    fi
done < "$GH_PRS"
"""


def toolchains(digest: str) -> str:
    return (
        f'build_image  = "quay.io/example/build@sha256:{"1" * 64}"\n'
        f'base_image   = "public.ecr.aws/docker/library/debian@{digest}"\n'
    )


class Repository:
    """An `origin` with `master`, and a fresh clone of it for each run of the step."""

    def __init__(self, root: Path):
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
        done: subprocess.CompletedProcess = subprocess.run(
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

    def run(self, found: str) -> None:
        """Run the step after `ocs update-base-image` has pinned the digest `found`."""
        directory: Path = self.clone()
        (directory / "toolchains.toml").write_text(toolchains(found))
        # Each run is on another day, so a commit made again is another commit.
        self.runs += 1
        date: str = f"@{1_800_000_000 + self.runs * 86_400} +0000"
        done: subprocess.CompletedProcess = subprocess.run(
            ["bash", "-e", "-c", STEP["run"]],
            cwd=directory,
            env={**self.env, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date},
            capture_output=True,
            text=True,
        )
        assert done.returncode == 0, done.stderr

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


def test_without_a_new_image_nothing_happens(repository: Repository):
    repository.run(PINNED)
    assert set(repository.branches()) == {"master"}
    assert repository.calls.read_text() == ""


def test_a_new_image_gets_its_own_branch_and_pull_request(repository: Repository):
    repository.run(NEW)
    assert set(repository.branches()) == {"master", NEW_BRANCH}
    assert repository.created() == [NEW_BRANCH]


def test_an_open_pull_request_is_never_pushed_to(repository: Repository):
    repository.run(NEW)
    before: dict[str, str] = repository.branches()
    repository.prs.write_text(f"{NEW_BRANCH} open\n")
    repository.run(NEW)
    assert repository.branches() == before
    assert repository.created() == [NEW_BRANCH]


def test_a_closed_pull_request_is_not_opened_again(repository: Repository):
    repository.prs.write_text(f"{NEW_BRANCH} closed\n")
    repository.run(NEW)
    assert set(repository.branches()) == {"master"}
    assert repository.created() == []


def test_a_branch_without_a_pull_request_gets_one_and_is_not_pushed_again(repository: Repository):
    repository.run(NEW)
    before: dict[str, str] = repository.branches()
    repository.run(NEW)  # as if creating the pull request had failed the first time
    assert repository.branches() == before
    assert repository.created() == [NEW_BRANCH, NEW_BRANCH]


def test_a_newer_image_leaves_the_older_branch_alone(repository: Repository):
    repository.run(NEW)
    before: dict[str, str] = repository.branches()
    repository.prs.write_text(f"{NEW_BRANCH} open\n")
    repository.run(NEWER)
    assert repository.branches()[NEW_BRANCH] == before[NEW_BRANCH]
    assert set(repository.branches()) == {"master", NEW_BRANCH, NEWER_BRANCH}
    assert repository.created() == [NEW_BRANCH, NEWER_BRANCH]
