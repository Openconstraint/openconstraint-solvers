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
| [Pumpkin](#pumpkin) | LCG | MIT OR Apache-2.0 | Default |
| [Huub](#huub) | LCG | MPL-2.0 | Default, with patches |
| [Picat SAT](#picat-sat) | SAT | Engine MPL-2.0; front end under Picat's licence and CMPL-1.1 | Default, with patches |
| [Picat CP](#picat-cp) | CP | Engine MPL-2.0; front end under Picat's licence and CMPL-1.1 | Default, with patches |
| [JaCoP](#deferred-jacop) | CP | AGPL-3.0 | Deferred |
| [Mistral](#not-included) | CP | AGPL-3.0 | Not included: dormant, no releases |

The first ten permit commercial SaaS use and redistribution without a paid licence. So do the Picat engine and Picat CP, by Picat's licence file.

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
| [SCIP](https://github.com/scipopt/scip/releases/tag/v10.1.1) | 10.1.1 | `9d1779cff509027e29d9ae4f45b09bca1dfbee40` | 2026-12-22 |
| [SoPlex](https://github.com/scipopt/soplex/releases/tag/v8.1.1) (for SCIP) | 8.1.1 | `58d6837b3c8c5e1eb270ebba96022fe7d5c4b675` | 2026-12-22 |
| [PaPILO](https://github.com/scipopt/papilo/releases/tag/v3.0.3) (for SCIP) | 3.0.3 | `13dae973cb2689f5db9edaf7329b279d7591018c` | 2026-12-21 |
| [Boost](https://github.com/boostorg/boost/releases/tag/boost-1.93.0) headers (for SCIP) | 1.93.0 | `7b29ce9925907d4aa7c464f17207b49dd1c02d76` | 2026-12-09 |
| [Choco](https://github.com/chocoteam/choco-solver/releases/tag/v6.0.5) | 6.0.5 | `8cf28f880192435b21e93c99b50e8ff858afd97e` | 2026-12-18 |
| [Yuck](https://github.com/informarte/yuck/releases/tag/20260620) | 20260620 | See the note below | |
| [Pumpkin](https://github.com/ConSol-Lab/Pumpkin/tree/pumpkin-solver-v0.5.0) | 0.5.0 | `b2574d46f8d5b64665f289e7f94e542994a73750` | 2026-08-05 |
| [Rust](https://github.com/rust-lang/rust/releases/tag/1.100.1) (for Pumpkin and Huub) | 1.100.1 | `20ddd01716a87c0fcf06ae4752d85a4abc15bcdf` | 2026-11-25 |
| [fnv](https://github.com/servo/rust-fnv) (for Pumpkin) | 1.0.7, from its branch `main` | `4e55052a343a4372c191141f29a17ab829cf1dbc` | 2024-03-20 |
| [Huub](https://github.com/huub-solver/huub/releases/tag/huub-v100.1.0) | 100.1.0 | `3b8a437c9676b46366798bb3307754bf840902ac` | 2026-06-01 |
| [Picat](https://github.com/picat-lang/Picat/tree/05816b3ec203a025788d95fc58446cc975d32689) | 4.0#4, not a release | `05816b3ec203a025788d95fc58446cc975d32689` | 2026-12-24 |
| Picat 3.7 sources (for Picat CP) | 3.7 | `6f1c17bc658936c8a44c7586f81a66419e18cd77` | 2025-12-31 |

Notes on the pins:

- **OR-Tools 10.0-rc.1** exists but is a [pre-release](https://github.com/google/or-tools/releases/tag/v10.0-rc.1) **[V]**, so it is not selected.
- **Yuck's tag has moved** **[V]**. The release assets date from 2026-06-20, but tag `20260620` now resolves to `aeef087cd8f64699663cb742fb560ebc47227202`, committed 2026-09-12. Building "the tag" would not reproduce the published binary. The last commit before the release is `4c26cdb15c` (2026-06-20 16:07 UTC). **[O]** Confirm with upstream which commit is intended.
- **Picat 4.0#4 is not a release.** On 2026-12-25 the [website](https://picat-lang.org/download.html) offered 4.0#1, and the repository has no tags. The commit above is the latest of `main`, whose README says "Current version 4.0#4" **[V]**. We pin it because 4.0#1 [gives wrong solutions](#picat-sat-and-choices-from-negative-numbers) that we cannot correct. Go back to releases with the next one.
- **Picat 3.7** came out on 2024-08-26. The repository then held only a README **[V]**. The commit above is a later one, whose three files that we use are the same as in the archive, byte for byte **[T]**. The repository has not had them since 2026-10-24. The archives of 3.8, 3.9 and 4.0 do not have them either, so 3.7 is the last release with this front end **[V]**.
- **PaPILO must not go below 3.0.** It is Apache-2.0 [from 3.0.0 on](https://github.com/scipopt/papilo/blob/v3.0.0/LICENSE), and was [LGPL-3.0 before](https://github.com/scipopt/papilo/blob/v2.4.4/COPYING.LESSER) **[V]**.
- **OR-Tools** also needs Abseil, Protobuf, zlib and bzip2, all pinned in [`components/or-tools/sources.lock.toml`](../components/or-tools/sources.lock.toml). bzip2 is pinned to a commit of its branch `master`, because no release of it can be built with CMake. On 2026-12-25 the tags of the others still pointed at our pinned commits **[V]**.
- CBC also needs Clp, Cgl, Osi and CoinUtils. Their pins are in [`components/cbc/sources.lock.toml`](../components/cbc/sources.lock.toml). On 2026-12-23 every tag used in Phase 1 still pointed at our pinned commit **[V]**.

### Licence and dependency detail

| Solver | Licence evidence | Bundled or linked third-party code | What we must do |
|---|---|---|---|
| MiniZinc | [MPL-2.0](https://github.com/MiniZinc/libminizinc/blob/2.11.1/LICENSE.txt) **[V]** | CBC is linked in. HiGHS and SCIP are loaded at run time **[V]** | Ship licence, say where to get source |
| CP-SAT | [Apache-2.0](https://github.com/google/or-tools/blob/v9.15/LICENSE) **[V]** | [Abseil, Protobuf, zlib, bzip2, fast-hash and code from randutils](#or-tools-third-party-code) are compiled in **[T]**. GLPK is optional and [off by default](https://github.com/google/or-tools/blob/v9.15/CMakeLists.txt) **[V]** | Ship licences and our `NOTICE`. Keep GLPK off: it is GPL **[A]** |
| Gecode | [MIT](https://github.com/Gecode/gecode/blob/release-6.6.3/LICENSE) **[V]** | Boost headers (BSL-1.0); [cp-profiler integration](#cp-profiler-integration) (MIT) **[V]**; MPFR optional; upstream's MiniZinc build [disables it](https://github.com/MiniZinc/minizinc-vendor/blob/main/recipes/gecode.sh) **[V]** | Ship licence, keep MPFR off |
| Chuffed | [MIT](https://github.com/chuffed/chuffed/blob/0.14.0/LICENSE) **[V]** | MiniSat (MIT text) and MurmurHash3 (public domain), with notices only in the source files; the [cp-profiler integration](#cp-profiler-integration) is left out **[V]** | Ship licence and our `NOTICE`, which also says what we [changed](#chuffed-division) |
| HiGHS | [MIT](https://github.com/ERGO-Code/HiGHS/blob/v1.16.1/LICENSE.txt) **[V]** | [Listed notices](https://github.com/ERGO-Code/HiGHS/blob/v1.16.1/THIRD_PARTY_NOTICES.md): pdqsort (Zlib) and [cuPDLP-C](https://github.com/ERGO-Code/HiGHS/blob/v1.16.1/highs/pdlp/cupdlp/LICENSE) (MIT) are compiled in. AMD, METIS and QDLDL only if HiPO is on (off by default) **[V]** | Ship licences and notices, keep HiPO off. The recipe fails if a symbol of theirs is in the library |
| CBC | [EPL-2.0 at the root](https://github.com/coin-or/Cbc/blob/releases/2.10.13/LICENSE), [EPL-1.0 in `Cbc/`](https://github.com/coin-or/Cbc/blob/releases/2.10.13/Cbc/LICENSE) **[V]** | Clp, Cgl, Osi, CoinUtils | Ship both texts and a source statement. `ocs` writes one, `SOURCE`, for every component. Our `NOTICE` says what we [changed](#cbc-time-limit) |
| SCIP | [Apache-2.0](https://github.com/scipopt/scip/blob/v10.1.1/LICENSE), as is [SoPlex](https://github.com/scipopt/soplex/blob/v8.1.1/LICENSE) and [PaPILO](https://github.com/scipopt/papilo/blob/v3.0.3/LICENSE) **[V]** | [Nauty, dejavu, CppAD, TinyCThread, fmt, pdqsort and Boost headers](#scip-third-party-code) are compiled in **[T]**. Upstream's prebuilt library also links GMP, MPFR, Ipopt, TBB, OpenBLAS, METIS and libgfortran **[T]** | Ship licences and our `NOTICE`, and keep those libraries off |
| Choco | [BSD-3-Clause](https://github.com/chocoteam/choco-solver/blob/v6.0.5/LICENSE) **[V]** | [xcsp3-tools, ANTLR](https://github.com/chocoteam/choco-solver/blob/v6.0.5/parsers/pom.xml) **[V]**; their licences are not yet checked **[O]** | Ship licences |
| Yuck | [MPL-2.0](https://github.com/informarte/yuck/blob/master/LICENSE) **[V]** | 12 JARs; the archive ships ASL-2.0, EPL-1.0, MPL-2.0, Scala and scopt licence texts **[T]** | Ship licences and a source statement |
| Pumpkin | [MIT](https://github.com/ConSol-Lab/Pumpkin/blob/pumpkin-solver-v0.5.0/LICENSE-MIT) OR [Apache-2.0](https://github.com/ConSol-Lab/Pumpkin/blob/pumpkin-solver-v0.5.0/LICENSE-APACHE) **[V]** | The dependency tree has 75 crates from crates.io, some only for the build, and `fnv`. All are permissively licensed; `unicode-ident` also needs Unicode-3.0. The Rust standard library is linked too **[T]** | Ship the licences, the crate list and Rust's notices. `ocs` does |
| Huub | [MPL-2.0](https://github.com/huub-solver/huub/blob/huub-v100.1.0/LICENSE) **[V]** | `LINKED` lists 64 packages in the solver, Huub's own two included. All are permissively licensed or MPL-2.0. The SAT solver CaDiCaL (MIT) is compiled in through `pindakaas-cadical`. [Five crate versions have no licence text](#huubs-licence-exceptions) of their own. The Rust standard library is linked too **[T]** | Ship the licences, the crate list, Rust's notices, a source statement and our `NOTICE`, which also says what we [changed](#huub). `ocs` does |

Licence obligations that shape the design:

- **MPL-2.0** lets us ship binaries if recipients are told where to get the source ([FAQ Q8](https://www.mozilla.org/en-US/MPL/2.0/FAQ/)). Running it on a server is not distribution (same FAQ) **[V]**.
- **EPL-2.0** [section 3.1](https://www.eclipse.org/legal/epl-2.0/) requires source availability and a statement saying so. [Section 4](https://www.eclipse.org/legal/epl-2.0/) makes a commercial distributor indemnify other contributors for claims it causes **[V]**. Companies that embed CBC should read it.
- The official MiniZinc 2.11.1 Linux archive contains **no licence files** **[T]**. Ours must.

#### cp-profiler integration

Both Gecode and Chuffed contain a small socket client for the CP Profiler. Checked on 2026-12-23 at the pinned commits.

- **Gecode: clear.** The three files in [`gecode/search/cpprofiler`](https://github.com/Gecode/gecode/tree/release-6.6.3/gecode/search/cpprofiler) carry the MIT text and name their authors **[V]**.
- **Chuffed: left out.** The files in [`thirdparty/cp-profiler-integration`](https://github.com/chuffed/chuffed/tree/0.14.0/thirdparty/cp-profiler-integration) have no copyright or licence notice. They are copied from [`MiniZinc/cpp-integration`](https://github.com/MiniZinc/cpp-integration), which has no licence file **[V]**. Chuffed's own MIT licence may cover them **[A]**, but our rule is not to ship code without a licence. So we build with `-DCP_PROFILER=OFF` and remove `--cp-profiler` from `chuffed.msc`. The recipe fails if a trace of it is left **[T]**.
- **What users lose:** Chuffed cannot send its search tree to the CP Profiler. Gecode still can. Revisit when `cpp-integration` has a licence.

#### SCIP third-party code

Checked on 2026-12-23 in the pinned sources, and in the dependency files that the compiler wrote during our build. Those list every header that was read.

| Compiled in | Licence **[V]** | Used for |
|---|---|---|
| [SoPlex](https://github.com/scipopt/soplex/blob/v8.1.1/LICENSE) 8.1.1 | Apache-2.0 | Linear programs |
| [PaPILO](https://github.com/scipopt/papilo/blob/v3.0.3/LICENSE) 3.0.3 | Apache-2.0 | Presolving |
| [Boost](https://github.com/boostorg/boost/blob/boost-1.93.0/LICENSE_1_0.txt) 1.93.0, headers only | BSL-1.0 | PaPILO |
| [pdqsort](https://github.com/scipopt/papilo/blob/v3.0.3/src/papilo/external/pdqsort/license.txt) | Zlib | PaPILO |
| [fmt](https://github.com/scipopt/papilo/blob/v3.0.3/src/papilo/external/fmt/LICENSE.rst) | MIT | PaPILO and SoPlex |
| [Nauty](https://github.com/scipopt/scip/blob/v10.1.1/src/nauty/COPYRIGHT) 2.8.8 | Apache-2.0 | Symmetries |
| [dejavu](https://github.com/scipopt/scip/blob/v10.1.1/src/dejavu/LICENSE), which SCIP calls sassy | MIT | Symmetries |
| [CppAD](https://github.com/scipopt/scip/blob/v10.1.1/src/cppad/COPYING) | EPL-1.0 | Derivatives |
| [TinyCThread](https://github.com/scipopt/scip/blob/v10.1.1/src/tinycthread/COPYRIGHT) 1.2 | Zlib | Threads |

- **In the archives, but not compiled:** the AMPL reader, zstr, LUSOL, Catch2 and PaPILO's own hash map **[T]**. We do not list their licences.
- **PaPILO's hash map** does not compile with GCC 14, because it does not include `<limits>`. PaPILO's CMake files then use the one from the standard library without a warning. Upstream's binary has the original. Both took the same time within 2.5%, on 7 models with 9 seeds each **[T]**. The recipe switches it off, so that another compiler does not change this unseen.
- **MultinomialSeries.jl:** [`expr_sum.c`](https://github.com/scipopt/scip/blob/v10.1.1/src/scip/expr_sum.c) calculates multinomials in a way adapted from this [MIT project](https://github.com/m-j-w/MultinomialSeries.jl/blob/master/LICENSE.md), without its notice **[V]**. Our `NOTICE` has it.
- **GAOL:** one line of inline assembly in [`intervalarith.c`](https://github.com/scipopt/scip/blob/v10.1.1/src/scip/intervalarith.c), which negates a number, is "taken from GAOL". GAOL is under the [LGPL 2.0](https://github.com/goualard-f/GAOL/blob/master/COPYING.LIB) **[V]**. Section 5 of that licence does not restrict object files that use only inline functions of up to ten lines, so we ship it under SCIP's licence **[A]**.
- **Nauty's random numbers:** [`naurng.c`](https://github.com/scipopt/scip/blob/v10.1.1/src/nauty/naurng.c) is by George Marsaglia, who published it in a forum without a licence. Nauty's authors say so, and include it under their own **[V]**.

#### OR-Tools third-party code

Checked on 2026-12-25 in the pinned sources, in the linker's map of `fzn-cp-sat`, and in the dependency files that the compiler wrote during our build. Together they list every object in the program and every file that was read for it.

| Compiled in | Licence **[V]** | Used for |
|---|---|---|
| [Abseil](https://github.com/abseil/abseil-cpp/blob/20250814.1/LICENSE) 20250814.1 | Apache-2.0 | Basic data structures |
| [Protobuf](https://github.com/protocolbuffers/protobuf/blob/v33.1/LICENSE) 33.1 | BSD-3-Clause | Models and parameters |
| [utf8_range](https://github.com/protocolbuffers/protobuf/blob/v33.1/third_party/utf8_range/LICENSE), part of Protobuf | MIT | Checking text |
| [zlib](https://github.com/madler/zlib/blob/v1.3.1/LICENSE) 1.3.1 | Zlib | Compressed files |
| [bzip2](https://gitlab.com/bzip2/bzip2/-/blob/66c46b8c9436613fd81bc5d03f63a61933a4dcc3/COPYING), commit `66c46b8c` | bzip2-1.0.6 | Compressed files |
| [fast-hash](https://github.com/ztanml/fast-hash), copied into [`hash.cc`](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/base/hash.cc) | MIT | Hashing |
| Code after [randutils](https://gist.github.com/imneme/540829265469e673d045), in Abseil's [`seed_material.cc`](https://github.com/abseil/abseil-cpp/blob/20250814.1/absl/random/internal/seed_material.cc) | MIT | Random seeds |

- **Missing notices:** neither OR-Tools nor Abseil ships the notice of the last two **[V]**. Our `NOTICE` has them.
- **Left out:** RE2 and Eigen. OR-Tools' build asks for both, but the program needs neither **[T]**. Only parsers for other file formats use RE2, and only PDLP and MathOpt use Eigen. The recipe removes those parsers, switches the other two off, and puts empty targets in the place of both libraries. If a later version needs one of them, the build fails.
- **Other solvers** that OR-Tools can include, such as GLPK, HiGHS and SCIP, are all switched off.

### Maintenance and integration

| Solver | Activity **[V]** | MiniZinc integration | Known issues to handle |
|---|---|---|---|
| CP-SAT | Pushed 2026-12-22; won Fixed, Free, Parallel and Open in the [2026 Challenge](https://www.minizinc.org/challenge/2026/results) | FlatZinc, in the official bundle | `-n` unsupported. We patch [float variables](#cp-sat-and-float-variables), [`inverse`](#cp-sat-and-inverse) and [divisor domains](#cp-sat-and-division) **[T]** |
| Gecode | 6.6.3 on 2026-12-14 | FlatZinc, in the official bundle (6.6.2) | None found |
| Chuffed | 0.14.0, July 2026 | FlatZinc, in the official bundle | No GitHub Releases since 0.10.3 of 2018, only tags **[V]**. We patch [`div` and `mod` with negative numbers](#chuffed-division) and [conditional `all_different`](#chuffed-and-all_different-in-a-condition) **[T]** |
| HiGHS | 1.16.1, December 2026 | Library loaded by MiniZinc | Overran a 5 s limit by about 3 s in one run of the official bundle. [Our build](#our-own-builds-phase-2) stopped within 0.7 s **[T]** |
| CBC | 2.10.13, March 2026 | Linked into MiniZinc | Overran a 5 s limit by about 4 s in 3 of 3 runs **[T]**. Could answer "unsatisfiable" when it ran out of time, which [we patch](#cbc-time-limit) **[T]** |
| SCIP | 10.1.1, December 2026 | Library loaded by MiniZinc, **not** in the official bundle | Upstream's archive carries another `libhighs.so.1`, which replaced ours **[T]**. `-p` has [no effect](#our-own-builds-phase-2) **[T]** |
| Choco | 6.0.5, December 2026; Challenge medals in Fixed and Parallel | FlatZinc, upstream `.msc` | See [launcher findings](#choco-launcher) **[T]** |
| Yuck | June 2026 release; bronze in Local Search | FlatZinc, upstream `.msc` | Never proves optimality or infeasibility **[T]** |
| Pumpkin | 0.5.0, August 2026; silver in Fixed | FlatZinc, our own `.msc` | `-n` and float variables unsupported. Several [known issues](#pumpkins-known-issues), one of them a wrong answer of its own **[T]** |
| Huub | 100.1.0, June 2026; pushed 2026-12-14 | FlatZinc, `.msc` generated by `cargo xtask` | `-n` and float variables unsupported. We patch [wrong answers and crashes](#huub) in 15 places **[T]** |

### MiniZinc and conditions that it simplifies twice

MiniZinc 2.11.1 crashes on some models with a linear condition, whichever solver is chosen. Found on 2026-12-24, and patched in our build since the same day.

- **What went wrong:** "Memory violation detected (segmentation fault)", before the solver starts. An example is `b <-> (f * x + 2 * x = y)`, if `constraint f = 1` comes after it **[T]**.
- **When:** if MiniZinc rebuilds a linear condition and then simplifies it again, and its Boolean variable occurs nowhere else. This is not only so with a factor of 1: terms that cancel each other are enough. `-O0` avoids it. The model above did not crash with CBC, for which MiniZinc rewrites conditions differently **[T]**.
- **Cause:** the optimiser records where each variable occurs. [`rebuild_linear`](https://github.com/MiniZinc/libminizinc/blob/2.11.1/lib/flatten/flatten_linear.cpp) adds the annotation `defines_var(b)` without recording it, so `b` can have no entry. `VarOccurrences::remove` then follows a null pointer **[T]**. On 2026-12-24 `develop` had no fix yet **[V]**. We have not reported this upstream yet.
- **What we do:** [`variable-without-occurrences.patch`](../components/minizinc/patches/variable-without-occurrences.patch) takes a missing entry for "no occurrences", as other functions there do. Recording the annotation also stopped the crash, but then MiniZinc kept variables that it can leave out **[T]**.
- **Correctness:** the `unit_factor` model. On 2,000 small random models with conditions and variable factors, half with Gecode and half with Chuffed, our build gave the solutions that we calculated by brute force. MiniZinc without the patch crashed on 450 of them, and wrote exactly the same FlatZinc for the other 1,550 **[T]**.

Remove the patch when a release has a fix.

### MiniZinc and sums in the gap of a domain

MiniZinc 2.11.1 crashes on some models without a solution, whichever solver is chosen. Found on 2027-01-01, and patched in our build on 2027-01-02.

- **What went wrong:** "Memory violation detected (segmentation fault)", before the solver starts. An example is `x = y + 1` followed by `x + x >= 0`, with `x` in `{-1, 3}` and `y` in `0..1` **[T]**.
- **When:** if an equation defines a variable whose domain has a gap, all values of the other side lie in that gap, and a later constraint on the variable reads its domain. Without such a constraint, MiniZinc noticed the empty domain at the end and answered "unsatisfiable". We know of no wrong answer from this **[T]**.
- **Cause:** [`flatten_linexp_binop`](https://github.com/MiniZinc/libminizinc/blob/2.11.1/lib/flatten/flatten_linear.cpp) restricts the domain of `x` to the bounds of `y + 1`. `domainIntersects`, its check for a common value, compares only the smallest and largest values. So MiniZinc stored an empty domain, and `check_domain_constraints` then read the largest value of an empty list **[T]**. This is not the error of the section above, which is in the optimiser. On 2027-01-02 `develop` still had the same code **[V]**. We have not reported this upstream yet.
- **What we do:** [`bounds-in-a-gap.patch`](../components/minizinc/patches/bounds-in-a-gap.patch) calculates the new domain first, and reports that there is no solution if it is empty **[T]**.
- **Correctness:** the `voucher_price` model. Without the patch, `gap_unsat` crashed with all ten solver configurations, and now all give the right answer. We also compared 2,000 small random models of linear constraints over domains with gaps, 1,057 of them with a solution, on Gecode and Chuffed. Our build gave the solutions that we calculated by brute force. MiniZinc without the patch crashed on 3 of them, and wrote exactly the same FlatZinc for the other 1,997 **[T]**.

Remove the patch when a release has a fix.

### MiniZinc and intersections that never end

MiniZinc 2.11.1 can use up all memory while it calculates the intersection of constant sets, whichever solver is chosen. Found on 2026-12-24, and patched in our build since the same day.

- **What went wrong:** `array_intersect([{-1,1},{1},{1,2,3}])` never ends. MiniZinc calculates this itself, before the solver starts, and `--time-limit` does not stop it. One process reached 47 GiB before Linux stopped it **[T]**.
- **When:** if the first set has a gap, and another set has an interval that starts after the first set's current interval and continues past the last value found. The order of the sets matters: with `{1,2,3}` first, the same intersection is right **[T]**.
- **Models without `array_intersect`** can have it too. The library that replaces set variables by Booleans, [`nosets.mzn`](https://github.com/MiniZinc/libminizinc/blob/2.11.1/share/minizinc/std/nosets.mzn), uses it to choose a set by a variable index. We found it with such a model, which failed for Chuffed, CBC, HiGHS and SCIP, but not for Gecode **[T]**.
- **Cause:** the loop in [`b_array_intersect`](https://github.com/MiniZinc/libminizinc/blob/2.11.1/lib/builtins.cpp#L3176) never moves on to the next interval of the first set, so it can go back and add the same interval again **[T]**. Versions 2.6.4 and 2.8.7 have the same loop, and on 2026-12-24 so did `develop` **[V]**. We have not reported this upstream yet.
- **What we do:** [`intersection-that-never-ends.patch`](../components/minizinc/patches/intersection-that-never-ends.patch) skips the intervals of the first set that end before the next possible value.
- **Correctness:** the `free_days` model. We also compared a copy of the loop with brute force, on all pairs of sets in 0..7 and all triples in 0..5. Of these 327,680 inputs, 7,620 never ended before, and all are right now **[T]**.

Remove the patch when a release has a fix.

### MiniZinc and optional values, sets and floats

Our tests found nine errors in MiniZinc 2.11.1 on 2026-12-25. The 2026-12-26 review added `reused-condition`, `value-only-in-one-context` and `variable-defined-by-constraint`. We have not reported them upstream yet.

| Patch | What went wrong without it **[T]** | Cause **[T]** | Model |
|---|---|---|---|
| [`value-of-total-function`](../components/minizinc/patches/value-of-total-function.patch) | **Wrong answers.** `ok <-> x ~= y` accepted equal values with `ok = false`, and `not (x ~= y)` excluded nothing | The body of a Boolean function with the annotation `promise_total` was translated as if it were a constraint, also where the call was negated or in a condition. Functions in a model can have the annotation too. See [below](#functions-that-promise-to-be-total) for local variables in them | `optional_totals`, `parcel_price`, `parcel_quote`, `parcel_rate`, `unneeded_price` |
| [`value-only-in-one-context`](../components/minizinc/patches/value-only-in-one-context.patch) | **Wrong answers.** `c -> f(x)` followed by `f(x) -> d` accepted `x = 4` with `d = false` if the body of `f` is `x + (let { var 0..8: p; constraint p = abs(x) + 1; } in p) > 3` | MiniZinc calculates equal calls once. In a positive context, the constraints of the `let` hold only if the result is true, so a false result says nothing about `f(x)`. MiniZinc used it in other contexts all the same. Functions of integers with a `bool2int` inside had a similar error. See [below](#calls-that-are-used-again) | `crate_order`, `insured_parcel`, `reused_cost`, `reused_inverse`, `reused_pair`, `shared_choice` |
| [`reused-condition`](../components/minizinc/patches/reused-condition.patch) | **Wrong answers.** `p \/ not f(x)` followed by `f(x)` accepted `x = 4` if the body of `f` is `(x > 1) > (x > 3)` | MiniZinc calculates equal calls once. If a later use needs the result in another context, `cse_result_change_ctx` must correct its operands too, but it skipped those outside arrays. `value-of-total-function` made this error reachable for functions with `promise_total` too. See [below](#conditions-that-are-used-again) for our checks | `medium_parcel` |
| [`variable-defined-by-constraint`](../components/minizinc/patches/variable-defined-by-constraint.patch) | MiniZinc refused some `bool2int` forms and other uses of a `let` in negative or mixed contexts | A local scalar with a direct defining equality was treated as free. See [local variables defined by a constraint](#local-variables-defined-by-a-constraint) | `defined_price` |
| [`scip-order-of-rows`](../components/minizinc/patches/scip-order-of-rows.patch) | **Wrong answers** with SCIP: rows of Booleans in the wrong order, lost solutions and wrong optima | [`SCIPcreateConsBasicOrbisack`](https://github.com/scipopt/scip/blob/v10.1.0/src/scip/cons_orbisack.c) switches off the check of its constraint and its enforcement during the search, even for a constraint of the model. SCIP needs both: with only the check, it still gave wrong optima | `badge_grid`, `lamp_rows` |
| [`negated-exclusive-or`](../components/minizinc/patches/negated-exclusive-or.patch) | **Wrong answers.** `not (false xor p(x))` excluded nothing if `p` is a predicate with a body | MiniZinc rewrites it to `false <-> p(x)`, but kept the old context for the operands | `glove_pairs` |
| [`float-domain-with-gaps`](../components/minizinc/patches/float-domain-with-gaps.patch) | A crash if the domain of an optional float variable is a set with gaps | It used `var_dom`, which the library does not have for optional floats | `float_observations` |
| [`condition-decomposed-later`](../components/minizinc/patches/condition-decomposed-later.patch) | A crash with a filter such as `where occurs(x) /\ x in chosen`, for solvers without set variables | It evaluated a condition that it had yet to decompose | `filtered_items` |
| [`set-operation-on-absent-sets`](../components/minizinc/patches/set-operation-on-absent-sets.patch) | "invalid set literal type" for `union` or `symdiff` of two absent sets | The type of the elements is not known | `optional_groups` |
| [`reified-iffall`](../components/minizinc/patches/reified-iffall.patch) | MiniZinc refused `iffall` in a condition or with optional values | `xorall` has a reified form, but `iffall` did not | `optional_votes`, `light_parity` |
| [`linear-chain-alias`](../components/minizinc/patches/linear-chain-alias.patch) | **Wrong answers** with CBC, HiGHS, SCIP and Gecode with `-G linear`. They accepted an empty `t` with `card(t intersect s) = 2` and `card(t intersect t) = 0`. Replacing the second `intersect` with `union` gave the same error | When counting uses of a membership variable, the linear chain compressor followed an alias that the optimiser's occurrence records kept separate. It then removed a required inequality | `repeated_sets` |
| [`optional-branch`](../components/minizinc/patches/optional-branch.patch) | Gecode stopped with "undefined identifier y" for `if b then z = 1 else z = y endif` when only `y` was optional | MiniZinc treated the equality as a definition of `z`. It gave both branch values the type of `z`, losing the optional type of `y` | `optional_branch` |

**After both fixes**, we checked the Podman archive against brute force on 2026-12-25 **[T]**.

- On 400 random set models with repeated operands, Gecode with `-G linear -a` found exactly the expected solutions. CBC, HiGHS and SCIP each gave a valid solution for all 327 feasible models and rejected all 73 infeasible ones.
- Gecode, Chuffed and CP-SAT found exactly the expected solutions on 400 small conditionals with optional integers, Booleans and sets. Gecode also passed 40 float cases. We tried both orders of the equality, the absent value `<>` and two optional operands.

**Earlier checks** used random small models with optional values, sets, `~=`, `~!=`, `xorall`, `iffall` and functions of their own, on the Podman build. Chuffed and CP-SAT gave the solutions that we calculated by brute force on 880 of them, both Picat front ends on 480, and Gecode on 1,757 of 1,760. It refused the other three because of the optional branch error. CBC, HiGHS and SCIP gave a right answer on 558 of 560. The other two exposed the linear chain error. MiniZinc also wrote exactly the same FlatZinc as before for all 1,318 of its own test models, with Gecode and with Chuffed. These checks preceded `negated-exclusive-or`, `linear-chain-alias` and `optional-branch` **[T]**.

Remove each patch when a release has a fix.

#### Functions that promise to be total

A Boolean function with `promise_total` can have a local variable without a value inside an operator, such as `x > 0 /\ let { var 0..9: y; constraint y = x + 1; } in y > 3`. If the call is negated or in a condition:

- **Without the patch,** MiniZinc gave wrong answers for `/\`, `\/`, `->`, `forall`, `exists` and comparisons, but right ones for sums such as `x + (let ...) > 3` **[T]**.
- **The first version of our patch** refused all of these with "free variable in non-positive context", also the sums. A review found this on 2026-12-25 **[T]**.
- **The second version** used the promise, but only in `/\`, `\/`, `->` and `<-`. In every other form it took the constraints of the `let` for constraints of the model. So with the body `forall([x > 0, let ...])`, the call `not f(x)` lost every `x` for which `y` has no value. The same happened with `exists`, `clause`, `xorall`, comparisons of Booleans, `bool2int`, arrays and predicates. This document said that all forms were right. A review found that they were not on 2026-12-25 **[T]**.
- **Our build now** uses the promise where MiniZinc would refuse the variable. The constraints of the `let` hold unless the operands to its left decide the value: here only if `x > 0`. This works for `/\`, `\/`, `->`, `<-`, for `<`, `<=`, `>` and `>=` between Booleans, and for the elements of `forall`, `exists` and `clause`, also in a comprehension. `<->`, `xor`, `=`, `!=` and comparisons of numbers always need both sides, so there the constraints always hold.
- **Refused forms** still report "free variable in non-positive context" when the variable has no recognised definition and MiniZinc cannot tell which operands are needed. Examples in `unneeded_price` include `xorall`, `iffall`, `bool2int`, sums, counts, predicate arguments, array operations, tuple fields and branches of `if`. Where the local variable is determined by an expression, use a [direct defining equality](#local-variables-defined-by-a-constraint), not an initializer. For a genuinely free variable, move the `let` into a supported guarded form where its constraints are needed **[T]**.
- **Local variables in a function that the body calls:** the third version refused all of them unless that function promises to be total itself, although MiniZinc without the patch is right for sums such as `x + price(x) > 3`. Functions of the library were affected too: `product` with three or more factors, `inverse` and `writes_seq`. A review found this on 2026-12-26. Now a function whose result is not a Boolean keeps the promise if no operand between the body and the call is a Boolean, because the value then needs the call in any case **[T]**.
- **Calls inside a Boolean operand** can now use a direct definition such as `constraint price = x + 1`. A called function with a local constrained by `price - x = 1` can still be refused. Writing that constraint as `price = x + 1` avoids the refusal. A function that satisfies the totality promise for every argument can declare `promise_total` **[T]**.
- **Negation inside the body** can still cause the refusal for a local with no recognised definition. Examples include a negated `let` in a posted call and `not ((let ...) -> x > 0)` in a negated call. Upstream MiniZinc can accept the latter and give wrong answers **[T]**.
- **Limit:** if a function breaks its promise, so that nothing to the left of the `let` excludes an `x` without a `y`, that `x` is lost. So the order matters: `(let ...) /\ x > 0` and `(let ...) >= (x > 0)` lose it, `x > 0 /\ let ...` does not **[T]**.
- **Unneeded variables:** where the constraints of the `let` do not have to hold, its variable gets one fixed value. Otherwise CP-SAT, which goes through the values of all variables with `-a`, printed 27,704 solutions for the 8 of `parcel_price/refund` **[T]**.
- **Required calls** in MiniZinc 2.11.1 are covered by `parcel_rate` (2026-12-26). In `charged -> by_volume(weight)`, the partial products keep their bounds even when the charge is optional. HiGHS, CBC and SCIP can then solve the model and CP-SAT finds all seven solutions. Recursive calls use the original local declaration at each level. The promise also reaches a call that produces a tuple for field access or an optional integer for `deopt`. CP-SAT finds all four solutions in each of these three cases **[T]**.
- **Other checks** cover the guarded forms in `parcel_price`, the calls in `parcel_quote`, the refusals in `unneeded_price` and the [direct definitions](#local-variables-defined-by-a-constraint) in `defined_price` **[T]**.
- **Called once only:** the checks here and below did not show that a function called twice could give wrong answers. We corrected that on 2026-12-26: see [below](#calls-that-are-used-again).
- **Errors of MiniZinc itself** that look similar, in 2.11.1 without our patches too. We have not patched or reported them **[T]**:
  - `not exists([a, forall([b, c])])` in a function, with the call negated, accepts values that it must exclude. MiniZinc turns a negated `exists` into `forall`, but keeps the old context for the elements.
  - `h <-> not forall(array1d(0..1, [a, b]))` excludes nothing.

#### Conditions that are used again

We checked `reused-condition` on 2026-12-26 with small random models, compared with brute force. Each uses a Boolean function or expression one to three times: posted, negated or in a condition **[T]**.

- **Comparisons and logical operators,** on Gecode: 19 of 3,000 models had wrong answers before the patch, and none after the change for operands outside arrays. MiniZinc without any of our patches was wrong for 10 of the 1,000 with an ordinary function.
- **Also with sums, `bool2int`, `forall`, `exists` and `clause`,** on Gecode, Chuffed and CP-SAT: together with `value-only-in-one-context`, 2,499 of 2,500 models were right. The other one has the error with a negated `exists` that is described above.
- **No side effects:** for all 1,688 combinations of test instance and solver (Gecode, Chuffed, CP-SAT and HiGHS), MiniZinc wrote the same FlatZinc, or gave the same error, as before the patch.
- **Operands inside `bool2int`,** as in `bool2int(x > 1) > bool2int(x > 3)`, had the same error. The first version of `reused-condition` corrected them too, but `value-only-in-one-context` does so without it. We removed that part, because on 17,100 models with many `bool2int` it changed the FlatZinc of 135 and the solutions of none.
- **Not patched yet:** a local `var bool` with a value, as in `let { var bool: b = (x > 1) > (x > 3); } in b`. `p \/ not f(x)` followed by `f(x)` still accepts `x = 4`, in 2.11.1 without our patches too. MiniZinc translates such a definition later, and `cse_result_change_ctx` does not tell it about the new context. Of 1,000 random models of this form on Gecode, at least 7 had wrong answers.

#### Calls that are used again

A review found on 2026-12-26 that a function with `promise_total` gave wrong answers if it was called in a positive context first, and negated or in a condition later. Without any patch, MiniZinc was right for sums in such functions, and wrong for functions without the promise. `value-only-in-one-context` corrects both **[T]**.

- **Our build now** calculates such a call once more if a later use needs its exact value, and uses that result from then on.
- **One value for both calculations.** The first version of the patch let a solver choose a free variable again for the second calculation. With `let { var 0..5: units } in 10 * units + 3 * bool2int(units > 2)` as the body of `cost`, `cost(1) >= 31` and `total = cost(1)` gave a lowest `total` of 0 in place of 33 on Gecode, Chuffed and CP-SAT. Now both results must be equal, and defined in the same cases. `reused_cost` checks this **[T]**.
- **After a use outside conditions,** the constraints of the `let` hold everywhere. The second calculation relies on that, so `cost(1) >= 31` followed by `cheap <-> cost(1) <= 40` is no longer refused **[T]**.
- **Operators with a body** pass the mark on when their result is used again inside another function. Without that, the function around them was reused where it was not valid, as in `crate_order` **[T]**.
- **Random models:** on 2026-12-26 we compared 1,178 small models with brute force, 492 on Gecode, 403 on Chuffed and 283 on CP-SAT. Each calls a function with a free variable two to four times. The first version got 14 wrong and refused 267. Our build got none wrong and refused 236. The models leave out functions that return arrays or floats, and calls directly inside `not`, see [below](#other-open-minizinc-errors) **[T]**.
- **Required arrays and tuples.** The first version of the patch rejected `inverse(x)[1] = 2` followed by `b <-> inverse(x)[2] = 3`. The first constraint already requires the inverse to be defined. MiniZinc now keeps that requirement when it takes an element or a field. On 2026-12-26 we checked both solutions of `reused_inverse` and the equality and inequality cases of `reused_pair` **[T]**.
- **Guarded access.** With `x = [3, 1, 2]`, changing the first constraint to `b -> inverse(x)[1] = 2` made `master` (`d4a9421`) accept `b = false` even though 2 is third. Our build still refuses this use and the form with the equivalence first. When the inverse must exist, define it once outside the condition and use that array in both constraints **[T]**.
- **Shared variables.** When a `let` only declares free variables and returns identifiers directly, alone or in a tuple or array, there is no conditional definition to enforce. Later calls reuse the same variables. On 2026-12-26 we checked `shared_choice` and MiniZinc 2.11.1's [`tuple_var_ite.mzn`](https://github.com/MiniZinc/libminizinc/blob/800ffdc5e8f2b2597ea6076f75d4da8050fff024/tests/spec/unit/types/tuple_var_ite.mzn). Moving the equivalence before the first positive use still gives a flattening error. So does a `let` that calculates with its variables, as in `let { var 0..5: p } in p + 1` or `in (p, p + 1)`, or that also declares a constant, if the first use is conditional: `c -> level(1) > 3` followed by `d <-> level(1) < 2`. `master` (`d4a9421`) solves these models correctly. Return `p` itself and add 1 outside the function, and declare the constant outside the `let` **[T]**.
- **Refused forms** still stop with "free variable in non-positive context" when a later use needs the exact result and a conditional constraint gives no recognised definition. `insured_parcel` form 6 exercises this with `price - w = 1`. Writing the constraint as `price = w + 1` lets MiniZinc compute its value in both contexts **[T]**.
- **Correctness** on our build of 2026-12-26 covers 560 single uses and 7,808 ordered pairs of uses across 24 forms on Gecode and CP-SAT. All matched brute force. A separate form using a user-defined tuple comparison still hits the internal error below **[T]**.
- **Earlier comparison:** for all 1,712 combinations of test instance and solver (Gecode, Chuffed, CP-SAT and HiGHS) except those of `insured_parcel`, MiniZinc wrote the same FlatZinc, or gave the same error, as before `value-only-in-one-context`.

#### Local variables defined by a constraint

MiniZinc 2.11.1 can refuse `let { var D: y; constraint y = e; } in f` in a negation, equivalence or `bool2int` because it treats `y` as free. [The patch](../components/minizinc/patches/variable-defined-by-constraint.patch) uses the equality as an initializer in those contexts, preserves the other constraints and allows an acyclic definition to depend on a later declaration. It accepts both `y = e` and `e = y`. A partial right-hand side such as `6 div x` still has to be defined when its value is used **[T]**.

- **Still refused** are locals without a recognised direct definition in those contexts, including `y - w = 1`, inequalities, equations buried inside conjunctions, cycles, and array, tuple or optional variables. For a non-optional scalar, write `constraint y = w + 1` in place of `constraint y - w = 1`. Do not use an initializer, `var D: y = e`, as a workaround: if `e` contains `bool2int`, it can turn the refusal into [wrong answers](#other-open-minizinc-errors). Move an equality out of a conjunction if it holds independently of the other conjuncts **[T]**.
- **Correction to the review** for the `bool2int` forms checked with Gecode. When the Boolean could affect the result, `master` got 57 of 95 cases wrong. It gave the expected results for 38 of those cases and for all 105 cases where the Boolean could not affect the result. The final package got all 200 cases right, including the 120 the branch previously refused **[T]**.
- **Regression checks** include both `defined_price` instances and 294 forms of direct definitions, each checked against brute force on Gecode, Chuffed and CP-SAT. Each solver got all 294 right. Across 1,772 compilations with Gecode, Chuffed, CP-SAT and HiGHS, 1,618 produced the same FlatZinc and output model as the build without the patch, and 146 produced the same error. The eight changes were the two `defined_price` instances newly accepted with all four solvers **[T]**.

#### Other open MiniZinc errors

Found on 2026-12-26 and reproduced with Gecode, Chuffed and CP-SAT using upstream MiniZinc 2.11.1 and our build of that day **[T]**.

| Model pattern | Observed result and cause |
|---|---|
| `(let { var 0..1: y = bool2int(x > 3); } in 1 - y) >= 1` with `x in 0..5` | Six solutions instead of four. The initializer takes the integer context of the whole `let` even though the body subtracts its value. With `constraint y = bool2int(x > 3)` instead, our build gives the right four. |
| `b -> 6 div x >= 1` together with `c <-> 6 div x >= 2` and `x in -3..4` | Fifteen solutions instead of twelve. In the reused definedness test, `x != 0` is enforced in one direction. For example, the model admits `x = 1, b = false, c = false`. |
| `b -> x + f(x) > 0` together with `c <-> x + x > 0`, where `f(x)` returns `x` subject to `x != 3` | Eight solutions with the wrong tuple at `x = 3`. It returns `(3, false, false)` in place of `(3, false, true)`. The reused expression carries the earlier operand's definedness. |
| `f(1)[1] >= 3` together with `f(1)[1] <= 2`, where `f` returns `[u, u]` for a free `var 0..3: u` | A solution instead of none, with and without `value-only-in-one-context`. MiniZinc does not keep the result of a function that returns an array literal, so each call chooses `u` again. |
| `a <-> f(1)` together with `d <-> not f(1)`, where `f` promises to be total and returns `u > 1` for a free `var 0..3: u` | Four solutions instead of two. MiniZinc does not look up a call directly inside `not`, so that call chooses `u` again. Without `value-of-total-function`, MiniZinc loses the solution with `a = false`. |
| A negated user-defined `<` on tuples | MiniZinc stops before the solver with the internal error "Operator not yet implemented". |

A separate run of 700 random local-definition models on Gecode matched brute force in 697 cases. Two models previously refused on the branch now return the same wrong answers as `master`. Another timed out after 25 seconds on `master`, the previous branch build and our build of 2026-12-26 **[T]**.

### MiniZinc and its library of global constraints

Our small models found four errors in the library of MiniZinc 2.11.1. We patched them on 2026-12-25. The [changes on `develop` since 2.11.1](https://github.com/MiniZinc/libminizinc/compare/800ffdc5e8f2b2597ea6076f75d4da8050fff024...2bd0d9f528d5ae6064915f5e684c44676bf796f9) on that date left the affected files unchanged **[V]**. We have not reported them upstream yet.

| Patch | What went wrong without it **[T]** | Cause **[T]** | Model |
|---|---|---|---|
| [`cumulative-zero-duration`](../components/minizinc/patches/cumulative-zero-duration.patch) | **Wrong answers.** A task with a duration of 0 consumed capacity, so MiniZinc lost solutions or gave wrong ones in a condition | When the time span exceeds 5000, the library checks capacity at the start of each task `j`. It added `r[j]` even when `d[j]` was 0. MiniZinc had [corrected](https://github.com/MiniZinc/libminizinc/issues/589) only the version without a condition and without optional tasks. The MIP library made the same mistake when the number of possible start times multiplied by the number of tasks exceeded 2000 | `kitchen_power`, `optional_power`, `late_orders` |
| [`lex-less-of-prefix`](../components/minizinc/patches/lex-less-of-prefix.patch) | **Wrong answers** with CBC, HiGHS and SCIP: `lex_less([1], [1, 0])` was false | The library for MIP solvers always asked for a place where the first array is less, even if it is a proper prefix of the second | `word_order`, `signal_order` |
| [`span-of-absent-tasks`](../components/minizinc/patches/span-of-absent-tasks.patch) | **Wrong answers.** In a condition, `span` and `alternative` were false if all tasks were absent. Outside conditions, MiniZinc stopped with an error if it knew in advance that they were | The reified `span` used `min` and `max`, which are undefined then. `fzn_span` uses `min_weak` and `max_weak`, but these have no bounds if no element can occur. `alternative` calls `span`, and needs no change of its own | `project_phase` |
| [`sum-set-in-condition`](../components/minizinc/patches/sum-set-in-condition.patch) | **Wrong answers.** In a condition, `sum_set` could use the wrong weights when values differed from their positions | The reified form checked whether the set contained `j` where it should have checked `values[j]` | `package_deal` |

On 2026-12-25 we ran all 41 instances of these models and [`power_budget`](#picat-sat-and-tasks-without-a-duration) on eight solver configurations with `--runxfail`. Before the fixes, 104 of 328 tests failed, including 33 already marked as expected failures. All 328 passed after the fixes. The 24 new instances cover the following cases **[T]**.

| Model | Failed on at least one original solver **[T]** | Passed before the fixes and guards against regressions **[T]** |
|---|---|---|
| `kitchen_power` | `sparse_inside` places a zero-duration task inside another. `sparse_overload` requires the capacity check to be false. | `idle_inside` checks the same overlap on a short timeline. `sparse_shared` still limits the combined load of running tasks. |
| `optional_power` | `sparse` and `sparse_inside` test both truth values. `sparse_inside_posted` and `sparse_shared` require sufficient capacity. `sparse_overload` requires an overload. | |
| `late_orders` | `idle` requires zero durations because each order alone exceeds capacity. | `shared` keeps feasible combinations and excludes excessive loads. `overload_unsat` fixes both durations to 1 and must remain infeasible. |
| `power_budget` | `idle_inside` exposes Picat SAT's rule for tasks of equal power when the budget is fixed after posting the constraint. | |
| `word_order`, `signal_order` | `signal_order/prefix` checks a proper Boolean prefix. | In `word_order`, `different_lengths` checks both truth values and `no_letters` checks the empty prefix. `equal_unsat` and `longer_unsat` rule out equality and a longer first word with the same prefix. |
| `project_phase` | `absent_posted` raised an empty-array error on all eight configurations. `one_day` tests both truth values and `not_covered` requires a false `span`. | |
| `package_deal` | `signed_items` uses negative and positive IDs. `wrong_total` requires a false `sum_set`. | `right_total` checks the posted constraint with signed IDs and their original weights. |

- **No change where it was right:** if no duration can be 0, MiniZinc writes the same FlatZinc for `cumulative` as before. We compared a model with optional and other tasks, in conditions and without **[T]**.
- **Correctness:** the models in the table, and 559 small random models with these constraints, alone, negated and in conditions. Our build gave the answers that we calculated by brute force, with three exceptions, none of which comes from the patches. Gecode got 15 models wrong, all because of its own `sum_set`, see below. CP-SAT did not finish one model in 30 s, because [`-a` can be slow](#cp-sat-and-its-flatzinc-front-end), and gave no wrong solution. CBC, HiGHS and SCIP refused 12 models, see the next point. Without the patches, on 239 of the models, Chuffed got 58 wrong, and CBC got 12 wrong and refused 7 **[T]**.
- **Not corrected:** for CBC, HiGHS and SCIP, MiniZinc stops with "needs finite upper bound for a big-M constraint" if a task in `span` or `alternative` is written as `<>`, has a variable duration, and another one can occur. It did so before the patches too **[T]**.
- **Gecode's own `sum_set`** is still wrong, also without our patches. MiniZinc uses it outside conditions. With `sum_set([-2, -1], [1, 2], c, t)` it loses every `c` with an element that is not in the list, and if the list is not in ascending order it can take the wrong weights **[T]**. We have not patched or reported this.

Remove each patch when a release has a fix.

### MiniZinc and all_disjoint in a condition

MiniZinc 2.11.1 refuses `all_disjoint` and `partition_set` in a condition with Gecode and CP-SAT. Found and patched on 2026-12-25.

- **What went wrong:** `b <-> partition_set(...)` stopped with "`fzn_disjoint` is used in a reified context but no reified version is available", unless the model included `disjoint.mzn` too **[T]**.
- **Cause:** the reified form of `all_disjoint` uses the one of `disjoint`, but its file [does not include it](https://github.com/MiniZinc/libminizinc/blob/2.11.1/share/minizinc/std/fzn_all_disjoint_reif.mzn) **[V]**. This matters only for solvers with their own `disjoint`. We have not reported this upstream yet.
- **What we do:** [`reified-all-disjoint.patch`](../components/minizinc/patches/reified-all-disjoint.patch) adds the line.
- **Correctness:** the `reified_sets` model. On 200 small random models each, Gecode and CP-SAT gave the answers that we calculated by brute force. For CP-SAT this includes our correction of `nvalue` **[T]**.

Remove the patch when a release has a fix.

### CBC time limit

CBC 2.10.13 can call a satisfiable model unsatisfiable when its time limit ends pre-processing. Checked on 2026-12-23.

- **How we found it:** `test_time_limit[cbc]` failed in a [CI run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51339457319), after it had passed in earlier runs. The 14-mark Golomb model has solutions, but CBC said `UNSATISFIABLE` after 3 s **[T]**.
- **Cause:** pre-processing returns nothing both for an infeasible model and when it runs out of time, and CBC takes both for infeasible **[V]** ([source](https://github.com/coin-or/Cbc/blob/8e898d0a4ab7bb5b202c2ebbf3f2d2c0823c1e9d/Cbc/src/CbcSolver.cpp#L4471)). CBC's own command line does the same, so MiniZinc is not involved **[T]**.
- **When:** only if the limit ends in one step, from about 0.37 to 0.43 s after CBC starts on this model on our desktop. A slower machine moves the step to later limits **[T]**.
- **Upstream:** fixed on `master` in [`f3ef9889`](https://github.com/coin-or/Cbc/commit/f3ef9889c8a040073e37097fed2572cd523571d3), but not in `stable/2.10` or any release **[V]**.
- **What we do:** backport that part of the fix, in [`components/cbc/patches/`](../components/cbc/patches/time-limit-is-not-infeasible.patch). The line that keeps a solution found earlier is from a later version of `master`, and no test of ours reaches it. Of 73 time limits around the step, 11 gave the wrong answer before and none after **[T]**. Remove the patch when a release has the fix.

### SCIP and cumulative

MiniZinc gives SCIP its own `cumulative` constraint if all durations, demands and the capacity are fixed. SCIP 10.1.1 gave wrong answers, errors and endless runs with it. Found on 2027-01-01, and patched the same day.

| Patch | What went wrong without it **[T]** | Cause | Model |
|---|---|---|---|
| [`scip-cumulative-before-zero`](../components/minizinc/patches/scip-cumulative-before-zero.patch) (MiniZinc) | **Wrong answers.** SCIP ignored every overload before time 0. It accepted three tasks at the same time where two fit, and proved a wrong optimum | SCIP's time axis [starts at 0](https://github.com/scipopt/scip/blob/v10.1.1/src/scip/cons_cumulative.c#L13716), and [MiniZinc](https://github.com/MiniZinc/libminizinc/blob/2.11.1/solvers/MIP/MIP_scip_wrap.cpp#L545) does not move it **[V]**. SCIP [refuses a negative start of the axis](https://github.com/scipopt/scip/blob/v10.1.1/src/scip/cons_cumulative.c#L13780) **[V]**, so the library now moves the tasks instead | `night_shifts`, `team_starts` |
| [`01-cumulative-no-dual-presolve`](../components/scip/patches/01-cumulative-no-dual-presolve.patch) (SCIP) | **Wrong optima**, also without any time before 0. An error, "the given key is already existing in table", if two tasks start at the same variable. An endless run on three or more tasks of which one needs more than the capacity | The patch turns SCIP's dual presolving of the constraint off. One of its steps [reads the objective of a variable that presolving replaced as 0](https://github.com/scipopt/scip/blob/v10.1.1/src/scip/cons_cumulative.c#L3805), and then fixes a task to any possible time. Another [adds a variable to a hash map twice](https://github.com/scipopt/scip/blob/v10.1.1/src/scip/cons_cumulative.c#L14355) **[V]**. We found neither the cause of the endless run nor that of two other wrong optima | `loading_dock`, `team_starts` |
| [`02-cumulative-time-table-position`](../components/scip/patches/02-cumulative-time-table-position.patch) (SCIP) | An endless run if a start is a multiple of another variable, as in `cumulative([c + c, d, c], ...)` | After it tightens a bound, the time table [moves its search position](https://github.com/scipopt/scip/blob/v10.1.1/src/scip/cons_cumulative.c#L4088) as if the bound had stopped where proposed **[V]**. The bound of a replaced variable can move further, and then it finds the same peak again without end | `follow_up` |

- **SCIP's time limit does not end these runs**, and neither does MiniZinc's `--time-limit` **[T]**.
- **Why SCIP's `cumulative` stays:** without it, MiniZinc would decompose the constraint, which avoids all of the above. On 24 random scheduling problems with two resources and a 60 s limit, the decomposition proved 11 optima against 13, took 89 s against 9 s on those that both proved, and found no solution for two of the largest **[T]**. Turning dual presolving off cost nothing on the same problems: 13 optima both ways, in 34 s against 36 s **[T]**.
- **Without a lower bound** for every start, there is nothing to move the tasks by. MiniZinc then decomposes the constraint, as it does for CBC and HiGHS, and stops with "arithmetic operation on infinite value". Before, SCIP gave starts of -10,000,000 that overload it **[T]**.
- **Not patched:** MiniZinc sets SCIP's gap limit to 1e-8, and SCIP can stop on it with a gap of 0, as after a restart. MiniZinc then prints the optimum without `==========`. One of 34,000 random `cumulative` models did so; none got a wrong solution or a wrong optimum, or ran without end **[T]**.
- **Upstream:** SCIP's `master` and MiniZinc's `develop` still had the same code on 2027-01-01 **[V]**. We have not reported these yet.

### Chuffed division

Chuffed 0.14.0 gives wrong answers for `div` and `mod` when the quotient is negative. Found on 2026-12-23, and patched in our build since 2026-12-24.

- **What went wrong:** it rounds the quotient down, and MiniZinc rounds towards zero. So it said that `-5 div 3` is -2 instead of -1. For `x` from -7 to -5 it found only `x = -6` for `r = x mod 3`, and said that this is the only solution. With `x != -6` added, it said `UNSATISFIABLE` **[T]**.
- **Two errors in the same function**, `int_div` in [`arithmetic.cpp`](https://github.com/chuffed/chuffed/blob/0.14.0/chuffed/primitives/arithmetic.cpp), stopped the solver without an answer **[T]**:
  - "Cannot handle non-sign-fixed vars", if a variable could be both positive and negative ([#125](https://github.com/chuffed/chuffed/issues/125)).
  - "Cannot handle this case", if `x` and `y` had opposite signs and the quotient could be 0 but not negative ([#190](https://github.com/chuffed/chuffed/issues/190)).
- **Upstream:** both issues are open, and neither mentions the wrong answers. The branch `develop` still had the same code on 2026-12-24 **[V]**. We have not reported the wrong answers yet.
- **What we do:** two patches in [`components/chuffed/patches/`](../components/chuffed/patches):

  | Patch | What it changes |
  |---|---|
  | `01-round-division-towards-zero` | Rounds negative quotients towards zero, and accepts a quotient of 0. Also excludes 0 from the divisor: FlatZinc that allows it crashed `fzn-chuffed`. MiniZinc excludes it itself **[T]** |
  | `02-non-sign-fixed-division` | Adds a propagator, `DivideAll`, for variables without a fixed sign |

- **Correctness:** `test_zero_divisor` checks FlatZinc in which only 0 is left for the divisor. `test_all_solutions` runs the division models, each with fixed and with free search, and passes under Docker, under Podman and from the archive. On 21,050 small random models our build gave the answers that we calculated by brute force, 3,050 of them through MiniZinc and the others as FlatZinc. They cover all solutions, optima and intermediate solutions, and values up to 400 million. Of 200 FlatZinc models with fixed signs, the unpatched build got 73 wrong, and stopped with an error or crashed on 37 more **[T]**.
- **Limit:** `DivideAll` only narrows the smallest and largest values of the variables, and does little while the divisor can still be both positive and negative. Such models may be slow **[A]**.

Remove the patches when a release has a fix.

### Chuffed and negative values

Chuffed 0.14.0 accepts wrong solutions of `table` and `inverse` when a variable can be negative. Found and patched on 2026-12-24.

- **What went wrong:** for two knight moves on a 3 by 3 board it gave 33 paths instead of 16. If the indexes of the arrays were negative, `inverse` had no effect: 216 solutions instead of 6 for three elements **[T]**.
- **Cause:** since [`ba3ca7c1`](https://github.com/chuffed/chuffed/commit/ba3ca7c165) of 2024, loops count with `unsigned int`. Adding a negative number to such a counter gives a large positive one, so Chuffed took the value for one outside the domain, and dropped the clause. MiniZinc 2.9.7's Chuffed 0.13.2 gives the right 16 paths **[T]**. The branch `develop` had the same `table.cpp` on 2026-12-24 **[V]**. We have not reported this upstream yet.
- **What we do:** [`03-negative-offsets.patch`](../components/chuffed/patches/03-negative-offsets.patch). It also corrects the same mistake in the element constraint, where MiniZinc hides it **[T]**.
- **Correctness:** the `knight_moves` and `first_index` models. On 869 small random models with `table`, `inverse` and arrays with negative indexes it gave the answers that we calculated by brute force. The build without the patch got 329 wrong **[T]**.

Remove the patch when a release has a fix.

### Chuffed and powers

Chuffed 0.14.0 gives wrong answers for `pow` with a variable exponent. Found and patched on 2026-12-25.

- **What went wrong:** for a base and an exponent from 1 to 3 it lost `3 ^ 1 = 3`. For the base 5, exponents from 1 to 3 and a value up to 30 it said `UNSATISFIABLE`, although there are two solutions **[T]**. As FlatZinc it also accepted `2 ^ 64 = 5`. MiniZinc itself refuses powers that do not fit in 64 bits **[T]**.
- **Cause:** [`PowerPos::propagate_y`](https://github.com/chuffed/chuffed/blob/0.14.0/chuffed/primitives/arithmetic.cpp#L237) calculates an upper bound for the exponent, but sets it on the base **[V]**.
- **A crash in the same propagator:** `propagate_z` can set a lower bound for the value that does not fit in an `int`. If the value has a range of more than 1000, Chuffed then crashes, for instance for `10000..10001` to the power of `1..3` with a value near 100 million. The wrong bound hid this model's crash behind `UNSATISFIABLE`, but others crashed without the patch too **[T]**.
- **Upstream:** the branch `develop` was at the commit of 0.14.0 on 2026-12-25, and we found no issue about this **[V]**. We have not reported it yet.
- **What we do:** [`04-power-bounds.patch`](../components/chuffed/patches/04-power-bounds.patch) sets the bound on the exponent, and limits the bound of the value to one more than its maximum. [`08-int-pow-signs.patch`](../components/chuffed/patches/08-int-pow-signs.patch) lets `int_pow` take a negative base and an exponent of 0 or less, which stopped the solver with an error: the library takes the power of the absolute value, and adds the sign.
- **Correctness:** the `powers/positive` and `chuffed_powers` instances. Without the patch, `positive`, `fixed_base`, `tight_value` and `wide_value` fail. With only the bound of the exponent corrected, `wide_value` still crashes. On 3,500 small random FlatZinc models and 300 MiniZinc models, each with fixed and with free search, our build gave the answers that we calculated by brute force. They cover all solutions and optima, and exponents up to 20 million. Of 1,000 such FlatZinc runs, the unpatched build got 178 wrong and crashed in 52 **[T]**. For the signs: `powers/signed`, and on 2026-12-27, 3,000 small random MiniZinc models with bases from -6 to 6 and exponents from -3 to 6, and 1,500 with the power inside a condition, on all of which our build gave the solutions that we calculated by brute force **[T]**.
- **Limits:** a loop counts up to the exponent, so exponents near 500 million need up to about a second **[T]**.
- **Fixed exponents** do not use this propagator: MiniZinc turns them into multiplications **[T]**.

Remove the patches when a release has a fix.

### Chuffed and value choices

Chuffed 0.14.0 stopped with an error at `indomain_middle` and `indomain_random`, although a search annotation is only advice. Found and patched on 2026-12-25. With [`05-value-choice-is-a-hint.patch`](../components/chuffed/patches/05-value-choice-is-a-hint.patch) it ignores them with a warning, as it does with others that it does not know. The `search_strategy` model covers them **[T]**.

Remove the patch when a release has a fix.

### Chuffed and minimum spanning trees

Chuffed 0.14.0 crashes on every `chuffed_minimal_spanning_tree`. Found and patched on 2026-12-25.

- **Cause:** [`p_mst_new`](https://github.com/chuffed/chuffed/blob/0.14.0/chuffed/flatzinc/registry.cpp) reads the weights into the list of end nodes, so there are no weights **[T]**. With them, it accepted trees that are not minimal, and any larger cost, because the propagator only excludes trees that cost more than `K`. Its documentation says that the tree is minimal, and that `K` is its cost. We have not reported this upstream yet.
- **What we do:** [`06-minimum-spanning-tree.patch`](../components/chuffed/patches/06-minimum-spanning-tree.patch) sets `K` to the cost of a minimum spanning tree, and requires every node.
- **Limit:** a graph with a loop, or with two edges between the same nodes, stops with an error. The propagator finds an edge by its nodes, and lost solutions or crashed on such graphs **[T]**.
- **Correctness:** the `chuffed_tree` model has a triangle, equal and negative costs, a single node, and a graph in two parts. `test_chuffed_tree_refuses` checks the limit above. On 4,905 small random graphs, half with free search, it gave the trees that we calculated by brute force, or refused the graph **[T]**.

Remove the patch when a release has a fix.

### Chuffed and all_different in a condition

Chuffed 0.14.0 fails on `b -> all_different(x)`. Reproduced on 2026-12-26 with the MiniZinc from `master`. The [propagator](https://github.com/chuffed/chuffed/blob/f698d5623bb0c2bcd497388ba966f0436d62caf4/chuffed/globals/alldiff.cpp#L705) attached to `b` with position `-1` and overwrote its own number. Once that was corrected, the upper-bound filter could still force `b` false too early. Empty arrays, repeated variables and explanation writes with `--lazy off` also failed **[T]**.

[`07-implied-all-different.patch`](../components/chuffed/patches/07-implied-all-different.patch) repairs the attachment and the filter, handles the empty and repeated-variable cases, and writes explanations only when enabled. The final package matched brute force on 11,500 FlatZinc models, each with default options, free search, and lazy explanations off. Regression tests cover `separate_rooms`, `test_chuffed_without_explanations` and the 31 solutions of `parts_order/signed` **[T]**.

Remove the patch when a release has a fix.

### Gecode and link_set_to_booleans

Gecode 6.6.3 accepts wrong solutions of `link_set_to_booleans` when some elements of the set are known from the start. Found and patched on 2026-12-24.

- **What went wrong:** with `1 in s` and three Boolean variables it gave 6 solutions instead of 4. In two of them 1 was in the set, and `b[1]` was false **[T]**.
- **Cause:** the propagator only learns about changes to the set, and does not look at its elements when it starts **[V]** ([source](https://github.com/Gecode/gecode/blob/release-6.6.3/gecode/set/channel/bool.hpp)). Gecode 6.3.0 has the same error **[T]**, and so has the branch `main` of 2026-12-24 **[V]**. We have not reported this upstream yet.
- **What we do:** [`01-channel-set-to-booleans.patch`](../components/gecode/patches/01-channel-set-to-booleans.patch).
- **Correctness:** the `prize_tour` model. On 891 small random models, half of them with free search, it gave the answers that we calculated by brute force. The build without the patch got 53 wrong **[T]**.
- **Limit:** Gecode refuses `inverse`, `arg_max` and `arg_min` for arrays with negative indexes, with the error "Number out of limits" **[T]**.

Remove the patch when a release has a fix.

### Gecode and float conditions

Gecode 6.6.3 accepts wrong solutions of conditions such as `b <-> x <= c` for a float variable `x`. Found on 2026-12-25, and patched on 2026-12-26.

- **What went wrong:** if `b` is false, `x` must be greater than `c`, but Gecode also accepted `x = c`. `b <-> x < c` had the same error if `b` is true. It needs a search that decides `b` before `x`. Two equal numbers were "not increasing" (`float_trend/half_units`), and `arg_max` could take the second of two equal scores (`float_ranking/two_scores`). Conditions on two variables or a sum, such as `b <-> x <= y` and `b -> x + y < c`, were wrong too, and so was the optimum of a small model that minimises `x` **[T]**. `b <-> x = y`, and `x < y` outside a condition, were right **[T]**.
- **Cause:** [`ReLqFloat::propagate`](https://github.com/Gecode/gecode/blob/release-6.6.3/gecode/float/rel/lq-le.hpp#L278) and [`ReLeFloat::propagate`](https://github.com/Gecode/gecode/blob/release-6.6.3/gecode/float/rel/lq-le.hpp#L366) can only set the bound of `x` to `c`, which leaves `c` in the domain. They then removed themselves, so nothing excluded `c` later **[V]**. MiniZinc writes conditions on a sum, on a variable with a coefficient and on two variables as `float_lin_le_reif` or `float_lin_lt_reif` **[T]**, and Gecode compares a helper variable for the sum with `c` in these two propagators **[V]** ([source](https://github.com/Gecode/gecode/blob/release-6.6.3/gecode/float/linear/post.cpp)). A declared variable compared with a constant becomes `float_le_reif` or `float_lt_reif`, which uses another propagator without this error, except on two neighbouring floats, see below **[T]**. The branch `main` of 2026-12-18 has the same error **[V]**. We have not reported this upstream yet.
- **What we do:** [`02-strict-float-bounds.patch`](../components/gecode/patches/02-strict-float-bounds.patch) replaces the helper variable with a propagator that compares the terms themselves with `c`. It rounds every term down and adds the terms exactly. The sum counts as at most `c` if it is less than the float after `c`. A variable can end with two neighbouring floats, and `fzn-gecode` prints the one nearer to zero. So the propagator compares that one, and its bounds keep one float more if the printed value needs it. A sum that is equal to `c` on paper then mostly counts as equal to `c` despite rounding: it fails `x < c` and `x > c`, but not `x <= c` and `x >= c` (`price_alerts`). A positive term that is smaller than the gap between `c` and the next float cannot use that room: with such terms, the other terms must be less than `c`. So a small term beside large ones is not rounded away, and if the large ones reach `c`, it must be 0. Whether a sum counts as at most `c` depends only on its terms, and a smaller term never turns "yes" into "no". So the same rule shows which values of a term are impossible, the bounds need no fixed tolerance, and the solutions do not depend on the search order, with the one exception under the limits. No total is above the largest float when it is rounded down, so `sum <= c` is true from the start if `c` is that float. An earlier version called it false for a total equal to `c` (`gecode_large_loads/largest` and `lowest`). Another turned a large negative sum into `-inf` and lost a solution with the loads `[M, -M]`, where `M` is the largest float (`gecode_large_loads/opposite_loads`) **[T]**.
- **Why not a smaller change:** five simpler versions were wrong **[T]**. Two of them kept the helper variable. Its value is an interval, and Gecode takes it as final when the two bounds are neighbouring floats. Above 4.5e15 these are 1.0 or more apart, so the sum looked final while a term was still open.
  - A bound at `c` lost sums that are equal to `c` on paper (`price_alerts`).
  - A bound 1e-9 beyond `c` accepted `5e15*u + v <= 5e15` for `u = v = 1`, and proved a wrong optimum (`gecode_large_loads`). It also left room above 0.0 for `x` in `b <-> 2.0*x <= 0.0`. The search then halved `x` about 1,000 times, and 200 such conditions ran out of 512 MiB (`gecode_full_tanks`).
  - A version without that variable rounded the sum down after every step. It lost the 1.0 in `1e16 + 1.0 - 1e16`, so it accepted a total of 1.0 for the limit 0.5, which Gecode without a patch does not (`gecode_large_loads/cancelled`). It could also leave two neighbouring floats for `x`, such as 1.0 and the float below. Gecode takes that as final, so an integer equal to `x` could not correct it, and solutions were missing (`gecode_large_loads/one_float`).
  - A version without the rule for small terms avoided the halving by setting every open term to its lowest value once the others reached `c`. That removed values which its own check accepted, so solutions were lost only if the search decided the condition first (`gecode_large_loads/small_loads`). Rounding each small term up to the gap instead would be shorter, but it calls `(2^53 - 2) + 1 + 1` more than `2^53`.
  - A version compared the end of two neighbouring floats that makes the term smallest, which can be the end that is not printed. `b <-> 2.0*x < 2.0000000000000004` gave `b` = false for `x = 1.0`, and both values of `b` if the search decided `b` first (`gecode_neighbouring_floats`). In 5,280 runs close to `c`, 522 had a `b` that did not agree with the printed `x`.
- **Correctness:** the models above, `load_alarm` and `load_order`. All results are from 2026-12-26 and 2026-12-27 **[T]**:
  - On 46,000 random models with large and small weights, each solved under four search orders, all answers were those of the rule calculated in exact arithmetic. The version before the rule gave answers that depend on the search order for 523 of 6,000 such models.
  - On 4,000 small random models with conditions on floats in half units, our build gave the answers that we calculated by brute force, except for 155 that it refused because of the first limit below.
  - MiniZinc does not use the propagators for `b -> x <= c` and `b <- x <= c`, which the patch changes too. So we also gave 350,000 random models directly to Gecode, with all three forms and exact sums. In 200,000 of them, terms up to 1.2e18 cancel out. All answers were right. The version that rounded after every step got 2,713 of 20,000 such models wrong, and Gecode without a patch 4,701.
  - Gecode's own tests for linear constraints on floats pass (391 of 391).
  - For a variable with any value, such as `b <-> 2.0*x <= 0.6`, 5,280 runs close to `c` all gave a `b` that agrees with the printed `x`. Without the patch, 450 had an `x` just beside `c` that was wrong, and 171 more were wrong because `x` had to be above or below `c` and was not. We also solved 12,000 models on domains of a few neighbouring floats, under four search orders, each with and without recomputation. All printed solutions were right, and none that search can print was missing. Some were printed twice, which Gecode without the patch also does on such domains.
- **Speed:** a model with 6 conditions on 24 terms took 0.40 seconds instead of 1.07 without the patch, for about the same number of nodes (29,265 and 30,493) **[T]**. If a condition is false and the other terms already make `c`, a continuous term must be more than 0, and the float search halves its domain about 1,000 times to get there. Without the patch it does the same: 20 such conditions took 21,501 nodes with the patch and 21,521 without **[T]**.
- **Other solvers:** HiGHS, CBC and SCIP also count such a sum as equal to `c`. CP-SAT refuses the model **[T]**. For `gecode_large_loads`, CBC and SCIP return wrong answers and HiGHS refuses the model, so that model is only for Gecode **[T]**.
- **Limits:**
  - Gecode has no `!=` for a weighted sum of floats in a condition. `b <-> x + y != 1.0` stops with "Constraint float_lin_ne_reif not found". `b <-> (x + y < 1.0 \/ x + y > 1.0)` works, and so does `b <-> x != 1.0` for a plain variable **[T]**.
  - Decimals such as 0.1 are not exact in binary, so a sum that is equal to `c` on paper can still count as smaller or larger, mostly if some terms are negative. On 1,200 random models in tenths, 116 solutions were wrong and 121 right ones were missing, all with such a sum. Without the patch, there were 1,277 and 210 **[T]**.
  - A term or a total that is not a float itself is rounded, so `b <-> 9007199254740990.0*u + 3.0*v <= 9007199254740992.0` is true for `u = v = 1`, although the total is 1 too large. Without the patch, this solution is missing for both values of `b` **[T]**.
  - `x + y < c` outside a condition and `b <-> x + y = c` still use a helper variable. Above 4.5e15 they can lose solutions, with or without the patch: `5e15*u + v < 5e15 + 1` loses `u = 1` and `v = 0` **[T]**.
  - If two conditions use the same sum, MiniZinc makes a variable for it, and Gecode uses the other propagator. With `b <-> 0.1*u + 0.2*v <= 0.3` and `c <-> 0.1*u + 0.2*v > 0.3`, the solutions with `u = v = 1` are missing, with or without the patch **[T]**.
  - Outside a condition, `0.1*u + 0.2*v <= 0.3` and `0.1*u + 0.2*v > 0.3` are both "unsatisfiable" for `u = v = 1`, with or without the patch **[T]**.
  - Plain search never prints the float of a domain that is farthest from zero: it ends with two floats, and they stand for the other one. A condition can leave only the far float, and then it is printed. So the solutions with that float can depend on the search order, also without the patch **[T]**.
  - A plain condition such as `b <-> x < c` uses Gecode's own propagator, which does not compare the printed value. If `x` is down to two floats at `c`, `b` can disagree with it: `b <-> x < 1.0000000000000002` can give `b` = false for `x = 1.0`. We have not patched this **[T]**.

Remove the patch when a release has a fix.

### Gecode and restarts

With `-a` or `-n`, Gecode 6.6.3 printed the first solution for ever if the model has a restart annotation, such as `restart_luby(10)`. Found and patched on 2026-12-25.

- **Cause:** after a restart the search begins again, and nothing excludes the solutions that it has found **[V]** ([source](https://github.com/Gecode/gecode/blob/release-6.6.3/gecode/flatzinc/flatzinc.cpp)). MiniZinc removes the copies, so the user saw one solution and then nothing until the time limit **[T]**.
- **What we do:** [`03-no-restarts-for-all-solutions.patch`](../components/gecode/patches/03-no-restarts-for-all-solutions.patch) ignores the annotation if more than one solution of a satisfaction problem is wanted. Models with `on_restart` keep their restarts, because they change with each one.
- **Correctness:** the `search_strategy` model. On 800 small random models with restart annotations it gave the answers that we calculated by brute force **[T]**.

Remove the patch when a release has a fix.

### CP-SAT and its FlatZinc front end

Our patches to the FlatZinc front end of CP-SAT 9.15 fix [`inverse`](#cp-sat-and-inverse), [float variables](#cp-sat-and-float-variables), [divisor domains](#cp-sat-and-division) and [three smaller errors](#cp-sat-smaller-patches). The failures below remain, reproduced with the pinned version **[T]**. The checks of upstream `main` and the issue tracker for the first four rows were on 2026-12-25 **[V]**.

| Model | What happens **[T]** | Cause **[V]** | Upstream |
|---|---|---|---|
| A set variable without a possible element | An error | An [empty domain](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L543) stops the program | [Reported](https://github.com/google/or-tools/issues/5856), open |
| `global_cardinality` without values | An error | An empty list of values is [refused](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L2315) | Same check on `main`. No report found |
| `mod` with a divisor that can be negative | `UNKNOWN` | [CP-SAT requires a positive divisor for `mod`](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/sat/cp_model_checker.cc#L327). The [divisor patch](#cp-sat-and-division) handles zero | Same check on `main`. No report found |
| `subcircuit` when a town has no possible next town | `UNKNOWN` instead of "unsatisfiable" | [The translation](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L1840) leaves an empty domain, which CP-SAT calls an invalid model | Same code on `main`. No report found |
| `var set of 1..2: s;` with the FlatZinc constraint `set_in(-1, s)` | "Check failed: index != -1" instead of "unsatisfiable" | [The translator](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L2758) asserts that the constant is in the set's universe | Reproduced on 9.15 and in our build of 2026-12-26 **[T]** |

- **Correctness:** besides these cases and those that we patch it gave the answers that we calculated by brute force on 4,593 small random models: all solutions of 2,333, the optimum of 1,605, and 655 with `-p 8` **[T]**.
- **`-a` can be slow.** MiniZinc leaves some helper variables free, and CP-SAT goes through all their values. For the 27 solutions of `exam_ranking/ties` it prints 55,164, of which MiniZinc drops the copies. That takes 4 s on the desktop and can take more than 10 s on GitHub's runners. Gecode, Chuffed and both Picat front ends need up to 0.2 s **[T]**.

Update this table with each release of OR-Tools.

### CP-SAT and division

CP-SAT 9.15 returned `UNKNOWN` for the posted constraint `6 div (abs(x) - 1) > 1` with `x in -4..4`, including with the MiniZinc from `master`. MiniZinc excluded `1` from the domain of `abs(x)` and emitted a divisor with domain `-1..3`. CP-SAT's [model checker](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/sat/cp_model_checker.cc#L406) rejects division when the divisor's domain includes zero **[T]**.

[`03-divisor-domain.patch`](../components/or-tools/patches/03-divisor-domain.patch) removes zero from divisor domains before translating FlatZinc constraints. A divisor fixed at zero makes the constraint false. The final package passed all `lift_stops` and `test_zero_divisor` cases for CP-SAT. It matched brute force on all 2,878 of 3,600 random FlatZinc models without a potentially negative `mod` divisor. The remaining 722 returned no answer, in line with CP-SAT's positive-divisor requirement for `mod` **[T]**.

Remove the patch when a release has a fix.

### CP-SAT and float variables

CP-SAT has no float variables, but 9.15 does not always say so. Found and patched on 2026-12-25. Upstream's binary gives the same wrong answers for the same FlatZinc. The first two cases need a recent MiniZinc: 2.9.7 writes the terms of the equation in another order, at which CP-SAT stops with an error **[T]**.

- **A variable taken for the objective:** 9.15 takes a single float variable with one linear equation [for the objective](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L3657), also if the model has another objective or none. It drops the bounds of the variable, and the real objective. With `cost = 0.5 * x` and `cost` up to 3, `maximize x` gave `x = 10` instead of 6 (`float_bound_opt`). With `-a` it returned 1 invalid solution instead of 7 valid ones (`price_cap/capped`), and invalid ones for a model without a solution (`price_cap/over_budget_unsat`). With bounds that exclude nothing, it returned 2 of 3 solutions (`price_cap/loose`) **[T]**.
- **A real float objective** lost its bounds in the same way: with a cost of at most 3 it returned 4.5 (`float_objective`) **[T]**.
- **A float variable that is equal to an integer:** its bounds were [rounded towards zero](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L3667), so `0.5..3.5` let in 0 (`whole_price`). Bounds like `-1e19..1e19` overflowed, which gave `UNKNOWN` **[T]**.
- **What we do:** [`02-float-variables.patch`](../components/or-tools/patches/02-float-variables.patch) refuses a float variable that is not the objective, and an objective with bounds that exclude a value. It rounds the bounds of the third case inwards. We chose this over adding the bounds as linear constraints. CP-SAT needs whole coefficients, so 0.1 would need scaling and a tolerance, and most other constraints on floats would still be refused.
- **What still works:** a float objective without bounds, or with bounds that exclude nothing. MiniZinc writes such bounds itself, and adding up the terms in another order can give another rounding error. So the patch allows the largest rounding error that a sum of terms of this size can have. Without that, it would refuse 43 of 400 random float objectives **[T]**. The first version allowed 1e-9 of the bound instead. That is 1.0 for a bound of 1e9, so it dropped large bounds that did exclude values (`large_float_bound`). In 1,500 random models with terms of up to about 1e10, it accepted 144 of 157 such bounds. The patch now refuses all 157, and none of 575 bounds that exclude nothing or are missing **[T]**. It looks only at the domains of the integer variables. So it also refuses harmless bounds if an integer variable has no bounds of its own and other constraints limit it **[T]**.
- **What users should do:** choose another solver for models with float variables. In a model with only a float objective, limit the integer variables instead of the objective.
- **Not patched:** two problems that give no wrong answer. CP-SAT finds the optimum of a float objective, but [does not report it as one](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L4033). It also stops with an error if the objective is not the last term of its equation, or has the coefficient 1 there, as in `cost = x - 0.5 * y` **[T]**.
- **Upstream:** the same code on `main` on 2026-12-24 and in 10.0-rc.1 **[V]**. No report found, and we have not reported it yet.
- **Floats are printed with six digits.** Found on 2026-12-27, not patched and not reported. The FlatZinc front end [prints a float](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L3588) with `absl::StrCat` **[V]**. A cost of 123456.75 is printed as `123457`, also when CP-SAT gets the FlatZinc without flattening. With `large_float_bound` and a bound of 1000000.5, `x` is right and the cost is printed as `1e+06` **[T]**. The test accepts only this rounding of the cost and the objective as a known failure.
- **Correctness:** the models above and `tariff`. On 4,000 small random models with a float variable, our build gave the answers that we calculated by brute force for 1,568 and refused the others. Without the patch, 1,051 of the 4,000 got a wrong answer **[T]**.

Remove the patch when a stable release has a fix.

### CP-SAT, smaller patches

Found and patched on 2026-12-25:

| Patch | What went wrong without it **[T]** | Upstream **[V]** |
|---|---|---|
| [`04-reified-nvalue.patch`](../components/or-tools/patches/04-reified-nvalue.patch) | MiniZinc refused `nvalue` in a condition: "`ortools_nvalue` is used in a reified context" (`reified_nvalue/three_items`) | No report found |
| [`05-number-in-annotation.patch`](../components/or-tools/patches/05-number-in-annotation.patch) | A syntax error for `restart_geometric(1.5, 10)`, because the parser accepts no number with a decimal point in an annotation (`search_strategy`) | Version 10 has another parser |
| [`06-fixed-position-in-arg-max.patch`](../components/or-tools/patches/06-fixed-position-in-arg-max.patch) | The right solutions of `arg_max` or `arg_min` with a fixed position, and then an error (`first_index/fixed_place`, `score_ranking/fixed_lowest`). The final check of a solution [expects a variable](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/checker.cc#L304) | [Reported](https://github.com/google/or-tools/issues/5849), open |

Remove each patch when a stable release has a fix.

### CP-SAT and inverse

CP-SAT 9.15 has two errors with `inverse`. Found and patched on 2026-12-25. Upstream's binary has both **[T]**.

- **Negative indexes:** with indexes from -1 it gave 18 solutions instead of 6, and no error. With other indexes it said "unsatisfiable" for a model with solutions, or gave 729 solutions and then an error **[T]**. [The translation](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L1874) expects both arrays to start at 0 or later, and otherwise drops or shifts some of their elements. [Reported](https://github.com/google/or-tools/issues/5758) and [fixed](https://github.com/google/or-tools/pull/5776) on 2026-12-08, but in no release **[V]**.
- **Any indexes:** when an equation links the variables to others, it called some models with a solution "unsatisfiable": 53 of 3,000 small random ones with indexes from 1. The error is in CP-SAT's presolve: with `cp_model_presolve:false` the answers are right **[T]**. [Reported](https://github.com/google/or-tools/issues/5607) and fixed in 10.0-rc.1, but in no stable release **[V]**.
- **What we do:** [`01-inverse.patch`](../components/or-tools/patches/01-inverse.patch). It does not use CP-SAT's own `inverse` constraint. It links each pair of values with a Boolean variable, as the translation of `circuit` does. It is not upstream's code, because that uses fields which 9.15 does not have. A first version with shifted copies of the variables ran into the presolve error.
- **Correctness:** the `first_index`, `gift_exchange` and `new_numbers` models. It gave the answers that we calculated by brute force on 4,000 small random models (all solutions, optima, and optima with `-p 8`), on 12,500 FlatZinc models, on 620 with one array on both sides or fixed elements, on the 3,000 above, and on 396 more like them with 4 elements. Upstream's example is right too **[T]**.
- **Speed:** as before on 27 models with 8 to 120 elements **[T]**.

Remove the patch when a stable release has both fixes.

## Picat SAT

Picat SAT took silver in Free and Parallel in the [2026 Challenge](https://www.minizinc.org/challenge/2026/results). We ship three parts of Picat besides [Picat CP](#picat-cp), since 2026-12-23:

- **The engine**, version 4.0#4, with its SAT solver Kissat.
- **The MiniZinc front end**, [`fzn_picat`](https://github.com/nfzhou/fzn_picat). We replace [`fzn_cumulative.mzn`](#picat-sat-and-tasks-without-a-duration) and add `redefinitions-2.2.1.mzn`. The solver configuration and the launcher are ours, because upstream's `picat.msc.in` has placeholders and names version 3.0.2. The archive also has a compiled `fzn_picat_sat`, which we do not ship.
- **The `picat` command**, for programs in the Picat language. Its modules `cp`, `sat`, `planner` and `mip` pass our tests, `mip` with our `scip`. `smt` needs Z3 or CVC4, and stops with `existence_error(smt_solver)` without one **[T]**.

The neural network module `nn` is left out, because it needs FANN, which is under the LGPL. A program that uses it stops with "Undefined procedure" **[T]**.

**Licence.** `fzn_picat` had none until 2026-12-24, and the maintainer had decided to ship it as an exception. Now it has a [licence file](https://github.com/nfzhou/fzn_picat/blob/a05e4411616970adb696c741315fcec87142f5e2/LICENSE) with the text of Picat's own: free "for any purposes, including commercial ones" **[V]**. We pin the commit that added it, which changes nothing else **[T]**, so the exception is over.

**Correctness.** Two "wrong UNSAT" reports are still open ([#4](https://github.com/nfzhou/fzn_picat/issues/4), [#6](https://github.com/nfzhou/fzn_picat/issues/6)). Our build gives correct answers to both models, which are now regression tests. On 115 small random models with integer, Boolean and set variables it found exactly the same solutions as Gecode, 67 times none **[T]**. Five more models hit the time limit and were not compared.

**Remainders of negative numbers** were wrong until 2026-12-23. `fzn_picat` uses Picat's `mod`, which rounds down, for MiniZinc's, which rounds towards zero. A model with three solutions was "unsatisfiable" **[T]**. No upstream report mentions it **[V]**. We leave the front end as it is, and define `int_mod` in a library file of our own, [`redefinitions-2.2.1.mzn`](../components/picat/files/redefinitions-2.2.1.mzn). MiniZinc looks for that name in every solver's library, and `fzn_picat` does not have it. Since then 60 random models with negative numbers gave the same optimum as Gecode **[T]**. None of them had a negative divisor, which was [another problem](#picat-and-negative-divisors).

### Picat and negative divisors

Picat 4.0#1 lost solutions of `div` and `mod` when the dividend cannot be negative and the divisor can. For `x` from 5 to 7, `x div -3` has three solutions, and Picat SAT and Picat CP both said `UNSATISFIABLE` **[T]**. We patched the engine on 2026-12-24 and [reported](https://github.com/picat-lang/Picat/issues/10) it. Version 4.0#3 has a fix **[V]**, so our patch is gone.

**Correctness:** the division cases cover a fixed and a variable negative divisor. On 520 small random models with `div` and `mod`, half of them with each front end, 4.0#4 gave the answers that we calculated by brute force **[T]**.

### Picat SAT and choices from negative numbers

Picat SAT 4.0#1 gives wrong solutions, and 4.0#4 can crash, in the search for an optimum. Found on 2026-12-25.

- **4.0#1:** with the values `[-2, 4, -1, 1]` to choose from, it said that the last one is -1 instead of 1, and called this the optimum **[T]**. This happens without our patches too **[T]**. 4.0#4 is right. We do not know the exact cause: the archive has only bytecode.
- **4.0#4:** when no better value was left, the engine stopped with a segmentation fault, after the last solution and before `==========`, so MiniZinc reported an error **[T]**. The engine asks Espresso for the clauses of a number with 0 bits. The vector of its bits is then the atom `{}`, and [`c_call_espresso`](https://github.com/picat-lang/Picat/blob/05816b3ec203a025788d95fc58446cc975d32689/emu/espresso_bp.c#L40) reads it as a structure **[V]**. We have not reported this upstream yet.
- **What we do:** use 4.0#4 with [`espresso-without-bits.patch`](../components/picat/patches/espresso-without-bits.patch). A number with 0 bits is 0, so the answer is known without Espresso.
- **Until 2027-01-02** our patch had an error of its own. If 0 was not one of the values, `c_call_espresso` failed, and Picat SAT said `UNSATISFIABLE`. That is wrong if the number is a part of a condition, which is then only false. It happened when propagation fixed all variables of a condition before it was encoded. Now the patch returns the empty clause, which is right in both cases **[T]**. The `fixed_switches` model covers this.
- **Correctness:** the `signed_choice` cases of `test_optimum`. On 900 small random models with a choice from negative numbers, 600 with `pow` and 520 with linear equations it gave the answers that we calculated by brute force **[T]**.

Remove the patch when a version has a fix.

### Picat, pow and sums of nothing

MiniZinc library definitions of our own, since 2026-12-25, in [`redefinitions-2.2.1.mzn`](../components/picat/files/redefinitions-2.2.1.mzn) for Picat SAT and [`redefinitions.mzn`](../components/picat-cp/files/redefinitions.mzn) for Picat CP:

- **`pow` with a variable exponent:** the engine printed debug text, `decomp_pow_vcv(...)`, which MiniZinc could not read. Picat CP said `UNKNOWN` **[T]**. The text comes from the engine's bytecode. **Programs for the `picat` command** still print it for `X ** Y` with `sat` **[T]**. For up to 10,000 combinations of base and exponent we take the powers from a table, and otherwise one power for each exponent. The `powers` model covers this. On 220 small random models Picat CP gave the answers that we calculated by brute force. On 2026-12-27 both front ends gave the solutions that we calculated by brute force on 800 models with bases from -6 to 6 and exponents from -3 to 6, and on 300 with the power inside a condition **[T]**.
- **A sum of nothing** made Picat SAT say `UNKNOWN` (`team_skills/no_skills`) **[T]**. The library gives it the value 0. For Picat CP a patch does this.

### Picat SAT, sliding_sum and arg_max

`fzn_picat` posts two global constraints wrongly. Found and corrected on 2026-12-24.

- **`sliding_sum`**, and `sliding_among`, which MiniZinc turns into it: the loop over the windows ends at the number of windows instead of at the last element, so the last windows are not checked. Picat SAT gave 16 solutions instead of 14 for `shift_pattern`, and 2 for a model without any **[T]**. If the window was longer than the array, it lost solutions **[T]**.
- **`arg_max`** counts from 1, whatever the first index of the array is. For indexes from -2 to 0 it said `UNSATISFIABLE` **[T]**.
- **What we do:** the front end's files stay as they are. We define both constraints in [`redefinitions-2.2.1.mzn`](../components/picat/files/redefinitions-2.2.1.mzn). We have not reported them upstream yet.
- **Our `arg_max` avoids an equation.** It says `x[i] >= best`, not `x[i] = best`, although both mean the same there. With the equation, an element such as `2 * a` caused [the next error](#picat-sat-and-conditions-with-a-factor-of-2): on 1,500 small random models with factors it got 470 wrong **[T]**.
- **Correctness:** the `shift_pattern`, `concert_program`, `first_index` and `weighted_scores` models. On 3,232 small random models with these constraints it gave the answers that we calculated by brute force, but none of them showed the error with the equation. After that change, so did 4,500 with `arg_max` and factors from -2 to 4. In an earlier run the build without the definitions got 518 of 852 wrong **[T]**.

### Picat SAT and tasks without a duration

Picat SAT loses solutions of `cumulative` if a duration is a variable and can be 0. Found in 4.0#1 on 2026-12-25, and corrected in our build since the same day. 4.0#4 still does: without our file it calls `kitchen_power/zero_duration` "unsatisfiable" (2026-12-27) **[T]**.

- **What went wrong:** `kitchen_power/zero_duration` was "unsatisfiable", although two tasks with a duration of 0 fit **[T]**. MiniZinc's own library has [a similar error](#minizinc-and-its-library-of-global-constraints), but Picat SAT does not use that part of it.
- **Cause:** two errors in the engine's `cumulative`. A task could never need more than the capacity, because the predicate `cumulative_constrain_task_resources` adds the resource of a task to the load at its start even if its duration is 0. And if all tasks need the same and no two fit together, the engine takes its constraint for tasks that must not overlap, which does not let an empty task start while another one runs. A duration that is fixed at 0 was right, because the engine leaves out such tasks first. The archive has only the bytecode, in `emu/picat_bc.h` **[T]**. We have not reported this upstream yet.
- **What we do:** our [`fzn_cumulative.mzn`](../components/picat/files/fzn_cumulative.mzn) replaces the file of that name in the front end, which only passes the arguments on. Ours gives the engine a resource of 0 for a task without a duration. If no duration can be 0, the engine gets the same arguments as before.
- **Correctness:** the `kitchen_power`, `late_orders` and `power_budget` models, and the random models with `cumulative` in the [section on MiniZinc's library](#minizinc-and-its-library-of-global-constraints) **[T]**.

Remove the file when a release of Picat has a fix.

### Picat, exclusive or, and solve annotations

Found and corrected on 2026-12-25. We have not reported these upstream yet.

- **Exclusive or of a single variable:** Picat SAT said `UNSATISFIABLE` for `xorall([x])` **[T]**. The engine's own constraint, `ic_bool_xor`, has the error, and is only in bytecode. For two or more variables it is right. Our [`redefinitions-2.2.1.mzn`](../components/picat/files/redefinitions-2.2.1.mzn) states the other cases directly. The `light_parity` model covers this.
- **`seq_search([])`:** both front ends stopped with a syntax error, and said `UNKNOWN` **[T]**. For Picat SAT, which ignores search annotations, the library leaves `seq_search` out. For Picat CP, [`no-searches.patch`](../components/picat-cp/patches/no-searches.patch) changes the parser. The `search_strategy` model covers this.
- **`warm_start` and restarts:** Picat CP said `UNSATISFIABLE` for models with solutions if the solve item had `warm_start`, `relax_and_reconstruct` or a restart annotation other than `restart_geometric` **[T]**. In `fzn_picat_cp.pi`, no rule of `solve_annotation_to_label_args` matched them, so the call failed, and the front end takes every failure for a proof that there is no solution. [`ignored-annotations.patch`](../components/picat-cp/patches/ignored-annotations.patch) ignores them with a warning. The `search_strategy` and `search_strategy_opt` models cover this.
- **`warm_start_array` and `restart_geometric`:** both front ends said `UNKNOWN`, because their parser cannot read a list of annotations with arguments, or a float **[T]**. For solvers without set variables, MiniZinc turns `warm_start` for sets into `warm_start_array`, so that failed too. The libraries of both now leave out these two annotations. The same models cover this.
- **What this means:** these annotations have no effect on either Picat solver. Only the search can take longer, the answers are the same.

### Picat SAT and conditions with a factor of 2

In a condition, Picat SAT 4.0#4 takes `2 * x` for `3 * x`. Found in 4.0#1 on 2026-12-24, and patched in our build since the same day.

- **What went wrong:** `b <-> (y = 2 * x)` had wrong solutions, and right ones were missing. With `b` true, Picat SAT accepted `x = 1`, `y = 3`, and rejected `x = 1`, `y = 2` **[T]**.
- **When:** only for an equation, or `!=`, that is a part of a condition, has two variables, one with twice the factor of the other, and no constant. `y = 2 * x` alone was right, and so were the factors 3 and 4, `y = 2 * x + 1`, and `<=` **[T]**. The engine also puts such equations together itself, so a different definition in MiniZinc's library was not enough **[T]**.
- **Cause:** an error in the engine, in the predicate `sat_gen_cls_scm`. If `C - 1` is a power of 2, it replaces `C * X` by `X + (X << K)`. `K` must be `log2(C - 1)`, but it was `log2(C)`, rounded down. That is the same number for 3, 5, 9 and so on, and wrong only for 2. The archive has only the bytecode of this predicate, in `emu/picat_bc.h` **[T]**. A program for the `picat` command had the same error with `sat`, and not with `cp` **[T]**. We have not reported this upstream yet.
- **What we do:** [`double-in-condition.sed`](../components/picat/patches/double-in-condition.sed) corrects one number in the bytecode. The recipe checks the result by its SHA-256.
- **Correctness:** the `exact_multiple` model. On 1,500 small random models with a condition, and 509 with a variable factor, it gave the answers that we calculated by brute force. The build without the fix got 81 and 22 wrong **[T]**.

Remove the script when a release has a fix.

### Picat SAT and wrong optima

Picat SAT 4.0#4 can report a wrong optimum when a variable can be negative. Found in 4.0#1 on 2026-12-24, and patched in our build since the same day.

- **What went wrong:** the search stopped too early and said `==========`. For `x` from -1 to 1, `q = 2 * x` and `r = x - q`, the largest value of `2 * r - q` is 4, and Picat SAT said 0. No division is needed **[T]**.
- **When:** only with an objective, as far as we have seen. Picat SAT searches for the optimum in steps, and each step limits the objective to a smaller range. That can fix the sign of a variable, while its domain still has values with the other sign **[T]**.
- **Cause:** an error in the engine, in the predicate `sat_add_encoded_neq_lits`. It writes "`r` is not -1" as "the sign of `r` differs, or one of its other bits". If the sign was known, it left the sign out without comparing it. So "`r` is not -1" became "`r` is not 1", and the clause excluded a solution. The predicate `sat_gen_cl_signed_var_neq_val`, which does the same for other constraints, compares the sign. The archive has only the bytecode of both, in `emu/picat_bc.h` **[T]**. A program for the `picat` command had the same error with `sat`, and not with `cp` **[T]**. We have not reported this upstream yet.
- **What we do:** [`known-sign.sed`](../components/picat/patches/known-sign.sed) changes one number in the bytecode, so that the code for an unknown sign is always used. It is right for a known sign too. The recipe checks the result by its SHA-256.
- **Correctness:** the `negative_optimum` cases of `test_optimum`. Of the 600 small random models in which we first saw the error, the build without the fix got 18 wrong, and the one with it none. On 2,000 others with linear equations and conditions our build gave the optimum that we calculated by brute force, or said correctly that there is no solution. Without the fix, 10 were wrong **[T]**.

Remove the script when a release has a fix.

### Picat SAT and small sums

Picat SAT 4.0#4 gives wrong solutions and wrong optima on small models with 0/1 variables. Three errors in the engine cause this. The first was found on 2027-01-01 with the models for Huub, the others on 2027-01-02. All three are patched in our build since 2027-01-02. We have not reported them upstream yet.

- **What went wrong:** `count([x, y], 0) = x` has no solution if `y` cannot be 0, but Picat SAT found two. With an objective, the search stopped too early and said `==========`. In `early_start` it even printed a worse solution after the best one **[T]**.
- **When:** the wrong optima need an objective. Picat SAT searches for the optimum in steps, and each step limits the objective to a smaller range and encodes the constraints again. In these steps, variables become fixed that were open before **[T]**.
- **Cause:** the archive has only the bytecode of all these predicates, in `emu/picat_bc.h` **[T]**.

| Script | Cause **[T]** | Test |
|---|---|---|
| [`forgotten-negation`](../components/picat/patches/forgotten-negation.sed) | For `b <-> (x = 0)` with `x` from 0 to 1, `sat_break_reif_arith_constr` notes that `b` is the negation of `x`, and drops the condition. Nothing looks at the note if `b` and `x` are the same variable, or if a later step fixes both. The script keeps the condition too | `number_rules/count_unsat` |
| [`fixed-variable-in-diagram`](../components/picat/patches/fixed-variable-in-diagram.sed) | `gcb_bit_nums` and `gcb` write a small sum as clauses, and fail if a later constraint has fixed one of its variables. The step then counts as "no better solution" | `empty_seats` |
| [`open-sign-of-sum`](../components/picat/patches/open-sign-of-sum.sed) | For `y = x + c` with positive `x` and `c`, `sat_gen_cls_add_cvv_aux` compares only the absolute values. If the domain of `y` still has negative values, `-y` is accepted too | `early_start` |

- **What we do:** the three scripts change the bytecode without changing its length. The recipe checks the result by its SHA-256.
- **Correctness:** each of the three tests fails on a build without its script **[T]**. On 400,000 small random programs for the `picat` command, about 30% of them with an objective and about half without a solution, and on 6,000 such MiniZinc models, the engine with all patches gave the answers that we calculated by brute force. On the first 200,000 programs, the engine without the changes of 2027-01-02 got 373 wrong **[T]**.

Remove each script when a release has a fix.

## Picat CP

Picat CP is Picat's constraint solver, behind the older MiniZinc front end from the official [Picat 3.7 source archive](https://picat-lang.org/download/picat37_src.tar.gz). It runs on the same engine as Picat SAT, version 4.0#4. The current `fzn_picat` supports only SAT.

In Phase 0 it reported all solutions found after 1 of 3 on a set model, so we left it out. The cause is now known, and we ship it since 2026-12-23 with patches, in [`components/picat-cp/patches/`](../components/picat-cp/patches):

| Patch | What went wrong without it **[T]** |
|---|---|
| `all-solutions` | With `-a` or `-n`, solutions were lost, and the output still said that there are no others. This happened with search annotations and with `-f` |
| `ignored-annotations` | False `UNSATISFIABLE` with `warm_start`, restart and LNS annotations. [Details](#picat-exclusive-or-and-solve-annotations). Added on 2026-12-25 |
| `output-variables` | The same as for `all-solutions`, for set variables, whose elements MiniZinc introduces itself |
| `remainder` | Remainders of negative numbers were rounded down, as in Picat SAT. [Negative divisors](#picat-and-negative-divisors) needed a change in the engine |
| `split` | With `indomain_split` or `indomain_reverse_split`, the search never ended if a variable could be negative. This happened in 23 of 200 random optimisation models |
| `no-searches` | `UNKNOWN` for `seq_search` with an empty list. Added on 2026-12-25 |
| `empty-sum` | `UNKNOWN` for a sum of nothing, which MiniZinc makes of the size of an empty set (`team_skills/no_skills`). Added on 2026-12-25 |
| `print-text` | MiniZinc could not read the output. The later front end has [this fix](https://github.com/nfzhou/fzn_picat/issues/3) |

- **The engine was the cause of the lost solutions.** In Picat's module `cp`, up to 4.0#1, a call of `solve` that follows an earlier one can find only one solution. For three variables from 0 to 1 with the sum 2, `solve([A]), solve([B,C])` found two of the three solutions. We [reported](https://github.com/picat-lang/Picat/issues/8) this, and 4.0#4 finds all three **[T]**. The front end calls `solve` for every search annotation, and then twice more. Our patch calls it once.
- **The engine also caused the endless search.** `X :: -1..0, solve([split], [X])` never ended up to 4.0#1. We [reported](https://github.com/picat-lang/Picat/issues/9) this, and it ends with 4.0#4 **[T]**.
- **The patches `all-solutions` and `split` may no longer be needed** with 4.0#4. We have not tried it without them **[O]**.
- **What the patches cost:** with `-a` or `-n` and several search annotations, only the options of the first one are used. The order of the variables stays. Values are tried one by one instead of splitting the domain, which may be slower for large domains **[A]**.
- **Correctness:** on 400 small random FlatZinc models with search annotations it found exactly the same solutions as Gecode, 172 times none. On 400 more it agreed on whether there is a solution, or on the optimum. It also found the same solutions of 101 random MiniZinc models with sets and negative numbers, and worked with all 428 combinations of search options and domains that we tried **[T]**.
- **Compiled modules:** Picat compiles the modules `fzn_parser` and `fzn_tokenizer` into `.qi` files next to their sources on first use. Unpatched, this failed in a read-only directory, and sometimes when 20 solvers started at once **[T]**. So the recipe compiles them, and leaves out their sources. With them, Picat compiles again if a source is at least a second newer, which can happen after `cp -r` **[T]**.
- **Speed:** in an earlier trial on 15 benchmark problems it proved 2 optimal within 6 s, Picat SAT 7 and Chuffed 8 **[T]**. Picat's own `all_different` and `cumulative` were not faster, so MiniZinc decomposes all global constraints.

### Picat third-party code

Checked on 2026-12-23 in the pinned archives, and in the dependency files that the compiler wrote when we built the engine with `-MMD` added. Those list every file that was read.

| Compiled in | Licence **[V]** |
|---|---|
| [Picat engine](https://github.com/picat-lang/Picat/blob/05816b3ec203a025788d95fc58446cc975d32689/LICENSE) | "Free of charge, for any purposes, including commercial ones"; C sources MPL-2.0 |
| [Kissat](https://github.com/picat-lang/Picat/blob/05816b3ec203a025788d95fc58446cc975d32689/emu/kissat/LICENSE) | MIT |
| [Espresso](https://github.com/picat-lang/Picat/blob/05816b3ec203a025788d95fc58446cc975d32689/emu/espresso/COPYING), from UC Berkeley | Its own, which asks only for its notice |
| [getline](https://github.com/picat-lang/Picat/blob/05816b3ec203a025788d95fc58446cc975d32689/emu/getline.c), by Chris Thewalt | HPND. The notice is only in the source file, so our `NOTICE` has it |
| A hash function by Bob Jenkins, in [`loader.c`](https://github.com/picat-lang/Picat/blob/05816b3ec203a025788d95fc58446cc975d32689/emu/loader.c) | Free for any use |

- **Not compiled:** FANN **[T]**. The recipe fails if a symbol of it is in the engine.
- **`fzn_parser.pi`**, in both front ends, has a licence of its own: the [Cisco-style MPL 1.1](https://eclipseclp.org/license/) **[V]**. Our `NOTICE` has its text, because the address in the file no longer leads to it.
- **`fzn_tokenizer.pi`**, in both front ends, has no notice, but it is a port of the second half of the same [file from ECLiPSe](https://github.com/bugix/eclipse-clp/blob/master/ZincInterface/flatzinc_parser.ecl), down to its comments **[T]**. So the same licence applies.
- **`fzn_picat_cp.pi`**, the main file of Picat CP, names only its authors. Picat's licence file calls only the C files MPL-2.0. We read its first sentence, that Picat is free "for any purposes, including commercial ones", as covering the `.pi` files in the archive too **[A]**.
- **SB-Prolog:** [`token.c`](https://github.com/picat-lang/Picat/blob/05816b3ec203a025788d95fc58446cc975d32689/emu/token.c) and parts of `loader.c` come from [SB-Prolog 3.1](https://www.cs.cmu.edu/afs/cs/project/ai-repository/ai/lang/prolog/impl/prolog/sbprolog/0.html) **[T]**. Its [licence](https://www.cs.cmu.edu/afs/cs/project/ai-repository/ai/lang/prolog/impl/prolog/sbprolog/copying.txt) allows changed versions only under the same terms **[V]**. Picat's authors publish both files under the MPL-2.0. Their guide calls `token.c`, "by Richard O'Keefe", a "public domain module", but it says the same of getline, Espresso and FANN, which have licences, and it does not mention SB-Prolog **[V]**. Whether they have permission is open **[O]**. We follow Picat's licence file.

### Chuffed and crashes on small constraints

Found on 2026-12-28 and 2027-01-01, and patched on 2027-01-01.

| Patch | What went wrong without it **[T]** | Model |
|---|---|---|
| [`10-element-without-values`](../components/chuffed/patches/10-element-without-values.patch) | A crash if an `element` constraint has no possible value, as in `[1, 4][i] = v` with `v` in `2..3`. Chuffed read the first of an empty list of values | `price_lookup`, `number_rules` |
| [`11-regular-short-arrays`](../components/chuffed/patches/11-regular-short-arrays.patch) | A crash on `regular` over one variable or none. The propagator reads a state between two variables | `last_shift` |
| [`12-strict-disjunctive-empty-tasks`](../components/chuffed/patches/12-strict-disjunctive-empty-tasks.patch) | `disjunctive_strict` with a duration of 0 was "unsatisfiable" or crashed. Chuffed's library now uses the propagator only if all durations are above 0 | `interview_slots`, `meeting_room` |

Chuffed's `develop` branch still had the same code on 2027-01-01 **[V]**. We have not reported these yet.

## Pumpkin

Pumpkin is the first solver here that is written in Rust. We build 0.5.0 from the pinned sources, with [one patch](../components/pumpkin/patches) and without network access ([`components/pumpkin/`](../components/pumpkin)). The solver configuration is our own.

- **Toolchain:** Rust 1.100.1 from the official installer. It is a source of the component, because its standard library is linked into the solver.
- **Crates:** `Cargo.lock` names 153 crates from crates.io and one from a git repository, [`fnv`](https://github.com/servo/rust-fnv), which is pinned as a source. `ocs` checks the licence expression of every crate from crates.io against the allowlist, and ships the texts of those that are not listed as unlinked. Three have no text: `defmt-parser`, `difflib` and `r-efi`. None of them is in the solver's dependency tree, and a test checks that **[T]**.
- **Binary:** 2.5 MB, and it needs only glibc **[T]**. Rust asks for `libgcc_s` by name, so the build gives it a linker script that uses the static libgcc instead.
- **Capabilities:** `all_solutions`, `intermediate_solutions` and `set_vars`. MiniZinc refuses `-n`, and float variables give an error **[T]**. Its own search finds the best solution of `knapsack` first, so the `knapsack` model got a search annotation that starts at the other end. With it the tests see intermediate solutions **[T]**.

### Pumpkin's known issues

Found on 2026-12-28 in 0.5.0 **[T]**. Pumpkin works with MiniZinc despite them, so we have not patched them: the fixes are deferred. None is reported upstream. The [known failures](../tests/conformance/known_failures.py) are strict, so a fix upstream shows up in the tests.

Each model below was run with `minizinc --solver pumpkin`.

| Model | Options | What happens |
|---|---|---|
| `include "cumulative.mzn"; var 0..6000: s; var 0..1: d; var 2..3: r; constraint cumulative([s], [d], [r], 1); solve satisfy;` | | **Wrong answer:** "unsatisfiable", but a task with a duration of 0 fits. Pumpkin's own `fzn_cumulative.mzn` has the [error](#minizinc-and-its-library-of-global-constraints) that `cumulative-zero-duration` corrects in MiniZinc's library. It needs a time span above 5000. Test: `kitchen_power` |
| `var 1..3: x; constraint let { var 0..999999: h; constraint h >= x } in true; solve satisfy;` | `-a --time-limit 3000` | The 3 solutions, but never "all solutions". Pumpkin excludes a found solution by every variable, also by those that are not printed, so it finds each one up to 1,000,000 times. Solutions can also be missing at the time limit: in `optional_totals/signed` it finds only 10 of the 16 within 60 s. In `exam_ranking/ties` it finds all 27, but needs 27 s on the desktop and more than 60 s on some of GitHub's runners, so that test has a longer limit. Test: `optional_totals/signed` |
| `var -2..2: f; var -6..6: w = 6 div (abs(f) - 1); solve satisfy;` | | Panic: the divisor can be 0, which MiniZinc allows. Test: `lift_stops` |
| `var -3..3: x; var -2..2: y; var -9..9: q = x div y; var -9..9: r = x mod y; solve satisfy;` | `-a` | Panic after 18 of 28 solutions. With `-f` all 28 come. Test: `division_mixed` |
| `var set of 1..0: s; var 0..0: n = card(s); solve satisfy;` | | Error "unexpected expression": it cannot read an empty array. Test: `team_skills/no_skills` |
| `var 1..2: x; solve :: restart_luby(100) satisfy;` | | Panic. The same for the other restart annotations. Pumpkin reads only the first solve annotation of the FlatZinc, and MiniZinc may put a restart there. A later one is ignored. Test: `search_strategy` |
| `var 1..2: x; solve :: int_search([x], dom_w_deg, indomain_min) satisfy;` | | Panic: not implemented. The same for `impact`, `most_constrained` and `occurrence`. Test: `search_strategy` |
| `array[1..3] of var 1..3: x; solve :: int_search(x, input_order, indomain_split_random) satisfy;` | | Panic. Test: `search_strategy` |
| `var 1..2: x; solve :: seq_search([]) satisfy;` | | Panic. Test: `search_strategy` |
| `var 1..3: x; solve satisfy;` | `--json-stream -s -v` | MiniZinc aborts, because Pumpkin prints statistics whose names start with a digit, which MiniZinc cannot write as JSON. Plain output works, and so does `-s` or `-v` alone. Test: `test_verbose_statistics` |

Pumpkin also shows the errors of MiniZinc's library that other solvers show: see [Small constraint models](#small-constraint-models).

We patched one error on 2027-01-01, [`01-set-in-constant`](../components/pumpkin/patches/01-set-in-constant.patch): `var {2,5}: c; var set of 1..3: g; constraint c in g; solve satisfy;` stopped with "unexpected expression". MiniZinc fixes `c` after it made the constraint, and writes `set_in(2, 1..3)`, which Pumpkin could not read **[T]**. Pumpkin's `main` branch still had the same code that day **[V]**. Test: `chosen_member/outside_unsat`.

## Huub

Huub is written in Rust and uses the SAT solver CaDiCaL. We build 100.1.0 from the pinned sources, without network access and with 15 patches ([`components/huub/`](../components/huub)). Its own `xtask` writes the solver configuration.

- **Pin:** 100.1.0 is the latest release. On 2027-01-01 the newest upstream commit, `cf381aef`, gave more wrong answers than 100.1.0 in our random tests, so we do not pin a commit **[T]**.
- **Toolchain:** the same Rust 1.100.1 as for [Pumpkin](#pumpkin).
- **Crates:** `Cargo.lock` names 128 crates from crates.io. We ship the notices of 119 and list the other 9 as unlinked. A test checks that none of those is in the solver **[T]**.
- **Binary:** 4.5 MB, and it needs only glibc **[T]**. CaDiCaL is C++, so libstdc++ is linked statically, as libgcc is.
- **Capabilities:** `all_solutions`, `intermediate_solutions` and `set_vars`. MiniZinc refuses `-n`, and float variables give an error **[T]**.

### Huub's licence exceptions

Five crate versions are linked into Huub and carry no licence text of their own. The maintainer allowed them on 2027-01-01. The author states the licence elsewhere, and we ship that text **[V]**. It is pinned in the [source lock](../components/huub/sources.lock.toml).

| Crate | Stated licence | Text that we ship |
|---|---|---|
| `flatzinc-serde` 0.5.0 | MPL-2.0, in its `Cargo.toml` and README | `LICENSE` of [`shackle-rs/shackle`](https://github.com/shackle-rs/shackle/tree/2d22ecae0916a3d962cdb7e186a39b377d1f816a), where it was developed before. Its new repository has no licence file |
| `pindakaas` 0.2.3 | MPL-2.0 | `LICENSE` of [its repository](https://github.com/pindakaashq/pindakaas/tree/a64bf0bb265bfc74135b924002e64b2f9d72763a), at the commit of the crate |
| `pindakaas-cadical` 0.2.1 | MIT, which is the licence of CaDiCaL | CaDiCaL's MIT text, which is in the crate, and the only licence of [the repository](https://github.com/pindakaashq/pindakaas/tree/7567925ef68cc7e44943218b8e7d4aed6c552a1a), the MPL-2.0 |
| `rangelist` 0.3.2 and 0.4.0 | MPL-2.0 | `LICENSE` of `shackle-rs/shackle`, at the commits of [0.3.2](https://github.com/shackle-rs/shackle/tree/13593f63cc2297a4973b5061119ee0be0ca457a1) and [0.4.0](https://github.com/shackle-rs/shackle/tree/a1090067ad19e24fabc0afb751a057a1926a4b85) |

CaDiCaL also has two files from CaDiCraig. Their notice is only in the source, so our `NOTICE` repeats it.

### Huub's patches

Found on 2027-01-01 in 100.1.0 **[T]**. The first lines of each [patch](../components/huub/patches) say what was wrong. Each test fails in a build without that one patch. Without any patch, `absent_number` passes, because only 05 makes 03 necessary.

| Patch | Without it | Origin | Test |
|---|---|---|---|
| `01-no-overlap` | `diffn_nonstrict` loses solutions if a size is 0 | Upstream `18dd4f4`, `2104aa6` | `picture_wall/line` |
| `02-disjunctive` | Accepts overlapping tasks if a domain has a gap. Finds no answer if a duration is 0 | Ours | `interview_slots`, `meeting_room/both_empty` |
| `03-integer-comparisons` | With 05, a count of a number in a gap of the domains crashes | Upstream `e0c4972` | `absent_number` |
| `04-unification-and-element-index` | `x in s` is ignored for an `x` that `s` cannot contain. `element` crashes | Upstream `a93eb7e`, `d172717` | `chosen_member`, `number_rules/element_unsat` |
| `05-linear-without-terms` | `abs(x) != x` is ignored | Upstream `8ec7e30` | `number_rules/absolute_unsat` |
| `06-all-different` | `all_different` accepts equal values if domains have gaps. With `:: domain` it loses solutions | Upstream `64b2580`, `4d02ae0` | `locker_numbers` |
| `07-precede-chains` | `value_precede_chain` accepts wrong solutions. `seq_precede_chain` crashes on negative values | Ours | `team_partition/five_in_three`, `guest_numbers/mixed` |
| `08-minimum-over-a-gap` | `max` and `min` crash on some domains with gaps | Ours | `number_rules/maximum_unsat` |
| `09-cumulative-before-time-zero` | `cumulative` loses solutions if a task can start before time 0 | Ours | `kitchen_power/before_midnight` |
| `10-regular-with-one-variable` | `regular` crashes | Ours | `last_shift/one_day` |
| `11-linear-limits` | "Unsatisfiable" for `balance + spent = -4` with an unbounded `balance`. A crash on an unbounded objective | Ours | `unbounded_balance`, `unbounded_profit` |
| `12-alias-of-itself` | Stack overflow on `count([x, y], 0) = x` | Ours | `number_rules/count_unsat` |
| `13-division-and-power` | `x div x = 0` and `pow(2, y) = 2` have wrong solutions | Ours | `number_rules/division_unsat`, `number_rules/power_unsat` |
| `14-eager-reasons` | Segmentation fault in CaDiCaL 2.1.3 | Ours. Upstream avoids it with CaDiCaL 3.0.0, since `af68305` | `ticket_numbers/no_repeats_unsat` |
| `15-cumulative-and-no-overlap` | `cumulative` and `diffn` accept solutions of models that have none, if a domain has a gap or a variable appears more than once | Ours | `team_starts`, `diagonal_stalls` |

- **Reports:** none of ours is reported upstream. The errors that they fix, except that of 14, are also in `cf381aef` **[T]**.
- **Cost of 14:** CaDiCaL now asks for the reason of each propagation in a conflict at once. That is its own default. On our generated scheduling, Golomb and knapsack models it took up to 11 % more time, and on most of them no more **[T]**. `--reason-eager false` switches it off.
- **Random tests:** About 29,000 random small models compared with a Python reference found no more wrong answers of Huub's own. The mismatches that are left also happen on Gecode and Chuffed, or come from a box with a negative size, about which our reference and the solvers disagree **[T]**. This is no proof that Huub is right.

### Huub's remaining issues

On our models Huub shows only errors of MiniZinc's library, which other solvers show too: `island_bridges/no_circle`, `marked_columns/one_column`, `seat_swap/outside` and `code_pair/rejected` **[T]**. See [Small constraint models](#small-constraint-models).

One more upstream fix, `ee19ea1`, is left out. It corrects an alias of a Boolean, but made no difference in our tests **[T]**.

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

Tested on 2026-12-23 in the same way, with MiniZinc 2.11.1, HiGHS 1.16.1, SCIP 10.1.0, Picat 4.0#1 and the front end from Picat 3.7 built from source by `ocs`, under Docker 29.10.2, under Podman 6.2.1 and from the unpacked archive **[T]**. For HiGHS and SCIP the same tests pass on [GitHub's runners](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51370347462), for Picat SAT in a [later run](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51432854382), and for Picat CP in [another](https://github.com/Openconstraint/openconstraint-solvers/actions/runs/51448855391) **[T]**. CP-SAT 9.15 was tested on 2026-12-25 on the same three targets, and Pumpkin 0.5.0, built with Rust 1.100.1, on 2026-12-28 **[T]**. Huub 100.1.0 with our patches was tested on 2027-01-01 **[T]**.

| Solver | Satisfy | Optimum proved | UNSAT proved | `-a` (15 expected) | `-n 2` | Float variables | Set variables |
|---|---|---|---|---|---|---|---|
| HiGHS | Yes | Yes | Yes | **1 only** | Rejected | Yes, proved | Yes |
| SCIP | Yes | Yes | Yes | **1 only** | Rejected | Yes, proved | Yes |
| CP-SAT | Yes | Yes | Yes | 15, complete | Rejected | No, an error, except for [some objectives](#cp-sat-and-float-variables) | Yes |
| Picat SAT | Yes | Yes | Yes | 15, complete | 2 | No, `UNKNOWN` | Yes |
| Picat CP | Yes | Yes | Yes | 15, complete | 2 | No, `UNKNOWN` | Yes |
| Pumpkin | Yes | Yes | Yes | 15, complete | Rejected | No, an error | Yes |
| Huub | Yes | Yes | Yes | 15, complete | Rejected | No, an error | Yes |

- **Time limit:** on the 14-mark Golomb model HiGHS stopped 0.6 s after a 3 s limit and 0.3 to 0.4 s after a 5 s limit, in 8 runs on the desktop, with one thread and with `-p 2` **[T]**. SCIP stopped within 0.1 s in 16 such runs, before it had found a solution **[T]**. CP-SAT stopped 0.02 to 0.03 s after a 3 s limit in 10 runs, 5 of them with `-p 2`, also before it had found a solution **[T]**. Picat SAT stopped within 0.1 s in 10 runs, and had found a solution each time **[T]**. Picat CP stopped within 0.1 s in 10 runs **[T]**. Pumpkin stopped 0.01 to 0.02 s after a 3 s or a 5 s limit in 20 runs, half of them with `-p 2`, before it had found a solution (2026-12-28) **[T]**. Huub stopped about 0.01 s after a 3 s or a 5 s limit in 16 runs, half of them with `-p 2`, and had found a solution each time (2027-01-01) **[T]**.
- **Threads:** the time limit and `SIGTERM` are now tested with `-p 2` too. Gecode, Chuffed, CBC, HiGHS, SCIP, CP-SAT, Picat SAT, Picat CP, Pumpkin and Huub all accept the flag and leave no process behind **[T]**. CP-SAT [starts 8 workers](https://github.com/google/or-tools/blob/551ad10d94835c99e5e1e684500d3db398c0e345/ortools/flatzinc/cp_model_fz_solver.cc#L3914) for `-p 2` to `-p 7`, and as many as asked for from 8 on **[T]**. With `-a` on a model without an objective it always uses one **[T]**. Picat SAT still uses one core with `-p 4`, and so does Picat CP, to which MiniZinc does not pass the flag, as it does not to Pumpkin and Huub **[T]**. So does SCIP with `-p 4` **[T]**: MiniZinc sets SCIP's `lp/threads`, which the interface to SoPlex does not support **[V]** ([MiniZinc](https://github.com/MiniZinc/libminizinc/blob/2.11.1/solvers/MIP/MIP_scip_wrap.cpp#L817), [SCIP](https://github.com/scipopt/scip/blob/v10.1.1/src/lpi/lpi_spx.cpp)).
- **CP-SAT's memory:** on two small models it needed up to 31 MB with one worker, and up to 96 MB with 8 **[T]**.
- **PaPILO makes SCIP faster**, so we include it. These are medians of 5 seeds on the desktop, on two [minizinc-benchmarks](https://github.com/MiniZinc/minizinc-benchmarks) problems. "Without" means that the presolver is switched off with a parameter **[T]**. Upstream's binary uses TBB in PaPILO and ours does not, which made no difference here.

  | Problem | Ours | Ours without PaPILO | Upstream's binary | Upstream's without PaPILO |
  |---|---|---|---|---|
  | `tpp` | 1.01 s | 1.88 s | 1.01 s | 1.90 s |
  | `bacp` | 0.56 s | 1.06 s | 0.58 s | 1.07 s |

- **SCIP's version** has four numbers in MiniZinc, such as `10.1.1.0` **[T]**.
- **The program `scip`** is in `bin/`, for Picat's `mip` module, which calls it by name. It holds all of SCIP and does not need `libscip.so` **[T]**.
- **Library:** `minizinc` loads HiGHS from `lib/minizinc/highs/` and SCIP from `lib/minizinc/scip/`, also when another `libhighs.so` or `libscip.so` is installed on the system **[T]**. See the [rules for the install tree](architecture.md#install-tree).

### Small constraint models

On 2026-12-24 the [models](../tests/models/) with JSON instances directly included all 118 files listed in MiniZinc 2.11.1's `globals.mzn`, plus `path.mzn`. This measures library coverage. A global can have several overloads and each solver can translate it differently **[T]**.

The [Python reference](../tests/conformance/brute_force/) enumerates the solutions independently. A JSON instance can also fix a decision variable. For example, fixing `opens` to false in [code_pair](../tests/models/code_pair/rejected.json) leaves exactly one pair, `[2, 1]`. All nine configurations reported it infeasible **[T]**.

The [conformance tests](../tests/conformance/test_correctness.py) compare complete solution sets on Gecode, Chuffed, CP-SAT, Pumpkin, Huub and both Picat front ends. CBC, HiGHS and SCIP must return one valid solution or prove infeasibility. The float models use quarter or half units. Solvers without float support must reject them or return `UNKNOWN` without a solution. CP-SAT must solve `whole_price`, in which each float is equal to an integer. The tests also check the diagnostic for a regular expression without built-in Gecode, unequal lengths in MIP `lex_lesseq`, and reified Gecode `cumulatives` **[T]**.

With the [pinned versions](#pins), our builds of 2026-12-27, of 2026-12-28 for Pumpkin, of 2027-01-01 for Huub, SCIP, Chuffed and Pumpkin's patch, and of 2027-01-02 for Picat SAT, have [known failures](../tests/conformance/known_failures.py) in 75 solver and instance combinations across 38 instances, 9 of them on CP-SAT, 12 on Pumpkin and 4 on Huub. Of the 75, 36 returned incorrect or incomplete answers, 13 reported false infeasibility, 9 returned `UNKNOWN` and 17 reported a solver error. Several solvers share the same MiniZinc translation: 4 of CP-SAT's 9 and all 4 of Huub's come from it **[T]**. Models without instance files are counted separately. CP-SAT returns `UNKNOWN` for three models that use `mod` with a potentially negative divisor, and [prints one cost wrongly](#cp-sat-and-float-variables). The search-strategy models (`search_strategy` and `search_strategy_opt`, with 44 satisfaction and 11 optimisation strategies) have known failures only on [Pumpkin](#pumpkins-known-issues) **[T]**.

| Configuration | Examples reproduced on 2026-12-24, on 2026-12-25 for CP-SAT and the later regression cases, and on 2027-01-01 for the cases that came with Huub **[T]** |
|---|---|
| All nine | A one-column orbitope accepts an empty row. |
| CP-SAT | See the [table of its errors](#cp-sat-and-its-flatzinc-front-end). `quotient/negative_mod` isolates `mod` while `quotient/mixed_div` passes. |
| CBC, HiGHS, SCIP | A subcircuit accepts town 3 in a graph of two towns. MiniZinc aborted on the optional Boolean implication in `optional_switch` until the [patch](#minizinc-and-optional-values-sets-and-floats) of 2026-12-25. |
| SCIP | `column_order/binary` returns columns in the wrong order. `team_starts/no_staff_unsat` and `night_shifts` accepted a `cumulative` that is overloaded before time 0, `team_starts/understaffed_unsat` and `repeated_team` ended in an error, `loading_dock` got a wrong optimum and `follow_up` never ended, until [our patches](#scip-and-cumulative) of 2027-01-01. |
| Picat SAT | `van_loads/zero_based` assigns both parcels to van 1 and reports the load in van 0. `optional_trip/two_towns` loses both solutions. `number_rules/count_unsat` accepted `count([x, y], 0) = x`, which has no solution, until [our scripts](#picat-sat-and-small-sums) of 2027-01-02. |
| Gecode | `mailing_list/outside` loses four solutions. `set_order/singletons` puts `{2}` before `{1}`. `long_jump/negative` fails on negative indexes in `arg_min`/`arg_max`. `float_trend/half_units` and `float_ranking/two_scores` returned wrong answers on equal floats until the [patch](#gecode-and-float-conditions) of 2026-12-26. Restart annotations looped after one solution under `-a` until the [patch](#gecode-and-restarts) of 2026-12-25. |
| Chuffed | `water_supply/directed_tree` selects the wrong root. `powers/positive` lost `(3, 1, 3)` until the [patch](#chuffed-and-powers) of 2026-12-25, and `powers/signed` stopped with an error until the second patch there. `indomain_middle` and `indomain_random` stopped with an error until [another](#chuffed-and-value-choices). `disjunctive_strict` with a duration of 0, `regular` over one variable and an `element` without a possible value failed until [three patches](#chuffed-and-crashes-on-small-constraints) of 2027-01-01. |
| Both Picat front ends, Chuffed and Pumpkin | `excluded_price/fixed` leaves a test declaration in FlatZinc. Chuffed and Pumpkin report an error, and both Picat front ends return `UNKNOWN`. |
| Pumpkin | See [its known issues](#pumpkins-known-issues). |
| Huub | Only the shared errors, with [our patches](#huubs-patches). |

A known failure is still compared with the correct solutions. A change in exit code, status or solution count fails the check. A correct answer gives a strict `XPASS`. To see the underlying assertion for one case, run `uv run pytest tests/conformance --target archive --solver picat -k zero_based --runxfail` after assembling the archive.

### Choco launcher

Choco's Java entry point works, but its command line does not match how MiniZinc calls solvers **[T]**:

1. `-a` takes an optional value. MiniZinc sends `-a model.fzn`, so the flag swallows the file name. The file must come first.
2. `-limit=[-1,...]` with `-a` throws `Invalid duration "-1"`. [Upstream's Python launcher](https://github.com/chocoteam/choco-solver/blob/v6.0.5/parsers/src/main/minizinc/fzn-choco.py) uses `-1` when no limit is given.
3. `-limit=[...,2sols]` returns one solution unless `-a` is also set.
4. Upstream's launcher needs Python and asks for `-Xms2G -Xmx8G`, which suits neither a small image nor a memory-limited container.

So we ship a small launcher of our own. These points are also worth reporting upstream.
