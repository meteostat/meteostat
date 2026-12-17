"""
DWD national hourly data import routine

Get hourly data for weather stations in Germany.

The code is licensed under the MIT license.
"""

from datetime import datetime
from ftplib import FTP
from io import BytesIO
from typing import Callable, Dict, List, NotRequired, Optional, TypedDict
from zipfile import ZipFile

import pandas as pd

from meteostat.enumerations import TTL, Parameter
from meteostat.core.logger import logger
from meteostat.typing import ProviderRequest, Station
from meteostat.core.cache import cache_service
from meteostat.utils.data import safe_concat
from meteostat.api.config import config
from meteostat.utils.conversions import jcm2_to_wm2, ms_to_kmh
from meteostat.providers.dwd.shared import get_condicode
from meteostat.providers.dwd.shared import get_ftp_connection


class ParameterDefinition(TypedDict):
    dir: str
    usecols: List[int]
    names: Dict[str, str]
    convert: NotRequired[Dict[str, Callable]]
    encoding: NotRequired[str]
    # Time format of MESS_DATUM (default: "%Y%m%d%H")
    time_format: NotRequired[str]
    # The files are in the parameter's directory, which isn't divided into
    # "historical" and "recent"
    flat: NotRequired[bool]


BASE_DIR = "/climate_environment/CDC/observations_germany/climate/hourly/"
PARAMETERS: List[ParameterDefinition] = [
    {
        "dir": "precipitation",
        "usecols": [1, 3],
        "names": {"R1": Parameter.PRCP},
    },
    {
        "dir": "air_temperature",
        "usecols": [1, 3, 4],
        "names": {"TT_TU": Parameter.TEMP, "RF_TU": Parameter.RHUM},
    },
    {
        "dir": "wind",
        "usecols": [1, 3, 4],
        "names": {"F": Parameter.WSPD, "D": Parameter.WDIR},
        "convert": {"wspd": ms_to_kmh},
    },
    {
        "dir": "pressure",
        "usecols": [1, 3],
        "names": {"P": Parameter.PRES},
    },
    {
        "dir": "sun",
        "usecols": [1, 3],
        "names": {"SD_SO": Parameter.TSUN},
    },
    {
        "dir": "cloudiness",
        "usecols": [1, 4],
        "names": {"V_N": Parameter.CLDC},
        # -1: sky not visible (not an okta value). -1 and NaN become missing
        "convert": {"cldc": lambda okta: okta if 0 <= okta <= 8 else None},
    },
    {
        "dir": "visibility",
        "usecols": [1, 4],
        "names": {"V_VV": Parameter.VSBY},
    },
    {
        "dir": "weather_phenomena",
        "usecols": [1, 3],
        "names": {"WW": Parameter.COCO},
        "convert": {"coco": get_condicode},
        "encoding": "latin-1",
    },
    {
        # Hourly sums (J/cm²) of the hour in true local solar time that ends
        # at MESS_DATUM (UTC, with minutes). Rounded to the nearest full hour,
        # half hours are rounded up.
        "dir": "solar",
        "usecols": [1, 4, 5],
        "names": {"FD_LBERG": Parameter.SDHI, "FG_LBERG": Parameter.SGHI},
        "convert": {Parameter.SDHI: jcm2_to_wm2, Parameter.SGHI: jcm2_to_wm2},
        "time_format": "%Y%m%d%H:%M",
        "flat": True,
    },
]


def find_file(ftp: FTP, path: str, needle: str) -> Optional[str]:
    """
    Find file in directory
    """
    match = None

    try:
        ftp.cwd(BASE_DIR + path)
        files = ftp.nlst()
        matching = [f for f in files if needle in f]
        match = matching[0]
        logger.debug(f"Found file '{match}' in '{path}' directory")
    except IndexError:
        logger.info(f"File '{needle}' not found in '{path}' directory")

    return match


@cache_service.cache(TTL.DAY, "pickle")
def get_df(parameter_dir: str, mode: str, station_id: str) -> Optional[pd.DataFrame]:
    """
    Get a file from DWD FTP server and convert to Polars DataFrame
    """
    logger.debug(
        f"Fetching {parameter_dir} data ({mode}) for DWD station '{station_id}'"
    )

    parameter = next(param for param in PARAMETERS if param["dir"] == parameter_dir)

    ftp = get_ftp_connection()
    try:
        remote_file = find_file(ftp, f"{parameter['dir']}/{mode}", station_id)

        if remote_file is None:
            return None

        buffer = BytesIO()
        ftp.retrbinary("RETR " + remote_file, buffer.write)
    finally:
        ftp.quit()

    # Unzip file
    with ZipFile(buffer, "r") as zipped:
        filelist = zipped.namelist()
        raw = None
        for file in filelist:
            if file[:7] == "produkt":
                with zipped.open(file, "r") as reader:
                    raw = BytesIO(reader.read())

    # Convert raw data to DataFrame
    df: pd.DataFrame = pd.read_csv(  # type: ignore
        raw,
        sep=";",
        skipinitialspace=True,
        na_values=[-999, "-999"],
        usecols=parameter["usecols"],
        encoding=parameter["encoding"] if "encoding" in parameter else None,
        dtype={"MESS_DATUM": str},
    )

    # Round to the nearest full hour. Not using round(), as it rounds half hours
    # to the even hour: 11:30 and 12:30 would both become 12:00.
    time = pd.to_datetime(
        df.pop("MESS_DATUM"), format=parameter.get("time_format", "%Y%m%d%H")
    )
    df["time"] = (time + pd.Timedelta(minutes=30)).dt.floor("h")

    logger.debug(f"Found {len(df)} rows in {remote_file}")

    # Rename columns
    df = df.rename(columns=lambda x: x.strip())
    df = df.rename(columns=parameter["names"])

    # Convert column data
    if "convert" in parameter:
        for col, func in parameter["convert"].items():
            df[col] = df[col].apply(func)

    # Set index
    df = df.set_index("time")

    # Round decimals
    df = df.round(1)

    return df


def get_parameter(
    parameter_dir: str, modes: list[str], station: Station
) -> Optional[pd.DataFrame]:
    logger.debug(f"Fetching {parameter_dir} data ({modes}) for station '{station.id}'")
    try:
        data = [
            get_df(parameter_dir, mode, station.identifiers["national"])
            for mode in modes
        ]
        df = safe_concat(data)
        if df is None:
            return None
        return df.loc[~df.index.duplicated(keep="first")]
    except Exception as error:
        logger.warning(error, exc_info=True)
        return None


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

    columns_list = [
        get_parameter(
            parameter["dir"],
            [""] if parameter.get("flat") else config.dwd_hourly_modes or modes,
            req.station,
        )
        for parameter in PARAMETERS
        if not set(req.parameters).isdisjoint(parameter["names"].values())
    ]

    return safe_concat(columns_list, axis=1)
