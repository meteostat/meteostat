"""
Generate the fixture of the interpolation accuracy test

Real data of 11 target stations in different climates and terrains (one per
region of the interpolation benchmarks) and of their 10 nearest stations
within 100 km. The neighbors' data is what the Meteostat API interpolates
(including model data), the targets' observations are the truth.

Run from the python/ folder (needs network access):

    poetry run python tests/generate_interpolation_fixture.py

Regenerating the fixture changes the data, so update the baseline afterwards
(see tests/integration/test_interpolate_accuracy.py).
"""

from datetime import datetime
from pathlib import Path

import pandas as pd

import meteostat as ms

FIXTURE = Path(__file__).parent / "fixtures" / "interpolation_accuracy.pickle.gz"

# One target per region of the interpolation benchmarks
TARGETS = [
    "D5814",  # North German Plain & Benelux
    "06632",  # Alps
    "03520",  # British Isles
    "01238",  # Norway (south)
    "08391",  # Iberia
    "KSET0",  # US Midwest & Plains
    "KEIK0",  # US Rocky Mountains
    "KHQM0",  # US West Coast
    "71244",  # Canadian Prairies
    "RJGG0",  # Japan
    "83784",  # Eastern Brazil
]

PERIODS = {
    "hourly": [
        (datetime(2023, 1, 9), datetime(2023, 1, 22, 23)),
        (datetime(2023, 7, 10), datetime(2023, 7, 23, 23)),
    ],
    "daily": [(datetime(2023, 1, 1), datetime(2023, 12, 31))],
    "monthly": [(datetime(2014, 1, 1), datetime(2023, 12, 31))],
}

FUNCTIONS = {"hourly": ms.hourly, "daily": ms.daily, "monthly": ms.monthly}


def generate():
    ms.config.block_large_requests = False
    cases = []
    for target in TARGETS:
        station = ms.station(target)
        assert station is not None and station.latitude is not None
        assert station.longitude is not None
        point = ms.Point(station.latitude, station.longitude, station.elevation)
        nearby = ms.stations.nearby(point, radius=100_000, limit=11)
        neighbors = [s for s in nearby.index if s != target][:10]
        case = {
            "id": target,
            "latitude": station.latitude,
            "longitude": station.longitude,
            "elevation": station.elevation,
        }
        for granularity, periods in PERIODS.items():
            func = FUNCTIONS[granularity]
            for i, (start, end) in enumerate(periods):
                truth = func(target, start, end, model=False).fetch()
                ts = func(neighbors, start, end)
                if truth is None or ts._df is None:
                    continue
                case[f"{granularity}_{i}"] = {
                    "start": start,
                    "end": end,
                    "truth": truth,
                    "stations": ts.stations,
                    "data": ts._df,
                }
        cases.append(case)
        print(target, "done", flush=True)
    pd.to_pickle(cases, FIXTURE, compression="gzip")


if __name__ == "__main__":
    generate()
