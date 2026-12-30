# The real Docker daemon, even when DOCKER_HOST points at Podman
docker := "DOCKER_HOST=unix:///var/run/docker.sock"

# List the recipes
default:
    @just --list

# Install the locked dependencies; fails when uv.lock is out of date, as in CI
sync:
    uv sync --locked

# The fast CI checks: lint, types, unit tests and licences; no containers
check: sync
    uv run ruff check .
    uv run ty check
    uv run pytest
    uv run ocs licenses

# Fix lint errors and format the code
format:
    uv run ruff check --fix .
    uv run ruff format .

# Run any ocs command, e.g. `just ocs build gecode --engine docker`
[positional-arguments]
ocs *args:
    uv run ocs "$@"

# Start the Base image workflow on GitHub using master
run-base-image:
    gh workflow run base-image.yml --repo Openconstraint/openconstraint-solvers --ref master

# Build what changed, then make the images and the archive with Podman
assemble:
    uv run ocs assemble --engine podman

# The test recipes pick the engine and target; ocs refuses a second --engine or --target

# Assemble, then test the Podman image, e.g. `just test gecode`
[positional-arguments]
test *args:
    uv run ocs test --engine podman --target podman "$@"

# Assemble, then test on Podman, on Docker and from the archive, all at once
[parallel]
test-all: _test-podman-prepared test-docker _test-archive-prepared

# Assemble, then test the Docker image, e.g. `just test-docker gecode`
[positional-arguments]
test-docker *args:
    {{ docker }} uv run ocs test --engine docker --target docker "$@"

# Assemble with Podman, then test the unpacked archive, e.g. `just test-archive gecode`
[positional-arguments]
test-archive *args:
    uv run ocs test --engine podman --target archive "$@"

_test-podman-prepared: assemble
    uv run ocs test --engine podman --no-assemble

_test-archive-prepared: assemble
    uv run ocs test --engine podman --target archive --no-assemble

# Delete the tool caches; .ocs and .venv stay
clean:
    rm -rf .pytest_cache .ruff_cache .mypy_cache
    find src tests -name __pycache__ -type d -prune -exec rm -rf {} +
