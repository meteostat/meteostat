"""
METAR cycles

Reads the latest hourly METAR cycle files published by the NOAA National
Weather Service. Each cycle file contains the METAR reports of all stations
worldwide which were received in the respective hour.

The code is licensed under the MIT license.
"""

import warnings
from datetime import datetime, timedelta, timezone
from typing import Iterator, List, Optional, Tuple

import numpy as np
import pandas as pd
from metar import Metar

from meteostat.api.config import config
from meteostat.api.stations import stations
from meteostat.core.cache import cache_service
from meteostat.core.logger import logger
from meteostat.core.network import network_service
from meteostat.enumerations import Parameter, Provider
from meteostat.providers.noaa.metar import CLDC_MAP, QNH, get_coco, get_msl
from meteostat.typing import ProviderRequest
from meteostat.utils.conversions import temp_dwpt_to_rhum
from meteostat.utils.memory import memoize

SOURCE = Provider.METAR.value
# Reports are at most this far ahead of their issue time
MAX_AHEAD = timedelta(minutes=30)
COVER_MAP = {
    **CLDC_MAP,
    "CLR": 0,
    "SKC": 0,
    "NSC": 0,
    "NCD": 0,
    "VV": 8,  # Sky obscured
}
PARAMETERS = [
    Parameter.TEMP,
    Parameter.RHUM,
    Parameter.PRCP,
    Parameter.SNWD,
    Parameter.WDIR,
    Parameter.WSPD,
    Parameter.WPGT,
    Parameter.PRES,
    Parameter.CLDC,
    Parameter.COCO,
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_cycle_hours(now: datetime, cycles: int) -> List[int]:
    """
    Get the UTC hours of the latest cycles (newest first)
    """
    return [(now - timedelta(hours=i)).hour for i in range(cycles)]


def parse_cycle(content: str) -> Iterator[Tuple[datetime, str]]:
    """
    Split a cycle file into (issue time, METAR code) tuples

    Each report consists of a timestamp line followed by the METAR code.
    """
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    for stamp, code in zip(lines[0::2], lines[1::2]):
        try:
            yield datetime.strptime(stamp, "%Y/%m/%d %H:%M"), code
        except ValueError:
            continue


def parse_metar(code: str, issued: datetime) -> Optional[Metar.Metar]:
    """
    Parse a METAR code issued at the given time (UTC)

    The report only has the day of the month, so it's parsed with the issue
    month first. If that dates it more than MAX_AHEAD after the issue time
    (e.g. the 31st, 23:50, issued on the 1st, 00:05), it's parsed again with
    the previous month. If neither gives a date at most MAX_AHEAD after the
    issue time, the report is dropped (None).
    """
    previous = (issued.replace(day=1) - timedelta(days=1)).replace(day=1)
    for month in (issued, previous):
        try:
            # Non-strict parsing warns about unparsed groups (and impossible
            # dates like the 31st of a 30-day month: then the time is None)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                report = Metar.Metar(
                    code, month=month.month, year=month.year, strict=False
                )
        except Metar.ParserError:
            return None
        if report.time is not None and report.time <= issued + MAX_AHEAD:
            return report
    return None


def _round(value: Optional[float], digits: int = 1) -> Optional[float]:
    return round(value, digits) if value is not None else None


def _to_int(value: Optional[float]) -> Optional[int]:
    return int(round(value)) if value is not None else None


def get_cldc(report: Metar.Metar) -> Optional[int]:
    """
    Get cloud cover (octas) from the highest coverage of all sky layers
    """
    octas = [COVER_MAP[cover] for cover, *_ in report.sky if cover in COVER_MAP]
    return max(octas) if octas else None


def map_report(code: str, issued: datetime) -> Optional[dict]:
    """
    Map a METAR code to Meteostat parameters
    """
    report = parse_metar(code, issued)

    if report is None or not report.station_id or not report.time:
        return None

    temp = report.temp.value("C") if report.temp else None
    dwpt = report.dewpt.value("C") if report.dewpt else None
    rhum = temp_dwpt_to_rhum({Parameter.TEMP: temp, Parameter.DWPT: dwpt})

    return {
        "icao": report.station_id.upper(),
        "issued": issued,
        "is_correction": report.mod == "COR",
        "time": report.time.replace(second=0, microsecond=0),
        Parameter.TEMP: _round(temp),
        Parameter.RHUM: _to_int(min(rhum, 100)) if rhum is not None else None,
        Parameter.PRCP: _round(
            report.precip_1hr.value("CM") * 10 if report.precip_1hr else None
        ),
        Parameter.SNWD: _to_int(
            report.snowdepth.value("M") * 100 if report.snowdepth else None
        ),
        Parameter.WDIR: _to_int(report.wind_dir.value() if report.wind_dir else None),
        Parameter.WSPD: _round(
            report.wind_speed.value("KMH") if report.wind_speed else None
        ),
        Parameter.WPGT: _round(
            report.wind_gust.value("KMH") if report.wind_gust else None
        ),
        # Raw pressures: reduced to sea level once the station's elevation is known
        "slp": report.press_sea_level.value("HPA") if report.press_sea_level else None,
        QNH: report.press.value("HPA") if report.press else None,
        Parameter.CLDC: get_cldc(report),
        Parameter.COCO: get_coco(report),
    }


@cache_service.cache(lambda *_, **__: config.metar_cycle_ttl, "pickle")
def get_cycle(url: str) -> Optional[pd.DataFrame]:
    """
    Download and parse a METAR cycle file
    """
    logger.info("Downloading METAR cycle from '%s'", url)

    response = network_service.get(url)
    response.raise_for_status()

    records = [
        record
        for issued, code in parse_cycle(response.text)
        if (record := map_report(code, issued)) is not None
    ]

    if not records:
        return None

    df = pd.DataFrame.from_records(records)
    # The sea-level pressure (PRES) is added later
    numeric = [p for p in PARAMETERS if p != Parameter.PRES] + ["slp", QNH]
    df[numeric] = df[numeric].astype("float64")

    return df


def get_stations() -> pd.DataFrame:
    """
    Get the Meteostat station ID and elevation of each ICAO code

    If an ICAO code is assigned to multiple stations, the first station
    (by ID) is used.
    """
    df = stations()[["identifiers_icao", "elevation"]].dropna(
        subset=["identifiers_icao"]
    )
    df = df.sort_index().reset_index()
    df["icao"] = df["identifiers_icao"].str.upper()

    return df.drop_duplicates("icao").set_index("icao")[["id", "elevation"]]


def get_df(now: datetime) -> Optional[pd.DataFrame]:
    """
    Get all reports of the latest METAR cycles

    All reports are kept at their observation time. Reports of the same
    station and time are duplicates; a corrected (COR) report replaces
    the original one.
    """
    frames = []

    for hour in get_cycle_hours(now, config.metar_cycles):
        try:
            frames.append(
                get_cycle(config.metar_cycle_endpoint.format(hour=f"{hour:02d}"))
            )
        except Exception:
            logger.warning("Could not load METAR cycle %02dZ", hour, exc_info=True)

    frames = [frame for frame in frames if frame is not None and not frame.empty]

    if not frames:
        return None

    df = pd.concat(frames, ignore_index=True)

    # Cycle files are overwritten daily, skip outdated reports
    df = df[df["issued"] >= now - timedelta(hours=config.metar_cycles + 1)]

    # Map ICAO codes to Meteostat stations
    df = df.join(get_stations(), on="icao", how="inner")

    if df.empty:
        return None

    # Keep the first report of each station and time, unless corrected
    # (then the latest correction)
    order = np.arange(len(df))
    df["rank"] = np.where(df["is_correction"], -order, order)
    df = df.sort_values(["is_correction", "rank"], ascending=[False, True])
    df = df.drop_duplicates(["id", "time"])

    df[Parameter.PRES] = [
        get_msl(
            {Parameter.PRES: slp, QNH: qnh, Parameter.TEMP: temp},
            None if pd.isna(elevation) else int(elevation),
        )
        for slp, qnh, temp, elevation in zip(
            df["slp"], df[QNH], df[Parameter.TEMP], df["elevation"]
        )
    ]
    df[Parameter.PRES] = pd.to_numeric(df[Parameter.PRES], errors="coerce").round(1)

    df = df.rename(columns={"id": "station"})
    df["source"] = SOURCE
    df["time"] = pd.to_datetime(df["time"])

    return (
        df.set_index(["station", "time", "source"])[PARAMETERS]
        .astype("float64")
        .sort_index()
    )


@memoize(lambda: config.metar_cycle_ttl)
def get_latest(_hour: datetime) -> Optional[pd.DataFrame]:
    """
    Get all reports of the latest METAR cycles, loading them at most once per
    ``config.metar_cycle_ttl`` seconds and hour

    The cycle files cover all stations, so a request for many stations
    parses them only once.
    """
    return get_df(_utcnow())


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    """
    Fetch the latest METAR reports of a weather station
    """
    hour = _utcnow().replace(minute=0, second=0, microsecond=0)
    df = get_latest(hour)

    if df is None:
        return None

    try:
        # A copy, so the shared DataFrame is never handed out
        return df.xs(req.station.id, level="station").copy()
    except KeyError:
        return None
