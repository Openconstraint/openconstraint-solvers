# Implementation roadmap

Status: **approved** by the maintainer on 2026-12-22. Each phase ends with something usable. Do not start a phase until the previous one meets its acceptance criteria.

See [architecture.md](architecture.md) for the design and [solver-matrix.md](solver-matrix.md) for solver decisions.

## Phase 0: Research and design

**Deliverables:** README, AGENTS.md, architecture, solver matrix, roadmap.

**Accepted when:**

- [x] The maintainer has approved the architecture
- [x] The [first decisions](#decisions) are made

## Phase 1: One path, end to end

Prove the whole pipeline with the fewest parts: MiniZinc, CBC, Gecode and Chuffed.

**Scope:** manifest format, component keys, `ocs build`, `ocs assemble` and `ocs test`, runtime image, archive, pull request workflow.

**Accepted when:**

- [x] The three solvers pass every conformance case that their manifests declare
- [x] The same tests pass under Docker, under Podman, and from the archive unpacked to a random path
- [x] Tests pass with a read-only root, a non-root user, no capabilities and no network
- [x] Changing one component's recipe rebuilds that component and its dependents only
- [x] No binary depends on anything beyond glibc and our own tree, and none needs glibc newer than 2.28
- [x] Every component's licence files are in the tree
- [x] CI refuses to publish a component whose licence is missing or not on the allowlist
- [x] The full pull request workflow runs on free standard runners

**Proof**, run on 2026-12-23 with Docker 29.10.2 and Podman 6.2.1 on one x86-64 desktop, and with Docker 28.0.4 and Podman 4.9.3 on GitHub:

| Criterion | Proof |
|---|---|
| Declared cases pass | `ocs test`: `tests/conformance/` |
| Docker, Podman, archive | `ocs test --target docker`, `podman` and `archive`. The archive is unpacked to a new directory with a space in its name |
| Restricted settings | `test_restrictions_are_in_force` looks from inside the container, and every container test runs with these settings |
| Rebuilds | `test_recipe_change_rebuilds_component_and_dependents_only` |
| Libraries and glibc | `check_tree`, which `ocs assemble` runs on every file |
| Licence files | `test_every_component_has_licence_files` |
| Refusal to publish | `test_push_refuses_unlicensed_component` and `ocs licenses`. The publish job also waits for every other check, as its [first run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51285057512) shows. No CI run has had a component to refuse yet |
| Free runners | [Pull request 1](https://github.com/Openconstraint/openconstraint-solvers/pull/1) passed every check on `ubuntu-24.04`. The [build times](architecture.md#ci-capacity) are in the architecture |

## Phase 2: Remaining native solvers

Add CP-SAT, HiGHS, SCIP, Pumpkin, Huub, Picat SAT and Picat CP. Also package findMUS as an auxiliary tool. The native solver count stays at ten.

**Accepted when:**

- [ ] All ten native solvers pass their declared conformance cases
- [x] HiGHS and SCIP load together and each reports its pinned version
- [x] SCIP works without `--scip-dll` or `LD_LIBRARY_PATH`
- [x] Picat SAT uses the current front end, with a recorded [licence exception](solver-matrix.md#picat-sat)
- [x] Picat SAT passes both upstream "wrong UNSAT" models, and never gives a wrong answer on set models
- [x] Picat CP finds all solutions of set models. In Phase 0 it [lost some](solver-matrix.md#picat-cp)
- [ ] Rust crate notices are generated from the lock files
- [ ] Time-limit overrun is measured per solver and recorded in `solvers.json`
- [ ] Every solver is at least as fast as the upstream binary, within 5%, on the benchmark set, or the difference is explained

### findMUS

Investigate which stable findMUS release works with [MiniZinc 2.11.1](../components/minizinc/component.toml), the pinned version as of 2026-12-24. Record the upstream source, build instructions, build and runtime dependencies, and licence evidence in the [solver matrix](solver-matrix.md) under a separate tools heading. Check licence files at the pinned commits before including any source.

**Accepted when:**

- [ ] findMUS builds from source. The manifest pins each source by version, full commit and SHA-256
- [ ] The shared install tree includes findMUS and its relocatable MiniZinc configuration (`.msc`)
- [ ] `minizinc --solvers-json` lists `org.minizinc.findmus` with the pinned findMUS version
- [ ] `minizinc --solver org.minizinc.findmus --json-stream --output-json model.mzn data.dzn` works with real model and data files
- [ ] Tests independently verify the reported unsat core against a known conflict and check JSON messages and exit codes for satisfiable models and invalid input
- [ ] Tests exercise a time limit and `SIGTERM`, check for surviving child processes and document observed overruns, cleanup behaviour and any limitations
- [ ] The findMUS cases pass from the unpacked archive and under Docker and Podman as a non-root user with a read-only root filesystem, a writable `/tmp`, no capabilities and no network
- [ ] With findMUS installed, CP-SAT, Gecode, Chuffed, HiGHS and CBC still pass their conformance cases through MiniZinc

## Phase 3: Updates

Make a version bump cheap before more components arrive.

**Scope:** `ocs update`, `[update]` rules in the manifests, update workflow. The command comes first, for one component at a time. The daily workflow then uses it.

**Accepted when:**

- [ ] `ocs update <component> <version>` writes the new version, commits, URLs and hashes into the manifest
- [ ] The update workflow opens correct pull requests for a GitHub release, a git tag and an `http-page` source
- [ ] It ignores a pre-release, reports a moved tag, and flags a changed licence file. Each has a test

## Phase 4: Java solvers

Add the GraalVM Community runtime, Choco and Yuck.

**Accepted when:**

- [ ] Choco and Yuck pass their declared conformance cases using our `sh` launchers
- [ ] Choco works with `-a`, `-n`, `-f`, `-p`, `-r` and a time limit, alone and combined
- [ ] Java solvers run in a 1 GB container without being killed for memory
- [ ] The benchmark confirms that the pinned GraalVM Community release is at least as fast as Temurin
- [ ] `OCS_JAVA_HOME` switches the JVM, and is tested with Temurin
- [ ] No Java process survives a time limit or `SIGTERM`

## Phase 5: Releases

**Scope:** release workflow, SBOM, attestations, source archive, `solvers.json` and downstream integration.

Publish the first public release to GitHub Container Registry (GHCR) as `ghcr.io/openconstraint/minizinc-solvers:<version>`. The runtime image contains MiniZinc and the packaged solvers, including our fixes. Phase 5 targets `linux/amd64` and uses the same versioned image tag for Docker and Podman. [GHCR documentation](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)

### Running the release on Windows, macOS and Linux

The image platform describes the operating system and CPU architecture inside the container. On Windows and macOS, the container engine supplies a Linux environment, so users run the Linux image that matches their CPU. A `windows/amd64` image would target Windows container mode. [Docker multi-platform builds](https://docs.docker.com/build/building/multi-platform/) **[V]**

| Host | Image platform | How to run it | Release phase |
|---|---|---|---|
| Windows x86-64 (Intel or AMD) | `linux/amd64` | Use Docker Desktop in Linux container mode with WSL 2, or start a Podman machine. [Docker WSL 2 setup](https://docs.docker.com/desktop/features/wsl/) **[V]** | 5 |
| macOS on Apple silicon | `linux/arm64` | Use Docker Desktop for Apple silicon or start a Podman machine. Both run the container in a Linux VM. [Docker Desktop VM options](https://docs.docker.com/desktop/features/vmm/) **[V]** | 7 |
| Linux x86-64 | `linux/amd64` | Run directly with Docker or Podman. | 5 |
| Linux ARM64 | `linux/arm64` | Run directly with Docker or Podman. | 7 |

On Windows and macOS, initialise a [Podman machine](https://docs.podman.io/en/latest/markdown/podman-machine.1.html) once with `podman machine init` and start it with `podman machine start` **[V]**. To list the packaged solvers, replace `<version>` with the published release tag and run the command for your engine.

```sh
docker run --rm "ghcr.io/openconstraint/minizinc-solvers:<version>" --solvers
podman run --rm "ghcr.io/openconstraint/minizinc-solvers:<version>" --solvers
```

### Picat SAT redistribution

The pinned `fzn_picat` front end has no licence file and uses the maintainer's 2026-12-23 packaging exception. The [solver matrix](solver-matrix.md#picat-sat) records that upstream added a licence file in a later revision on 2026-12-24. Before including the front end in a public release, confirm and record the licence or written redistribution permission for the exact revision being shipped **[O]**. This question concerns the `fzn_picat` front end used by Picat SAT. The Picat engine and Picat CP have their own [licence evidence](solver-matrix.md#picat-cp).

### Acceptance criteria

- [ ] Pushing a release tag publishes the `linux/amd64` images to public GHCR and publishes the archive, sources, SBOM, checksums and attestations
- [ ] `gh attestation verify` succeeds on the published image and archive
- [ ] The source archive covers every copyleft component
- [ ] The documented Docker, Podman and Kubernetes examples are run in CI
- [ ] Docker and Podman can both pull and run the same public runtime image tag, and the documented Windows x86-64 steps are verified
- [ ] The runtime image, `-dist` image and Linux archive contain the same MiniZinc, solvers and findMUS, including their versions and configuration files
- [ ] Each release publishes the runtime and `-dist` image digests. The downstream example pins its base and the `-dist` image by digest and uses `COPY --from` to copy `/opt/minizinc` without downloading the official MiniZinc bundle
- [ ] CI builds that example on an independent minimal base with Docker and Podman. MiniZinc runs a model with each packaged solver and the [findMUS cases](#findmus) pass in the resulting image
- [ ] The runtime contract lists the system libraries and minimum versions the base image must provide, verified against the copied tree
- [ ] Dependency checks and a model run in the minimal image confirm that Gecode needs no Qt, Gist, OpenGL or X11
- [ ] `2026.xx.0` is released, and one downstream project uses it through `COPY --from` or the archive

## Phase 6: Performance and reproducibility

Every item here depends on measurement. "No change" is a valid result.

**Accepted when:**

- [ ] A benchmark set covering at least 20 problem types is published with its method
- [ ] LTO, PGO, `x86-64-v3` and SCIP with PaPILO each have a recorded result and decision
- [ ] The Java runtime choice is confirmed on that set, with longer runs
- [ ] Java AOT caches are adopted or rejected on measured startup and size
- [ ] Bit-for-bit rebuild status is published for every component

A CPU variant ships only if it is at least 10% faster overall and no solver gets slower.

## Phase 7: ARM64

GitHub offers [free ARM64 Linux runners for public repositories](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), and manylinux has an `aarch64` image, so native builds are possible without emulation.

Add `linux/arm64` to new GHCR releases. Each versioned tag points to an OCI image index with `linux/amd64` and `linux/arm64` entries. Docker and Podman pull the matching image from the same tag. This also covers Apple silicon through the [macOS setup in Phase 5](#running-the-release-on-windows-macos-and-linux).

**Accepted when:**

- [ ] Every default solver passes the same conformance cases on ARM64, or is listed as unsupported with a reason
- [ ] The same versioned GHCR tag serves both architectures, and Docker and Podman pull and run the matching image on each
- [ ] The documented Apple silicon macOS steps are verified with Docker Desktop and Podman
- [ ] An ARM64 archive is published

## Later, if there is demand

- Glasgow Constraint Solver and Sabori CSP, once they have versioned releases
- JaCoP, if an AGPL component becomes acceptable
- Other MiniZinc tools
- A GPU variant

## Decisions

Made by the maintainer on 2026-12-22:

| Decision | Outcome |
|---|---|
| Picat SAT | Included, with an older front end unless `fzn_picat` gets a licence. Changed on 2026-12-23, see below |
| JaCoP | Deferred, so there is no separate AGPL image |
| Licence for this repository | Apache-2.0 |
| Default branch | `master` |
| Image name | `ghcr.io/openconstraint/minizinc-solvers` |
| Java runtime | The fastest we may ship: GraalVM Community |

On 2026-12-23 the maintainer moved `ocs update` out of the release phase and into its own phase, right after Phase 2. Every later phase moved back by one number.

On the same day the maintainer decided to ship the current `fzn_picat` although it has [no licence](solver-matrix.md#picat-sat), and every part of Picat except its neural network module `nn`. The front end got a licence on 2026-12-24, so this exception is over.

Proposed, awaiting confirmation:

| Decision | Proposal |
|---|---|
| Pull requests opened by the update bot | Start with `GITHUB_TOKEN` and one approval click |
