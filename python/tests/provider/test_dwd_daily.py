from datetime import datetime
import meteostat as ms
from meteostat.providers.dwd.daily import fetch
from meteostat.typing import ProviderRequest


def test_dwd_daily():
    """
    It should load data from DWD Open Data (daily)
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


def test_dwd_daily_solar():
    """
    It should load solar radiation from DWD Open Data (daily)
    """
    query = ProviderRequest(
        start=datetime(2024, 6, 1),
        end=datetime(2024, 6, 10),
        station=ms.Station(id="10637", identifiers={"national": "01420"}),
        parameters=[ms.Parameter.SGHI, ms.Parameter.SDHI],
    )
    df = fetch(query)

    assert df is not None and not df.empty, "No data returned at all."
    df = df.loc[query.start : query.end]
    assert df["sghi"].notna().sum() >= 8, "Insufficient global radiation returned."
    assert df["sdhi"].notna().sum() >= 8, "Insufficient diffuse radiation returned."
    # Daily sum in MJ/m²
    assert df["sghi"].dropna().between(0.5, 40).all(), (
        "Global radiation isn't in MJ/m²."
    )
