"""
Conversion of Meteostat's units to the metric, imperial and SI unit systems

Meteostat stores °C, mm, cm (snow), km/h, °, hPa, m (visibility), minutes and
oktas (the metric system). SchemaService.convert converts a DataFrame to the
requested unit system.

The code is licensed under the MIT license.
"""

import pandas as pd
import pytest

from meteostat.core.schema import schema_service
from meteostat.enumerations import Granularity, Parameter as P, UnitSystem

HOURLY = pd.DataFrame(
    {
        P.TEMP: [10.0],
        P.DWPT: [5.0],
        P.RHUM: [71],
        P.PRCP: [25.4],
        P.SNOW: [2.54],
        P.SNWD: [10.0],
        P.WDIR: [270],
        P.WSPD: [36.0],
        P.WPGT: [72.0],
        P.PRES: [1013.2],
        P.TSUN: [30],
        P.CLDC: [4],
        P.VSBY: [1000.0],
        f"{P.TEMP}_source": ["dwd_hourly"],
    }
)


def convert(
    units: UnitSystem, df: pd.DataFrame = HOURLY, granularity=Granularity.HOURLY
) -> pd.Series:
    return schema_service.convert(df, granularity, units).iloc[0]


def test_metric_is_unchanged():
    row = convert(UnitSystem.METRIC)
    for column in HOURLY.columns:
        assert row[column] == HOURLY[column].iloc[0]


def test_imperial():
    row = convert(UnitSystem.IMPERIAL)
    assert row[P.TEMP] == 50.0  # °F
    assert row[P.DWPT] == 41.0  # °F
    assert row[P.PRCP] == pytest.approx(1.0)  # in
    assert row[P.SNOW] == pytest.approx(1.0)  # in
    assert row[P.SNWD] == pytest.approx(3.937)  # in
    assert row[P.WSPD] == pytest.approx(22.4)  # mph
    assert row[P.WPGT] == pytest.approx(44.7)  # mph
    assert row[P.VSBY] == pytest.approx(3280.8)  # ft
    # Not converted
    assert row[P.PRES] == 1013.2
    assert row[P.RHUM] == 71
    assert row[P.WDIR] == 270
    assert row[P.TSUN] == 30
    assert row[P.CLDC] == 4
    assert row[f"{P.TEMP}_source"] == "dwd_hourly"


def test_si():
    row = convert(UnitSystem.SI)
    assert row[P.TEMP] == pytest.approx(283.15)  # K
    assert row[P.DWPT] == pytest.approx(278.15)  # K
    assert row[P.WSPD] == 10.0  # m/s
    assert row[P.WPGT] == 20.0  # m/s
    # Not converted
    assert row[P.PRCP] == 25.4
    assert row[P.SNWD] == 10.0
    assert row[P.VSBY] == 1000.0
    assert row[P.PRES] == 1013.2


def test_daily_and_monthly_temperatures():
    daily = pd.DataFrame(
        {P.TEMP: [10.0], P.TMIN: [0.0], P.TMAX: [20.0], P.PRCP: [25.4], P.SNWD: [2.54]}
    )
    row = convert(UnitSystem.IMPERIAL, daily, Granularity.DAILY)
    assert (row[P.TEMP], row[P.TMIN], row[P.TMAX]) == (50.0, 32.0, 68.0)
    assert row[P.PRCP] == pytest.approx(1.0)
    assert row[P.SNWD] == pytest.approx(1.0)

    monthly = pd.DataFrame({P.TXMN: [-10.0], P.TXMX: [30.0], P.TSUN: [600]})
    row = convert(UnitSystem.IMPERIAL, monthly, Granularity.MONTHLY)
    assert (row[P.TXMN], row[P.TXMX], row[P.TSUN]) == (14.0, 86.0, 600)
