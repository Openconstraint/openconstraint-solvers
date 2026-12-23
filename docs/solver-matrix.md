# Solver compatibility and licensing matrix

Status: research snapshot, 2026-12-22. Versions move; re-verify before relying on a row.

This is an engineering assessment, not legal advice.

**How to read the evidence labels**

| Label | Meaning |
|---|---|
| **[V]** | Verified on 2026-12-22 from the linked upstream source |
| **[T]** | Tested by us on 2026-12-22 (setup in [Test evidence](#test-evidence)) |
| **[A]** | Assumption or inference, not verified |
| **[O]** | Open question that needs a decision or an upstream answer |

## Summary

| Solver | Type | Licence | Decision |
|---|---|---|---|
| [OR-Tools CP-SAT](#included-by-default) | CP/SAT/LP hybrid | Apache-2.0 | Default |
| Gecode | CP | MIT | Default |
| Chuffed | LCG | MIT | Default |
| HiGHS | MIP | MIT | Default |
| COIN-OR CBC | MIP | EPL-2.0 (EPL-1.0 text also present) | Default |
| SCIP | MIP/CIP | Apache-2.0 | Default, with a minimal dependency set |
| Choco | CP, LCG | BSD-3-Clause | Default, with our own launcher |
| Yuck | Local search | MPL-2.0 | Default |
| Pumpkin | LCG | MIT OR Apache-2.0 | Default |
| Huub | LCG | MPL-2.0 | Default |
| [Picat SAT](#picat-sat) | SAT | Engine MPL-2.0; current front end has no licence | Default, **published only once the licence is clear** |
| [JaCoP](#deferred-jacop) | CP | AGPL-3.0 | Deferred |
| [Picat CP](#picat-sat) | CP | Same as the fallback front end | Not included: wrong result on a set model |
| [Mistral](#not-included) | CP | AGPL-3.0 | Not included: dormant, no releases |

The first ten permit commercial SaaS use and redistribution without a paid licence. So does the Picat engine.

## Included by default

### Pins

These are the latest stable releases on 2026-12-22 **[V]**.

| Component | Version | Commit | Commit date |
|---|---|---|---|
| [MiniZinc](https://github.com/MiniZinc/libminizinc/releases/tag/2.11.1) | 2.11.1 | `800ffdc5e8f2b2597ea6076f75d4da8050fff024` | 2026-12-14 |
| [OR-Tools](https://github.com/google/or-tools/releases/tag/v9.15) | 9.15 | `551ad10d94835c99e5e1e684500d3db398c0e345` | 2026-01-09 |
| [Gecode](https://github.com/Gecode/gecode/releases/tag/release-6.6.3) | 6.6.3 | `1d63fd206a069037c1297d6e76bd4d49e066f000` | 2026-12-13 |
| [Chuffed](https://github.com/chuffed/chuffed/tree/0.14.0) | 0.14.0 | `f698d5623bb0c2bcd497388ba966f0436d62caf4` | 2026-07-12 |
| [HiGHS](https://github.com/ERGO-Code/HiGHS/releases/tag/v1.16.1) | 1.16.1 | `ae2dc9ee986af5687dc9c0bf2759f3d5e8b558da` | 2026-12-02 |
| [CBC](https://github.com/coin-or/Cbc/releases/tag/releases%2F2.10.13) | 2.10.13 | `8e898d0a4ab7bb5b202c2ebbf3f2d2c0823c1e9d` | 2026-03-11 |
| [SCIP](https://github.com/scipopt/scip/releases/tag/v10.1.0) | 10.1.0 | `c8e5737a847219d2811f7dfbd7cc6aa5b96df684` | 2026-09-17 |
| [SoPlex](https://github.com/scipopt/soplex/releases/tag/v8.1.0) (for SCIP) | 8.1.0 | `a00610534e044f35aa298059eb963312336c4c9c` | 2026-09-13 |
| [Choco](https://github.com/chocoteam/choco-solver/releases/tag/v6.0.5) | 6.0.5 | `8cf28f880192435b21e93c99b50e8ff858afd97e` | 2026-12-18 |
| [Yuck](https://github.com/informarte/yuck/releases/tag/20260620) | 20260620 | See the note below | |
| [Pumpkin](https://github.com/ConSol-Lab/Pumpkin/tree/pumpkin-solver-v0.5.0) | 0.5.0 | `b2574d46f8d5b64665f289e7f94e542994a73750` | 2026-08-05 |
| [Huub](https://github.com/huub-solver/huub/releases/tag/huub-v100.1.0) | 100.1.0 | `3b8a437c9676b46366798bb3307754bf840902ac` | 2026-06-01 |
| [Picat](https://picat-lang.org/download.html) | 4.0#1 | `01e79c2a60215ff7a72ca78b43e00b4ef7ce6f3a` | 2026-11-30 |

Notes on the pins:

- **OR-Tools 10.0-rc.1** exists but is a [pre-release](https://github.com/google/or-tools/releases/tag/v10.0-rc.1) **[V]**, so it is not selected.
- **Yuck's tag has moved** **[V]**. The release assets date from 2026-06-20, but tag `20260620` now resolves to `aeef087cd8f64699663cb742fb560ebc47227202`, committed 2026-09-12. Building "the tag" would not reproduce the published binary. The last commit before the release is `4c26cdb15c` (2026-06-20 16:07 UTC). **[O]** Confirm with upstream which commit is intended.
- **Picat has no tags.** The commit above matches the release date. The official `picat40_1_src.tar.gz` (SHA-256 `85118248a0a91b320e5e9c6c8c9602d67ff46b16664986a319666352937c89bb`) differs from it in a few files **[T]**, so pin the archive and record the commit.
- CBC also needs Clp, Cgl, Osi and CoinUtils. Their pins are in [`components/cbc/component.toml`](../components/cbc/component.toml). On 2026-12-23 every tag used in Phase 1 still pointed at our pinned commit **[V]**.

### Licence and dependency detail

| Solver | Licence evidence | Bundled or linked third-party code | What we must do |
|---|---|---|---|
| MiniZinc | [MPL-2.0](https://github.com/MiniZinc/libminizinc/blob/2.11.1/LICENSE.txt) **[V]** | CBC is linked in. HiGHS and SCIP are loaded at run time **[V]** | Ship licence, say where to get source |
| CP-SAT | [Apache-2.0](https://github.com/google/or-tools/blob/v9.15/LICENSE) **[V]** | [abseil, protobuf, Eigen, RE2, zlib and others](https://github.com/google/or-tools/blob/v9.15/Dependencies.txt). GLPK is optional and [off by default](https://github.com/google/or-tools/blob/v9.15/CMakeLists.txt) **[V]** | Ship licences. Keep GLPK off: it is GPL **[A]** |
| Gecode | [MIT](https://github.com/Gecode/gecode/blob/release-6.6.3/LICENSE) **[V]** | Boost headers (BSL-1.0); [cp-profiler integration](#cp-profiler-integration) (MIT) **[V]**; MPFR optional; upstream's MiniZinc build [disables it](https://github.com/MiniZinc/minizinc-vendor/blob/main/recipes/gecode.sh) **[V]** | Ship licence, keep MPFR off |
| Chuffed | [MIT](https://github.com/chuffed/chuffed/blob/0.14.0/LICENSE) **[V]** | MiniSat (MIT text) and MurmurHash3 (public domain), with notices only in the source files; the [cp-profiler integration](#cp-profiler-integration) is left out **[V]** | Ship licence and our `NOTICE` |
| HiGHS | [MIT](https://github.com/ERGO-Code/HiGHS/blob/v1.16.1/LICENSE.txt) **[V]** | [Listed notices](https://github.com/ERGO-Code/HiGHS/blob/v1.16.1/THIRD_PARTY_NOTICES.md): pdqsort (Zlib) and [cuPDLP-C](https://github.com/ERGO-Code/HiGHS/blob/v1.16.1/highs/pdlp/cupdlp/LICENSE) (MIT) are compiled in. AMD, METIS and QDLDL only if HiPO is on (off by default) **[V]** | Ship licences and notices, keep HiPO off. The recipe fails if a symbol of theirs is in the library |
| CBC | [EPL-2.0 at the root](https://github.com/coin-or/Cbc/blob/releases/2.10.13/LICENSE), [EPL-1.0 in `Cbc/`](https://github.com/coin-or/Cbc/blob/releases/2.10.13/Cbc/LICENSE) **[V]** | Clp, Cgl, Osi, CoinUtils | Ship both texts and a source statement. `ocs` writes one, `SOURCE`, for every component. Our `NOTICE` says what we [changed](#cbc-time-limit) |
| SCIP | [Apache-2.0](https://github.com/scipopt/scip/blob/v10.1.0/LICENSE), as is [SoPlex](https://github.com/scipopt/soplex/blob/v8.1.0/LICENSE) and [PaPILO](https://github.com/scipopt/papilo/blob/v3.0.2/LICENSE) **[V]** | Upstream's prebuilt library links GMP, MPFR, Ipopt, TBB, OpenBLAS, METIS, libgfortran **[T]** | Build our own with only SoPlex at first |
| Choco | [BSD-3-Clause](https://github.com/chocoteam/choco-solver/blob/v6.0.5/LICENSE) **[V]** | [xcsp3-tools, ANTLR](https://github.com/chocoteam/choco-solver/blob/v6.0.5/parsers/pom.xml) **[V]**; their licences are not yet checked **[O]** | Ship licences |
| Yuck | [MPL-2.0](https://github.com/informarte/yuck/blob/master/LICENSE) **[V]** | 12 JARs; the archive ships ASL-2.0, EPL-1.0, MPL-2.0, Scala and scopt licence texts **[T]** | Ship licences and a source statement |
| Pumpkin | [MIT](https://github.com/ConSol-Lab/Pumpkin/blob/pumpkin-solver-v0.5.0/LICENSE-MIT) OR [Apache-2.0](https://github.com/ConSol-Lab/Pumpkin/blob/pumpkin-solver-v0.5.0/LICENSE-APACHE) **[V]** | Crates are all permissively licensed **[T]** | Generate crate notices |
| Huub | [MPL-2.0](https://github.com/huub-solver/huub/blob/huub-v100.1.0/LICENSE) **[V]** | Crates permissive or MPL-2.0; embeds CaDiCaL through `pindakaas-cadical` **[T]** | Generate crate notices, add CaDiCaL's |

Licence obligations that shape the design:

- **MPL-2.0** lets us ship binaries if recipients are told where to get the source ([FAQ Q8](https://www.mozilla.org/en-US/MPL/2.0/FAQ/)). Running it on a server is not distribution (same FAQ) **[V]**.
- **EPL-2.0** [section 3.1](https://www.eclipse.org/legal/epl-2.0/) requires source availability and a statement saying so. [Section 4](https://www.eclipse.org/legal/epl-2.0/) makes a commercial distributor indemnify other contributors for claims it causes **[V]**. Companies that embed CBC should read it.
- The official MiniZinc 2.11.1 Linux archive contains **no licence files** **[T]**. Ours must.

#### cp-profiler integration

Both Gecode and Chuffed contain a small socket client for the CP Profiler. Checked on 2026-12-23 at the pinned commits.

- **Gecode: clear.** The three files in [`gecode/search/cpprofiler`](https://github.com/Gecode/gecode/tree/release-6.6.3/gecode/search/cpprofiler) carry the MIT text and name their authors **[V]**.
- **Chuffed: left out.** The files in [`thirdparty/cp-profiler-integration`](https://github.com/chuffed/chuffed/tree/0.14.0/thirdparty/cp-profiler-integration) have no copyright or licence notice. They are copied from [`MiniZinc/cpp-integration`](https://github.com/MiniZinc/cpp-integration), which has no licence file **[V]**. Chuffed's own MIT licence may cover them **[A]**, but our rule is not to ship code without a licence. So we build with `-DCP_PROFILER=OFF` and remove `--cp-profiler` from `chuffed.msc`. The recipe fails if a trace of it is left **[T]**.
- **What users lose:** Chuffed cannot send its search tree to the CP Profiler. Gecode still can. Revisit when `cpp-integration` has a licence.

### Maintenance and integration

| Solver | Activity **[V]** | MiniZinc integration | Known issues to handle |
|---|---|---|---|
| CP-SAT | Pushed 2026-12-22; won Fixed, Free, Parallel and Open in the [2026 Challenge](https://www.minizinc.org/challenge/2026/results) | FlatZinc, in the official bundle | `-n` unsupported **[T]** |
| Gecode | 6.6.3 on 2026-12-14 | FlatZinc, in the official bundle (6.6.2) | None found |
| Chuffed | 0.14.0, July 2026 | FlatZinc, in the official bundle | No GitHub Releases, only tags |
| HiGHS | 1.16.1, December 2026 | Library loaded by MiniZinc | Overran a 5 s limit by about 3 s in one run of the official bundle. [Our build](#our-own-builds-phase-2) stopped within 0.7 s **[T]** |
| CBC | 2.10.13, March 2026 | Linked into MiniZinc | Overran a 5 s limit by about 4 s in 3 of 3 runs **[T]**. Could answer "unsatisfiable" when it ran out of time, which [we patch](#cbc-time-limit) **[T]** |
| SCIP | 10.1.0, September 2026 | Library loaded by MiniZinc, **not** in the official bundle | Its archive carries another `libhighs.so.1`, which replaced ours **[T]** |
| Choco | 6.0.5, December 2026; Challenge medals in Fixed and Parallel | FlatZinc, upstream `.msc` | See [launcher findings](#choco-launcher) **[T]** |
| Yuck | June 2026 release; bronze in Local Search | FlatZinc, upstream `.msc` | Never proves optimality or infeasibility **[T]** |
| Pumpkin | 0.5.0, August 2026; silver in Fixed | FlatZinc, upstream `.msc` | `-n` and float variables unsupported. `.msc` has trailing commas, so it is not strict JSON; MiniZinc still reads it **[T]** |
| Huub | 100.1.0, June 2026 | FlatZinc, `.msc` generated by `cargo xtask` | `-n` unsupported **[T]** |

### CBC time limit

CBC 2.10.13 can call a satisfiable model unsatisfiable when its time limit ends pre-processing. Checked on 2026-12-23.

- **How we found it:** `test_time_limit[cbc]` failed in a [CI run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51339457319), after it had passed in earlier runs. The 14-mark Golomb model has solutions, but CBC said `UNSATISFIABLE` after 3 s **[T]**.
- **Cause:** pre-processing returns nothing both for an infeasible model and when it runs out of time, and CBC takes both for infeasible **[V]** ([source](https://github.com/coin-or/Cbc/blob/8e898d0a4ab7bb5b202c2ebbf3f2d2c0823c1e9d/Cbc/src/CbcSolver.cpp#L4471)). CBC's own command line does the same, so MiniZinc is not involved **[T]**.
- **When:** only if the limit ends in one step, from about 0.37 to 0.43 s after CBC starts on this model on our desktop. A slower machine moves the step to later limits **[T]**.
- **Upstream:** fixed on `master` in [`f3ef9889`](https://github.com/coin-or/Cbc/commit/f3ef9889c8a040073e37097fed2572cd523571d3), but not in `stable/2.10` or any release **[V]**.
- **What we do:** backport that part of the fix, in [`components/cbc/patches/`](../components/cbc/patches/time-limit-is-not-infeasible.patch). The line that keeps a solution found earlier is from a later version of `master`, and no test of ours reaches it. Of 73 time limits around the step, 11 gave the wrong answer before and none after **[T]**. Remove the patch when a release has the fix.

## Picat SAT

Picat SAT took silver in Free and Parallel in the [2026 Challenge](https://www.minizinc.org/challenge/2026/results). The engine is ready to ship. The open point is the licence of its MiniZinc front end.

| Part | Licence | Status |
|---|---|---|
| [Picat engine](https://github.com/picat-lang/Picat/blob/main/LICENSE) 4.0#1 | "Free of charge, for any purposes, including commercial ones"; C sources MPL-2.0 **[V]** | Ready. Builds from source and passes our tests **[T]** |
| Bundled Kissat / Espresso / FANN | MIT / permissive with notice / LGPL-2.1-or-later **[V]** | Ready, with notices and source |
| Current front end, [`fzn_picat`](https://github.com/nfzhou/fzn_picat) commit `a4baee3bbac1fb59b25506b8ee63cbc941868724` | **No licence file** **[V]** | **Do not publish unless it gets one** |
| Older front end, inside the official `picat37_src.tar.gz` | Shipped in the same archive as Picat's licence **[V]** | Fallback |

**Plan**

1. When Phase 2 starts, check `fzn_picat` again. If it has a licence by then, ship it. It passed every test we ran. On 2026-12-22 no issue there mentioned the licence **[V]**.
2. Otherwise, ship the front end from the official Picat 3.7 source archive (SHA-256 `65b28cede94442d9b38cd8a9c5faf3d96c7dd81110398cb2825d3a5a7394ef41`) on the 4.0 engine.

**The fallback is weaker** **[T]**

- It needs a two-line output fix and a one-line MiniZinc library of our own.
- With those, it passes all integer and Boolean tests, including both "wrong UNSAT" models below.
- It fails on set variables with an error. Without our library it is worse: it answers "unsatisfiable" to a satisfiable model.
- It has fewer native global constraints, so expect it to be slower **[A]**.
- Picat's licence names only the C files as MPL. We read its general "for any purposes" grant as covering the bundled `.pi` files **[A]**. `fzn_parser.pi` has its own Cisco-style MPL 1.1 header.

**Picat CP** has a front end in the same 3.7 archive and on [Picat's site](https://picat-lang.org/projects.html). With the same fixes it reported all solutions found after 1 of 3 on a set model **[T]**. It stays out until that is understood.

**Correctness.** Two "wrong UNSAT" reports are still open ([#4](https://github.com/nfzhou/fzn_picat/issues/4), [#6](https://github.com/nfzhou/fzn_picat/issues/6)). Both models gave correct answers with the current front end and engine **[T]**. Keep both as regression tests.

## Deferred: JaCoP

The maintainer chose to leave JaCoP out for now. These findings are kept for later:

- Licence: [AGPL-3.0](https://github.com/radsz/jacop/blob/4.10.0/LICENSE.md), also on the 5.0 branch **[V]**. It permits commercial SaaS use and redistribution. [Section 13](https://spdx.org/licenses/AGPL-3.0-only.html) requires offering source to network users **if you modify the program** **[V]**. Many organisations ban AGPL outright **[A]**.
- JaCoP 4.10.0 (2023-11-18) fails to flatten every test model on MiniZinc 2.11.1, because its library passes 2-D arrays to FlatZinc builtins **[T]**.
- The fix is upstream but unreleased. Commit `f5444652f1d8a9eed4164171a9a9cd59e4a49cfa` (2023-12-03) includes it, and the 4.10.0 JAR with that commit's library passed our tests **[T]**.
- JaCoP 5.0 is in active development and targets Java 25 **[V]**.

## Not included

| Solver | Reason | Revisit when |
|---|---|---|
| [Mistral 2.0](https://github.com/ehebrard/Mistral-2.0) | AGPL-3.0, last push 2024-02-22, no releases or tags **[V]** | Development resumes |
| [Atlantis](https://github.com/astra-uu-se/atlantis) | No licence file, no releases **[V]** | It gets a licence |
| [Crusher](https://github.com/siegelzero/crusher) | No licence file **[V]** | It gets a licence |
| [Geas](https://github.com/gkgange/geas) | No licence file, last push 2023-09-06 **[V]** | It gets a licence |
| [Glasgow Constraint Solver](https://github.com/ciaranm/glasgow-constraint-solver) | MIT/Apache and active, but only event tags such as `CP2026` **[V]** | Versioned releases. Strong candidate |
| [Sabori CSP](https://github.com/tofjw/sabori_csp) | MIT, but only Challenge snapshot tags **[V]** | Versioned releases |
| [NuCS](https://github.com/yangeorget/nucs) | MIT and active, but needs Python, NumPy, Numba and LLVM **[V]** | There is demand that justifies the size |
| [Aries](https://github.com/plaans/aries) | MIT/Apache; its FlatZinc interface is marked experimental **[V]** | Interface is stable |
| [Zelen](https://github.com/radevgit/zelen) | MIT, last push 2025-11-19 **[V]**; not tested | It appears in the Challenge |
| [flatzingo](https://github.com/potassco/flatzingo) | MIT, last push 2024-10-15; needs a three-tool chain **[V]** | Development resumes |
| OscaR-CBLS | LGPL; the MiniZinc backend snapshot dates from 2021 **[V]** | Unlikely |
| [Concrete](https://github.com/concrete-cp/concrete) | LGPL-2.1, last release 2019 **[V]** | Unlikely |
| [Turbo](https://github.com/ptal/turbo) | Apache-2.0, needs an NVIDIA GPU **[V]** | A GPU variant is wanted |
| [Parasol](https://github.com/Portfolio-Solver-Platform/parasol), [sunny-cp](https://github.com/CP-Unibo/sunny-cp) | Portfolio runners over other solvers, not solvers **[V]** | Solver selection becomes a goal |
| CPLEX, CP Optimizer, Gurobi, Xpress, SICStus | Commercial **[A]** | Never. MiniZinc can still load a user's own copy |
| QiuQi, CUFE, MiniFolio, Thornbill | Challenge entries; no redistributable release found, licences not investigated **[O]** | A public release appears |

## Test evidence

Setup: Linux x86-64, official MiniZinc 2.11.1 bundle (Gecode 6.6.2, Chuffed 0.14.0, CP-SAT 9.15, HiGHS 1.16.1, CBC 2.10.13). Added: the upstream SCIP 10.1.0 binary, Choco 6.0.5, Yuck 20260620, JaCoP 4.10.0 with the later library, and Picat 4.0#1, plus Pumpkin 0.5.0 and Huub 100.1.0 built from source. Runs used `--json-stream`, except JaCoP's satisfy, optimum and UNSAT runs, which used plain output. These are single small models, so they show integration works, not that a solver is correct or fast in general.

| Solver | Satisfy | Optimum proved | UNSAT proved | `-a` (15 expected) | `-n 2` | Float variables | Set variables |
|---|---|---|---|---|---|---|---|
| Gecode | Yes | Yes | Yes | 15, complete | 2 | Solution, no proof in 6 s | Yes |
| Chuffed | Yes | Yes | Yes | 15, complete | 2 | No | Yes |
| CP-SAT | Yes | Yes | Yes | 15, complete | Rejected | No | Yes |
| HiGHS | Yes | Yes | Yes | **1 only** | Rejected | Yes, proved | Yes |
| CBC | Yes | Yes | Yes | **1 only** | Rejected | Yes, proved | Yes |
| SCIP | Yes | Yes | Yes | **1 only** | Rejected | Yes, proved | Yes |
| Choco | Yes | Yes | Yes | 15, **no completion status** | 2 | No | Yes |
| Yuck | Yes | **Never** | **Never** | **1 only** | Rejected | No | Yes |
| Pumpkin | Yes | Yes | Yes | 15, complete | Rejected | No | Yes |
| Huub | Yes | Yes | Yes | 15, complete | Rejected | No | Yes |
| JaCoP | Yes | Yes | Yes | 15, complete | 2 | Solution, no proof in 6 s | Yes |
| Picat SAT | Yes | Yes | Yes | 15, complete | 2 | No | Yes |

"Set variables" may be handled by MiniZinc's own decomposition rather than natively by the solver.

### Our own builds, Phase 1

Tested on 2026-12-23 with MiniZinc 2.11.1, CBC 2.10.13, Gecode 6.6.3 and Chuffed 0.14.0, all built from source by `ocs`. The conformance tests gave the same results under Docker 29.10.2, under Podman 6.2.1 and from the unpacked archive **[T]**. They also pass on GitHub's runners with Docker 28.0.4 and Podman 4.9.3 **[T]**.

| Solver | Satisfy | Optimum proved | UNSAT proved | `-a` (15 expected) | `-n 2` | Float variables | Set variables |
|---|---|---|---|---|---|---|---|
| Gecode | Yes | Yes | Yes | 15, complete | 2 | Solution, no proof in 4 s | Yes |
| Chuffed | Yes | Yes | Yes | 15, complete | 2 | No, reports an error | Yes |
| CBC | Yes | Yes | Yes | **1 only** | Rejected | Yes, proved | Yes |

On an idle machine all three stopped within 0.1 s of a 3 s time limit. CBC needs its larger tolerance only when the machine is busy.

### Our own builds, Phase 2

Tested on 2026-12-23 in the same way, with MiniZinc 2.11.1 and HiGHS 1.16.1 built from source by `ocs`, under Docker 29.10.2, under Podman 6.2.1 and from the unpacked archive **[T]**. The same tests pass on [GitHub's runners](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51356753516) **[T]**.

| Solver | Satisfy | Optimum proved | UNSAT proved | `-a` (15 expected) | `-n 2` | Float variables | Set variables |
|---|---|---|---|---|---|---|---|
| HiGHS | Yes | Yes | Yes | **1 only** | Rejected | Yes, proved | Yes |

- **Time limit:** on the 14-mark Golomb model HiGHS stopped 0.6 s after a 3 s limit and 0.3 to 0.4 s after a 5 s limit, in 8 runs on the desktop, with one thread and with `-p 2` **[T]**.
- **Threads:** the time limit and `SIGTERM` are now tested with `-p 2` too. Gecode, Chuffed, CBC and HiGHS all accept the flag and leave no process behind **[T]**.
- **Library:** `minizinc` loads HiGHS from `lib/minizinc/highs/`, also when another `libhighs.so` is installed on the system **[T]**. See the [rules for the install tree](architecture.md#install-tree).

### Choco launcher

Choco's Java entry point works, but its command line does not match how MiniZinc calls solvers **[T]**:

1. `-a` takes an optional value. MiniZinc sends `-a model.fzn`, so the flag swallows the file name. The file must come first.
2. `-limit=[-1,...]` with `-a` throws `Invalid duration "-1"`. [Upstream's Python launcher](https://github.com/chocoteam/choco-solver/blob/v6.0.5/parsers/src/main/minizinc/fzn-choco.py) uses `-1` when no limit is given.
3. `-limit=[...,2sols]` returns one solution unless `-a` is also set.
4. Upstream's launcher needs Python and asks for `-Xms2G -Xmx8G`, which suits neither a small image nor a memory-limited container.

So we ship a small launcher of our own. These points are also worth reporting upstream.
