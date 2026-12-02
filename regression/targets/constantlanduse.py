"""Regression target wrapping src/constantlanduse/calculate_luh2_secondary_agedist.py."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

import xarray as xr

_SCRIPT_PATH = (
    Path(__file__).resolve().parents[2]
    / "src"
    / "constantlanduse"
    / "calculate_luh2_secondary_agedist.py"
)


def _load_script_module():
    spec = importlib.util.spec_from_file_location(
        "calculate_luh2_secondary_agedist", _SCRIPT_PATH
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_script = _load_script_module()


def add_arguments(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument(
        "--input",
        required=True,
        help="Path to the LUH2/LUH3 states/transitions/management NetCDF file",
    )
    subparser.add_argument(
        "--year-to-calc-steadystate",
        type=int,
        default=_script.DEFAULT_STEADYSTATE_YEAR,
        help="Calendar year used to estimate steady-state harvest rates",
    )
    subparser.add_argument(
        "--nages",
        type=int,
        default=_script.DEFAULT_NAGES,
        help="Number of age bins to track",
    )
    subparser.add_argument(
        "--age-mature",
        type=int,
        default=_script.DEFAULT_AGE_MATURE,
        help="Age threshold separating young and mature secondary forest",
    )
    subparser.add_argument(
        "--year-luh2-start",
        type=int,
        default=_script.DEFAULT_LUH2_START_YEAR,
        help="First calendar year represented by the transient LUH dataset",
    )
    subparser.add_argument(
        "--n-age-max",
        type=int,
        default=_script.DEFAULT_N_AGE_MAX,
        help="Maximum age bin used in the piecewise fit",
    )
    subparser.add_argument(
        "--n-ts-out",
        type=int,
        default=_script.DEFAULT_OUTPUT_TIMESTEPS,
        help="Number of identical steady-state timesteps to write to output",
    )


def run(args: argparse.Namespace) -> xr.Dataset:
    fin_luh2 = xr.open_dataset(args.input)
    results = _script.run_workflow(
        fin_luh2=fin_luh2,
        nages=args.nages,
        age_mature=args.age_mature,
        year_luh2_start=args.year_luh2_start,
        year_to_calc_steadystate=args.year_to_calc_steadystate,
        n_age_max=args.n_age_max,
        n_ts_out=args.n_ts_out,
    )
    return results["fout"]


def default_baseline_name(args: argparse.Namespace) -> str:
    return f"constantlanduse_{args.year_to_calc_steadystate}_baseline.nc"


def output_encoding(dataset: xr.Dataset) -> dict:
    return {var: {"_FillValue": -999.0} for var in dataset.data_vars}
