# Local regression testing

`regression_test.py` is a local developer tool for checking whether a code
change has altered a tool's numeric output, using your own real input data.
It is intentionally **not** wired into CI: the input datasets (LUH2/LUH3,
CLM5 THESIS files) are multi-GB and live outside the repo, so this is meant
to be run by hand before/after making changes.

Currently supported targets:

- `constantlanduse` — wraps `src/constantlanduse/calculate_luh2_secondary_agedist.py`

## Requirements

In addition to the project's normal dependencies, the `constantlanduse`
target requires `scipy` and `matplotlib` to be installed (these are used by
the underlying script but are not yet declared in `pyproject.toml`):

```sh
pip install scipy matplotlib
# or
conda install scipy matplotlib
```

## Usage

Pick a local directory to store baselines in — any directory you control,
outside the git repo is recommended. Nothing in `--baseline-dir` is ever
written into or read from the repo itself.

Generate a baseline from your current code + real input data:

```sh
python regression/regression_test.py constantlanduse \
    --input /path/to/your/luh2_or_luh3_combined_file.nc \
    --baseline-dir /path/to/your/baselines \
    -g
```

After making a code change, compare fresh output against that baseline:

```sh
python regression/regression_test.py constantlanduse \
    --input /path/to/your/luh2_or_luh3_combined_file.nc \
    --baseline-dir /path/to/your/baselines \
    -c
```

A clean comparison exits `0` and prints `OK: output matches baseline ...`.
A detected difference exits `1` and prints one diagnostic line per variable
that changed (shape mismatch, or max absolute/relative difference). Use
`--keep-output <path>` to also save the freshly generated output somewhere
for manual inspection.

Pass-through options matching the underlying script's own tunable parameters
(`--year-to-calc-steadystate`, `--nages`, `--age-mature`, `--year-luh2-start`,
`--n-age-max`, `--n-ts-out`) are available so a regression run can use the
same settings as a real run; see `--help` for defaults.

If `--baseline-name` is not given, a target-specific default name is used
(for `constantlanduse`, this includes `--year-to-calc-steadystate` since
that materially changes the output). Use `--baseline-name` to keep multiple
scenarios side by side in the same `--baseline-dir`.

## Adding a new target

1. Create `targets/<name>.py` implementing the interface in `targets/base.py`
   (`add_arguments`, `run`, `default_baseline_name`, and optionally
   `output_encoding`).
2. Register it in the `TARGETS` dict in `regression_test.py`.
