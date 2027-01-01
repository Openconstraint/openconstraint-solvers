import subprocess
from pathlib import Path
from typing import NoReturn, TypedDict, Unpack

import pytest

from ocs.internal.engine import ContainerEngine, EngineError, default_engine

REAL_DOCKER: str = "Engine;containerd;runc;docker-init;"
PODMAN_AS_DOCKER: str = "Podman Engine;Conmon;OCI Runtime (crun);Engine;"


class RunOptions(TypedDict):
    """What ContainerEngine passes to subprocess.run."""

    stdin: int
    stdout: int
    stderr: int
    encoding: str
    errors: str


class FakeRun:
    """Records commands. Runs a shell line instead of the ones whose subcommand it knows."""

    def __init__(self, **scripts: str) -> None:
        self.scripts: dict[str, str] = scripts
        self.commands: list[list[str]] = []

    def __call__(
        self, command: list[str], **options: Unpack[RunOptions]
    ) -> subprocess.CompletedProcess[str]:
        self.commands.append(command)
        script: str = self.scripts.get(command[1], "true")
        return subprocess.run(["sh", "-c", script], **options)

    def called(self, subcommand: str) -> list[list[str]]:
        return [command for command in self.commands if command[1] == subcommand]


def has(command: list[str], *arguments: str) -> bool:
    """True if the arguments are in the command, next to each other."""
    size: int = len(arguments)
    return any(tuple(command[i : i + size]) == arguments for i in range(len(command)))


def test_docker_connected_to_podman_is_rejected() -> None:
    run: FakeRun = FakeRun(version=f"echo '{PODMAN_AS_DOCKER}'")
    with pytest.raises(EngineError, match="DOCKER_HOST.*--engine podman"):
        ContainerEngine("docker", run=run).verify()


def test_real_docker_is_accepted() -> None:
    run: FakeRun = FakeRun(version=f"echo '{REAL_DOCKER}'")
    ContainerEngine("docker", run=run).verify()
    assert "{{range .Server.Components}}{{.Name}};{{end}}" in run.commands[0]


def test_engine_that_does_not_answer_is_rejected() -> None:
    run: FakeRun = FakeRun(version="echo 'cannot connect' >&2; exit 1")
    name: str
    for name in ("docker", "podman"):
        with pytest.raises(EngineError, match="cannot connect"):
            ContainerEngine(name, run=run).verify()


def test_missing_command_is_reported() -> None:
    def run(command: list[str], **options: object) -> NoReturn:
        raise FileNotFoundError(command[0])

    with pytest.raises(EngineError, match="podman.*not installed"):
        ContainerEngine("podman", run=run).verify()


def test_unknown_engine_is_rejected() -> None:
    with pytest.raises(EngineError, match="nerdctl"):
        ContainerEngine("nerdctl")


@pytest.mark.parametrize("name", ["docker", "podman"])
def test_build_is_offline_on_both_engines(name: str) -> None:
    run: FakeRun = FakeRun()
    context: Path = Path("/work/context")
    ContainerEngine(name, run=run).build(context, "demo:1", target="dist", build_args={"JOBS": "4"})
    command: list[str]
    (command,) = run.called("build")
    assert command[0] == name
    assert has(command, "--network", "none")
    assert "--no-cache" not in command
    assert has(command, "-f", "/work/context/Containerfile")
    assert has(command, "-t", "demo:1")
    assert has(command, "--target", "dist")
    assert has(command, "--build-arg", "JOBS=4")
    assert command[-1] == "/work/context"


@pytest.mark.parametrize("name", ["docker", "podman"])
def test_rebuild_disables_layer_cache(name: str) -> None:
    run: FakeRun = FakeRun()
    ContainerEngine(name, run=run).build(Path("/c"), "demo:1", no_cache=True)
    assert "--no-cache" in run.called("build")[0]


def test_only_docker_gets_load() -> None:
    name: str
    expected: bool
    for name, expected in (("docker", True), ("podman", False)):
        run: FakeRun = FakeRun()
        ContainerEngine(name, run=run).build(Path("/c"), "demo:1")
        assert ("--load" in run.called("build")[0]) is expected


def test_failed_build_shows_last_lines_of_output() -> None:
    run: FakeRun = FakeRun(build="seq 1 500; echo 'main.c:3: oh no' >&2; exit 2")
    caught: pytest.ExceptionInfo[EngineError]
    with pytest.raises(EngineError) as caught:
        ContainerEngine("podman", run=run).build(Path("/c"), "demo:1")
    message: str = str(caught.value)
    assert "main.c:3: oh no" in message and "\n500\n" in message
    assert "\n1\n" not in message


@pytest.mark.parametrize("name", ["docker", "podman"])
def test_run_command_is_restricted(name: str) -> None:
    command: list[str] = ContainerEngine(name).run_command(
        "demo:1",
        mounts={Path("/host/models"): "/models"},
        env={"A": "b c"},
        entrypoint="sh",
        user="12345:0",
    )
    assert command[:2] == [name, "run"]
    flag: str
    for flag in ("--rm", "--read-only"):
        assert flag in command
    pair: tuple[str, str]
    for pair in (
        ("--network", "none"),
        ("--tmpfs", "/tmp"),
        ("--cap-drop", "ALL"),
        ("--security-opt", "no-new-privileges"),
        ("--pull", "never"),
        ("--memory", "2g"),
        ("--memory-swap", "2g"),
        ("-v", "/host/models:/models:ro"),
        ("-e", "A=b c"),
        ("--entrypoint", "sh"),
        ("--user", "12345:0"),
    ):
        assert has(command, *pair), pair
    assert command[-1] == "demo:1"


def test_exists() -> None:
    assert ContainerEngine("podman", run=FakeRun(image="true")).exists("demo:1")
    assert not ContainerEngine("podman", run=FakeRun(image="exit 1")).exists("demo:1")


def test_registry_inspection_never_pulls_a_local_tag() -> None:
    tag: str = "ghcr.io/example/demo:1"
    run: FakeRun = FakeRun()
    assert ContainerEngine("docker", run=run).remote_exists(tag)
    assert run.commands == [["skopeo", "inspect", "--raw", f"docker://{tag}"]]


def test_only_a_confirmed_missing_manifest_allows_publication() -> None:
    tag: str = "ghcr.io/example/demo:1"
    message: str = (
        r'time="2026-12-29T12:00:00Z" level=fatal msg="Error parsing image name '
        rf'\"docker://{tag}\": reading manifest 1 in ghcr.io/example/demo: manifest unknown"'
    )
    run: FakeRun = FakeRun(inspect=f"printf '%s' '{message}' >&2; exit 1")
    assert not ContainerEngine("podman", run=run).remote_exists(tag)
    with pytest.raises(EngineError, match="demo:2"):
        ContainerEngine("docker", run=run).remote_exists("ghcr.io/example/demo:2")


def test_skopeo_1_25_2_confirms_only_the_requested_ghcr_manifest() -> None:
    tag: str = "ghcr.io/astral-sh/uv:ocs-missing-20261229"
    message: str = (
        f'Error: parsing image name "docker://{tag}": '
        "reading manifest ocs-missing-20261229 in ghcr.io/astral-sh/uv: manifest unknown"
    )
    run: FakeRun = FakeRun(inspect=f"printf '%s' '{message}' >&2; exit 2")
    engine: ContainerEngine = ContainerEngine("docker", run=run)
    assert not engine.remote_exists(tag)
    with pytest.raises(EngineError):
        engine.remote_exists(tag.replace("ocs-missing", "OCS-MISSING"))


@pytest.mark.parametrize(
    "answer",
    [
        "401",
        "403 Forbidden",
        "unauthorized",
        "error from registry: denied",
        "not found",
        "name unknown",
        "i/o timeout",
        "503 Service Unavailable",
        "403 Forbidden: manifest unknown",
        "manifest unknown\nunauthorized",
        "reading manifest 2 in ghcr.io/example/demo: manifest unknown",
        'Error: parsing image name "docker://ghcr.io/example/demo:1": '
        "reading manifest 1 in ghcr.io/example/other: manifest unknown",
        'Error: parsing image name "docker://ghcr.io/example/demo:1": '
        "fetching manifest 1 in ghcr.io/example/demo: Requesting bearer token: "
        "received unexpected HTTP status: 403 Forbidden",
    ],
)
def test_uncertain_registry_response_cannot_authorise_a_push(answer: str) -> None:
    run: FakeRun = FakeRun(inspect=f"printf '%s' '{answer}' >&2; exit 1")
    with pytest.raises(EngineError, match="package read/write permissions"):
        ContainerEngine("docker", run=run).remote_exists("ghcr.io/example/demo:1")


@pytest.mark.parametrize("answer", ["unauthorized", "not found", "503 Service Unavailable"])
def test_failed_pull_is_a_warning(answer: str, capsys: pytest.CaptureFixture[str]) -> None:
    run: FakeRun = FakeRun(pull=f"echo '{answer}' >&2; exit 1")
    assert not ContainerEngine("docker", run=run).pull_if_possible("demo:1")
    assert f"warning: could not pull demo:1: {answer}" in capsys.readouterr().err


def test_pull_says_whether_the_registry_has_the_image() -> None:
    assert ContainerEngine("docker", run=FakeRun()).pull_if_possible("demo:1")
    run: FakeRun = FakeRun(pull="echo 'manifest unknown' >&2; exit 1")
    assert not ContainerEngine("docker", run=run).pull_if_possible("demo:1")


@pytest.mark.parametrize(
    ("name", "tag", "message"),
    [
        (
            "docker",
            "ghcr.io/astral-sh/uv:ocs-missing-20261229",
            "Error response from daemon: manifest unknown",
        ),
        (
            "docker",
            "quay.io/pypa/manylinux_2_28_x86_64:ocs-missing-20261229",
            "Error response from daemon: manifest for {tag} not found: "
            "manifest unknown: manifest unknown",
        ),
        (
            "podman",
            "ghcr.io/astral-sh/uv:ocs-missing-20261229",
            "Trying to pull {tag}...\n"
            "Error: unable to copy from source docker://{tag}: "
            "initializing source docker://{tag}: "
            "reading manifest ocs-missing-20261229 in ghcr.io/astral-sh/uv: manifest unknown",
        ),
    ],
)
def test_missing_pull_is_quiet_but_cannot_authorise_publication(
    name: str, tag: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Docker 29.10.2 and Podman 6.2.1 report missing tags differently from Skopeo.
    script: str = f"printf '%s' '{message.format(tag=tag)}' >&2; exit 1"
    engine: ContainerEngine = ContainerEngine(name, run=FakeRun(pull=script, inspect=script))
    assert not engine.pull_if_possible(tag)
    assert capsys.readouterr().err == ""
    with pytest.raises(EngineError):
        engine.remote_exists(tag)


def test_failed_push_is_an_error() -> None:
    run: FakeRun = FakeRun(push="echo 'permission denied' >&2; exit 1")
    with pytest.raises(EngineError, match="permission denied"):
        ContainerEngine("docker", run=run).push("demo:1")


def test_export_copies_contents_and_removes_container(tmp_path: Path) -> None:
    run: FakeRun = FakeRun(create="echo c0ffee")
    ContainerEngine("podman", run=run).export("demo:1", "/tree", tmp_path / "out" / "tree")
    assert (tmp_path / "out" / "tree").is_dir()
    create: list[str]
    (create,) = run.called("create")
    assert has(create, "--pull", "never")
    assert create.index("demo:1") == len(create) - 2  # images from scratch have no command
    assert run.called("cp") == [["podman", "cp", "c0ffee:/tree/.", str(tmp_path / "out" / "tree")]]
    assert run.called("rm") == [["podman", "rm", "c0ffee"]]


def test_export_removes_container_when_copy_fails(tmp_path: Path) -> None:
    run: FakeRun = FakeRun(create="echo c0ffee", cp="echo 'no such path' >&2; exit 1")
    with pytest.raises(EngineError, match="no such path"):
        ContainerEngine("docker", run=run).export("demo:1", "/tree", tmp_path)
    assert run.called("rm") == [["docker", "rm", "c0ffee"]]


def test_export_keeps_the_copy_error_when_removal_also_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run: FakeRun = FakeRun(
        create="echo c0ffee",
        cp="echo 'no such path' >&2; exit 1",
        rm="echo 'container is busy' >&2; exit 1",
    )
    with pytest.raises(EngineError, match="no such path"):
        ContainerEngine("docker", run=run).export("demo:1", "/tree", tmp_path)
    warning: str = capsys.readouterr().err
    assert warning.startswith("warning: docker rm failed")
    assert "container is busy" in warning


def test_export_fails_when_only_removal_fails(tmp_path: Path) -> None:
    run: FakeRun = FakeRun(create="echo c0ffee", rm="echo 'container is busy' >&2; exit 1")
    with pytest.raises(EngineError, match="container is busy"):
        ContainerEngine("docker", run=run).export("demo:1", "/tree", tmp_path)


def test_default_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    installed: set[str] = {"docker", "podman"}
    monkeypatch.setattr(
        "ocs.internal.engine.shutil.which", lambda name: name if name in installed else None
    )
    monkeypatch.setenv("OCS_ENGINE", "docker")
    assert default_engine() == "docker"
    monkeypatch.delenv("OCS_ENGINE")
    assert default_engine() == "podman"
    installed.remove("podman")
    assert default_engine() == "docker"
