# Design notes: local regression testing

This document records the reasoning behind `regression/`'s design, so future
changes (adding `luh2`/`lupft` targets, revisiting CI, etc.) start from the
same context instead of re-deriving it. `README.md` in this directory covers
usage; this file covers *why* it looks the way it does.

## Problem

The repo had no regression coverage for its actual data-producing code paths
(`fates-landusedata luh2`, `fates-landusedata lupft`, and the standalone
`src/constantlanduse/calculate_luh2_secondary_agedist.py`). Existing
`tests/` only cover small helper functions.

The binding constraint is input data size: the real LUH2/LUH3 historical
files and CLM5 THESIS files are multi-GB, with the largest single file
around 14GB. They live outside the repo (downloaded by users from
luh.umd.edu / GDEX / input4MIPs per `README.md`) and are not realistic to
synthesize faithfully or to stage in CI.

## Options considered

**1. GitHub Actions CI with synthetic/downsized fixtures + baselines stored
as GitHub Release assets.** This was the initial plan: three path-filtered
workflows (one per run option), each comparing fresh output against a
baseline NetCDF stored as an asset on a dedicated release (chosen over
Actions artifacts specifically because artifacts expire — 90-day max
retention — which is wrong for a "stable known-good" baseline that should
only change when a maintainer deliberately updates it; Release assets never
expire and don't need a refresh job to dodge that limit). This was
abandoned in favor of option 2 below, at the user's direction, mainly
because:
- GitHub-hosted runners have ~14GB of *usable* disk, which is already
  tight-to-insufficient for the largest real input alone, let alone its
  intermediate regridding output. Even with synthetic fixtures standing in
  for the real files, synthetic data risks silently diverging from real
  data's structure/edge cases over time, giving false confidence.
- Building faithful synthetic fixtures for `luh2`/`lupft` (which need
  LUH2 static + states/transitions/management + four CLM5 THESIS files,
  each with specific required variables) is nontrivial and doesn't
  exercise the actual production inputs.

**2. Local developer CLI pointed at real input data (chosen).** A script a
developer runs by hand, before/after a code change, against their own real
downloaded datasets, storing/comparing against a baseline in a local
directory they choose. No CI, no synthetic data, no disk-size problem — the
developer's machine already has (or can access) the real files needed for
their own development work.

The tradeoff accepted: this isn't automatic on every PR. It depends on a
human remembering to run it. That was an explicit, deliberate choice given
the data-size constraint; it could be revisited later (e.g. a self-hosted
runner with the real datasets staged, which would let option 1's workflow
shape be reinstated almost as-is) if that infrastructure becomes available.

## Design of the chosen approach

- **Scope for the first pass: `constantlanduse` only.** `luh2`/`lupft` are
  deferred, not rejected — the tool is structured so adding them later is
  additive, not a redesign.
- **Plugin-style targets** (`regression/targets/`): each run option is a
  module implementing `add_arguments`/`run`/`default_baseline_name` from
  `targets/base.py`, registered in a `TARGETS` dict in
  `regression_test.py`. Adding `luh2` or `lupft` means writing one new
  module and one registry line, not touching the CLI/comparison machinery.
- **Reuse production code paths directly**, not reimplementations.
  `targets/constantlanduse.py` loads
  `src/constantlanduse/calculate_luh2_secondary_agedist.py` via
  `importlib.util.spec_from_file_location` (it's a standalone script, not
  part of the installed `landusedata` package) and calls its
  `run_workflow(...)` function directly, so the regression harness can
  never drift from what the real script actually does.
- **`-g`/`-c` are mutually exclusive and explicit** rather than one "smart"
  mode, matching exactly what was asked for: generate vs. compare are
  different operations with different risk profiles (one overwrites a
  baseline, the other doesn't) and shouldn't be inferred.
- **`--baseline-dir` has no default and is required.** This is deliberate:
  a default location would risk a baseline file (built from real,
  potentially sensitive/large data) accidentally ending up inside the git
  repo. Forcing an explicit choice avoids that class of mistake entirely.
- **Compare mode checks the baseline exists *before* running the target.**
  This was a bug caught during manual testing: the first implementation ran
  the (potentially hours-long, on real 14GB inputs) computation first and
  only checked for a missing baseline afterward. Fixed to fail fast.
- **`compare.py` collects every mismatch, not just the first.** A single
  `-c` run should tell the developer everything that changed in one pass
  rather than requiring repeated runs to discover each difference.
- **Pass-through CLI args mirror the underlying script's own flags**
  (`--year-to-calc-steadystate`, `--nages`, `--age-mature`, etc., with the
  same names/defaults) so a regression run can reproduce the same
  parameters as a real run, rather than inventing a separate parameter
  surface.

## Related finding (fixed separately, not in this branch)

While smoke-testing this harness, a latent bug was found in
`calculate_luh2_secondary_agedist.py`: `fit_piecewise_harvest_rates()`
called `scipy.optimize.curve_fit` directly against
`piecewise_exponential_cumulative`, whose `m` (age_mature) parameter
defaults to the module constant `DEFAULT_AGE_MATURE` (94) — the actual
`--age-mature` CLI value was never threaded through to the curve fit. Any
run with a non-default `--age-mature`, or with `--nages` smaller than 94,
silently used the wrong value or raised `IndexError`. This was fixed on a
separate branch (`fix-constantlanduse-age-mature`, off `main`, commit
`94f523c`) by binding `age_mature` via `functools.partial` before passing
it to `curve_fit`. It's unrelated to the regression-harness design itself
but is recorded here because it was discovered through exercising this
tool, and because it's the kind of latent bug this harness exists to catch
automatically in the future.

## Open items for future design updates

- `scipy` and `matplotlib` are required by `calculate_luh2_secondary_agedist.py`
  but are not declared in `pyproject.toml`. Worth fixing independently of
  this harness (e.g. a `constantlanduse` extras group).
- `luh2` and `lupft` targets are not yet implemented. Each needs several
  input files (see each subcommand's required args in root `README.md`);
  the `--input` convention used for `constantlanduse` (one file) won't
  generalize as-is — likely each target should define its own
  input-file arguments on its subparser rather than sharing a single
  `--input` flag.
- Revisit whether a CI path (option 1 above) becomes worthwhile later if a
  self-hosted runner with the real datasets staged becomes available.
