#!/usr/bin/env python
"""Local regression-test CLI for tools-fates-landusedata run options.

Runs a given tool against user-supplied real input data and either records
the output as a new baseline (-g) or compares fresh output against an
existing baseline (-c). Baselines are stored wherever the user points
--baseline-dir; nothing is written into the git repo.

Example:
    python regression/regression_test.py constantlanduse \\
        --input /data/LUH2/luh2_combined.nc \\
        --baseline-dir /data/fates_regression_baselines \\
        -g

    python regression/regression_test.py constantlanduse \\
        --input /data/LUH2/luh2_combined.nc \\
        --baseline-dir /data/fates_regression_baselines \\
        -c
"""

import argparse
import sys
import tempfile
from pathlib import Path

import xarray as xr

from compare import compare_datasets
from targets import constantlanduse

TARGETS = {
    "constantlanduse": constantlanduse,
}


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="target", required=True)

    for name, module in TARGETS.items():
        subparser = subparsers.add_parser(name, help=f"regression test the {name} tool")

        mode_group = subparser.add_mutually_exclusive_group(required=True)
        mode_group.add_argument(
            "-g", "--generate", action="store_true",
            help="run the tool and write/overwrite the baseline",
        )
        mode_group.add_argument(
            "-c", "--compare", action="store_true",
            help="run the tool and compare its output against the existing baseline",
        )

        subparser.add_argument(
            "--baseline-dir", required=True, type=Path,
            help="local directory where baselines are stored (not committed to git)",
        )
        subparser.add_argument(
            "--baseline-name", default=None,
            help="baseline filename within --baseline-dir (default is target-specific)",
        )
        subparser.add_argument(
            "--rtol", type=float, default=1e-6,
            help="relative tolerance for numeric comparison (default: 1e-6)",
        )
        subparser.add_argument(
            "--atol", type=float, default=1e-9,
            help="absolute tolerance for numeric comparison (default: 1e-9)",
        )
        subparser.add_argument(
            "--keep-output", default=None, type=Path,
            help="also save the freshly generated output to this path",
        )

        module.add_arguments(subparser)

    return parser


def main(argv=None):
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    target = TARGETS[args.target]

    baseline_name = args.baseline_name or target.default_baseline_name(args)
    baseline_path = args.baseline_dir / baseline_name

    # Fail fast on a missing baseline before running the (potentially very
    # expensive, on real multi-GB inputs) target computation.
    if args.compare and not baseline_path.exists():
        print(
            f"error: no baseline found at {baseline_path}; run with -g first",
            file=sys.stderr,
        )
        return 2

    print(f"Running {args.target} regression target...")
    dataset = target.run(args)
    encoding = target.output_encoding(dataset)

    if args.generate:
        args.baseline_dir.mkdir(parents=True, exist_ok=True)
        dataset.to_netcdf(baseline_path, encoding=encoding)
        print(f"Baseline written to {baseline_path}")
        return 0

    # Compare mode
    if args.keep_output is not None:
        actual_path = args.keep_output
        dataset.to_netcdf(actual_path, encoding=encoding)
    else:
        tmp = tempfile.NamedTemporaryFile(suffix=".nc", delete=False)
        tmp.close()
        actual_path = Path(tmp.name)
        dataset.to_netcdf(actual_path, encoding=encoding)

    try:
        baseline_ds = xr.open_dataset(baseline_path)
        actual_ds = xr.open_dataset(actual_path)
        diffs = compare_datasets(baseline_ds, actual_ds, rtol=args.rtol, atol=args.atol)
    finally:
        if args.keep_output is None:
            actual_path.unlink(missing_ok=True)

    if diffs:
        print(f"REGRESSION DETECTED: {len(diffs)} difference(s) from baseline {baseline_path}")
        for diff in diffs:
            print(f"  - {diff}")
        return 1

    print(f"OK: output matches baseline {baseline_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
