"""NetCDF dataset comparison helper for the regression test CLI."""

import numpy as np


def compare_datasets(baseline_ds, actual_ds, rtol=1e-6, atol=1e-9):
    """Compare two xarray Datasets and return a list of diagnostic strings.

    Returns an empty list if the datasets match within tolerance. Collects
    every mismatch found (missing/extra variables, shape mismatches, and
    numeric differences) rather than stopping at the first one.
    """
    diffs = []

    baseline_vars = set(baseline_ds.data_vars)
    actual_vars = set(actual_ds.data_vars)

    missing = sorted(baseline_vars - actual_vars)
    if missing:
        diffs.append(f"variables missing from actual output: {missing}")

    extra = sorted(actual_vars - baseline_vars)
    if extra:
        diffs.append(f"variables present in actual output but not baseline: {extra}")

    for var in sorted(baseline_vars & actual_vars):
        baseline_arr = baseline_ds[var]
        actual_arr = actual_ds[var]

        if baseline_arr.shape != actual_arr.shape:
            diffs.append(
                f"{var}: shape mismatch, baseline={baseline_arr.shape} "
                f"actual={actual_arr.shape}"
            )
            continue

        baseline_vals = baseline_arr.to_numpy()
        actual_vals = actual_arr.to_numpy()

        if not np.allclose(
            baseline_vals, actual_vals, rtol=rtol, atol=atol, equal_nan=True
        ):
            abs_diff = np.abs(baseline_vals - actual_vals)
            max_abs_diff = np.nanmax(abs_diff)
            denom = np.abs(baseline_vals)
            with np.errstate(divide="ignore", invalid="ignore"):
                rel_diff = np.where(denom > 0, abs_diff / denom, 0.0)
            max_rel_diff = np.nanmax(rel_diff)
            diffs.append(
                f"{var}: values differ, max_abs_diff={max_abs_diff:.6g} "
                f"max_rel_diff={max_rel_diff:.6g}"
            )

    return diffs
