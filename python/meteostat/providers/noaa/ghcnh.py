"""
Process GHCNh data

The code is licensed under the MIT license.
"""

from datetime import datetime
from typing import Optional
from urllib.error import HTTPError

import pandas as pd

from meteostat.enumerations import TTL, Frequency, Parameter
from meteostat.typing import ProviderRequest
from meteostat.core.cache import cache_service
from meteostat.core.logger import logger
from meteostat.utils.conversions import ms_to_kmh
from meteostat.utils.data import enforce_freq, safe_concat

ENDPOINT = "https://noaa-ghcnh-pds.s3.amazonaws.com/hourly/access/by-year/"
COLUMN_NAMES = {
    "DATE": "time",
    "temperature": Parameter.TEMP,
    "dew_point_temperature": Parameter.DWPT,
    "relative_humidity": Parameter.RHUM,
    "sea_level_pressure": Parameter.PRES,
    "wind_direction": Parameter.WDIR,
    "wind_speed": Parameter.WSPD,
    "wind_gust": Parameter.WPGT,
    "precipitation": Parameter.PRCP,
    "snow_depth": Parameter.SNWD,
    "visibility": Parameter.VSBY,
}
# Quality codes of values which NOAA considers suspect or erroneous (digits) or
# which failed one of its quality checks (letters), see table 3 in
# https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/doc/ghcnh_DOCUMENTATION.pdf
FAILED_QUALITY_CODES = set("2367abcdefhiklmnoprstuvwxzGKNOQXYZ")
# Codes with a different meaning in precipitation data of US cooperative stations
# (C-HPD): accumulated over several hours (A), deleted (D), suspect timing (R).
# Other sources use A and R for accepted values.
CHPD_SOURCE_CODE = "382"
CHPD_FAILED_QUALITY_CODES = set("ADR")
# BUFR reports (since April 2026). Their "hourly" precipitation is often a total
# of another period, without any indication: of the last 24 hours in Japan, of
# several weeks or months in Singapore. Quality codes only catch some of them.
BUFR_SOURCE_CODE = "412"


def get_ttl(_station: str, year: int) -> int:
    """
    Get TTL based on year

    Current + previous year = one day
    Else = 30 days
    """
    current_year = datetime.now().year
    return TTL.DAY if current_year - year < 2 else TTL.MONTH


def _get_failed_precipitation(
    df: pd.DataFrame, quality: pd.Series, source: pd.Series
) -> pd.Series:
    """
    Get a mask of the precipitation values to drop

    Precipitation reports within an hour are running totals. If the last one
    failed, the earlier ones only cover a part of the hour and are dropped, too.
    """
    failed = quality.isin(FAILED_QUALITY_CODES) | (
        source.eq(CHPD_SOURCE_CODE) & quality.isin(CHPD_FAILED_QUALITY_CODES)
    )
    # Same bins as in enforce_freq
    hours = df["DATE"].dt.ceil("h")
    report_hours = hours[df["precipitation"].notna()]
    last_report_hours = report_hours[~report_hours.duplicated(keep="last")]
    failed_hours = last_report_hours[failed[last_report_hours.index]]
    return failed | hours.isin(failed_hours)


@cache_service.cache(get_ttl, "pickle")
def get_df(station: str, year: int) -> Optional[pd.DataFrame]:
    if not station:
        return None

    filename = f"GHCNh_{station}_{year}.psv"
    url = f"{ENDPOINT}{year}/psv/{filename}"
    quality_columns = {
        f"{column}_Quality_Code": column for column in COLUMN_NAMES if column != "DATE"
    }

    try:
        df = pd.read_csv(  # type: ignore
            url,
            sep="|",
            usecols=[*COLUMN_NAMES, *quality_columns, "precipitation_Source_Code"],
            dtype=dict.fromkeys([*quality_columns, "precipitation_Source_Code"], str),
        )
        df["DATE"] = pd.to_datetime(df["DATE"])

        # Drop values which failed NOAA's quality checks
        precipitation_source = df.pop("precipitation_Source_Code")
        df["precipitation"] = df["precipitation"].mask(
            precipitation_source.eq(BUFR_SOURCE_CODE)
        )
        for quality_column, column in quality_columns.items():
            quality = df.pop(quality_column)
            if column == "precipitation":
                failed = _get_failed_precipitation(df, quality, precipitation_source)
            else:
                failed = quality.isin(FAILED_QUALITY_CODES)
            df[column] = df[column].mask(failed)

        # Rename columns
        df = df.rename(columns=COLUMN_NAMES)

        # Adapt columns
        # Wind direction is masked as 999 when winds are calm
        df[Parameter.WDIR] = df[Parameter.WDIR].where(df[Parameter.WDIR] <= 360)
        df[Parameter.WSPD] = df[Parameter.WSPD].apply(ms_to_kmh)
        df[Parameter.WPGT] = df[Parameter.WPGT].apply(ms_to_kmh)
        df[Parameter.SNWD] = df[Parameter.SNWD].div(10)
        df[Parameter.VSBY] = df[Parameter.VSBY].mul(1000)

        # Set time index and enforce hourly frequency
        df = df.set_index("time")
        df = enforce_freq(df, Frequency.HOURLY)

        return df.round(1)

    except HTTPError as error:
        if error.code == 404:
            logger.info(f"GHCNh file not found: {filename}")
        else:
            logger.warning(
                f"Couldn't load GHCNh file {filename} (status: {error.code})"
            )
        return None

    except Exception as error:
        logger.warning(error)
        return None


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    if req.start is None or req.end is None:
        return None

    ghcn_id = req.station.identifiers.get("ghcnh") or req.station.identifiers.get(
        "ghcn"
    )
    if not ghcn_id:
        return None

    years = range(req.start.year, req.end.year + 1)
    data = tuple(get_df(ghcn_id, year) for year in years)

    return safe_concat(data)
