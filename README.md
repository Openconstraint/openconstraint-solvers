# openconstraint-solvers

A reproducible MiniZinc distribution with as many free solvers as we can legally ship and reliably test.

> **Status: early development.** MiniZinc, CBC, Gecode, Chuffed, HiGHS, SCIP, OR-Tools CP-SAT, Picat SAT, Picat CP, Pumpkin and Huub build and run. Small models expose [known wrong answers and errors](docs/solver-matrix.md#small-constraint-models). There is no release yet, so the commands under [Planned usage](#planned-usage) do not work today. You can [build it yourself](#build-it-yourself).

## What it will provide

- MiniZinc and twelve solvers in one package, tested together
- [findMUS](docs/roadmap.md#findmus), a tool for identifying conflicting constraints in a model, planned for Phase 2
- OCI images for Docker, Podman and Kubernetes, and a standalone Linux archive
- Exact versions, commits and checksums for every input
- Licence texts, sources for copyleft components, and an SBOM with every release
- A machine-readable file describing what each solver can do

It targets Linux x86-64 first, then ARM64.

## Solvers

All of them run through MiniZinc 2.11.1. Solvers marked "Works" are included in the build and tested through MiniZinc. The others are planned for the [phase](docs/roadmap.md) shown, with the version we have pinned: the latest stable release on 2026-12-22. "Language" is what the solver itself is written in; the models are always MiniZinc.

| Solver | Language | Version | Type | Licence | Status |
|---|---|---|---|---|---|
| Picat CP | C, front end in Picat | 3.7 | Constraint programming | MPL-2.0 | Works |
| Picat SAT | C, front end in Picat | 4.0#4 | SAT compilation | MPL-2.0 engine; front end free for any use | Works |
| SCIP | C | 10.1.1 | Mixed integer programming | Apache-2.0 | Works |
| Chuffed | C++ | 0.14.0 | Lazy clause generation | MIT | Works |
| COIN-OR CBC | C++ | 2.10.13 | Mixed integer programming | EPL-2.0 | Works |
| Gecode | C++ | 6.6.3 | Constraint programming | MIT | Works |
| HiGHS | C++ | 1.16.1 | Mixed integer programming | MIT | Works |
| OR-Tools CP-SAT | C++ | 9.15 | CP/SAT/LP hybrid | Apache-2.0 | Works |
| Choco | Java | 6.0.5 | CP and lazy clause generation | BSD-3-Clause | Phase 4 |
| Huub | Rust | 100.1.0 | Lazy clause generation | MPL-2.0 | Works |
| Pumpkin | Rust | 0.5.0 | Lazy clause generation | MIT OR Apache-2.0 | Works |
| Yuck | Scala | 20260620 | Local search | MPL-2.0 | Phase 4 |

All of these allow commercial SaaS use and redistribution without a paid licence.

- **JaCoP** (AGPL-3.0) is deferred.
- **Mistral** is not included: it is dormant and has no releases.

The [solver matrix](docs/solver-matrix.md) has the evidence for each decision and about 20 other solvers we looked at.

### What we include from Picat

Picat is a programming language with several solvers inside. We ship all of it except neural networks.

- **Picat SAT**, a MiniZinc solver: the engine with its SAT solver Kissat and the latest [`fzn_picat`](https://github.com/nfzhou/fzn_picat) front end. We replace [`fzn_cumulative.mzn`](docs/solver-matrix.md#picat-sat-and-tasks-without-a-duration) so tasks of zero duration consume no resources. A second library file corrects the remainders of negative dividends, [two global constraints](docs/solver-matrix.md#picat-sat-sliding_sum-and-arg_max) and [`pow`](docs/solver-matrix.md#picat-pow-and-sums-of-nothing). We also fix the engine for [conditions such as `b <-> (y = 2 * x)`](docs/solver-matrix.md#picat-sat-and-conditions-with-a-factor-of-2) and for [wrong optima](docs/solver-matrix.md#picat-sat-and-wrong-optima) and [a crash](docs/solver-matrix.md#picat-sat-and-choices-from-negative-numbers) with negative numbers. Picat SAT solves models with integer, Boolean and set variables, but not floats.
- **Picat CP**, a MiniZinc solver: the same engine with the older front end from Picat 3.7, in which we [fixed bugs](docs/solver-matrix.md#picat-cp) that lost solutions. For most models Gecode or Chuffed is faster.
- **The `picat` command**, for your own programs in the Picat language. Its `mip` module uses our `scip` command. Its `smt` module needs Z3 or CVC4, which you install yourself.
- **Not included:** the neural network module `nn`, which MiniZinc does not use and which needs an LGPL library.

## Build it yourself

You need Linux on x86-64, [uv](https://docs.astral.sh/uv/), and Docker 28+ or Podman 4.9+. We have tested Docker 28.0 and 29.10, and Podman 4.9 and 6.2.

```sh
uv run ocs build      # build or reuse the component images
uv run ocs assemble   # make the images and archive from local component images
uv run ocs test       # run the conformance tests on the existing package
```

Use the same engine for all three commands. Choose it with `--engine docker`
or `--engine podman`. The default is `$OCS_ENGINE`, then Podman if installed,
otherwise Docker. Assembly produces the following files and images.

- the image `minizinc-solvers:dev`
- the image `minizinc-solvers:dev-dist`, which holds only the files, for `COPY --from`
- an archive in `.ocs/dist/<engine>/`, which works from any directory

After changing a component, repeat all three commands. `ocs build` reuses
unchanged images. If any required component image is missing locally,
`ocs assemble` stops before exporting any files.

With [just](https://just.systems/), run `just build`, `just assemble` and
`just test` for Podman, or add `-docker` to each recipe for Docker.
`just test-archive` tests the existing Podman archive. To run everything,
use `just test-all`. It builds and assembles once per engine and tests
both images and the Podman archive in parallel.

Use `uv run ocs build pumpkin --rebuild` to compile Pumpkin again without
reusing an image or cached layers. Verified source downloads are kept.
Name dependants too, as in `uv run ocs build cbc minizinc --rebuild`.
Omit the names to rebuild everything.

```sh
podman run --rm --read-only --tmpfs /tmp -v "$PWD:/work:ro,Z" \
  minizinc-solvers:dev --solver gecode /work/model.mzn
```

## Planned usage

Docker:

```sh
docker run --rm --read-only --tmpfs /tmp -v "$PWD:/work:ro" \
  ghcr.io/openconstraint/minizinc-solvers:latest --solver cp-sat /work/model.mzn
```

Podman:

```sh
podman run --rm --read-only --tmpfs /tmp -v "$PWD:/work:ro,Z" \
  ghcr.io/openconstraint/minizinc-solvers:latest --solver cp-sat /work/model.mzn
```

In your own image, replace `<dist-digest>` with the published digest of the `-dist` image, including the `sha256:` prefix. The [Phase 5 release checks](docs/roadmap.md#phase-5-releases) will verify which system libraries your base image must provide.

```dockerfile
COPY --from=ghcr.io/openconstraint/minizinc-solvers@<dist-digest> /opt/minizinc /opt/minizinc
```

If you call MiniZinc from an application, read the [runtime contract](docs/architecture.md#runtime-contract-for-consumers) first. Time limits are not strict, and solvers differ in which options they support.

## Documentation

- [Architecture](docs/architecture.md): design, alternatives, Java runtime choice, consumer contract
- [Solver matrix](docs/solver-matrix.md): licences, versions, compatibility and test results
- [Roadmap](docs/roadmap.md): phases, acceptance criteria and open decisions
- [AGENTS.md](AGENTS.md): rules for contributors and coding agents

## Scope

This project packages MiniZinc, solvers and supporting tools. It has no API server, job queue, billing or solver selection, and it does not depend on any private repository.

## Licence

This repository's own code is licensed under [Apache-2.0](LICENSE). Each bundled solver keeps its own licence.
