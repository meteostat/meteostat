"""
GeoSphere Austria Data Hub SYNOP hourly data import routine

Get SYNOP (synoptic observation) hourly data for weather stations in Austria.

License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
"""

from datetime import datetime
from typing import Dict, Optional

import pandas as pd

from meteostat.enumerations import TTL, Parameter
from meteostat.core.logger import logger
from meteostat.typing import ProviderRequest
from meteostat.core.cache import cache_service
from meteostat.api.config import config
from meteostat.core.network import network_service
from meteostat.utils.conversions import ms_to_kmh, pres_to_msl


RESOURCE_ID = "synop-v1-1h"

# Mapping from GeoSphere Austria SYNOP parameter names to Meteostat parameters
# See: https://dataset.api.hub.geosphere.at/v1/station/historical/synop-v1-1h/metadata
PARAMETER_MAPPING: Dict[str, Parameter] = {
    "T": Parameter.TEMP,  # Air temperature (°C) - Lufttemperatur
    "Pg": Parameter.PRES,  # Air pressure (hPa) - Luftdruck auf Stationshöhe
    "rel": Parameter.RHUM,  # Relative humidity (%) - Relative Feuchte
    "ff": Parameter.WSPD,  # Wind speed (m/s) - Windgeschwindigkeit
    "boe": Parameter.WPGT,  # Wind gust (m/s) - Windböe
    "dd": Parameter.WDIR,  # Wind direction (°) - Windrichtung
    # Precipitation (mm) in the period tr; 0 = trace, -1 = no precipitation
    "RRR": Parameter.PRCP,  # Niederschlagsmenge im Beobachtungszeitraum tr
    "N": Parameter.CLDC,  # Cloud cover (okta) - Bedeckungsgrad
}

# Inverse mapping
METEOSTAT_TO_GSA = {v: k for k, v in PARAMETER_MAPPING.items()}

# Period of RRR (SYNOP code table 4019): RRR is the total of this period, which is
# mostly 6 or 12 hours. Hourly precipitation is only the total of one hour.
PRECIPITATION_PERIOD = "tr"
ONE_HOUR = 5
# RRR codes for a period without measurable precipitation: no precipitation (-1)
# and trace (0). The period ends at the observation, so its last hour was dry too.
DRY = [-1, 0]


def get_hourly_precipitation(rrr: pd.Series, period: Optional[pd.Series]) -> pd.Series:
    """
    Get the precipitation of the hour (mm) from RRR and its period tr

    One-hour totals are kept. Longer totals are missing unless the whole period
    was dry, which applies to the hour as well. Without tr, only dry periods are
    known.
    """
    one_hour = (
        period.eq(ONE_HOUR) if period is not None else pd.Series(False, index=rrr.index)
    )
    return rrr.where(one_hour & rrr.ge(0)).mask(rrr.isin(DRY), 0.0)


@cache_service.cache(TTL.DAY, "pickle")
def get_data(
    station_id: str,
    elevation: int | None,
    parameters: list[str],
    start: datetime,
    end: datetime,
) -> Optional[pd.DataFrame]:
    """
    Fetch SYNOP data from GeoSphere Austria Data Hub API
    """
    logger.debug(
        f"Fetching SYNOP hourly data for station '{station_id}' from {start} to {end}"
    )

    # Format dates as ISO 8601
    start_str = start.strftime("%Y-%m-%dT%H:%M")
    end_str = end.strftime("%Y-%m-%dT%H:%M")

    # Build URL
    url = f"{config.gsa_api_base_url}/station/historical/{RESOURCE_ID}"

    # Make request
    response = network_service.get(
        url,
        params={
            "parameters": ",".join(parameters),
            "station_ids": station_id,
            "start": start_str,
            "end": end_str,
            "output_format": "geojson",
        },
    )

    if response.status_code != 200:
        logger.warning(
            f"Failed to fetch SYNOP data for station {station_id} (status: {response.status_code})"
        )
        return None

    try:
        data = response.json()

        if not data.get("features"):
            logger.info(f"No SYNOP data returned for station {station_id}")
            return None

        # Get timestamps array
        timestamps = data.get("timestamps")
        if not timestamps:
            logger.warning("No timestamps in SYNOP response")
            return None

        # Extract time series data from GeoJSON response
        # New API format has timestamps at top level and data as arrays
        feature = data["features"][0]
        props = feature.get("properties", {})
        params_data = props.get("parameters", {})

        if not params_data:
            logger.info(f"No parameter data returned for station {station_id}")
            return None

        # Build DataFrame from timestamps and parameter arrays
        df_dict = {}
        for param in parameters:
            if param in params_data:
                param_info = params_data[param]
                if "data" in param_info:
                    df_dict[param] = param_info["data"]

        if not df_dict:
            return None

        # Create DataFrame with timestamps as index
        df = pd.DataFrame(df_dict)
        dt_index = pd.DatetimeIndex(pd.to_datetime(timestamps))
        df.index = dt_index.tz_localize(None)
        df.index.name = "time"

        # Sort by time
        df = df.sort_index()

        # Rename columns to Meteostat parameter names
        rename_map = {}
        for gsadh_param, meteostat_param in PARAMETER_MAPPING.items():
            if gsadh_param in df.columns:
                rename_map[gsadh_param] = meteostat_param

        df = df.rename(columns=rename_map)

        # Convert units where necessary
        if Parameter.WSPD in df.columns:
            df[Parameter.WSPD] = df[Parameter.WSPD].apply(ms_to_kmh)

        if Parameter.WPGT in df.columns:
            df[Parameter.WPGT] = df[Parameter.WPGT].apply(ms_to_kmh)

        # RRR is the total of the period tr (see get_hourly_precipitation)
        period = df.pop(PRECIPITATION_PERIOD) if PRECIPITATION_PERIOD in df else None
        if Parameter.PRCP in df.columns:
            df[Parameter.PRCP] = get_hourly_precipitation(df[Parameter.PRCP], period)

        if Parameter.PRES in df.columns:
            df[Parameter.PRES] = df.apply(
                lambda row: pres_to_msl(row, elevation), axis=1
            )

        # Round values
        df = df.round(1)

        return df

    except Exception as error:
        logger.warning(f"Error parsing SYNOP response: {error}", exc_info=True)
        return None


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    """
    Fetch SYNOP hourly data from GeoSphere Austria Data Hub
    """
    if "wmo" not in req.station.identifiers:
        return None

    station_id = req.station.identifiers["wmo"]

    # Map Meteostat parameters to GeoSphere Austria SYNOP parameters
    gsa_params = []
    for param in req.parameters:
        if param in METEOSTAT_TO_GSA:
            gsa_params.append(METEOSTAT_TO_GSA[param])

    if not gsa_params:
        logger.info("No mappable parameters for GeoSphere Austria SYNOP data")
        return None

    # The precipitation period is needed to tell hourly totals from longer ones
    if METEOSTAT_TO_GSA[Parameter.PRCP] in gsa_params:
        gsa_params.append(PRECIPITATION_PERIOD)

    # Fetch data
    df = get_data(station_id, req.station.elevation, gsa_params, req.start, req.end)

    if df is None or df.empty:
        return None

    return df
