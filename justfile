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
ocs *args:
    uv run ocs {{ args }}

# Start the Base image workflow on GitHub using master
run-base-image:
    gh workflow run base-image.yml --repo Openconstraint/openconstraint-solvers --ref master

# Build what changed, then make the images and the archive with Podman
assemble:
    uv run ocs assemble --engine podman

# Assemble, then test the Podman image, e.g. `just test --solver gecode`
test *args: assemble
    uv run ocs test --engine podman {{ args }}

# Assemble, then test on Podman, on Docker and from the archive, all at once
[parallel]
test-all: test test-docker test-archive

# Assemble, then test the Docker image
test-docker:
    {{ docker }} uv run ocs assemble --engine docker
    {{ docker }} uv run ocs test --engine docker

# Assemble with Podman, then test the unpacked archive
test-archive: assemble
    uv run ocs test --engine podman --target archive

# Delete the tool caches; .ocs and .venv stay
clean:
    rm -rf .pytest_cache .ruff_cache .mypy_cache
    find src tests -name __pycache__ -type d -prune -exec rm -rf {} +
