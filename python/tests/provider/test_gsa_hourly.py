from datetime import datetime
import meteostat as ms
from meteostat.providers.gsa.hourly import fetch
from meteostat.typing import ProviderRequest


def test_gsa_hourly():
    """
    It should load data from GeoSphere Austria Data Hub (hourly)
    """
    query = ProviderRequest(
        start=datetime(2018, 1, 1, 0),
        end=datetime(2018, 1, 1, 5),
        station=ms.Station(id="11035", identifiers={"national": "105"}),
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


def test_gsa_hourly_solar():
    """
    It should load global radiation from GeoSphere Austria Data Hub (hourly)
    """
    query = ProviderRequest(
        start=datetime(2024, 6, 1),
        end=datetime(2024, 6, 1, 23),
        station=ms.Station(id="11035", identifiers={"national": "5904"}),
        parameters=[ms.Parameter.SGHI],
    )
    df = fetch(query)

    assert df is not None and not df.empty, "No data returned at all."
    assert df["sghi"].notna().sum() >= 20, "Insufficient global radiation returned."
    assert 100 < df["sghi"].max() < 1200, "Global radiation isn't in W/m²."
