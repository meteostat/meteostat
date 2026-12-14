from datetime import datetime
import meteostat as ms
from meteostat.providers.dwd.hourly import fetch
from meteostat.typing import ProviderRequest


def test_dwd_hourly():
    """
    It should load data from DWD Open Data (hourly)
    """
    query = ProviderRequest(
        start=datetime(2000, 2, 1, 15),
        end=datetime(2000, 2, 1, 17),
        station=ms.Station(id="10637", identifiers={"national": "01420"}),
        parameters=[ms.Parameter.TEMP, ms.Parameter.PRCP],
    )
    df = fetch(query)

    # Check if data is returned at all.
    assert df is not None and not df.empty, "No data returned at all."
    assert "temp" in df, "Temperature data is missing altogether."
    assert "prcp" in df, "Precipitation data is missing altogether."

    # Check that data contains reasonable number of non-missing entries.
    assert df["temp"].notna().sum() >= 3, "Insufficient temperature data returned."
    assert df["prcp"].notna().sum() >= 3, "Insufficient precipitation data returned."


def test_dwd_hourly_solar():
    """
    It should load solar radiation from DWD Open Data (hourly)
    """
    query = ProviderRequest(
        start=datetime(2024, 6, 1),
        end=datetime(2024, 6, 1, 23),
        station=ms.Station(id="10637", identifiers={"national": "01420"}),
        parameters=[ms.Parameter.SGHI, ms.Parameter.SDHI],
    )
    df = fetch(query)

    assert df is not None and not df.empty, "No data returned at all."
    df = df.loc[query.start : query.end]
    assert df["sghi"].notna().sum() >= 20, "Insufficient global radiation returned."
    assert df["sdhi"].notna().sum() >= 20, "Insufficient diffuse radiation returned."
    # Mean irradiance in W/m²: even an overcast June day exceeds 100 W/m²
    assert df["sghi"].max() > 100, "Global radiation isn't in W/m²."
    assert df["sghi"].max() < 1200, "Global radiation isn't in W/m²."
