"""
Provider Index

This module contains a list of all available data providers.
"""

from datetime import date, timedelta

from meteostat.typing import License, ProviderSpec
from meteostat.enumerations import Grade, Granularity, Parameter, Provider, Priority

PROVIDER_HOURLY = ProviderSpec(
    id=Provider.HOURLY,
    name="Meteostat Hourly",
    granularity=Granularity.HOURLY,
    priority=Priority.NONE,
    grade=None,
    license=None,
    parameters=[
        Parameter.TEMP,
        Parameter.DWPT,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.SNWD,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRES,
        Parameter.TSUN,
        Parameter.CLDC,
        Parameter.COCO,
    ],
    start=date(1890, 1, 1),
    module="meteostat.providers.meteostat.hourly",
    requires=["id"],
)

PROVIDER_OBSERVATIONS = ProviderSpec(
    id=Provider.OBSERVATIONS,
    name="Meteostat Real-Time Observations",
    granularity=Granularity.HOURLY,
    priority=Priority.NONE,
    grade=None,
    license=None,
    parameters=[
        Parameter.TEMP,
        Parameter.DWPT,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.SNWD,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRES,
        Parameter.TSUN,
        Parameter.CLDC,
        Parameter.COCO,
    ],
    # The observations file covers the last few days
    start=date.today() - timedelta(days=3),
    module="meteostat.providers.meteostat.observations",
    requires=["id"],
)

PROVIDER_DAILY = ProviderSpec(
    id=Provider.DAILY,
    name="Meteostat Daily",
    granularity=Granularity.DAILY,
    priority=Priority.NONE,
    grade=None,
    license=None,
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.SNWD,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRES,
        Parameter.TSUN,
        Parameter.CLDC,
    ],
    start=date(1781, 1, 1),
    module="meteostat.providers.meteostat.daily",
    requires=["id"],
)

PROVIDER_DAILY_DERIVED = ProviderSpec(
    id=Provider.DAILY_DERIVED,
    name="Meteostat Daily Derived",
    granularity=Granularity.DAILY,
    priority=Priority.NONE,
    grade=None,
    license=None,
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.PRCP,
        Parameter.SNOW,
        Parameter.WSPD,
        Parameter.WDIR,
        Parameter.WPGT,
        Parameter.PRES,
        Parameter.TSUN,
        Parameter.CLDC,
    ],
    start=date(1890, 1, 1),
    module="meteostat.providers.meteostat.daily_derived",
    requires=["id"],
)

PROVIDER_MONTHLY = ProviderSpec(
    id=Provider.MONTHLY,
    name="Meteostat Monthly",
    granularity=Granularity.MONTHLY,
    priority=Priority.NONE,
    grade=None,
    license=None,
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.TXMN,
        Parameter.TXMX,
        Parameter.PRCP,
        Parameter.PRES,
        Parameter.TSUN,
    ],
    start=date(1781, 1, 1),
    module="meteostat.providers.meteostat.monthly",
    requires=["id"],
)

PROVIDER_MONTHLY_DERIVED = ProviderSpec(
    id=Provider.MONTHLY_DERIVED,
    name="Meteostat Monthly Derived",
    granularity=Granularity.MONTHLY,
    priority=Priority.NONE,
    grade=None,
    license=None,
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.TXMN,
        Parameter.TXMX,
        Parameter.PRCP,
        Parameter.PRES,
        Parameter.TSUN,
    ],
    start=date(1781, 1, 1),
    module="meteostat.providers.meteostat.monthly_derived",
    requires=["id"],
)

PROVIDER_DWD_HOURLY = ProviderSpec(
    id=Provider.DWD_HOURLY,
    name="DWD Hourly",
    granularity=Granularity.HOURLY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="Deutscher Wetterdienst",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    countries=["DE"],
    parameters=[
        Parameter.TEMP,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.PRES,
        Parameter.TSUN,
        Parameter.VSBY,
        Parameter.COCO,
    ],
    start=date(1939, 1, 1),
    module="meteostat.providers.dwd.hourly",
    requires=["identifiers.national"],
)

PROVIDER_DWD_POI = ProviderSpec(
    id=Provider.DWD_POI,
    name="DWD POI",
    granularity=Granularity.HOURLY,
    priority=Priority.MEDIUM,
    grade=Grade.OBSERVATION,
    license=License(
        commercial=True,
        attribution="Deutscher Wetterdienst",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    parameters=[
        Parameter.CLDC,
        Parameter.TEMP,
        Parameter.VSBY,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRCP,
        Parameter.RHUM,
        Parameter.WDIR,
        Parameter.PRES,
        Parameter.TSUN,
        Parameter.COCO,
        Parameter.SNWD,
    ],
    start=date.today() - timedelta(days=1),
    module="meteostat.providers.dwd.poi",
    requires=["identifiers.wmo"],
)

PROVIDER_DWD_MOSMIX = ProviderSpec(
    id=Provider.DWD_MOSMIX,
    name="DWD MOSMIX",
    granularity=Granularity.HOURLY,
    priority=Priority.LOWEST,
    grade=Grade.FORECAST,
    license=License(
        commercial=True,
        attribution="Deutscher Wetterdienst",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    parameters=[
        Parameter.TEMP,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRES,
        Parameter.TSUN,
        Parameter.CLDC,
        Parameter.COCO,
    ],
    start=date.today(),
    module="meteostat.providers.dwd.mosmix",
    requires=["identifiers.mosmix"],
)

PROVIDER_DWD_DAILY = ProviderSpec(
    id=Provider.DWD_DAILY,
    name="DWD Daily",
    granularity=Granularity.DAILY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="Deutscher Wetterdienst",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    countries=["DE"],
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.SNWD,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRES,
        Parameter.TSUN,
        Parameter.CLDC,
    ],
    start=date(1781, 1, 1),
    module="meteostat.providers.dwd.daily",
    requires=["identifiers.national"],
)

PROVIDER_DWD_MONTHLY = ProviderSpec(
    id=Provider.DWD_MONTHLY,
    name="DWD Monthly",
    granularity=Granularity.MONTHLY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="Deutscher Wetterdienst",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    countries=["DE"],
    parameters=[Parameter.TEMP, Parameter.TMIN, Parameter.TMAX, Parameter.PRCP],
    start=date(1851, 1, 1),
    module="meteostat.providers.dwd.monthly",
    requires=["identifiers.national"],
)

PROVIDER_ECCC_HOURLY = ProviderSpec(
    id=Provider.ECCC_HOURLY,
    name="ECCC Hourly",
    granularity=Granularity.HOURLY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="Environment and Climate Change Canada",
        name="Environment and Climate Change Canada Data Servers End-use Licence",
        url="https://eccc-msc.github.io/open-data/licence/readme_en/",
    ),
    countries=["CA"],
    parameters=[
        Parameter.TEMP,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.VSBY,
    ],
    start=date(1939, 1, 1),
    module="meteostat.providers.eccc.hourly",
    requires=["identifiers.national"],
)

PROVIDER_ECCC_DAILY = ProviderSpec(
    id=Provider.ECCC_DAILY,
    name="ECCC Daily",
    granularity=Granularity.DAILY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="Environment and Climate Change Canada",
        name="Environment and Climate Change Canada Data Servers End-use Licence",
        url="https://eccc-msc.github.io/open-data/licence/readme_en/",
    ),
    countries=["CA"],
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.PRCP,
        Parameter.SNOW,
        Parameter.SNWD,
        Parameter.WPGT,
    ],
    start=date(1939, 1, 1),
    module="meteostat.providers.eccc.daily",
    requires=["identifiers.national"],
)

PROVIDER_ECCC_MONTHLY = ProviderSpec(
    id=Provider.ECCC_MONTHLY,
    name="ECCC Monthly",
    granularity=Granularity.MONTHLY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="Environment and Climate Change Canada",
        name="Environment and Climate Change Canada Data Servers End-use Licence",
        url="https://eccc-msc.github.io/open-data/licence/readme_en/",
    ),
    countries=["CA"],
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.PRCP,
        Parameter.PDAY,
        Parameter.SNOW,
    ],
    start=date(1939, 1, 1),
    module="meteostat.providers.eccc.monthly",
    requires=["identifiers.national"],
)

PROVIDER_ISD_LITE = ProviderSpec(
    id=Provider.ISD_LITE,
    name="NOAA ISD Lite",
    granularity=Granularity.HOURLY,
    priority=Priority.HIGH,
    grade=Grade.OBSERVATION,
    license=License(
        commercial=True,
        name="CC0 1.0 Universal",
        url="https://creativecommons.org/publicdomain/zero/1.0/",
    ),  # source: https://registry.opendata.aws/noaa-isd/
    parameters=[
        Parameter.TEMP,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRES,
        Parameter.CLDC,
    ],
    start=date(1931, 1, 1),
    end=date(2025, 8, 27),
    module="meteostat.providers.noaa.isd_lite",
    requires=["identifiers.usaf"],
)

PROVIDER_GHCND = ProviderSpec(
    id=Provider.GHCND,
    name="NOAA GHCN-Daily",
    granularity=Granularity.DAILY,
    priority=Priority.HIGH,
    grade=Grade.OBSERVATION,
    license=License(
        commercial=True,
        name="CC0 1.0 Universal",
        url="https://creativecommons.org/publicdomain/zero/1.0/",
    ),  # source: https://registry.opendata.aws/noaa-ghcn/
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.PRCP,
        Parameter.SNOW,
        Parameter.WSPD,
        Parameter.WDIR,
        Parameter.WPGT,
        Parameter.TSUN,
        Parameter.CLDC,
    ],
    start=date(1931, 1, 1),
    module="meteostat.providers.noaa.ghcnd",
    requires=[("identifiers.ghcnd", "identifiers.ghcn")],
)

PROVIDER_GHCNH = ProviderSpec(
    id=Provider.GHCNH,
    name="NOAA GHCN-Hourly",
    granularity=Granularity.HOURLY,
    priority=Priority.HIGH,
    grade=Grade.OBSERVATION,
    license=License(
        commercial=True,
        name="CC0 1.0 Universal",
        url="https://creativecommons.org/publicdomain/zero/1.0/",
    ),  # source: https://registry.opendata.aws/noaa-ghcnh/
    parameters=[
        Parameter.TEMP,
        Parameter.DWPT,
        Parameter.RHUM,
        Parameter.PRES,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRCP,
        Parameter.SNWD,
        Parameter.VSBY,
    ],
    start=date(1750, 1, 1),
    module="meteostat.providers.noaa.ghcnh",
    requires=[("identifiers.ghcnh", "identifiers.ghcn")],
)

PROVIDER_CLIMAT = ProviderSpec(
    id=Provider.CLIMAT,
    name="DWD CLIMAT",
    granularity=Granularity.MONTHLY,
    priority=Priority.HIGH,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="Deutscher Wetterdienst",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.TXMN,
        Parameter.TXMX,
        Parameter.PRES,
        Parameter.PRCP,
        Parameter.TSUN,
    ],
    start=date(1875, 6, 1),
    module="meteostat.providers.dwd.climat",
    requires=["identifiers.wmo"],
)

PROVIDER_METAR = ProviderSpec(
    id=Provider.METAR,
    name="METAR",
    granularity=Granularity.HOURLY,
    priority=Priority.LOW,
    grade=Grade.OBSERVATION,
    license=License(
        commercial=True,
    ),
    parameters=[
        Parameter.TEMP,
        Parameter.RHUM,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.PRES,
        Parameter.COCO,
    ],
    start=date.today() - timedelta(days=1),
    module="meteostat.providers.noaa.metar",
    requires=["identifiers.icao"],
)

PROVIDER_METNO_FORECAST = ProviderSpec(
    id=Provider.METNO_FORECAST,
    name="MET Norway Forecast",
    granularity=Granularity.HOURLY,
    priority=Priority.LOWEST - 1,  # MOSMIX is more specific, therefore higher prio
    grade=Grade.FORECAST,
    license=License(
        commercial=True,
        attribution="MET Norway",
        name="NLOD 2.0",
        url="https://data.norge.no/nlod/en/2.0",
    ),
    parameters=[
        Parameter.TEMP,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.WDIR,
        Parameter.WSPD,
        Parameter.WPGT,
        Parameter.PRES,
        Parameter.CLDC,
        Parameter.COCO,
    ],
    start=date.today(),
    module="meteostat.providers.metno.forecast",
    requires=["latitude", "longitude"],
)

PROVIDER_GSA_HOURLY = ProviderSpec(
    id=Provider.GSA_HOURLY,
    name="GeoSphere Austria Hourly",
    granularity=Granularity.HOURLY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="GeoSphere Austria",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    countries=["AT"],
    parameters=[
        Parameter.TEMP,
        Parameter.PRCP,
        Parameter.PRES,
        Parameter.WSPD,
        Parameter.WDIR,
        Parameter.RHUM,
        Parameter.TSUN,
    ],
    start=date(1880, 4, 1),
    module="meteostat.providers.gsa.hourly",
    requires=["identifiers.national"],
)

PROVIDER_GSA_SYNOP = ProviderSpec(
    id=Provider.GSA_SYNOP,
    name="GeoSphere Austria SYNOP",
    granularity=Granularity.HOURLY,
    priority=Priority.HIGH,
    grade=Grade.OBSERVATION,
    license=License(
        commercial=True,
        attribution="GeoSphere Austria",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    countries=["AT"],
    parameters=[
        Parameter.TEMP,
        Parameter.PRES,
        Parameter.RHUM,
        Parameter.WSPD,
        Parameter.WDIR,
        Parameter.PRCP,
    ],
    start=date(2000, 1, 1),
    module="meteostat.providers.gsa.synop",
    requires=["identifiers.wmo"],
)

PROVIDER_GSA_DAILY = ProviderSpec(
    id=Provider.GSA_DAILY,
    name="GeoSphere Austria Daily",
    granularity=Granularity.DAILY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="GeoSphere Austria",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    countries=["AT"],
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.PRCP,
        Parameter.PRES,
        Parameter.RHUM,
        Parameter.WSPD,
        Parameter.TSUN,
    ],
    start=date(1880, 4, 1),
    module="meteostat.providers.gsa.daily",
    requires=["identifiers.national"],
)

PROVIDER_GSA_MONTHLY = ProviderSpec(
    id=Provider.GSA_MONTHLY,
    name="GeoSphere Austria Monthly",
    granularity=Granularity.MONTHLY,
    priority=Priority.HIGHEST,
    grade=Grade.RECORD,
    license=License(
        commercial=True,
        attribution="GeoSphere Austria",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    countries=["AT"],
    parameters=[
        Parameter.TEMP,
        Parameter.TMIN,
        Parameter.TMAX,
        Parameter.PRCP,
        Parameter.PRES,
        Parameter.TSUN,
    ],
    start=date(1880, 4, 1),
    module="meteostat.providers.gsa.monthly",
    requires=["identifiers.national"],
)


PROVIDER_ERA5 = ProviderSpec(
    id=Provider.ERA5,
    name="ERA5-Land",
    granularity=Granularity.HOURLY,
    # ERA5-Land showed the highest bias compared to forecasts
    priority=Priority.LOWEST - 3,
    grade=Grade.ANALYSIS,
    license=License(
        commercial=True,
        attribution="ECMWF ERA5-Land",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    parameters=[
        Parameter.TEMP,
        Parameter.DWPT,
        Parameter.RHUM,
        Parameter.PRCP,
        Parameter.SNOW,
        Parameter.SNWD,
        Parameter.WDIR,
        Parameter.WSPD,
    ],
    start=date(1950, 1, 1),
    module="meteostat.providers.era5.hourly",
    requires=["latitude", "longitude"],
)

PROVIDER_REANALYSIS = ProviderSpec(
    id="reanalysis",
    name="ERA5-Land (Bias-Corrected)",
    granularity=Granularity.HOURLY,
    # Bias-corrected ERA5-Land is slightly more reliable than raw ERA5-Land
    priority=Priority.LOWEST - 2,
    grade=Grade.ANALYSIS,
    license=License(
        commercial=True,
        attribution="ECMWF ERA5-Land",
        name="CC BY 4.0",
        url="https://creativecommons.org/licenses/by/4.0/",
    ),
    parameters=[
        Parameter.TEMP,
        Parameter.RHUM,
        Parameter.WSPD,
        Parameter.SNWD,
        Parameter.WDIR,
    ],  # Bias-corrected parameters plus raw wind direction passthrough
    start=date(1950, 1, 1),
    requires=["latitude", "longitude"],
)


DEFAULT_PROVIDERS = [
    PROVIDER_HOURLY,
    PROVIDER_OBSERVATIONS,
    PROVIDER_DAILY,
    PROVIDER_DAILY_DERIVED,
    PROVIDER_MONTHLY,
    PROVIDER_MONTHLY_DERIVED,
    PROVIDER_DWD_HOURLY,
    PROVIDER_DWD_POI,
    PROVIDER_DWD_MOSMIX,
    PROVIDER_DWD_DAILY,
    PROVIDER_DWD_MONTHLY,
    PROVIDER_ECCC_HOURLY,
    PROVIDER_ECCC_DAILY,
    PROVIDER_ECCC_MONTHLY,
    PROVIDER_ISD_LITE,
    PROVIDER_GHCND,
    PROVIDER_GHCNH,
    PROVIDER_CLIMAT,
    PROVIDER_METAR,
    PROVIDER_METNO_FORECAST,
    PROVIDER_GSA_HOURLY,
    PROVIDER_GSA_SYNOP,
    PROVIDER_GSA_DAILY,
    PROVIDER_GSA_MONTHLY,
    PROVIDER_ERA5,
    PROVIDER_REANALYSIS,
]
