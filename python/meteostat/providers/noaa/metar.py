"""
The code is licensed under the MIT license.
"""

from typing import Any, Optional

import pandas as pd
from metar import Metar

from meteostat.core.logger import logger
from meteostat.api.config import config
from meteostat.enumerations import TTL, Frequency, Parameter
from meteostat.typing import ProviderRequest
from meteostat.utils.conversions import (
    pres_to_msl,
    qnh_to_station_pres,
    temp_dwpt_to_rhum,
)
from meteostat.core.cache import cache_service
from meteostat.utils.data import enforce_freq
from meteostat.core.network import get_user_agent, network_service


ENDPOINT = config.aviationweather_endpoint
# Altimeter setting (hPa), only used to get the sea-level pressure
QNH = "qnh"
CLDC_MAP = {
    "FEW": 2,  # 1-2 octas
    "SCT": 4,  # 3-4 octas
    "BKN": 6,  # 5-7 octas
    "OVC": 8,  # 8 octas (fully overcast)
}
COCO_MAP = {
    "RA": 8,
    "SHRA": 17,
    "DZ": 7,
    "DZRA": 7,
    "FZRA": 10,
    "FZDZ": 10,
    "RASN": 12,
    "SN": 15,
    "SHSN": 21,
    "SG": 12,
    "IC": 12,
    "PL": 24,
    "GR": 24,
    "GS": 24,
    "FG": 5,
    "BR": 5,
    "MIFG": 5,
    "BCFG": 5,
    "HZ": 5,
    "TS": 25,
    "TSRA": 25,
    "PO": 27,
    "SQ": 27,
    "FC": 27,
    "SS": 27,
    "DS": 27,
}


# Condition codes of light ("-") and heavy ("+") weather, by moderate code
INTENSITY_MAP = {
    "-": {8: 7, 15: 14},
    "+": {8: 9, 10: 11, 12: 13, 15: 16, 17: 18, 21: 22, 25: 26},
}


def safe_get(
    obj: Optional[Any], units: Optional[str] = None, factor: float = 1
) -> Optional[Any]:
    """
    Get the value of a python-metar datatype in the given units

    Without units, python-metar returns a value in the units of the report
    (e.g. knots, inches of mercury or statute miles), so always pass them.
    The factor converts to units python-metar doesn't offer (e.g. cm -> mm).
    """
    try:
        if obj is not None and hasattr(obj, "value"):
            value = obj.value(units) if units else obj.value()
            return None if value is None else value * factor
        return None
    except AttributeError:
        return None


def get_cldc(report: Metar.Metar) -> Optional[int]:
    """
    Get cloud cover (octas) from METAR report

    Layers are reported from the lowest to the highest, so the sky is covered
    at least as much as by the densest of them.
    """
    return max(
        (CLDC_MAP[layer[0]] for layer in report.sky if layer[0] in CLDC_MAP),
        default=None,
    )


def get_coco(report: Metar.Metar) -> Optional[int]:
    """
    Get weather condition code from METAR report
    """
    try:
        intensity, *items = report.weather[0]
        if intensity == "VC":  # In the vicinity, not at the station
            return None
        coco = COCO_MAP.get("".join(item for item in items if item is not None))
        return INTENSITY_MAP.get(intensity, {}).get(coco, coco)
    except IndexError:
        return None


def get_msl(row: pd.Series, elevation: Optional[int]) -> Optional[float]:
    """
    Get the sea-level pressure (hPa)

    The SLP remark (mostly at US stations) is the pressure reduced to sea level.
    Otherwise, the altimeter setting (QNH) is reduced with the standard
    atmosphere instead of the observed temperature, which makes a difference of
    10 hPa and more at high stations. It's converted back to station pressure
    and reduced like other station pressures. Without the station's elevation
    or temperature, the QNH is the closest value.
    """
    if pd.notna(row[Parameter.PRES]):
        return row[Parameter.PRES]

    qnh = row[QNH]
    if pd.isna(qnh) or elevation is None:
        return None if pd.isna(qnh) else qnh

    msl = pres_to_msl(
        {
            Parameter.PRES: qnh_to_station_pres(qnh, elevation),
            Parameter.TEMP: row[Parameter.TEMP],
        },
        elevation,
    )
    return qnh if msl is None else msl


def map_data(record: str) -> Optional[dict[str, Any]]:
    """
    Map METAR data to Meteostat column names
    """
    try:
        parsed_report = Metar.Metar(record)

        return {
            "time": parsed_report.time,
            Parameter.TEMP: safe_get(parsed_report.temp, "C"),
            Parameter.DWPT: safe_get(parsed_report.dewpt, "C"),
            # python-metar has no mm: cm -> mm
            Parameter.PRCP: safe_get(parsed_report.precip_1hr, "CM", 10),
            # A distance without cm: m -> cm
            Parameter.SNWD: safe_get(parsed_report.snowdepth, "M", 100),
            Parameter.WDIR: safe_get(parsed_report.wind_dir),
            Parameter.WSPD: safe_get(parsed_report.wind_speed, "KMH"),
            Parameter.WPGT: safe_get(parsed_report.wind_gust, "KMH"),
            # Sea-level pressure (SLP remark) and altimeter setting (see get_msl)
            Parameter.PRES: safe_get(parsed_report.press_sea_level, "HPA"),
            QNH: safe_get(parsed_report.press, "HPA"),
            Parameter.VSBY: safe_get(parsed_report.vis, "M"),
            Parameter.CLDC: get_cldc(parsed_report),
            Parameter.COCO: get_coco(parsed_report),
        }
    except Metar.ParserError:
        return None


@cache_service.cache(TTL.HOUR, "pickle")
def get_df(station: str, elevation: Optional[int] = None) -> Optional[pd.DataFrame]:
    """
    Get CSV file from Meteostat and convert to DataFrame
    """
    user_agent = get_user_agent(config.aviationweather_user_agent)
    if not user_agent:
        return None
    url = ENDPOINT.format(station=station)
    headers = {"User-Agent": user_agent}

    response = network_service.get(url, headers=headers)

    # Raise an exception if the request was unsuccessful
    response.raise_for_status()

    # Parse the JSON content into a DataFrame
    data = [
        item for item in map(map_data, response.text.splitlines()) if item is not None
    ]

    # Return None if no data is available
    if not len(data):
        return None

    # Create DataFrame
    df = pd.DataFrame(data)

    # Return None if DataFrame is empty
    if df.empty:
        return None

    # Add RHUM column
    df[Parameter.RHUM] = df.apply(lambda row: temp_dwpt_to_rhum(row), axis=1)
    df[Parameter.RHUM] = pd.to_numeric(df[Parameter.RHUM], errors="coerce").round()

    # Sea-level pressure from the SLP remark or the QNH
    df[Parameter.PRES] = pd.to_numeric(
        df.apply(lambda row: get_msl(row, elevation), axis=1), errors="coerce"
    )
    df = df.drop(columns=QNH)

    # Set time index
    df = df.set_index(["time"])

    # Round values converted from the report's units (e.g. 21 kt = 38.892 km/h)
    df = df.round(1)

    return enforce_freq(df, Frequency.HOURLY)


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    if "icao" not in req.station.identifiers:
        return None

    user_agent = get_user_agent(config.aviationweather_user_agent)
    if not user_agent:
        logger.warning(
            "Aviation Weather Center requires a user agent. "
            "Please set config.user_agent or "
            "config.aviationweather_user_agent. "
            "For now, this provider is skipped."
        )
        return None

    return get_df(req.station.identifiers["icao"], req.station.elevation)
