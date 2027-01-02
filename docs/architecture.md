# Architecture

Status: **approved** by the maintainer on 2026-12-22. Phase 1 is implemented, and tested locally and on GitHub, as of 2026-12-23. See the [roadmap](roadmap.md) for what is done.

Evidence labels: **[V]** verified from a linked upstream source, **[T]** tested by us, **[A]** assumption, **[O]** open question. Unlabelled statements are design decisions.

## Purpose

openconstraint-solvers builds one tested, redistributable package of MiniZinc plus as many free solvers as we can legally and reliably ship. It serves OpenConstraint, its MCP server, and anyone else who runs MiniZinc.

### Goals

- Every input is pinned by version, commit and checksum.
- Every included solver is tested through MiniZinc, not just compiled.
- The same files ship as an OCI image and as a Linux archive.
- A solver update rebuilds that solver and little else.
- All of it runs on GitHub's free standard runners.

### Non-goals

- No gateway, billing, database, queue or worker logic.
- No HTTP API or long-running service. This package is files and executables.
- No solver portfolio or automatic solver selection.
- No commercial solvers. Users can still point MiniZinc at their own copy.
- No Windows or macOS builds. Upstream MiniZinc covers those.

## Overview

```
components/<name>/          one directory per component: pin, recipe, launcher
        |
        |  build (manylinux_2_28 container)
        v
component images            FROM scratch, holding only that component's files
ghcr.io/.../components/<name>:<version>-<platform>-<key>
        |
        |  ocs exports and merges them, and fails if two provide the same file
        v
one install tree            /opt/minizinc
        |
        +--> runtime image       Debian slim + tree
        +--> dist image          FROM scratch + tree, for COPY --from in your own image
        +--> Linux archive       the same tree, .tar.gz
        |
        v
conformance tests           run against the image (Docker and Podman) and the archive
        |
        v
release                     images, archive, sources, SBOM, checksums, attestations
```

## Approaches considered

| Approach | For | Against |
|---|---|---|
| **A. Build components from source, assemble from OCI images** (chosen) | Full control of versions, flags, licences and dependencies. Standard container tools only | We maintain about a dozen recipes |
| B. Repackage upstream binaries | Least CI time and least code | Tied to upstream's versions and flags. The official bundle has no licence files and no SCIP or JVM solvers **[T]**. Upstream SCIP drags in ten extra libraries **[T]** |
| C. Nix, Guix or Spack | Strong reproducibility and caching | High learning curve for contributors. Relocatable archives need extra work **[A]** |

Approach B still has a use: upstream binaries are a good reference to test and benchmark ours against.

**Prior art.** [`MiniZinc/minizinc-vendor`](https://github.com/MiniZinc/minizinc-vendor) builds CBC, HiGHS, CP-SAT, Gecode and Chuffed from one pinned manifest, publishes each build separately, and opens a pull request per update **[V]**. That is close to what we need, and its recipes are a good starting point. The repository states no licence **[V]**, so we write our own recipes and copy none of its code. The [Homebrew tap](https://github.com/Dekker1/homebrew-minizinc) shows how to package Choco, Yuck, Picat, Pumpkin and Huub.

## Repository layout

```
components/
  gecode/
    component.toml       version, licences, dependencies, build system and solver settings
    sources.lock.toml    source pins, licence file hashes and any Rust lock files
    Containerfile        build recipe; last stage is FROM scratch
    NOTICE               optional, notices that upstream keeps only inside source files, and our changes
    patches/             optional, fixes for upstream bugs that no release has yet
    files/               optional, other files that the build needs
    solver.msc           MiniZinc solver configuration, when we own it
    launcher             optional, for JVM solvers
  ...
toolchains.toml          build and base images, pinned by digest, and the licence allowlist
dist/Containerfile       assembles runtime and dist images
src/ocs/                 Python CLI, developer and CI use only
tests/
  models/                one directory for each model: model.mzn, and a JSON file for each instance
  conformance/           conformance cases, brute force and solution checkers
    solvers/             tests for one solver only
  unit/                  fast tests of ocs itself
docs/
```

### Component manifest

The directory names the component. Its [component.toml](../components/gecode/component.toml) describes what to build and test. By default, `needs` is empty and `build_system` is `"native"`. [MiniZinc](../components/minizinc/component.toml) sets `needs = ["cbc"]`.

```toml
version  = "6.6.3"
licenses = ["MIT", "BSL-1.0"]        # SPDX ids, each must be on the allowlist

[solver]
id           = "org.gecode.gecode"
capabilities = ["all_solutions", "num_solutions", "intermediate_solutions", "float_vars", "set_vars"]
# time_limit_grace = 15.0           # seconds a time limit may be overrun in tests, default 5
```

Every component also needs a [sources.lock.toml](../components/gecode/sources.lock.toml). Each source has a unique name within the component. For example, [Picat CP](../components/picat-cp/sources.lock.toml) uses the source `picat37`.

```toml
[[source]]                           # one block per source archive
name   = "gecode"
repo   = "https://github.com/Gecode/gecode"
ref    = "release-6.6.3"
commit = "1d63fd206a069037c1297d6e76bd4d49e066f000"
url    = "https://codeload.github.com/Gecode/gecode/tar.gz/1d63fd206a069037c1297d6e76bd4d49e066f000"
sha256 = "31cd6561f2f763b95245467edd081fec602dfcc2319cf7a0086d32b229da3c39"

[source.license_files]               # path in the archive = SHA-256
"LICENSE" = "1ef29b58075f55a63000f35cc4a9f9610d44ebede930f51f920080c1dcfe38e6"
"gecode/third-party/boost/LICENSE_1_0.txt" = "c9bff75738922193e67fa726fa225535870d2aa1059f91452c411736284ad566"
```

**[V]** Every `[[source]]` needs a [non-empty `[source.license_files]` table](../src/ocs/internal/manifest.py).
Check the licence at the pinned commit and record each file's path and SHA-256.
Without a licence file, we do not ship the source ([rule 2](../AGENTS.md)).

A component often needs several sources. CBC needs five. MiniZinc's own build downloads mimalloc, tree-sitter and tree-feller unless told otherwise **[T]**, so those are pinned here too.

`deps/` is reserved in a component's directory. The build puts what each needed component provides into `deps/<name>/`, and refuses a component that has files of its own under `deps/`.

For Rust, set `build_system = "rust"` in [component.toml](../components/pumpkin/component.toml). After the sources in [sources.lock.toml](../components/pumpkin/sources.lock.toml), map each source that provides a Cargo lock file to its path inside the archive.

```toml
[rust]
unlinked_crates = ["defmt-parser", "difflib", "r-efi"]

[rust.cargo_locks]
pumpkin = "Cargo.lock"

[[rust.license_texts]]               # optional, this one is from Huub
crate   = "pindakaas"
version = "0.2.3"
repo    = "https://github.com/pindakaashq/pindakaas"
commit  = "a64bf0bb265bfc74135b924002e64b2f9d72763a"
path    = "LICENSE"
sha256  = "1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5"
```

`ocs` checks each crates.io download against the checksum in the Cargo lock file. For a Git dependency, the repository URL (without `git+` or the query string) and the full commit after `#` must match the same `[[source]]` entry. The build gets the unpacked crates in `vendor/`, which is reserved like `deps/`.

Every crate needs an allowed licence expression. Only crates listed in `unlinked_crates` may lack licence text. A package test checks that none of them is linked.

Some authors leave the licence file of their repository out of the crate. `license_texts` then pins that file, for one version of one crate, and `ocs` ships it with the crate's notices. The commit must be the one that cargo recorded in the crate. Any other commit needs a `reason`, which also goes into `SOURCE`. An entry that is not needed is an error, so an update cannot keep an old one. [Huub](solver-matrix.md#huub) uses this.

**[V]** In OCS 0.1.0 (2026-12-30), [licence inspection](../src/ocs/licenses.py),
[compilation](../src/ocs/build.py) and [publication](../src/ocs/publish.py) use the same
[input checks](../src/ocs/internal/sources/verify.py). They check the licence allowlist,
[archive hashes](../src/ocs/internal/sources/download.py) and licence file hashes.
Before compiling a component, OCS checks its entire dependency tree, including
components whose images are already available. Each dependency contributes its
own notices under `licenses/<component>/contains/<dependency>/`.

**[V]** The [Rust strategy](../src/ocs/internal/sources/strategies/rust.py) reads pinned
Cargo locks and verifies Git pins, crate checksums and licences.
It stages the checked crates in `vendor/` for offline builds and adds the crate
texts, `CRATES` and a line in `SOURCE`. The [native strategy](../src/ocs/internal/sources/strategies/__init__.py)
needs no extra files. The [Pumpkin recipe](../components/pumpkin/Containerfile)
still generates `LINKED` for the [package test](../tests/conformance/test_package.py).

`capabilities` is a claim that the tests check. It is also published for consumers (see [Capability file](#capability-file)).

## Building

### Toolchain

- Build in `quay.io/pypa/manylinux_2_28_x86_64`, pinned by digest. It has [GCC 14 and a glibc 2.28 floor](https://github.com/pypa/manylinux) **[V]**, so binaries run on Debian 10+, Ubuntu 20.04+ and RHEL 8+ **[A]**. MiniZinc uses the same base **[V]**.
- **Builds have no network.** `ocs` downloads and checks the sources first, then builds with `--network none`. All ten components so far build this way **[T]**.
- Link libstdc++ and libgcc statically, and use `-Wl,--as-needed`. A finished binary may depend only on glibc and files in our own tree. CI checks every binary. A test build of `minizinc` without `--as-needed` asked for `libatomic` and `libz`. It ran on a desktop and failed in Debian slim **[T]**. With both flags, `minizinc`, `fzn-gecode`, `fzn-chuffed`, `fzn-cp-sat`, `libhighs.so`, `libscip.so`, `scip` and `picat` need only glibc libraries, and nothing newer than glibc 2.26 **[T]**.
- **Rust** comes from the official installer, as a `[[source]]` of the component and not from `toolchains.toml`. Its standard library is linked into the solver, so its licences and `COPYRIGHT-library.html` belong to that component.
- Never pull from Docker Hub. Anonymous pulls hit its rate limit during this research **[T]**. Use quay.io, gcr.io or the AWS public mirror.

### Component caching

**[V]** [Key format 4](../src/ocs/internal/keys.py) (OCS 0.1.0, 2026-12-29) hashes the following inputs with SHA-256.

- the component name, version, build system and licences
- the validated source entries and Rust settings from `sources.lock.toml`
- the names, contents and executable bits of the recipe files, including patches and notices
- the pinned build image with its digest
- the target platform and CPU baseline
- the names and keys of the components it needs

OCS reads both TOML files on the host and leaves them out of the build context. Changes to `[solver]`, TOML comments and TOML formatting do not change the key. Bump the format when a change to OCS can change a component's contents for the same inputs.

**[V]** An ordinary [build](../src/ocs/build.py) first checks for a local
image, then tries GHCR. A hit skips source preparation and compilation.
`--rebuild` skips both lookups for the selected components and passes
`--no-cache` to [Docker or Podman](../src/ocs/internal/engine.py).
OCS still verifies and reuses downloaded sources. It builds each selected
component once in dependency order. Name affected dependants explicitly,
or omit all names to rebuild the whole project.

We use GHCR instead of the GitHub Actions cache because the latter is [limited to 10 GB per repository and evicts entries](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching) **[V]**. [Container storage for public packages is free](https://docs.github.com/en/billing/concepts/product-billing/github-packages) today; GitHub promises a month's notice of changes **[V]**.

### Component publication

**[V]** In OCS 0.1.0 (2026-12-29), the [master workflow](../.github/workflows/master.yml)
loads the tested Docker images after the checks on both engines pass. It runs
[`ocs publish --engine docker`](../src/ocs/publish.py). Before the first push,
OCS requires every local tag derived from the checkout, verifies all component
inputs and licences, then checks every remote tag. Publication never builds
or pulls a replacement.

**[V]** The [publish job](../.github/workflows/master.yml) uses one
[concurrency group](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
with `queue: max` so master runs publish one at a time. OCS checks each missing
tag again immediately before pushing and skips tags that have appeared.
An uncertain result during the initial checks prevents all pushes. During a
recheck it stops the remaining pushes. The check and push are separate
operations, so a writer outside this group could still publish between them.

**[V]** The [registry lookup](../src/ocs/internal/engine.py) uses
`skopeo inspect --raw` to leave the tested local images in place. OCS skips
existing tags and pushes only those with a clear `manifest unknown` response.
Access errors, generic `not found` messages, timeouts and other uncertain
responses stop publication. An ordinary build handles Docker and Podman
pull errors separately. It builds locally without a warning for a missing
manifest and warns when the registry cannot answer.

**[T]** GHCR answers `manifest unknown` to the publish job for a package that
does not exist yet, as it does for a missing tag of an existing package. On
2027-01-01 a [temporary workflow](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/53151650090)
with the same login asked for `components/huub`, once with the package
permission `write` and once with `read`, using Skopeo 1.13.3. So the first
publication of a component needs no extra step. Without a login the answer is
`403 Forbidden`, which does not establish that a tag is absent. If that stops a
publication, check the GHCR login used by Skopeo and the workflow's package
permissions.

### Files inside a component image

- `/tree/` is merged into the install tree.
- `/dev-files/` holds headers and static libraries that only other components need. `ocs` copies them into the build context of those components.

**[V]** In OCS 0.1.0 (2026-12-30), [assembly](../src/ocs/assemble.py) checks
the [local image tags](../src/ocs/internal/project.py) for the current
component keys in dependency order. If any tag is missing, assembly stops
before the first export and names the `ocs build` command for that engine.
The [CI test jobs](../.github/workflows/build-test.yml) load their engine's
component images from the preceding build jobs before running `ocs assemble`.
The [runtime base image](#base-image) is resolved separately.

**[V]** The [distribution code](../src/ocs/internal/package/distribution.py)
merges directories, rejects file collisions, keeps libraries under each
component's `lib/minizinc/<component>/`, and normalises permissions. After
writing `manifest.json` and checking the [ELF files](../src/ocs/internal/package/elf.py),
OCS uses one tree for the runtime image, dist image and deterministic archive.
Each engine has its own tree and archive.

The tree can be unpacked anywhere, so no link and no run path entry may leave
it, not even to come back. Each library must find what it needs on its own run
path, even if the program that opens it has loaded that already. This is
stricter than the loader: MiniZinc opens HiGHS and SCIP at run time, so the
files do not show what is loaded by then.

A `Containerfile` never names another local image in `FROM`. That fails when the user's default Docker builder uses the `docker-container` driver, which cannot see local images **[T]**.

### Dependencies between components

```
cbc ----> minizinc          CBC is linked into the minizinc binary
highs, scip                 loaded at run time, independent of minizinc
jre ----> choco, yuck       built separately, joined at assembly
```

So a CBC update rebuilds MiniZinc, while a HiGHS update does not.

### CI capacity

Standard public runners have [4 CPUs, 16 GB RAM and 14 GB disk](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), are free for public repositories, and allow [6 hours per job](https://docs.github.com/en/actions/reference/limits) **[V]**. The heaviest builds fit easily. These are job times from [minizinc-vendor's public runs](https://github.com/MiniZinc/minizinc-vendor/actions) on Linux x86-64 **[V]**:

| OR-Tools | Gecode | HiGHS | CBC | Chuffed |
|---|---|---|---|---|
| 19–21 min | 18–22 min | 6–35 min | 6–27 min | 6–7 min |

On a 20-core desktop Pumpkin and Huub each built in under a minute, and Picat in 5 seconds **[T]**. Our `pumpkin` component, with its sources already downloaded, took 79 s with Podman and under 43 s with Docker (2026-12-28) **[T]**. On the same machine Podman built Chuffed in 24 s, and then Gecode in 147 s while CBC and MiniZinc took 200 s together. Docker needed 118 s and 142 s for the last two **[T]**. SCIP, with SoPlex and PaPILO, took 141 s with Podman **[T]**. OR-Tools took 194 s with Podman and 159 s with Docker **[T]**.

On GitHub's 4-core runners our own components took this long in the [first run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51285057512) on 2026-12-23, one after the other **[T]**:

| Engine | CBC | Gecode | Chuffed | MiniZinc | Whole job |
|---|---|---|---|---|---|
| Docker 28.0.4 | 4.0 min | 6.3 min | 0.6 min | 2.7 min | 14.8 min |
| Podman 4.9.3 | 2.7 min | 4.6 min | 0.4 min | 2.0 min | 10.5 min |

The whole job includes the conformance tests. The Docker job also tests the archive and saves the images. Times vary: in [pull request 1](https://github.com/Openconstraint/openconstraint-solvers/pull/1) the same jobs took 12.4 and 10.9 minutes **[T]**.

Later the same day each group of components got its own job, `component`, which also keeps it within the 14 GB disk. CBC and MiniZinc share a group, because CBC is linked into `minizinc`: built apart, the published CBC would not be the one inside it. The job `package` then loaded the images, assembled and tested them, and built nothing. Since 2026-12-25 the job `test` does this, as described below. The [first run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51335703527) took 9.2 minutes for both engines together **[T]**:

| Engine | CBC and MiniZinc | Gecode | Chuffed | `package` |
|---|---|---|---|---|
| Docker | 7.7 min | 7.9 min | 1.1 min | 1.1 min |
| Podman | 5.0 min | 7.1 min | 1.2 min | 0.8 min |

The [regression test for CBC](solver-matrix.md#cbc-time-limit) then added 13 to 20 s for each tested target. In the [first run with it](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51347043103) `package` took 1.7 min on Docker, which tests two targets, and 1.0 min on Podman. The whole run took 9.1 minutes **[T]**.

HiGHS has its own group. In its [first run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51356753516) the job took 2.5 min on Docker and 2.4 min on Podman. With HiGHS, and with the time limit and `SIGTERM` also tested with two threads, `package` took 2.4 and 1.4 min, and the whole run 10.1 minutes **[T]**.

SCIP has its own group too. In its [first run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51370347462) the job took 7.3 min on Docker and 8.5 min on Podman. `package` took 2.9 and 1.8 min, and the whole run 11.6 minutes **[T]**.

Picat has its own group as well, and is the quickest to build. In its [first run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51432854382) the job took 1.3 min on Docker and 1.0 min on Podman. `package` took 3.4 and 2.0 min, and the whole run 11.9 minutes **[T]**.

Picat CP is in Picat's group, because it needs Picat's engine to compile its modules. In its [first run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51448855391) the group took 1.4 min on Docker and 1.1 min on Podman. With its tests, and more tests for all solvers, `package` took 4.1 and 2.2 min, and the whole run 11.8 minutes **[T]**.

OR-Tools has its own group, and is the slowest to build. In its [first run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51693587558) on 2026-12-25 the job took 19.6 min on Docker and 15.2 min on Podman, and in the [second](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51751188198) 13.2 and 16.6 min, so the limit of 90 minutes stays. The complete solution sets had already made `package` [longer](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51689673080): 21.9 min on Docker and 11.2 min on Podman. With CP-SAT it took 13.0 min on Podman **[T]**.

Since the same day, three changes make the runs shorter:

- **Published components are pulled.** Pull requests built all components, also those that they do not change, because the published images cannot be read without a login. Now the workflow logs in with read access to packages. If that fails, `ocs build` builds them as before. In the [first run with it](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51754575030) the jobs for unchanged components took 15 to 20 s, for example 18 s for Gecode **[T]**. A changed component is still built, on both engines.
- **Each target has its own job.** `test` runs for Docker, Podman and the archive at the same time. The archive is made with Docker. Before, its tests waited for the Docker tests in the same job.
- **The tests wait less.** After each run they count the leftover processes. They waited a second first, and now stop as soon as two counts find none.

In the [first complete run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51756087543) `test` took 7.7 min for Docker, 8.2 min for Podman and 5.0 min for the archive. The whole run took 22.2 minutes, 13.5 of them to build OR-Tools, which that pull request changes. The [last run before](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51689673080) took 30.6 minutes without OR-Tools **[T]**. A run without a changed component should need about 10 minutes **[A]**.

**When the full run happens.** The maintainer decided on 2026-12-25 that a push to a pull request runs only lint, type check, unit tests and licences, which take about 40 s **[T]**. The builds and the conformance tests, for Docker, Podman and the archive, run:

- **in the [merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)**, on the changes together with the latest `master`. GitHub merges a pull request only if they pass.
- on `master` after the merge. Only this run can publish components, and it publishes the images that it tested.
- on any branch, when someone starts the workflow `Full tests`: Actions > Full tests > Run workflow, or `gh workflow run full-tests.yml --ref <branch>`. GitHub offers it only [once the file is on `master`](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch) **[V]**.
- locally, with `just test-all`.

The rules for `master` require `check`, `package (docker)` and `package (podman)`, both to enter the queue and to leave it. In the queue each `package` passes only if all three test jobs did. In a pull request it passes at once and says that it tested nothing. GitHub counts a skipped check as passed, so `package` always runs, and fails if a build or a test did not succeed.

The queue is a setting of the repository, and needs these workflows on `master` first. Until the first pull request has gone through it, that part is untested **[O]**. Before this change, a [commit that broke Chuffed's recipe](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51337710501) made both `package` checks fail and blocked the pull request **[T]**.

### Optimisation

Start with each project's own release flags and a plain x86-64 baseline. LTO, PGO and `-march` have no measured benefit yet **[O]**. The roadmap includes a benchmark, and a flag change must show a gain there to be adopted.

## Install tree

```
/opt/minizinc/
  bin/                       minizinc, FlatZinc solvers, and the programs scip and picat
  lib/minizinc/<solver>/     private libraries and files, one directory per solver
  share/minizinc/            standard library, solver libraries, solvers/*.msc
  jre/                       Java runtime
  licenses/<component>/      licence texts, notices, and SOURCE: where to get the source code.
                             For Rust also CRATES, crates/ and LINKED, the list of packages
  manifest.json              versions, commits, checksums, component keys
  solvers.json               capability file (from Phase 5 on)
```

Rules:

1. **Relocatable.** `.msc` files use relative paths. Launchers find their own location. The tree works from any directory.
2. **Private libraries.** Each solver gets its own library directory. When we put SCIP's libraries in the shared `lib/`, its `libhighs.so.1` replaced MiniZinc's and HiGHS silently changed from 1.16.1 to 1.15.1 **[T]**.
3. **No `LD_LIBRARY_PATH`.** We build `minizinc` with a `RUNPATH` that includes the HiGHS and SCIP directories. Our own build loads both this way, without `--scip-dll`, and prefers them to a `libhighs.so` or `libscip.so` installed on the system. A `libhighs.so` in the user's own `LD_LIBRARY_PATH` still comes first **[T]**.
4. **POSIX `sh` launchers.** No Python or Bash at run time. Launchers `exec` the solver so signals reach it.

## Java runtime

Choco and Yuck need Java 17 or later **[V]**.

### Decision

Ship **GraalVM Community 25**, reduced with `jlink`. It was the fastest runtime we may legally bundle. Let users supply their own JVM through `OCS_JAVA_HOME`.

Pin for Phase 4: [`graal-25.6.5.1`](https://github.com/graalvm/graalvm-ce-builds/releases/tag/graal-25.6.5.1) (JDK 25.0.5.1), `graalvm-community-jdk-25i6-25.0.5.1_linux-x64_bin.tar.gz`, SHA-256 `d792848db26f1602f0a5cf2cd9279d9a652d32ab450d891ce616c9ca67e359d0` **[V]**. Our tests used 25.3.4.1, so repeat them with this version.

Temurin 25 is the fallback if GraalVM Community falls behind on security updates. For the last three security updates (25.0.4.1, 25.0.5 and 25.0.5.1) it followed Temurin by 6 to 12 days, going by [its](https://github.com/graalvm/graalvm-ce-builds/releases) and [Temurin's](https://github.com/adoptium/temurin25-binaries/releases) release dates **[V]**.

### Licensing

| Runtime | Licence | Can we ship it in a package others may sell? |
|---|---|---|
| [Eclipse Temurin](https://adoptium.net/docs/faq/) (OpenJDK) | GPLv2 with Classpath Exception | Yes, with source available |
| **GraalVM Community** | [GPLv2 with Classpath Exception](https://www.graalvm.org/faq/), also stated in the archive's own licence file | Yes, with source available |
| Oracle JDK 25 | [NFTC](https://www.oracle.com/downloads/licenses/no-fee-license.html) | **No** |
| Oracle GraalVM | [GFTC](https://www.oracle.com/downloads/licenses/graal-free-license.html) | **No** |

Both Oracle licences allow redistribution only if you charge no fees, "including, without limitation, fees for products that include or are bundled with a copy of the Program or for services that involve the use of the distributed Program" **[V]**. Oracle's FAQ says charging for a *hosted* service is generally fine **[V]**. But we distribute, and anyone who bundles our image into a paid product would inherit the restriction.

Oracle JDK 25 updates are also planned to [leave the free licence after September 2028](https://www.oracle.com/java/technologies/java-se-support-roadmap.html) **[V]**. GraalVM for JDK 24 was the [last version supported as part of Oracle Java SE](https://docs.oracle.com/en/graalvm/support-roadmap.html), and Oracle points Java workloads to its JDK **[V]**.

### Performance

Work done in 20 seconds, compared with Temurin 25.0.5.1 **[T]**. Higher is better. For Choco we count search nodes, for Yuck local-search moves.

| Solver | Problems | GraalVM Community 25.3.4.1 | Faster in | Memory, Temurin → GraalVM |
|---|---|---|---|---|
| Choco | 11 | **+11%** (+7% without `vrp`) | 20 of 22 runs | 127 → 182 MB |
| Choco with `-lcg` | 4 | **+11%** (+6% without `vrp`) | 7 of 8 runs | 372 → 423 MB |
| Yuck | 10 | **+8%** | 20 of 20 runs | 385 → 451 MB |

- The largest gain was `vrp`, vehicle routing: +70% with Choco. The rest ranged from −2% to +27%.
- The parallel garbage collector gave Choco nothing clear. It gave Yuck about 4% and doubled its memory, so the serial collector stays the default.
- Method: problems from [minizinc-benchmarks](https://github.com/MiniZinc/minizinc-benchmarks), two repetitions, two pinned performance cores (Choco) or efficiency cores (Yuck) per JVM of an Intel Core Ultra 7 265F, 2 GB heap. Compared runs ran at the same time and swapped cores between repetitions.
- Limits: one machine, 20-second runs, and a desktop with other programs open and builds running on the spare cores. Single results varied by up to 15%, sometimes more, so trust the averages and not single problems. GraalVM's build was one security update older than Temurin's.

An earlier, smaller test on one problem type also included Oracle's two runtimes. Oracle JDK matched Temurin, and Oracle GraalVM was close to GraalVM Community **[T]**. We lose little by not being allowed to ship them.

Other OpenJDK builds (Corretto, Zulu, Liberica) use the same compiler as Temurin, so we expect the same speed **[A]**.

### Startup and size

- With the same modules, a `jlink` runtime was 131 MB for GraalVM Community and 92 MB for Temurin. The full GraalVM is 733 MB. The trimmed runtime kept its faster compiler: it stayed 54% ahead of Temurin on `vrp` **[T]**. A smaller module set brought Temurin to 63 MB, so there is room to trim.
- A trivial Choco model took 0.20 s on GraalVM and 0.18 s on Temurin **[T]**.
- On Temurin, Java 25's AOT cache cut startup from 0.15 to 0.07 s for Choco, 0.08 to 0.03 s for JaCoP, and 0.43 to 0.32 s for Yuck. Each cache is 16–32 MB **[T]**. It is a later, optional step.

### Memory

Under a 512 MB container limit the JVM chose a 128 MB heap, a quarter of the limit **[T]**. Our launchers set `-XX:MaxRAMPercentage` with an override, rather than fixed sizes like Choco's `-Xms2G -Xmx8G`.

## Runtime contract for consumers

The behaviours below apply to ordinary solvers. [Phase 2](roadmap.md#findmus) calls for packaging findMUS and its MiniZinc configuration in the same install tree. Treat findMUS as an auxiliary tool with separate tests and exclude it from the solver count.

**[O]** Which findMUS release works with MiniZinc 2.11.1, and how does it report conflicts, errors and timeouts? Record its observed behaviour here after testing, including what happens to child processes on termination.

**Interface.** Call `minizinc --solver <id> --json-stream ...` and read [JSON messages](https://docs.minizinc.dev/en/stable/json-stream.html) from stdout.

**Things callers must handle** (all **[T]** unless noted):

| Behaviour | What to do |
|---|---|
| A satisfaction problem that stops at its first solution emits **no** status message | Treat "one or more solutions, exit code 0" as satisfied |
| `--time-limit` is not strict. CBC took 9 s for a 5 s limit, and 16 s for a 4 s limit on a busy machine. HiGHS took 8 s for 5 s | Set your own hard deadline, with a grace period |
| `SIGTERM` to `minizinc` stops the solver too. `SIGKILL` leaves it running | Send `SIGTERM` first, then kill the process group or container |
| Unsupported standard flags such as `-n` are an error | Check `solvers.json` first |
| MIP solvers and Yuck accept `-a` but return one solution | Check `solvers.json` first |
| Choco does not report completion for `-a` | Do not assume the list is complete |
| MiniZinc needs a writable temporary directory | Mount one at `/tmp` |

### Capability file

`solvers.json` lists each solver's id, version, licence and tested capabilities. It is generated from the manifests and checked by the conformance tests. OpenConstraint and other callers can read it instead of hard-coding solver knowledge.

## Container images

| Image | Contents |
|---|---|
| `ghcr.io/openconstraint/minizinc-solvers:<version>` | Debian slim plus the tree |
| `...:<version>-dist` | `FROM scratch`, only the tree, for `COPY --from` |

For [Phase 5](roadmap.md#phase-5-releases), test the same install tree in an independent minimal image. Pin the `-dist` image by digest and copy `/opt/minizinc` directly from it. **[O]** Which system libraries must the base image supply for the full release, including findMUS? Document the verified requirements in the runtime contract.

- **Base:** Debian 13 slim, pinned by digest, from a mirror other than Docker Hub. Distroless is smaller, but our launchers need `sh`. Alpine uses musl, and our binaries need glibc. See [Base image](#base-image) for its updates.
- **Entrypoint:** `minizinc`.
- **User:** a fixed non-root numeric UID, which Kubernetes' `runAsNonRoot` check needs **[A]**.
- **OCI only:** no `HEALTHCHECK`, since it is a Docker extension that the OCI image format does not carry **[A]**. No Docker-only build features. `Containerfile`s must build with both `docker build` and `podman build`.

The official MiniZinc bundle ran correctly under both Docker 29.10 and Podman 6.2 with a read-only root filesystem, a non-root user, all capabilities dropped, no network, and a temporary `/tmp` **[T]**. That matches a restricted Kubernetes pod, so our tests use the same settings. They also limit each container to 2 GB of memory without swap, and each process of the unpacked archive to 4 GB of addresses, so that an [endless loop](solver-matrix.md#minizinc-and-intersections-that-never-end) cannot stop the test machine. Without a writable temporary directory it fails in both **[T]**.

**Check which engine answers.** The `docker` command can be connected to Podman through `DOCKER_HOST`, and then a "Docker" test silently tests Podman. This happened during this research; the results above are from a repeat against the real Docker daemon **[T]**. `ocs` therefore asks the server what it is and stops if it does not match `--engine`.

```console
$ docker run --rm --read-only --tmpfs /tmp -v "$PWD:/work:ro" \
    ghcr.io/openconstraint/minizinc-solvers:2026.12.0 --solver cp-sat /work/model.mzn
$ podman run --rm --read-only --tmpfs /tmp -v "$PWD:/work:ro,Z" \
    ghcr.io/openconstraint/minizinc-solvers:2026.12.0 --solver cp-sat /work/model.mzn
```

`Z` relabels the mount for SELinux hosts.

## Testing

| Layer | Checks | Runs on |
|---|---|---|
| Manifest | Schema, pins present, licence hashes, key calculation | Every pull request |
| Component | Binary starts, version matches the pin, library allowlist, licence files present | Changed components |
| Conformance | The matrix below, through `minizinc --json-stream` | Merge queue, `master` and on demand, all solvers |
| Runtime | Conformance subset under Docker **and** Podman with restricted settings; archive unpacked to a random path | Merge queue, `master` and on demand |
| Benchmark | Speed against upstream binaries and the previous release | On demand and before release |

**[V]** In OCS 0.1.0 (2026-12-29), the [test runner](../src/ocs/internal/minizinc/runner.py)
reads [probe.sh](../src/ocs/internal/minizinc/probe.sh) from the installed OCS package.
Docker, Podman and the host run the same text with `sh -c` and pass solver
arguments separately. The probe reports MiniZinc's exit code, leftover process
count and timestamps on stderr, leaving stdout for the [JSON stream](../src/ocs/internal/minizinc/output.py).
The [package tests](../tests/conformance/test_package.py) check that the probe
stays out of the solver installation.

Conformance cases for each solver, filtered by its declared capabilities:

1. Satisfaction, with the solution checked against the model
2. Optimisation, with a known optimum
3. Infeasibility
4. All solutions, compared one by one with a stored list, and `-n`
5. Time limit on a hard model: returns within limit plus a tolerance, leaves no process behind
6. Intermediate solutions
7. JSON output: every line parses, and values have the right types
8. Integer, float and set variables where supported
9. Regression models from upstream bug reports

**Brute force.** Small models have several instances, with their data in `tests/models/<model>/<instance>.json`. MiniZinc and Python read the same file, so no data is written twice. `../tests/conformance/brute_force` finds all solutions by trying all values, without MiniZinc or a solver, and the conformance tests compare every solver with them. Nothing is stored: all instances take under 2 s. For an optimisation, the tests check every solution and the optimum, which the unit tests confirm. An instance whose name ends in `_unsat` has no solution.

An undeclared capability is tested too: the solver must fail clearly or return `UNKNOWN`, never a wrong answer. Solutions are checked independently, because two solvers agreeing is not proof.

Docker 28 and Podman 4.9 are both [preinstalled on the `ubuntu-24.04` runner](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md) **[V]**. CI runs independent solver tests in parallel.

## Updates

In [Phase 3](roadmap.md#phase-3-updates), a daily workflow will run `ocs update` to check upstream releases and open one pull request per component. A maintainer adds it to the merge queue, which tests it. Nothing merges automatically.

- **Stable only.** Pre-releases are skipped by pattern and by GitHub's pre-release flag. OR-Tools 10.0-rc.1 is a live example.
- **Commit exceptions.** `kind = "commit"` is allowed only with a written reason. Picat's front end is the one current case, because it has no releases.
- **Moved tags.** The check compares each pinned commit with the tag's current commit and reports differences. Yuck's current tag has moved **[V]**.
- **Licence changes.** If a licence file's hash changes, the pull request is marked for licence review.
- **Non-GitHub sources.** Picat publishes on [its own site](https://picat-lang.org/download.html), so an `http-page` rule exists.
- **Workflow and Python dependencies** use Dependabot, not our tool.
- **The Debian base image** has its own workflow, see [Base image](#base-image).

Two GitHub behaviours matter here **[V]**:

- Pull requests opened with `GITHUB_TOKEN` [start their checks only after a maintainer approves the run](https://docs.github.com/en/actions/concepts/security/github_token). That one click is acceptable. A GitHub App can remove it later.
- Scheduled workflows in public repositories [stop after 60 days without activity](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows).

### Base image

`toolchains.toml` pins Debian 13 slim by digest, so it changes only through a pull request.

**A copy in our registry.** The AWS public registry limits anonymous pulls. On 2026-12-25 it refused one with `toomanyrequests: Data limit exceeded`, and a [run on `master`](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51765068988) failed **[T]**. `ocs assemble` therefore builds from the first of these that it finds: a local image, our copy `ghcr.io/openconstraint/minizinc-solvers/base-image`, the image at AWS. All have the same digest, so the content is the same. AWS stays the fallback, because our copy needs a login, as our components do.

**Updates.** The `Base image` workflow is scheduled daily at 10:43 in the `Europe/Berlin` time zone and runs `ocs update-base-image`. If Debian 13 slim has a new digest, the command copies the image to our registry and pins it. The workflow then opens a pull request from a branch named after the image, `update/base-image-<start of the digest>`. It never pushes to that branch again, so an open pull request keeps its checks, its approval and its place in the merge queue. A newer image gets a new pull request, and the older one is closed by hand. The command adds the copy also if only that is missing. A new Debian release, such as 14, is never chosen automatically. The base image is not part of a component's key, so no solver is built again.

Run `just run-base-image` to start the workflow manually on `master`.

The run is daily because GitHub can [delay or drop a scheduled run](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) **[V]**. The weekly run of 2026-12-27 had not started two hours after its time **[T]**.

The updater tries AWS ECR Public first, then [Google's mirror](https://docs.cloud.google.com/artifact-registry/docs/pull-cached-dockerhub-images) **[V]** at `mirror.gcr.io/library/debian`. If both tag lookups fail, it reads the index digest from the [Docker Official Images metadata for Debian 13 slim](https://raw.githubusercontent.com/docker-library/repo-info/refs/heads/master/repos/debian/remote/13-slim.md) **[V]**. With a digest from one of those sources, [Vultr's public cache](https://docs.vultr.com/products/orchestration/container-registry/dockerhub-proxy) **[V]** at `fra.vultrcr.com/docker.io/library/debian` is the final download source. On 2026-12-26 its Debian 13 slim index matched the digest in the official metadata **[T]**. On 2026-12-27, from a developer machine, AWS, Google and Vultr each served the pinned index and its amd64 image **[T]**. No run of the workflow has used a fallback yet.

The job log records the source of the resolved digest, errors that trigger fallbacks, and whether the image was copied or already available on GHCR. All copies use the resolved digest and preserve every platform. The manifest keeps the AWS repository and changes its digest only after the image is available on GHCR.

Two things are still open **[O]**:

- The first copy was made on 2026-12-27 by a [run started by hand](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/52075161957) **[T]**. No CI job has been seen to build from it yet.
- The workflow has not opened a pull request yet. It needs the setting "Allow GitHub Actions to create and approve pull requests" under Settings > Actions > General, first in the organization and then in the repository. Both have been on since 2026-12-25 **[T]**. Without it the last step would fail, after the copy is made.

## Releases

- **Version:** calendar based, `YYYY.MM.N`. The package has many upstream versions, so no single one can name it. Labels and `manifest.json` list them all.
- **Tags:** `2026.12.0` never changes. `2026.12` and `latest` move.
- **Trigger:** a maintainer pushes a release tag. Base-image security updates get a new `N`.

Each release contains the images, the archive, `SHA256SUMS`, an SPDX SBOM, [build attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations), and a **source archive** for every copyleft component. Mirroring sources ourselves satisfies the MPL, EPL, LGPL and GPL terms even if an upstream site disappears.

### What "reproducible" means here

| Level | Promise |
|---|---|
| Pinned inputs | **Guaranteed.** Every source and build image is identified by commit, digest or checksum |
| Same components | **Guaranteed.** A release records the digest of each component image, and unchanged components are reused byte for byte |
| Bit-for-bit rebuild | **Goal, not a promise.** We measure it, and publish which components achieve it |

First measurement, on 2026-12-23: Docker and Podman built the same recipes on the same day. Every file in the two trees was identical except `bin/minizinc`. CBC's static libraries, which are linked into it, already differed. We have not looked for the cause **[T]**. HiGHS, SCIP and Picat, added later that day, came out identical **[T]**. Picat CP's two compiled modules differ in every build: the order of the names in them depends on memory addresses, which Linux randomises **[T]**. But SCIP stores the kernel version of the machine that builds it **[T]**, so its files will differ on a machine with another kernel **[A]**. MiniZinc and CBC also store the build date. We do not set `SOURCE_DATE_EPOCH`, because `minizinc` then prints "1970" in its copyright line **[T]**. Phase 6 continues from here.

## Developer commands

Python with uv drives builds. It is never included in the runtime image.

```
uv run pytest                   run unit tests
uv run ocs licenses             list all licences and verify source archives and licence files
uv run ocs build                build or reuse all component images
uv run ocs build gecode         build one component, or reuse it if the key exists
uv run ocs build cbc minizinc --rebuild  compile both again, CBC first
uv run ocs assemble             make the images and archive from local component images
uv run ocs test                 run conformance tests on the existing image
uv run ocs test gecode          test one solver only
uv run ocs test --target archive  run the tests on the unpacked archive
uv run ocs update               check for new upstream versions (from Phase 3 on)
```

`--engine docker|podman` selects the container tool. The CLI calls it as a subprocess and does not depend on a daemon API.

**[V]** In OCS 0.1.0 (2026-12-30), [`ocs test`](../src/ocs/test.py) checks
the solver name and version before looking for the existing package. For
the default image target it needs both images and the archive. With
`--target archive`, `--engine docker|podman` selects the archive directory
without starting the engine. [`just test-all`](../justfile) builds and
assembles once per engine. It tests both images and the archive in parallel,
sharing the Podman package between the image and archive tests.

## Risks

| Risk | Response |
|---|---|
| A component's licence is unclear | Do not ship it until the licence has been verified at the pinned commit ([rule 2](../AGENTS.md)) |
| A solver returns wrong answers | Independent solution checks, regression models, and the option to drop a solver from a release |
| An upstream project goes quiet | The matrix records activity, and sources are mirrored |
| A new MiniZinc breaks a solver's library, as happened to JaCoP | Conformance tests run every solver on each MiniZinc update |
| GHCR pricing changes | Component images can be rebuilt from mirrored sources |
| Too many solvers to maintain | A solver needs a licence, versioned releases and passing tests to join |

## Open questions

1. **Picat:** may the engine's [code from SB-Prolog](solver-matrix.md#picat-third-party-code) be used under the MPL-2.0?
2. **Yuck:** which commit is release 20260620 meant to be?
3. **CPU variants:** is an `x86-64-v3` build measurably faster?
4. **Choco:** are its ANTLR and xcsp3-tools licences fully covered?
