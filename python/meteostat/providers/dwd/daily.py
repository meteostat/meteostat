"""
DWD national daily data import routine

Get daily data for weather stations in Germany.

The code is licensed under the MIT license.
"""

from datetime import datetime
from ftplib import FTP
from io import BytesIO
from typing import Optional
from zipfile import ZipFile

import pandas as pd

from meteostat.api.config import config
from meteostat.core.logger import logger
from meteostat.enumerations import TTL, Parameter
from meteostat.typing import ProviderRequest
from meteostat.core.cache import cache_service
from meteostat.utils.data import safe_concat
from meteostat.utils.conversions import jcm2_to_mjm2, ms_to_kmh, pres_to_msl
from meteostat.providers.dwd.shared import get_ftp_connection

BASE_DIR = "/climate_environment/CDC/observations_germany/climate/daily/kl/"
# Daily solar data isn't divided into "historical" and "recent"
SOLAR_DIR = "/climate_environment/CDC/observations_germany/climate/daily/solar/"
SOLAR_USECOLS = [1, 4, 5]
SOLAR_NAMES = {
    "FD_STRAHL": Parameter.SDHI,  # Daily sum of diffuse radiation (J/cm²)
    "FG_STRAHL": Parameter.SGHI,  # Daily sum of global radiation (J/cm²)
}
USECOLS = [1, 3, 4, 6, 8, 9, 10, 12, 13, 14, 15, 16]  # CSV cols which should be read
NAMES = {
    "FX": Parameter.WPGT,
    "FM": Parameter.WSPD,
    "RSK": Parameter.PRCP,
    "SDK": Parameter.TSUN,
    "SHK_TAG": Parameter.SNWD,
    "NM": Parameter.CLDC,
    "PM": Parameter.PRES,
    "TMK": Parameter.TEMP,
    "UPM": Parameter.RHUM,
    "TXK": Parameter.TMAX,
    "TNK": Parameter.TMIN,
}


def find_file(ftp: FTP, path: str, needle: str) -> Optional[str]:
    """
    Find file in directory
    """
    match = None

    try:
        ftp.cwd(path)
        files = ftp.nlst()
        matching = [f for f in files if needle in f]
        match = matching[0]
    except BaseException:
        pass

    return match


def get_product(ftp: FTP, path: str, station: str) -> Optional[BytesIO]:
    """
    Download a station's zip file from a directory and return its data file
    """
    remote_file = find_file(ftp, path, f"_{station}_")

    if remote_file is None:
        return None

    buffer = BytesIO()
    ftp.retrbinary("RETR " + remote_file, buffer.write)

    raw = None
    with ZipFile(buffer, "r") as zipped:
        for file in zipped.namelist():
            if file[:7] == "produkt":
                with zipped.open(file, "r") as reader:
                    raw = BytesIO(reader.read())

    return raw


@cache_service.cache(TTL.DAY, "pickle")
def get_solar_df(station: str) -> Optional[pd.DataFrame]:
    """
    Get a station's daily solar radiation (MJ/m²)
    """
    ftp = get_ftp_connection()
    try:
        raw = get_product(ftp, SOLAR_DIR, station)
    finally:
        ftp.quit()

    if raw is None:
        return None

    df: pd.DataFrame = pd.read_csv(  # type: ignore
        raw,
        sep=r"\s*;\s*",
        na_values=["-999", -999],
        usecols=SOLAR_USECOLS,
        engine="python",
        dtype={"MESS_DATUM": str},
    )
    df = df.rename(columns=lambda x: x.strip()).rename(columns=SOLAR_NAMES)
    df["time"] = pd.to_datetime(df.pop("MESS_DATUM"), format="%Y%m%d")
    df = df.set_index("time")

    for col in SOLAR_NAMES.values():
        df[col] = df[col].apply(jcm2_to_mjm2)

    return df.round(2)


@cache_service.cache(TTL.DAY, "pickle")
def get_df(station: str, elevation: int, mode: str) -> Optional[pd.DataFrame]:
    """
    Get a file from DWD FTP server and convert to DataFrame
    """
    ftp = get_ftp_connection()
    try:
        raw = get_product(ftp, BASE_DIR + mode, station)
    finally:
        ftp.quit()

    if raw is None:
        return None

    # Convert raw data to DataFrame
    df: pd.DataFrame = pd.read_csv(  # type: ignore
        raw,
        sep=r"\s*;\s*",
        date_format="%Y%m%d",
        na_values=["-999", -999],
        usecols=USECOLS,
        engine="python",
    )

    # Rename columns
    df = df.rename(columns=lambda x: x.strip())
    df = df.rename(columns=NAMES)

    # Parse date column (first column contains the date)
    df["time"] = pd.to_datetime(df.iloc[:, 0], format="%Y%m%d")
    df = df.drop(df.columns[0], axis=1)

    # Convert data (snow depth is already in cm, as Meteostat stores it)
    df[Parameter.WPGT] = df[Parameter.WPGT].apply(ms_to_kmh)
    df[Parameter.WSPD] = df[Parameter.WSPD].apply(ms_to_kmh)
    df[Parameter.TSUN] = df[Parameter.TSUN] * 60
    df[Parameter.PRES] = df.apply(lambda row: pres_to_msl(row, elevation), axis=1)

    # Set index
    df = df.set_index("time")

    # Round decimals
    df = df.round(1)

    return df


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    if "national" not in req.station.identifiers:
        return None

    # Check which modes to consider for data fetching
    #
    # The dataset is divided into a versioned part with completed quality check ("historical"),
    # and a part for which the quality check has not yet been completed ("recent").
    #
    # There is no definite answer as to when the quality check is completed. We're assuming a
    # period of 3 years here. If the end date of the query is within this period, we will also
    # consider the "recent" mode.
    modes = ["historical"]
    if abs((req.end - datetime.now()).days) < 3 * 365:
        modes.append("recent")

    data = [
        get_df(
            req.station.identifiers["national"],
            req.station.elevation,
            mode,
        )
        for mode in config.dwd_daily_modes or modes
    ]

    df = safe_concat(data)

    if df is not None:
        df = df.loc[~df.index.duplicated(keep="first")]

    if not set(req.parameters).isdisjoint(SOLAR_NAMES.values()):
        # The solar data is optional: keep the KL data if it can't be loaded
        try:
            solar = get_solar_df(req.station.identifiers["national"])
            df = safe_concat([df, solar], axis=1)
        except Exception as error:
            logger.warning(error, exc_info=True)

    return df
