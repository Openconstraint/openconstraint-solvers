# AGENTS.md

Rules for coding agents and human contributors.

## Status

The maintainer approved [docs/architecture.md](docs/architecture.md) on 2026-12-22. Phase 1 is complete: it is built and tested locally and on GitHub. Follow [docs/roadmap.md](docs/roadmap.md) one phase at a time.

## Scope

This repository packages MiniZinc and free solvers. It must not contain:

- gateway, billing, database, queue or worker logic
- code, names, URLs or details from private repositories
- secrets, or anything needing a commercial solver licence

## Hard rules

1. **Pin everything.** Every source needs a version, a full commit and a SHA-256. Every image needs a digest. Never use `latest` or a bare tag as a build input: upstream tags do move.
2. **Check licences at the source.** Read the licence file at the pinned commit. Do not trust GitHub's label, a package index or another distribution. No licence file means we do not ship it. Only the maintainer can allow an exception, and only if the author states the licence elsewhere. Record it in the source lock and in the solver matrix.
3. **Do not add AGPL solvers.** JaCoP is deferred for this reason. Changing that is the maintainer's decision.
4. **Do not ship Oracle JDK or Oracle GraalVM.** Their licences forbid charging for products that bundle them.
5. **Stable releases only.** A commit pin needs a written reason in the manifest.
6. **Give each solver its own library directory.** Never copy a solver's libraries into a shared one.
7. **No Docker Hub pulls** in builds or tests.
8. **Both engines.** Every `Containerfile` must build and run with Docker and with Podman.
9. **Python is for development only.** It must not be in the runtime image or archive.
10. **English** for all repository content.
11. **Write explicit Python types throughout the repository, including tests.**
    - Annotate every variable at its first declaration, even when the type is obvious. This includes constants, module and local variables, class and instance attributes. For example, write `city: int = 0` and `visited: set[int] = set()`. Do not repeat the annotation on reassignment.
    - When Python disallows inline annotations, declare the names before binding them where possible. For example, write `city: int` before `for city in cities:`. For comprehensions, make the element type clear from the annotated iterable.
    - Annotate every parameter and return type of every function and method, including nested functions, fixtures and tests. Use `-> None` for functions that return no value, including `__init__`. For example, write `def visit(city: int, visited: set[int]) -> None:`.
    - Use precise types, including collection element types. Do not use `Any` or suppress diagnostics just to satisfy this rule.

## Adding or updating a solver

1. Record the evidence in [docs/solver-matrix.md](docs/solver-matrix.md): licence, dependencies, activity, pin.
2. Run it through `minizinc --json-stream`, not only on its own command line. Most problems found so far were in how MiniZinc calls the solver.
3. Declare only capabilities that the tests confirm.
4. Test satisfaction, optimisation, infeasibility, all solutions, `-n`, a time limit, and leftover processes.
5. Check solutions independently. Agreement between two solvers is not proof.
6. Add a regression model, `tests/models/<model>/model.mzn`, for every upstream bug that affects us. If a model is small enough to try all values, give it instances in JSON files next to it and a function in `tests/conformance/brute_force`, which the tests use to find all solutions. A model without data is also named in `MODELS_WITHOUT_DATA` there. The optimum of an optimisation goes into `OPTIMA` in `tests/conformance/optima.py`. A test for one solver only goes into `tests/conformance/solvers/test_<solver>.py`.
7. Test set and float models even when the solver does not claim to support them. An old Picat front end answered "unsatisfiable" to a satisfiable set model.

## Writing documentation

- Label claims in design documents: **[V]** verified with a link, **[T]** tested by us, **[A]** assumption, **[O]** open question.
- Do not turn an assumption into a fact without evidence.
- State the version and date for anything that can change.
- When a test contradicts a document, fix the document in the same change.

## Commands

Run all Python through uv.

```sh
uv sync                            # set up the environment
uv run ruff check .                # lint
uv run ty check                    # type check, without ignore comments
uv run pytest                      # unit tests, a few seconds, no containers
uv run ocs licenses                # list all licences and verify source archives and licence files
uv run ocs build [name...]         # build components, or reuse images with the same key
uv run ocs assemble                # make the images and archive from local component images
uv run ocs update-base-image       # pin the newest Debian image; a workflow does this every day
uv run ocs test                    # run conformance tests on the existing image
uv run ocs test --target archive   # run the same tests on the existing archive
uv run ocs test gecode             # one solver only
```

With [just](https://just.systems) installed, the `justfile` has shortcuts for these, plus `format` and `clean`. CI does not use it.

```sh
just                          # list the recipes
just check                    # the fast CI checks: lint, types, unit tests, licences
just build                    # build or reuse Podman component images
just build gecode             # build one component with Podman
just build-docker             # build or reuse component images on the real Docker daemon
just assemble                 # assemble the package from local Podman components
just assemble-docker          # assemble the package from local Docker components
just test                     # test the existing Podman image
just test gecode              # one solver only
just test-docker              # the same on the real Docker daemon, whatever DOCKER_HOST says
just test-archive             # the same on the unpacked archive
just test-all                 # build and assemble once per engine, then test in parallel
just ocs licenses             # any other ocs command
```

- Put new logic in `ocs`, not in the `justfile`.
- `build`, `assemble` and `test` take `--engine docker|podman`. The default is `$OCS_ENGINE`, else Podman if it is installed, else Docker.
- Run `ocs build`, `ocs assemble` and `ocs test` in order with the same engine. Repeat after changing components. Use the same version for assembly and testing.
- `ocs assemble` checks all required local tags before exporting any component. Only `ocs build` pulls or builds component images. CI loads the component images from the preceding build jobs before assembly.
- `ocs test` validates any solver name before checking the package or calling an engine. `just test-all` shares the Podman package between the image and archive tests.
- The default `--target image` needs the runtime image, dist image and archive. With `--target archive`, only the archive is needed and the engine is never started.
- If `DOCKER_HOST` points at Podman, `ocs` refuses `--engine docker`. To use the real Docker daemon, prefix the command: `DOCKER_HOST=unix:///var/run/docker.sock uv run ocs test --engine docker`.
- Do not claim a Docker result unless the real Docker daemon ran it.

## Commits

- The default branch is `master`.
- `master` changes only through pull requests, for the maintainer too. A pull request needs passing checks and a branch based on the latest `master`.
- A push to a pull request runs only lint, type check, unit tests and licences. There, `package (docker)` and `package (podman)` pass without testing anything, so do not report them as a test result.
- The merge queue builds and tests with Docker and Podman, and merges only if that passes. For an earlier result, run `just test-all`, or start the full tests on GitHub: `gh workflow run full-tests.yml --ref <branch>`.
- A pull request is squashed into one commit, so keep each one to one solver or one concern.
- Do not commit build output, downloaded sources or binaries.
- Update pins, matrix and tests together.
