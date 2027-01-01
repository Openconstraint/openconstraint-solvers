"""Builds, assembles and tests the openconstraint-solvers package. Not part of what we ship.

`cli.py` is the entry point. Every other module at this level is one command.

The package workflow, in order:

1. `build.py` builds the component images, or reuses existing ones.
2. `assemble.py` makes the images and archive from them.
3. `test.py` runs the conformance tests on the result.

Commands outside that workflow:

- `licenses.py` checks source archives and licence files. It needs no container engine.
- `publish.py` uploads tested component images. Only CI runs it, on `master`.
- `ocs update-base-image` has no module here; it is `update` in `internal/base.py`.

Shared code is in `internal/`. Start with `internal/manifest.py`, which loads the component
manifests and puts components in dependency order.
"""
