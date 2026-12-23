# AGENTS.md

Rules for coding agents and human contributors.

## Status

The maintainer approved [docs/architecture.md](docs/architecture.md) on 2026-12-22. There is no build system yet. Follow [docs/roadmap.md](docs/roadmap.md) one phase at a time. Plans are in `docs/superpowers/plans/`.

## Scope

This repository packages MiniZinc and free solvers. It must not contain:

- gateway, billing, database, queue or worker logic
- code, names, URLs or details from private repositories
- secrets, or anything needing a commercial solver licence

## Hard rules

1. **Pin everything.** Every source needs a version, a full commit and a SHA-256. Every image needs a digest. Never use `latest` or a bare tag as a build input: upstream tags do move.
2. **Check licences at the source.** Read the licence file at the pinned commit. Do not trust GitHub's label, a package index or another distribution. No licence file means we do not ship it.
3. **Do not add AGPL solvers.** JaCoP is deferred for this reason. Changing that is the maintainer's decision.
4. **Do not ship Oracle JDK or Oracle GraalVM.** Their licences forbid charging for products that bundle them.
5. **Stable releases only.** A commit pin needs a written reason in the manifest.
6. **Give each solver its own library directory.** Never copy a solver's libraries into a shared one.
7. **No Docker Hub pulls** in builds or tests.
8. **Both engines.** Every `Containerfile` must build and run with Docker and with Podman.
9. **Python is for development only.** It must not be in the runtime image or archive.
10. **English** for all repository content.

## Adding or updating a solver

1. Record the evidence in [docs/solver-matrix.md](docs/solver-matrix.md): licence, dependencies, activity, pin.
2. Run it through `minizinc --json-stream`, not only on its own command line. Most problems found so far were in how MiniZinc calls the solver.
3. Declare only capabilities that the tests confirm.
4. Test satisfaction, optimisation, infeasibility, all solutions, `-n`, a time limit, and leftover processes.
5. Check solutions independently. Agreement between two solvers is not proof.
6. Add a regression model for every upstream bug that affects us.
7. Test set and float models even when the solver does not claim to support them. An old Picat front end answered "unsatisfiable" to a satisfiable set model.

## Writing documentation

- Label claims in design documents: **[V]** verified with a link, **[T]** tested by us, **[A]** assumption, **[O]** open question.
- Do not turn an assumption into a fact without evidence.
- State the version and date for anything that can change.
- When a test contradicts a document, fix the document in the same change.

## Commands

None yet. The planned commands are in [docs/architecture.md](docs/architecture.md#developer-commands). Replace this section with working commands in Phase 1.

## Commits

- The default branch is `master`.
- Keep each commit to one solver or one concern.
- Do not commit build output, downloaded sources or binaries.
- Update pins, matrix and tests together.
