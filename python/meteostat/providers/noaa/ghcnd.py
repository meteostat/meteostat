"""
Process GHCND data

This code is based on an implementation by
Aaron Penne (https://github.com/aaronpenne).

The code is licensed under the MIT license.
"""

from io import StringIO
from ftplib import FTP
from typing import Optional

from numpy import nan
import pandas as pd

from meteostat.enumerations import TTL, Parameter
from meteostat.typing import ProviderRequest
from meteostat.core.cache import cache_service
from meteostat.core.logger import logger
from meteostat.utils.conversions import ms_to_kmh, percentage_to_okta

FTP_SERVER = "ftp.ncdc.noaa.gov"
COLUMN_NAMES = {
    "MM/DD/YYYY": "time",
    "TMAX": Parameter.TMAX,
    "TMIN": Parameter.TMIN,
    "TAVG": Parameter.TEMP,
    "PRCP": Parameter.PRCP,
    "SNWD": Parameter.SNWD,
    "AWDR": Parameter.WDIR,
    "AWND": Parameter.WSPD,
    "TSUN": Parameter.TSUN,
    "WSFG": Parameter.WPGT,
    "ACMC": Parameter.CLDC,
}


def connect_to_ftp() -> FTP:
    """
    Connect to FTP server
    """
    ftp = FTP(FTP_SERVER)
    ftp.login()

    return ftp


def read_quality_flag(string: StringIO) -> str:
    """
    Read a value's flags (measurement, quality, source) and return the quality
    flag, which is blank if the value passed NOAA's quality checks
    """
    return string.read(3)[1].strip()


def create_df(element: str, dict_element: dict[str, list[str]]) -> pd.DataFrame:
    """
    Create dataframes from dicts, turn indices into date strings (YYYY-MM-DD)
    """
    element = element.upper()
    df_element = pd.DataFrame(dict_element)

    # Add dates (YYYY-MM-DD) as index on df. Pad days with zeros to two places
    df_element.index = (
        df_element["YEAR"]
        + "-"
        + df_element["MONTH"]
        + "-"
        + df_element["DAY"].str.zfill(2)
    )
    df_element.index.name = "DATE"

    # Arrange columns so ID, YEAR, MONTH, DAY are at front. Leaving them in
    # for plotting later - https://stackoverflow.com/a/31396042
    for col in ["DAY", "MONTH", "YEAR", "ID"]:
        df_element = move_col_to_front(col, df_element)

    # Convert numerical values to float
    df_element[element] = df_element[element].astype(float)

    return df_element


def move_col_to_front(element: str, df: pd.DataFrame) -> pd.DataFrame:
    """
    Move DataFrame column to position 0
    """
    element = element.upper()
    cols = df.columns.tolist()
    cols.insert(0, cols.pop(cols.index(element)))
    df = df.reindex(columns=cols)

    return df


# pylint: disable=too-many-locals
def dly_to_df(ftp: FTP, station_id: str) -> pd.DataFrame:
    """
    Convert .dly files to DataFrame
    """
    ftp_filename = station_id + ".dly"

    # Write .dly file to stream using StringIO using FTP command 'RETR'
    stream = StringIO()
    ftp.retrlines("RETR " + "/pub/data/ghcn/daily/all/" + ftp_filename, stream.write)

    # Move to first char in file
    stream.seek(0)

    # File params
    num_chars_line = 269

    # Read through entire StringIO stream (the .dly file)
    # and collect the data
    all_dicts = {}
    element_flag = {}
    index = 0

    while True:
        index += 1

        # Read metadata for each line
        # (one month of data for a particular element per line)
        stream.read(11)  # station ID (not used in this loop)
        year = stream.read(4)
        month = stream.read(2)
        day = 0
        element = stream.read(4)

        # If this is blank then we've reached EOF and should exit loop
        if not element:
            break

        # Loop through each day in rest of row,
        # break if current position is end of row
        while stream.tell() % num_chars_line != 0:
            day += 1
            # Fill in contents of each dict depending on element type in
            # current row
            if day == 1:
                try:
                    element_flag[element]
                except BaseException:
                    element_flag[element] = 1
                    all_dicts[element] = {}
                    all_dicts[element]["ID"] = []
                    all_dicts[element]["YEAR"] = []
                    all_dicts[element]["MONTH"] = []
                    all_dicts[element]["DAY"] = []
                    all_dicts[element][element.upper()] = []

            value = stream.read(5)
            quality_flag = read_quality_flag(stream)
            # Skip missing values and values that failed NOAA's quality checks
            if value == "-9999" or quality_flag:
                continue
            all_dicts[element]["ID"] += [station_id]
            all_dicts[element]["YEAR"] += [year]
            all_dicts[element]["MONTH"] += [month]
            all_dicts[element]["DAY"] += [str(day)]
            all_dicts[element][element.upper()] += [value]

    # Drop elements without a single usable value (all missing or flagged):
    # their empty columns can't form dates, and pandas would type them float
    all_dicts = {
        element: values for element, values in all_dicts.items() if values["ID"]
    }

    if not all_dicts:
        return pd.DataFrame(index=pd.Index([], name="MM/DD/YYYY"))

    # Create dataframes from dict
    all_dfs = {}
    for element in list(all_dicts.keys()):
        all_dfs[element] = create_df(element, all_dicts[element])

    # Combine all element dataframes into one dataframe,
    # indexed on date.
    #
    # pd.concat automagically aligns values to matching indices, therefore the
    # data is date aligned!
    list_dfs = []
    for df in list(all_dfs.keys()):
        list_dfs += [all_dfs[df]]
    df_all = pd.concat(list_dfs, axis=1, sort=False)
    df_all.index.name = "MM/DD/YYYY"

    # Remove duplicated/broken columns and rows
    # https://stackoverflow.com/a/40435354
    df_all = df_all.loc[:, ~df_all.columns.duplicated()]
    # Keep dates with a value of any element. (The remaining ID column is the
    # first element's: it's empty on dates without a value of that element.)
    elements = [element.upper() for element in all_dicts]
    df_all = df_all.dropna(how="all", subset=elements)

    return df_all


@cache_service.cache(TTL.DAY, "pickle")
def get_df(station: str) -> Optional[pd.DataFrame]:
    try:
        ftp = connect_to_ftp()
        try:
            df = dly_to_df(ftp, station)
        finally:
            ftp.quit()
    except Exception as error:
        logger.warning(
            "Could not fetch GHCND data for station %s: %s",
            station,
            error,
        )
        # Re-raise to avoid caching a failure result
        raise
    # Filter relevant columns
    df = df.drop(columns=[col for col in df if col not in COLUMN_NAMES.keys()])
    # Add missing columns
    for col in list(COLUMN_NAMES.keys())[1:]:
        if col not in df.columns:
            df[col] = nan

    # Rename columns
    df = df.reset_index().rename(columns=COLUMN_NAMES)

    # Adapt columns
    df["time"] = pd.to_datetime(df["time"])
    df[Parameter.TEMP] = df[Parameter.TEMP].div(10)
    df[Parameter.TMIN] = df[Parameter.TMIN].div(10)
    df[Parameter.TMAX] = df[Parameter.TMAX].div(10)
    df[Parameter.PRCP] = df[Parameter.PRCP].div(10)
    df[Parameter.SNWD] = df[Parameter.SNWD].div(10)
    df[Parameter.WSPD] = df[Parameter.WSPD].div(10).apply(ms_to_kmh)
    df[Parameter.WPGT] = df[Parameter.WPGT].div(10).apply(ms_to_kmh)
    df[Parameter.CLDC] = df[Parameter.CLDC].apply(percentage_to_okta)

    return df.set_index("time")


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    ghcn_id = req.station.identifiers.get("ghcnd") or req.station.identifiers.get(
        "ghcn"
    )
    if not ghcn_id:
        return None
    return get_df(ghcn_id)
