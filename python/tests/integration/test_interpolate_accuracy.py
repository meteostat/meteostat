"""
Accuracy of the interpolation

Interpolates real data of 11 target stations in different climates and
terrains from their 10 nearest stations (leave-one-out, with the defaults of
ms.interpolate) and compares the mean absolute errors with a baseline. The
test fails if any parameter gets worse; improvements pass.

After a deliberate change that improves the interpolation overall (check it
with the full benchmarks), update the baseline:

    METEOSTAT_UPDATE_INTERPOLATION_BASELINE=1 poetry run pytest \\
        tests/integration/test_interpolate_accuracy.py

To regenerate the data, see tests/generate_interpolation_fixture.py.
"""

import json
import os
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Granularity

FIXTURES = Path(__file__).parent.parent / "fixtures"
DATA = FIXTURES / "interpolation_accuracy.pickle.gz"
BASELINE = FIXTURES / "interpolation_accuracy.json"

# Interpolated parameters (categorical parameters use the nearest station)
PARAMETERS = [
    "temp",
    "tmin",
    "tmax",
    "dwpt",
    "rhum",
    "prcp",
    "wspd",
    "wpgt",
    "wdir",
    "pres",
]

# Tolerance for numerical differences (e.g. of pandas or NumPy versions)
TOLERANCE = 0.001


def _errors() -> Dict[str, Dict[str, float]]:
    """
    Mean absolute errors per granularity and parameter, of all targets'
    values together
    """
    cases = pd.read_pickle(DATA, compression="gzip")
    errors: Dict[str, Dict[str, list]] = {}
    for case in cases:
        point = ms.Point(case["latitude"], case["longitude"], case["elevation"])
        for key, period in case.items():
            if not isinstance(period, dict):
                continue
            granularity = key.split("_")[0]
            ts = TimeSeries(
                Granularity(granularity),
                period["stations"],
                period["data"],
                start=period["start"],
                end=period["end"],
                multi_station=True,
            )
            result = ms.interpolate(ts, point).fetch()
            if result is None:
                continue
            truth = period["truth"]
            if isinstance(truth.index, pd.MultiIndex):
                truth = truth.droplevel("station")
            result = result.reindex(truth.index)
            for parameter in PARAMETERS:
                if parameter not in truth or parameter not in result:
                    continue
                observed = truth[parameter].astype(float)
                estimated = result[parameter].astype(float)
                diff = (estimated - observed).to_numpy()
                if parameter == "wdir":
                    # Angular difference, only with wind at the target
                    diff = (diff + 180) % 360 - 180
                    diff = np.where(truth["wspd"].to_numpy(float) > 0, diff, np.nan)
                diff = np.abs(diff[~np.isnan(diff)])
                errors.setdefault(granularity, {}).setdefault(parameter, []).append(
                    diff
                )
    return {
        granularity: {
            parameter: round(float(np.concatenate(diffs).mean()), 4)
            for parameter, diffs in sorted(parameters.items())
            if np.concatenate(diffs).size
        }
        for granularity, parameters in sorted(errors.items())
    }


@pytest.fixture(scope="module")
def errors():
    return _errors()


def test_interpolation_is_not_less_accurate(errors):
    if os.environ.get("METEOSTAT_UPDATE_INTERPOLATION_BASELINE"):
        BASELINE.write_text(json.dumps(errors, indent=2) + "\n")
        pytest.skip("Baseline updated")
    baseline = json.loads(BASELINE.read_text())
    worse = {
        f"{granularity} {parameter}": (errors[granularity][parameter], mae)
        for granularity, parameters in baseline.items()
        for parameter, mae in parameters.items()
        if errors.get(granularity, {}).get(parameter, np.inf)
        > mae * (1 + TOLERANCE) + 1e-9
    }
    assert not worse, f"Less accurate than the baseline (MAE, baseline): {worse}"
