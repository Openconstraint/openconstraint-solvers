# Phase 1: One Path, End to End — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build MiniZinc, CBC, Gecode and Chuffed from pinned source into one tested package, as an OCI image and a Linux archive, on Docker and Podman.

**Architecture:** `ocs`, a small Python CLI, downloads and checks sources, builds each component offline into a `FROM scratch` image, exports those images, and merges them into one tree. The runtime image and the archive are made from that same tree. Conformance tests run the tree through `minizinc --json-stream` in three places: Docker, Podman and the unpacked archive.

**Tech Stack:** Python 3.12+ with uv, pytest, pytest-xdist, pyelftools, ruff. Docker 28+ or Podman 4.9+. GitHub Actions.

**Spec:** [docs/architecture.md](../../architecture.md), Phase 1 of [docs/roadmap.md](../../roadmap.md), pins in [docs/solver-matrix.md](../../solver-matrix.md).

## Global Constraints

- Every source needs a version, a full commit and a SHA-256. Every image needs a digest.
- No Docker Hub pulls in builds or tests.
- Builds run with `--network none`.
- Every `Containerfile` must build and run with Docker and with Podman.
- A `Containerfile` never names another local image in `FROM` or `COPY --from`.
- Binaries need glibc 2.28 at most, and only libraries from glibc or our own tree.
- Give each solver its own library directory.
- Python is for development only. It must not be in the runtime image or archive.
- The CLI calls the container tool as a subprocess. No daemon API.
- Image name: `ghcr.io/openconstraint/minizinc-solvers`. Default branch: `master`. Licence: Apache-2.0.
- English for all repository content. Never commit build output, downloaded sources or binaries.
- Build image: `quay.io/pypa/manylinux_2_28_x86_64@sha256:70ef1f19865cfe172f19bc340a8937d119f29a00822803ae3f1880a6e5ae4de7`
- Base image: `public.ecr.aws/docker/library/debian@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979`

## Review Focus

1. **`docker` is really Podman.** `DOCKER_HOST` can point the Docker command at Podman, as on the maintainer's machine. Expect a clear error, not a "Docker" result that tested Podman. (Task 4)
2. **An interrupted download.** A truncated file in the cache must be fetched again, not reported as a wrong checksum forever. (Task 2)
3. **Stray files in a component directory.** An editor backup or `.DS_Store` must not trigger a 20-minute rebuild. (Task 3)
4. **Awkward install locations.** The archive must work from a path with spaces, and through a symlink such as `/usr/local/bin/minizinc`. (Task 8)
5. **An arbitrary user ID.** Kubernetes platforms may run the image as a UID that is not in `/etc/passwd`. It must still solve. (Task 8)

## Files

| File | Responsibility |
|---|---|
| `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore` | Project setup. `.gitignore` covers `.ocs/` and `.venv/` |
| `toolchains.toml` | Build and base image digests, platform, licence allowlist |
| `components/<name>/component.toml` | Pins, licences, capabilities |
| `components/<name>/Containerfile` | Build recipe |
| `components/<name>/NOTICE` | Notices that upstream keeps only inside source files |
| `dist/Containerfile` | `runtime` and `dist` targets |
| `src/ocs/manifest.py` | Load and validate TOML |
| `src/ocs/sources.py` | Download, verify, extract licence files |
| `src/ocs/keys.py` | Component keys and image tags |
| `src/ocs/engine.py` | The only module that runs `docker` or `podman` |
| `src/ocs/build.py` | Build one component and what it needs |
| `src/ocs/elf.py` | Library and glibc checks |
| `src/ocs/assemble.py` | Merge, `manifest.json`, images, archive |
| `src/ocs/runner.py` | Run MiniZinc in a target and parse its output |
| `src/ocs/cli.py` | Argument parsing only |
| `tests/unit/` | Fast tests, no containers |
| `tests/models/`, `tests/conformance/` | Models, checkers, conformance cases |
| `.github/workflows/` | `build-test.yml` (reusable), `pull-request.yml`, `master.yml` |

Working files go in `.ocs/`: `sources/<sha256>`, `work/`, `trees/<engine>/`, `dist/<engine>/`.

---

### Task 1: Project setup and manifests

**Files:**
- Create: `pyproject.toml`, `.python-version` (`3.13`), `.gitignore`, `toolchains.toml`, `src/ocs/__init__.py`, `src/ocs/manifest.py`
- Test: `tests/unit/test_manifest.py`

**Interfaces:**
- Produces (all dataclasses frozen):

```python
class ManifestError(ValueError): ...
class Source:    name: str; repo: str; ref: str; commit: str; url: str; sha256: str; license_files: dict[str, str]
class Solver:    id: str; capabilities: frozenset[str]; time_limit_grace: float  # seconds, default 5.0
class Component: name: str; version: str; licenses: tuple[str, ...]; needs: tuple[str, ...]; sources: tuple[Source, ...]; solver: Solver | None; dir: Path; raw: dict
class Toolchain: build_image: str; base_image: str; platform: str; cpu_baseline: str; allowed_licenses: frozenset[str]
CAPABILITIES = frozenset({"all_solutions", "num_solutions", "intermediate_solutions", "float_vars", "set_vars"})
def load_toolchain(path: Path) -> Toolchain
def load_component(dir: Path) -> Component
def load_components(root: Path) -> dict[str, Component]      # every root/*/component.toml, checks needs
def build_order(components: dict[str, Component], names: Iterable[str]) -> list[str]  # needs first
```

- [x] **Step 1: Create the project files**

`pyproject.toml`: package `ocs` in `src/`, `requires-python = ">=3.12"`, script `ocs = "ocs.cli:main"`, no runtime dependencies, dev group `pytest`, `pytest-xdist`, `pyelftools`, `pyyaml` (for the workflow tests), `ruff`. Set pytest `testpaths = ["tests/unit"]`. Run `uv lock`.

`toolchains.toml`:

```toml
build_image  = "quay.io/pypa/manylinux_2_28_x86_64@sha256:70ef1f19865cfe172f19bc340a8937d119f29a00822803ae3f1880a6e5ae4de7"
base_image   = "public.ecr.aws/docker/library/debian@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979"
platform     = "linux-amd64"
cpu_baseline = "x86-64"
allowed_licenses = ["Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "BSL-1.0", "EPL-1.0", "EPL-2.0", "MIT", "MPL-2.0", "Unicode-DFS-2016"]
```

- [x] **Step 2: Write the failing tests**

A `write(tmp_path, **changes)` helper writes a valid one-source `component.toml` and applies changes.

```python
def test_loads_valid_component(tmp_path):
    c = load_component(write(tmp_path))
    assert (c.name, c.sources[0].commit, c.solver.time_limit_grace) == ("demo", "a" * 40, 5.0)

@pytest.mark.parametrize("change, message", [
    ({"commit": "abc123"}, "commit"),                 # not 40 hex characters
    ({"sha256": "xyz"}, "sha256"),
    ({"url": "http://example.org/a.tar.gz"}, "https"),
    ({"licenses": []}, "licenses"),
    ({"capabilities": ["flies"]}, "flies"),
    ({"extra_key": 1}, "extra_key"),                  # typos must not pass silently
    ({"name": "other"}, "directory"),                 # name must equal the directory name
])
def test_rejects_bad_component(tmp_path, change, message):
    with pytest.raises(ManifestError, match=message):
        load_component(write(tmp_path, **change))

def test_toolchain_images_need_digests(tmp_path): ...   # "debian:13-slim" raises ManifestError matching "digest"
def test_unknown_need_is_rejected(tmp_path): ...        # needs = ["ghost"] raises ManifestError matching "ghost"
def test_build_order_puts_needs_first(tmp_path):
    assert build_order(components, ["minizinc"]) == ["cbc", "minizinc"]
def test_cycle_is_rejected(tmp_path): ...               # a needs b, b needs a: ManifestError matching "cycle"
def test_repository_manifests_load():
    load_toolchain(ROOT / "toolchains.toml"); load_components(ROOT / "components")
```

- [x] **Step 3: Run** `uv run pytest tests/unit/test_manifest.py`. Expected: FAIL, `ocs.manifest` has no `load_component`.
- [x] **Step 4: Implement `src/ocs/manifest.py`** with `tomllib`. `load_components` returns `{}` when the directory does not exist yet.
- [x] **Step 5: Run the tests again, and** `uv run ruff check .` Expected: PASS.
- [x] **Step 6: Commit** `feat: add project setup and component manifests`

---

### Task 2: Sources and licence files

**Files:**
- Create: `src/ocs/sources.py`, `src/ocs/cli.py`
- Test: `tests/unit/test_sources.py`

**Interfaces:**
- Consumes: `Component`, `Source`, `Toolchain`, `load_components`, `load_toolchain`
- Produces:

```python
class SourceError(RuntimeError): ...
def fetch(source: Source, cache: Path) -> Path                    # cache/<sha256>, verified on every call
def extract_licenses(component: Component, cache: Path, dest: Path) -> None
def license_problems(component: Component, toolchain: Toolchain) -> list[str]   # empty means it may be published
def main(argv: list[str] | None = None) -> int                    # cli.py
```

- `extract_licenses` writes `dest/<component>/<source>/<path with "/" replaced by "__">`, and copies `NOTICE` to `dest/<component>/NOTICE` when the component has one.
- `ocs licenses` prints each component's licences, fetches its sources, checks every licence hash, and exits 1 on any problem.

- [x] **Step 1: Write the failing tests.** Serve archives from a local `http.server` fixture and patch `ocs.sources._require_https` off for them.

```python
def test_fetch_verifies_and_caches(server, tmp_path): ...       # second call makes no request
def test_truncated_cache_file_is_fetched_again(server, tmp_path):
    path = fetch(src, tmp_path); path.write_bytes(path.read_bytes()[:10])
    assert sha256(fetch(src, tmp_path)) == src.sha256
def test_wrong_download_is_rejected_and_not_cached(server, tmp_path):
    with pytest.raises(SourceError, match="expected .* got"): fetch(bad_src, tmp_path)
    assert not any(tmp_path.iterdir())
def test_changed_licence_file_is_reported(...): ...             # SourceError names the component, file and both hashes
def test_missing_licence_file_is_reported(...): ...             # SourceError names the file
def test_license_problems():
    assert license_problems(mit_component, toolchain) == []
    assert "AGPL-3.0-only" in license_problems(agpl_component, toolchain)[0]
    assert "no licence file" in license_problems(component_with_unlicensed_source, toolchain)[0]
```

- [x] **Step 2: Run them.** Expected: FAIL on import.
- [x] **Step 3: Implement.** Download to a temporary file in the cache directory, hash while writing, then `os.replace`. Read licence files with `tarfile`, dropping the first path component. Never extract the whole archive.
- [x] **Step 4: Run the tests.** Expected: PASS.
- [x] **Step 5: Commit** `feat: fetch pinned sources and check licence files`

---

### Task 3: Component keys

**Files:**
- Create: `src/ocs/keys.py`
- Test: `tests/unit/test_keys.py`

**Interfaces:**
- Consumes: `Component`, `Toolchain`, `build_order`
- Produces:

```python
IMAGE = "ghcr.io/openconstraint/minizinc-solvers"
def component_keys(components: dict[str, Component], toolchain: Toolchain) -> dict[str, str]  # name -> 64 hex
def component_tag(component: Component, toolchain: Toolchain, key: str) -> str
# f"{IMAGE}/components/{name}:{version}-{platform}-{key[:16]}"
```

A key is the SHA-256 of canonical JSON holding: a format number (`1`), the manifest without its `solver` table, the path, executable bit and SHA-256 of each other file in the directory, the build image, the platform, the CPU baseline, and the keys of the components in `needs`. Skip files whose name starts with `.` or ends with `~`.

- [x] **Step 1: Write the failing tests** on a temporary copy of a `cbc` / `minizinc` (needs cbc) / `gecode` set.

```python
def changed(before, after): return {n for n in before if before[n] != after[n]}

def test_recipe_change_rebuilds_component_and_dependents_only(...):
    append(cbc / "Containerfile", "# x");  assert changed(k0, keys()) == {"cbc", "minizinc"}
def test_leaf_change_rebuilds_only_itself(...):          # gecode/Containerfile -> {"gecode"}
def test_toolchain_change_rebuilds_everything(...):      # new build_image -> all three
def test_capability_change_rebuilds_nothing(...):        # [solver] edit -> set()
def test_editor_and_hidden_files_are_ignored(...):       # .DS_Store, Containerfile~ -> set()
def test_executable_bit_counts(...):                     # chmod +x on a launcher -> {"gecode"}
def test_tag_format(...):
    assert re.fullmatch(r"ghcr\.io/openconstraint/minizinc-solvers/components/gecode:6\.6\.3-linux-amd64-[0-9a-f]{16}", tag)
```

- [x] **Step 2: Run them.** Expected: FAIL on import.
- [x] **Step 3: Implement, then run again.** Expected: PASS.
- [x] **Step 4: Commit** `feat: compute content keys for components`

---

### Task 4: Container engine

**Files:**
- Create: `src/ocs/engine.py`
- Test: `tests/unit/test_engine.py`

**Interfaces:**
- Produces:

```python
class EngineError(RuntimeError): ...
class Engine:
    name: str                                    # "docker" or "podman"
    def __init__(self, name: str, run=subprocess.run): ...
    def verify(self) -> None
    def build(self, context: Path, tag: str, *, target: str | None = None, build_args: Mapping[str, str] | None = None) -> None
    def exists(self, tag: str) -> bool           # in the local store
    def pull(self, tag: str) -> bool             # False if the registry does not have it
    def push(self, tag: str) -> None
    def export(self, tag: str, path: str, dest: Path) -> None   # create, cp, rm
    def run_command(self, tag: str, *, mounts: Mapping[Path, str] | None = None, env: Mapping[str, str] | None = None, entrypoint: str | None = None, user: str | None = None) -> list[str]
def default_engine() -> str                      # $OCS_ENGINE, else podman if installed, else docker
```

- `verify` for Docker runs `docker version --format '{{range .Server.Components}}{{.Name}};{{end}}'`. Podman's server answers `Podman Engine;Conmon;OCI Runtime (crun);Engine;`. Real Docker answers `Engine;containerd;runc;docker-init;`.
- `build` always passes `--network none` and `-f <context>/Containerfile`. For Docker it adds `--load`, which the `docker-container` driver needs.
- `run_command` always returns the restricted settings: `run --rm --network none --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges`. Mounts are read-only.

- [x] **Step 1: Write the failing tests** with a fake `run` that records commands.

```python
def test_docker_connected_to_podman_is_rejected():
    with pytest.raises(EngineError, match="DOCKER_HOST.*--engine podman"):
        Engine("docker", run=answers("Podman Engine;Conmon;OCI Runtime (crun);Engine;")).verify()
def test_real_docker_is_accepted(): ...                  # "Engine;containerd;runc;docker-init;"
def test_build_is_offline_on_both_engines(): ...         # "--network", "none" adjacent in both
def test_only_docker_gets_load(): ...
def test_run_command_is_restricted(): ...                # every flag listed above is present
def test_export_removes_container_when_copy_fails(): ... # rm still called, EngineError raised
def test_failed_build_shows_last_lines_of_output(): ...  # EngineError contains the tail of stderr
```

- [x] **Step 2: Run them** (FAIL), **implement, run again** (PASS).
- [x] **Step 3: Check against the real engines.** Run `uv run python -c "from ocs.engine import Engine; Engine('podman').verify()"`, then the same for Docker with `DOCKER_HOST=unix:///var/run/docker.sock`. Both exit 0.
- [x] **Step 4: Commit** `feat: add container engine wrapper`

---

### Task 5: Build the first component: Chuffed

**Files:**
- Create: `src/ocs/build.py`, `components/chuffed/component.toml`, `components/chuffed/Containerfile`, `components/chuffed/NOTICE`
- Modify: `src/ocs/cli.py`
- Test: `tests/unit/test_build.py`

**Interfaces:**
- Consumes: everything above
- Produces:

```python
@dataclass(frozen=True)
class Project: root: Path; components: dict[str, Component]; toolchain: Toolchain; keys: dict[str, str]; work: Path
def load_project(root: Path) -> Project                                     # work = root / ".ocs"
def prepare_context(project, name: str, dep_files: dict[str, Path], dest: Path) -> None
def build_component(project, name: str, engine: Engine, *, push: bool = False) -> str   # returns the image tag
```

- Context layout: the component's own files, `sources/<source name>.tar.gz`, `licenses/` from `extract_licenses`, `deps/<component>/` from the dependency's `/dev-files`.
- Order of work: use the local image, else pull, else build the needs and then the component. Build arguments: `BUILD_IMAGE`, `JOBS` (CPU count).
- `push=True` first calls `license_problems` and raises `BuildError` listing them.
- `ocs build <name>... [--engine E] [--push]`. No names means all components.

- [x] **Step 1: Write the failing tests** with a fake `Engine`.

```python
def test_context_contents(...): ...                       # exact relative file list for a component with one need
def test_existing_image_is_not_built(...): ...            # exists() True -> no build call
def test_pulled_image_is_not_built(...): ...
def test_needs_are_built_first(...): ...                  # build calls: ["cbc", "minizinc"]
def test_push_refuses_unlicensed_component(...):
    with pytest.raises(BuildError, match="AGPL-3.0-only"): build_component(p, "bad", engine, push=True)
    assert engine.pushed == []
```

- [x] **Step 2: Run them** (FAIL), **implement `build.py` and the CLI command, run again** (PASS).
- [x] **Step 3: Add the Chuffed component**

```toml
name     = "chuffed"
version  = "0.14.0"
licenses = ["MIT"]
needs    = []

[[source]]
name   = "chuffed"
repo   = "https://github.com/chuffed/chuffed"
ref    = "0.14.0"
commit = "f698d5623bb0c2bcd497388ba966f0436d62caf4"
url    = "https://codeload.github.com/chuffed/chuffed/tar.gz/f698d5623bb0c2bcd497388ba966f0436d62caf4"
sha256 = "099fcfa9523f109a634c5d14a6575cdcde36a3d76ef6b1304a5cf8c1dcd3c680"
[source.license_files]
"LICENSE" = "66e1a8cf3ac3906253e91ed59116bfbab2e318ff70acda2060b5343da51475b3"

[solver]
id           = "org.chuffed.chuffed"
capabilities = ["all_solutions", "num_solutions", "intermediate_solutions", "set_vars"]
```

`NOTICE`: the MiniSat copyright and permission text from the top of `chuffed/support/heap.h`, and a line saying `thirdparty/MurmurHash3` is public domain by Austin Appleby.

`Containerfile`, which the other recipes follow:

```dockerfile
# check=skip=InvalidDefaultArgInFrom
ARG BUILD_IMAGE
FROM ${BUILD_IMAGE} AS build
ARG JOBS=4
COPY sources/ /sources/
RUN mkdir /src && tar -xzf /sources/chuffed.tar.gz -C /src --strip-components=1 \
 && cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_INSTALL_PREFIX=/install -DCMAKE_INSTALL_LIBDIR=lib \
      -DCMAKE_EXE_LINKER_FLAGS="-static-libstdc++ -static-libgcc -Wl,--as-needed" \
 && cmake --build /build -j "${JOBS}" --target install \
 && mkdir -p /tree/bin && cp -a /install/bin/fzn-chuffed /tree/bin/ && strip /tree/bin/fzn-chuffed \
 && cp -a /install/share /tree/

FROM scratch
COPY --from=build /tree/ /tree/
COPY licenses/ /tree/licenses/
```

- [x] **Step 4: Run** `uv run ocs build chuffed`, twice. Expected: the first run builds (about 20 s on 20 cores), the second reports the existing image.
- [x] **Step 5: Commit** `feat: build Chuffed as the first component`

---

### Task 6: Gecode, CBC and MiniZinc

**Files:**
- Create: `components/{gecode,cbc,minizinc}/component.toml`, `Containerfile`; `components/minizinc/NOTICE`

**Interfaces:**
- Consumes: the recipe shape from Task 5
- Produces: `/tree/bin/fzn-gecode`, `/tree/bin/minizinc`, `/tree/share/minizinc/**`; CBC's `/dev-files/{include,lib}`

- [x] **Step 1: Gecode 6.6.3.** Use the manifest in `docs/architecture.md`, with a second licence file `gecode/third-party/boost/LICENSE_1_0.txt` = `c9bff75738922193e67fa726fa225535870d2aa1059f91452c411736284ad566` and capabilities `all_solutions, num_solutions, intermediate_solutions, float_vars, set_vars`. Extra CMake flags: `-DBUILD_SHARED_LIBS=OFF -DBUILD_TESTING=OFF -DGECODE_ENABLE_QT=OFF -DGECODE_ENABLE_GIST=OFF -DGECODE_ENABLE_MPFR=OFF -DGECODE_ENABLE_EXAMPLES=OFF`. Ship `bin/fzn-gecode` and `share`.

- [x] **Step 2: CBC 2.10.13.** Licences `EPL-2.0`, `EPL-1.0`. Five sources, each with URL `https://codeload.github.com/coin-or/<Repo>/tar.gz/<commit>`:

| name | repo | ref | commit | sha256 |
|---|---|---|---|---|
| cbc | Cbc | releases/2.10.13 | `8e898d0a4ab7bb5b202c2ebbf3f2d2c0823c1e9d` | `4cbad43146ca6c730067fb3a482f8d5e2d9b7b936a2727ad057b5f3cf6f1bbd0` |
| clp | Clp | releases/1.17.11 | `9310c186d546e21d482be3455166ee6fb4cd6302` | `d3e9e3217d48431569246c908229c51a42e4b689b72200751066d86c41b37135` |
| cgl | Cgl | releases/0.60.10 | `1a63715dbb33997701b896f62afec7651a2b3cac` | `a15909a60b1bb2e85724ee01c41f9a1b2cf0e2a12a517e3e3ee474a471ab0b41` |
| osi | Osi | releases/0.108.12 | `b3dbb7c910a9992717b1107542606262296a0e7e` | `5e5de95cc6f52b4f94291e5804197bdba656d6e750e8b20f66fab4a58fc35896` |
| coinutils | CoinUtils | releases/2.11.13 | `1f3484e0578944a506452e1e35360c09e1490315` | `34e8fb10aa35ae3139d297fc962cf18ab7e92fa7425ab1e9c6b7de3e677209c9` |

In every one, `LICENSE` = `5af94e656b0a51f0694901e8ee715dfb738ab65b88e8e2b9c52fa80340fa1500` and `<Repo>/LICENSE` = `0076749b626931ea5aaee25ddd5019fbfd96da78243cc0d5bd24fe246500981f`.

`[solver]`: id `org.minizinc.mip.coin-bc`, capabilities `float_vars, set_vars`, `time_limit_grace = 15.0`.

Unpack `cbc` into `/src`, move the inner `CoinUtils`, `Osi`, `Clp` and `Cgl` directories of the others into `/src`, and build in `/build`:

```sh
/src/configure --prefix=/dev-files --disable-shared --enable-static --with-pic \
  --disable-zlib --disable-bzlib --without-blas --without-lapack --enable-cbc-parallel \
  CFLAGS="-O3 -DNDEBUG" CXXFLAGS="-O3 -DNDEBUG -std=c++14"
```

The final stage copies `/dev-files/` and `licenses/`. CBC puts no program in the tree.

- [x] **Step 3: MiniZinc 2.11.1.** `needs = ["cbc"]`, no `[solver]`, licences `MPL-2.0`, `MIT`, `Unicode-DFS-2016`:

| name | repo, ref, commit | url | sha256 | licence files |
|---|---|---|---|---|
| minizinc | MiniZinc/libminizinc, 2.11.1, `800ffdc5e8f2b2597ea6076f75d4da8050fff024` | codeload, by commit | `88d5a2a315eec1804b63dfa4738010e0fcfda00c00e597a5c9a8cd05aaf6332a` | `LICENSE.txt` = `438c2e1e733f0b0d4be900d5de7b452a20bb3be7dc8677e6b1b494590339c504`; `lib/thirdparty/tree_sitter_minizinc/LICENSE` = `4b89d4518bd135ab4ee154a7bce722246b57a98c3d7efc1a09409898160c2bd1` |
| mimalloc | microsoft/mimalloc, v3.5.3, `d4881d338125e1cb7c47ba4cfb398d6f7c0c8d45` | `https://github.com/microsoft/mimalloc/archive/refs/tags/v3.5.3.tar.gz` | `3b4a15153a59905995f7070296ed604bb5ccc00cabb8b93446931aff77224d47` | `LICENSE` = `82ade5d7d9b029044b5fbbc326207fc47c2d44ee4dd71e8a559c36d728217de9` |
| tree-sitter | tree-sitter/tree-sitter, v0.26.12, `808e4b1fc06e269a107c4bd8bd936cc6fde18b00` | `https://github.com/tree-sitter/tree-sitter/archive/refs/tags/v0.26.12.tar.gz` | `428e2b182fe38eddc100d8bd851e47c96921a69281b66abafc25ba4b0aaeeeab` | `LICENSE` = `c5cfb43042b6b72045f4ba997834d0a7786d2793d91680868b5815b39f14fc78`; `lib/src/unicode/LICENSE` = `6a18c5fac70d7860b57f5b72b4e2c9a1ba6b3d2741eef7ff9767c5379364f10d` |
| tree-feller | Dekker1/tree-feller, v0.1.1, `d7fbfcf156cbb4568989841a3dee7090b3028139` | `https://github.com/Dekker1/tree-feller/archive/refs/tags/v0.1.1.tar.gz` | `4a6b463da95ec6a9a1014732df6e77dabdb5e20c95cd9005107d1d4596e92cf9` | `LICENSE` = `73401ecab9bb22185dd5f4f636d7f6d1276a68cb398e3d24fb7c19340222c37f` |

The last three URLs and hashes are the ones MiniZinc's own CMake files use. `NOTICE`: the MIT notice from the top of `lib/thirdparty/miniz.c`.

Unpack each source to `/src/<name>`, `COPY deps/cbc/ /cbc/`, and add these CMake flags:

```
-DOsiCBC_ROOT=/cbc -DFETCHCONTENT_FULLY_DISCONNECTED=ON
-DFETCHCONTENT_SOURCE_DIR_MIMALLOC=/src/mimalloc
-DFETCHCONTENT_SOURCE_DIR_TREE-SITTER=/src/tree-sitter
-DFETCHCONTENT_SOURCE_DIR_TREE_FELLER=/src/tree-feller
```

Ship `bin/minizinc` and `share`. End the build stage with `/tree/bin/minizinc --solvers | grep -q "COIN-BC 2.10.13"`, because MiniZinc silently builds without CBC when it cannot find it.

- [x] **Step 4: Run** `uv run ocs licenses` and `uv run ocs build`. Expected: exit 0. Reference times on a 20-core desktop: Gecode 139 s, CBC 108 s, MiniZinc 61 s.
- [x] **Step 5: Run** `uv run ocs build` **on the other engine.** Expected: exit 0.
- [x] **Step 6: Commit**, one commit per component: `feat: build Gecode`, `feat: build CBC`, `feat: build MiniZinc with CBC`

---

### Task 7: Assemble the tree, images and archive

**Files:**
- Create: `src/ocs/elf.py`, `src/ocs/assemble.py`, `dist/Containerfile`
- Modify: `src/ocs/cli.py`
- Test: `tests/unit/test_elf.py`, `tests/unit/test_assemble.py`

**Interfaces:**
- Produces:

```python
# elf.py
@dataclass(frozen=True)
class ElfInfo: needed: tuple[str, ...]; versions: tuple[str, ...]     # e.g. "GLIBC_2.26", "GLIBCXX_3.4"
def read_elf(path: Path) -> ElfInfo | None                            # None if not a dynamic ELF file
def elf_problems(info: ElfInfo, own_libraries: set[str]) -> list[str]
def check_tree(tree: Path) -> list[str]
# assemble.py
class CollisionError(RuntimeError): ...
def merge_trees(trees: dict[str, Path], dest: Path) -> None
def write_manifest(project: Project, tree: Path, version: str) -> None
def write_archive(tree: Path, dest: Path, top: str) -> None
def assemble(project: Project, engine: Engine, version: str) -> Path   # returns the archive path
```

- Allowed libraries: `libc.so.6 libm.so.6 libpthread.so.0 libdl.so.2 librt.so.1 ld-linux-x86-64.so.2`, plus files in our tree.
- `manifest.json`: `{"schema": 1, "version", "platform", "components": [{"name", "version", "licenses", "key", "sources": [{"name", "url", "commit", "sha256"}]}]}`.
- Local tags: `minizinc-solvers:<version>` and `minizinc-solvers:<version>-dist`. Archive: `.ocs/dist/<engine>/minizinc-solvers-<version>-linux-x86_64.tar.gz`, with one top directory of the same name. Each engine has its own folder, because `minizinc` built by Docker and by Podman is not byte-identical (tested on 2026-12-23).
- `ocs assemble [--engine E] [--version V]`. The version defaults to `dev`.

- [x] **Step 1: Write the failing tests**

```python
def test_rejects_libraries_missing_from_debian_slim():     # the real failure from the design spike
    info = ElfInfo(("libatomic.so.1", "libz.so.1", "libc.so.6"), ("GLIBC_2.26",))
    assert len(elf_problems(info, set())) == 2
def test_rejects_new_glibc(): ...                          # GLIBC_2.29 is a problem; GLIBC_2.28 and GLIBC_2.9 are not (compare as numbers)
def test_rejects_shared_libstdcxx(): ...                   # needed "libstdc++.so.6"
def test_accepts_own_library(): ...                        # needed "libscip.so.10.1", own_libraries has it
def test_collision_names_file_and_both_components(tmp_path):
    with pytest.raises(CollisionError, match=r"lib/libhighs\.so\.1.*highs.*scip"): merge_trees(...)
def test_merge_starts_from_an_empty_directory(tmp_path): ...  # a stale file in dest is gone
def test_archive_is_deterministic(tmp_path): ...           # two calls, different mtimes and umask: same SHA-256
def test_archive_owner_and_modes(tmp_path): ...            # uid 0, gid 0, 0755 or 0644, mtime 0
```

- [x] **Step 2: Run them** (FAIL), **implement, run again** (PASS). Use pyelftools for `read_elf`. Import it only in `elf.py`.
- [x] **Step 3: Write `dist/Containerfile`**

```dockerfile
# check=skip=InvalidDefaultArgInFrom
ARG BASE_IMAGE
FROM scratch AS dist
COPY tree/ /opt/minizinc/

FROM ${BASE_IMAGE} AS runtime
COPY tree/ /opt/minizinc/
ENV PATH=/opt/minizinc/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
USER 65532:65532
WORKDIR /work
ENTRYPOINT ["minizinc"]
```

- [x] **Step 4: Run** `uv run ocs assemble` on both engines. Expected: exit 0, two images, one archive. `podman run --rm minizinc-solvers:dev --version` prints `2.11.1`.
- [x] **Step 5: Commit** `feat: assemble images and archive from one tree`

---

### Task 8: Conformance tests

**Files:**
- Create: `src/ocs/runner.py`, `tests/models/*.mzn`, `tests/conformance/{conftest,checkers,test_solvers,test_package}.py`
- Modify: `src/ocs/cli.py`
- Test: `tests/unit/test_runner.py`, `tests/unit/test_checkers.py`

**Interfaces:**
- Consumes: `Engine.run_command`, `load_project`, the Task 7 images and archive
- Produces:

```python
@dataclass(frozen=True)
class Result: exit_code: int; solutions: list[dict]; status: str | None; errors: list[str]; bad_lines: list[str]; seconds: float; leftover: int
def parse_stream(stdout: str) -> tuple[list[dict], str | None, list[str], list[str]]   # solutions, status, errors, bad lines
def decode(value) -> object                       # turns {"set": [[4, 5], 7]} into {4, 5, 7}, recursively
class ContainerTarget: def __init__(self, engine: Engine, image: str, models: Path, user: str | None = None)
class TreeTarget:      def __init__(self, minizinc: Path, models: Path)
# both: def solve(self, solver: str, model: str, *args: str, term_after: float | None = None) -> Result
```

- Each call runs `minizinc --solver <id> --json-stream --output-mode json <args> <model>` through this script, so leftover processes are counted in the same way everywhere:

```sh
env OCS_MARK="$OCS_ID" "${OCS_MINIZINC:-minizinc}" "$@" & p=$!
[ -n "$OCS_TERM_AFTER" ] && { sleep "$OCS_TERM_AFTER"; kill -TERM "$p"; }
wait "$p"; code=$?; sleep 1; n=0
for file in $(grep -lzx "OCS_MARK=$OCS_ID" /proc/[0-9]*/environ 2>/dev/null); do
  pid=${file#/proc/}; n=$((n+1)); kill -KILL "${pid%/environ}"
done
echo "ocs-probe $code $n" >&2
```

The script must also kill what it counts, and stop a run that never ends (corrected while implementing). A leftover solver keeps the output pipe open, so the archive tests would hang instead of reporting it. The full version is in `src/ocs/runner.py`.

- `seconds` excludes the probe's one-second pause. `TreeTarget` sets `OCS_MINIZINC`, removes `MZN_SOLVER_PATH` and `LD_LIBRARY_PATH` from the environment and uses an empty `HOME`.

- [x] **Step 1: Write failing unit tests** for `parse_stream` (solution, status, error object, a non-JSON line lands in `bad_lines`), `decode` (`{"set": [[4, 5]]}` is `{4, 5}`, `{"set": [1, 3]}` is `{1, 3}`), and each checker below with one right and one wrong solution. Run (FAIL), implement, run (PASS).

- [x] **Step 2: Add the models.** Checkers are plain Python and share no code with MiniZinc.

| Model | Content | Expected |
|---|---|---|
| `queens.mzn` | 10 queens, `q[1..10]` | Any valid placement |
| `knapsack.mzn` | weights `[5,8,3,11,7,9,4,6]`, values `[12,17,6,25,14,19,9,13]`, capacity 26, `x[1..8]` | Optimum 59 |
| `pigeonhole.mzn` | 5 all-different variables in 1..4 | `UNSATISFIABLE` |
| `enumerate.mzn` | `x[1..3]` in 1..3, `x[1]<x[2] \/ x[3]=1` | Exactly 15 distinct solutions |
| `sets.mzn` | `s`, `t` subsets of 1..5, two elements each, disjoint, sum of `s` = 9 | 3 solutions, `s = {4,5}` |
| `floats.mzn` | maximise `3x+4y`, `x+2y<=14`, `3x-y>=0`, `x-y<=2`, both in 0..10 | Feasible within 1e-4; if status is `OPTIMAL_SOLUTION`, 34 within 1e-4 |
| `golomb.mzn` | Golomb ruler with 14 marks, minimise the length | Not solved in the time limit |

- [x] **Step 3: Write `test_solvers.py`**, parametrised over every component that has a `[solver]` table. Every test also asserts `bad_lines == []` and `leftover == 0`.

```python
def test_version_matches_pin          # --solvers-json version starts with component.version
def test_satisfaction                 # queens: checker passes, status is None, exit code 0
def test_optimisation                 # knapsack: last solution is worth 59, status OPTIMAL_SOLUTION
def test_infeasible                   # pigeonhole: no solutions, status UNSATISFIABLE
def test_all_solutions                # enumerate -a. Declared: 15 distinct, ALL_SOLUTIONS. Undeclared: valid ones only, status not ALL_SOLUTIONS
def test_num_solutions                # enumerate -n 2. Declared: 2 distinct. Undeclared: exit code != 0, error mentions `-n'
def test_intermediate_solutions       # knapsack -i. Always: values never decrease, last is 59. Declared: at least 2
def test_sets                         # sets, 10 s limit. Declared: checker passes. Undeclared: no solution and not UNSATISFIABLE
def test_floats                       # floats, 4 s limit. Declared: checker passes. Undeclared: no solution, status ERROR or UNKNOWN
def test_time_limit                   # golomb --time-limit 3000: seconds <= 3 + solver.time_limit_grace
def test_terminate                    # golomb, term_after=2: exit code 143, ends within the grace period
```

Gecode never finishes `floats.mzn` by itself, so the limit there is required.

- [x] **Step 4: Write `test_package.py`**

```python
def test_every_component_has_licence_files         # licenses/<component>/ exists and matches the manifests' hashes
def test_no_python_in_tree                         # no *.py, no file named python*
def test_restrictions_are_in_force                 # container targets: seen from inside, UID 65532, no capabilities, only `lo`, read-only root
def test_arbitrary_user_id                         # container targets: user="12345:0" solves knapsack. Rootless Podman cannot map UIDs above 65535
def test_runs_through_symlink                      # archive target: symlink in another directory
def test_same_tree_everywhere                      # container targets: files and hashes in the dist image == archive
```

- [x] **Step 5: Add** `ocs test [--target docker|podman|archive] [--engine E] [--solver NAME]`, which runs pytest on `tests/conformance`. `--engine` is the default target, and says whose archive to test. The archive target unpacks into a new temporary directory whose name contains a space. Use `-n 4`; mark `test_time_limit` and `test_terminate` with one `xdist_group` so timings are not disturbed.
- [x] **Step 6: Run** all three targets. Expected: all pass. `docker` needs a real Docker daemon: on a machine where `DOCKER_HOST` points at Podman, prefix `DOCKER_HOST=unix:///var/run/docker.sock`.
- [x] **Step 7: Check that the tests can fail.** Remove `num_solutions` from Gecode's manifest and run `uv run ocs test --solver gecode`. Expected: `test_num_solutions` fails. Restore it.
- [x] **Step 8: Commit** `test: add conformance tests for all targets`

---

### Task 9: Continuous integration

**Files:**
- Create: `.github/workflows/build-test.yml`, `pull-request.yml`, `master.yml`, `.github/dependabot.yml`
- Test: `tests/unit/test_workflows.py`

**Interfaces:**
- `build-test.yml` is a reusable workflow (`workflow_call`) with one boolean input, `push`.
- `pull-request.yml` calls it with `push: false` and `permissions: contents: read`.
- `master.yml` calls it with `push: true` and `permissions: contents: read`. Its own `publish` job then needs that call, gets `packages: write`, and publishes the tested images from an artifact (changed after the final review: publishing inside the Docker job did not wait for `check` or for Podman).

- [x] **Step 1: Write the failing test**: every `uses:` of another repository is pinned to a 40-character commit, `pull-request.yml` never grants a write permission, and no workflow uses `pull_request_target`.
- [x] **Step 2: Write the workflows.** Runner `ubuntu-24.04`. Jobs:
  - `check`: `uv sync --locked`, `uv run ruff check .`, `uv run pytest`, `uv run ocs licenses`
  - `package`, matrix `engine: [docker, podman]`, 90-minute limit: `ocs build`, `ocs assemble`, `ocs test --target <engine>`. The Docker job also runs `ocs test --target archive`, and uploads the component images when `push` is true.

  Pins: `actions/checkout` `3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1), `astral-sh/setup-uv` `36300bab3f61b84e19f32b6bd26b7897f3c7e951` (v10.4.2) with `version: "0.14.0"`, `docker/login-action` `8aa5831fb8d48d8f76594c7ddde61ae58019f550` (v4.8.0).

  Four small components fit in one job per engine. Phase 2 adds OR-Tools and should split builds into one job per component.
- [x] **Step 3: Add Dependabot** for `github-actions` and `uv`, weekly.
- [x] **Step 4: Run** `uv run pytest`. Expected: PASS.
- [x] **Step 5: Commit** `ci: build and test on Docker and Podman`
- [x] **Step 6: Ask the maintainer before this step.** It needs a public GitHub repository and a push. Then open a test pull request, confirm both jobs pass, and record the job times in `docs/architecture.md`.
- [ ] **Step 7: The maintainer sets the four new GHCR packages to public.** Until then a pull request cannot pull them, and builds every component itself.

---

### Task 10: Documentation and acceptance

**Files:**
- Modify: `AGENTS.md`, `README.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/solver-matrix.md`

- [x] **Step 1: `AGENTS.md`**: replace the "Commands" section with the working commands: `uv sync`, `uv run pytest`, `uv run ocs licenses|build|assemble|test`, and the `DOCKER_HOST` note from Task 8.
- [x] **Step 2: `README.md`**: add "Build it yourself" with `uv run ocs build` and `uv run ocs assemble`. Keep "Planned usage" for the published image, which arrives in Phase 4.
- [x] **Step 3: Check every Phase 1 criterion** in `docs/roadmap.md` and tick it with the test or command that proves it:

| Criterion | Proof |
|---|---|
| Solvers pass their declared cases | `ocs test`, all targets |
| Docker, Podman, archive at a random path | the three targets |
| Read-only root, non-root, no capabilities, no network | `test_run_command_is_restricted` and the container targets |
| A change rebuilds only what depends on it | `test_recipe_change_rebuilds_component_and_dependents_only` |
| glibc 2.28, no outside libraries | `check_tree` in `ocs assemble` |
| Licence files in the tree | `test_every_component_has_licence_files` |
| CI refuses unlicensed components | `test_push_refuses_unlicensed_component`, `ocs licenses` |
| Free standard runners | Task 9, Step 6 |

- [x] **Step 4: Commit** `docs: record working commands and Phase 1 results`
