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

- [ ] The three solvers pass every conformance case that their manifests declare
- [ ] The same tests pass under Docker, under Podman, and from the archive unpacked to a random path
- [ ] Tests pass with a read-only root, a non-root user, no capabilities and no network
- [ ] Changing one component's recipe rebuilds that component and its dependents only
- [ ] No binary depends on anything beyond glibc and our own tree, and none needs glibc newer than 2.28
- [ ] Every component's licence files are in the tree
- [ ] CI refuses to publish a component whose licence is missing or not on the allowlist
- [ ] The full pull request workflow runs on free standard runners

## Phase 2: Remaining native solvers

Add CP-SAT, HiGHS, SCIP, Pumpkin, Huub and Picat SAT.

**Accepted when:**

- [ ] All nine native solvers pass their declared conformance cases
- [ ] HiGHS and SCIP load together and each reports its pinned version
- [ ] SCIP works without `--scip-dll` or `LD_LIBRARY_PATH`
- [ ] Picat SAT uses the current front end if it is licensed by then, otherwise the [fallback](solver-matrix.md#picat-sat)
- [ ] Picat SAT passes both upstream "wrong UNSAT" models, and never gives a wrong answer on set models
- [ ] Rust crate notices are generated from the lock files
- [ ] Time-limit overrun is measured per solver and recorded in `solvers.json`
- [ ] Every solver is at least as fast as the upstream binary, within 5%, on the benchmark set, or the difference is explained

## Phase 3: Java solvers

Add the GraalVM Community runtime, Choco and Yuck.

**Accepted when:**

- [ ] Choco and Yuck pass their declared conformance cases using our `sh` launchers
- [ ] Choco works with `-a`, `-n`, `-f`, `-p`, `-r` and a time limit, alone and combined
- [ ] Java solvers run in a 1 GB container without being killed for memory
- [ ] The benchmark confirms that the pinned GraalVM Community release is at least as fast as Temurin
- [ ] `OCS_JAVA_HOME` switches the JVM, and is tested with Temurin
- [ ] No Java process survives a time limit or `SIGTERM`

## Phase 4: Releases and updates

**Scope:** release workflow, update detection, SBOM, attestations, source archive, `solvers.json`.

**Accepted when:**

- [ ] Pushing a release tag publishes images, archive, sources, SBOM, checksums and attestations
- [ ] `gh attestation verify` succeeds on the published image and archive
- [ ] The source archive covers every copyleft component
- [ ] The update workflow opens correct pull requests for a GitHub release, a git tag and an `http-page` source
- [ ] It ignores a pre-release, reports a moved tag, and flags a changed licence file. Each has a test
- [ ] The documented Docker, Podman and Kubernetes examples are run in CI
- [ ] `2026.xx.0` is released, and one downstream project uses it through `COPY --from` or the archive

## Phase 5: Performance and reproducibility

Every item here depends on measurement. "No change" is a valid result.

**Accepted when:**

- [ ] A benchmark set covering at least 20 problem types is published with its method
- [ ] LTO, PGO, `x86-64-v3` and SCIP with PaPILO each have a recorded result and decision
- [ ] The Java runtime choice is confirmed on that set, with longer runs
- [ ] Java AOT caches are adopted or rejected on measured startup and size
- [ ] Bit-for-bit rebuild status is published for every component

A CPU variant ships only if it is at least 10% faster overall and no solver gets slower.

## Phase 6: ARM64

GitHub offers [free ARM64 Linux runners for public repositories](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), and manylinux has an `aarch64` image, so native builds are possible without emulation.

**Accepted when:**

- [ ] Every default solver passes the same conformance cases on ARM64, or is listed as unsupported with a reason
- [ ] The image tag serves both architectures
- [ ] An ARM64 archive is published

## Later, if there is demand

- Picat CP, once its set-model results are understood
- Glasgow Constraint Solver and Sabori CSP, once they have versioned releases
- JaCoP, if an AGPL component becomes acceptable
- findMUS and other MiniZinc tools
- A GPU variant

## Decisions

Made by the maintainer on 2026-12-22:

| Decision | Outcome |
|---|---|
| Picat SAT | Included |
| JaCoP | Deferred, so there is no separate AGPL image |
| Licence for this repository | Apache-2.0 |
| Default branch | `master` |
| Image name | `ghcr.io/openconstraint/minizinc-solvers` |
| Java runtime | The fastest we may ship: GraalVM Community |
| Contacting the Picat authors | No. Use the [fallback](solver-matrix.md#picat-sat) unless they license `fzn_picat` on their own |

Proposed, awaiting confirmation:

| Decision | Proposal |
|---|---|
| Pull requests opened by the update bot | Start with `GITHUB_TOKEN` and one approval click |
