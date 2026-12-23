# openconstraint-solvers

A reproducible MiniZinc distribution with as many free solvers as we can legally ship and reliably test.

> **Status: design phase.** Nothing is built or published yet. The commands under [Planned usage](#planned-usage) show the intended interface and do not work today.

## What it will provide

- MiniZinc and eleven solvers in one package, tested together
- OCI images for Docker, Podman and Kubernetes, and a standalone Linux archive
- Exact versions, commits and checksums for every input
- Licence texts, sources for copyleft components, and an SBOM with every release
- A machine-readable file describing what each solver can do

It targets Linux x86-64 first, then ARM64.

## Solvers

| Solver | Type | Licence |
|---|---|---|
| OR-Tools CP-SAT | CP/SAT/LP hybrid | Apache-2.0 |
| Gecode | Constraint programming | MIT |
| Chuffed | Lazy clause generation | MIT |
| Pumpkin | Lazy clause generation | MIT OR Apache-2.0 |
| Huub | Lazy clause generation | MPL-2.0 |
| Choco | CP and lazy clause generation | BSD-3-Clause |
| HiGHS | Mixed integer programming | MIT |
| COIN-OR CBC | Mixed integer programming | EPL-2.0 |
| SCIP | Mixed integer programming | Apache-2.0 |
| Yuck | Local search | MPL-2.0 |
| Picat SAT | SAT compilation | MPL-2.0 engine; front end [being clarified](docs/solver-matrix.md#picat-sat) |

All of these allow commercial SaaS use and redistribution without a paid licence, except that Picat SAT's front end is still unconfirmed.

- **Picat SAT** will only be published once its MiniZinc front end has a clear licence.
- **JaCoP** (AGPL-3.0) is deferred.
- **Mistral** is not included: it is dormant and has no releases.

The [solver matrix](docs/solver-matrix.md) has the evidence for each decision and about 20 other solvers we looked at.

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

In your own image:

```dockerfile
COPY --from=ghcr.io/openconstraint/minizinc-solvers:2026.12.0-dist /opt/minizinc /opt/minizinc
```

If you call MiniZinc from an application, read the [runtime contract](docs/architecture.md#runtime-contract-for-consumers) first. Time limits are not strict, and solvers differ in which options they support.

## Documentation

- [Architecture](docs/architecture.md): design, alternatives, Java runtime choice, consumer contract
- [Solver matrix](docs/solver-matrix.md): licences, versions, compatibility and test results
- [Roadmap](docs/roadmap.md): phases, acceptance criteria and open decisions
- [AGENTS.md](AGENTS.md): rules for contributors and coding agents

## Scope

This project packages solvers. It has no API server, job queue, billing or solver selection, and it does not depend on any private repository.

## Licence

This repository's own code is licensed under [Apache-2.0](LICENSE). Each bundled solver keeps its own licence.
