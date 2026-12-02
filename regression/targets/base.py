"""Interface that each regression test target module implements.

A target module is expected to provide three module-level functions matching
the signatures below. ``regression_test.py`` discovers targets via the
``TARGETS`` registry in that file; adding a new target means writing a new
module here and registering it there.
"""

from __future__ import annotations

import argparse
import xarray as xr


def add_arguments(subparser: argparse.ArgumentParser) -> None:
    """Add target-specific CLI arguments (e.g. input file paths, tunable
    parameters) to the given subparser. Common arguments (-g/-c,
    --baseline-dir, etc.) are already added by regression_test.py."""
    raise NotImplementedError


def run(args: argparse.Namespace) -> xr.Dataset:
    """Run the target tool against args and return the output Dataset."""
    raise NotImplementedError


def default_baseline_name(args: argparse.Namespace) -> str:
    """Return a default baseline filename for this target/args combination,
    used when --baseline-name is not supplied."""
    raise NotImplementedError


def output_encoding(dataset: xr.Dataset) -> dict:
    """Return the to_netcdf() encoding to use when writing output for this
    target, matching how the underlying tool writes its own output."""
    return {var: {"_FillValue": -999.0} for var in dataset.data_vars}
