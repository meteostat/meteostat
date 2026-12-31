"""
Catalog

Meteorological parameters, granularities and unit systems, based on the
Meteostat Python library's definitions.
"""

import inspect
from collections.abc import Callable
from typing import Any

from meteostat import Granularity, Parameter, normals
from meteostat import UnitSystem as Units
from meteostat.api.daily import DEFAULT_PARAMETERS as DAILY_DEFAULTS
from meteostat.api.hourly import DEFAULT_PARAMETERS as HOURLY_DEFAULTS
from meteostat.api.monthly import DEFAULT_PARAMETERS as MONTHLY_DEFAULTS
from meteostat.core.parameters import parameter_service
from meteostat.core.providers import provider_service
from meteostat.enumerations import Grade
from meteostat.typing import ParameterSpec, ProviderSpec
from meteostat.utils.conversions import CONVERSION_MAPPINGS, to_condition

# Parameters per granularity: the library's default parameters. They define
# the allowed values (and the default) of ``parameters``.
PARAMETERS: dict[Granularity, list[str]] = {
    Granularity.HOURLY: [str(p) for p in HOURLY_DEFAULTS],
    Granularity.DAILY: [str(p) for p in DAILY_DEFAULTS],
    Granularity.MONTHLY: [str(p) for p in MONTHLY_DEFAULTS],
    # Annual data and climate normals are computed from monthly data
    Granularity.ANNUAL: [str(p) for p in MONTHLY_DEFAULTS],
    Granularity.NORMALS: [str(p) for p in MONTHLY_DEFAULTS],
}

# Parameters which are only returned if they're requested: calculated from
# other parameters
CALCULATED: dict[Granularity, list[str]] = {Granularity.HOURLY: [str(Parameter.DWPT)]}

# The library's default reference period of climate normals
_NORMALS = inspect.signature(normals).parameters
DEFAULT_NORMALS_PERIOD = (int(_NORMALS["start"].default), int(_NORMALS["end"].default))

# Unit labels in other unit systems, by metric unit. Units which aren't
# listed are the same in all unit systems. Matches the library's conversions
# (meteostat.utils.conversions.CONVERSION_MAPPINGS).
UNIT_LABELS: dict[str, dict[Units, str]] = {
    "°C": {Units.IMPERIAL: "°F", Units.SI: "K"},
    "mm": {Units.IMPERIAL: "in"},
    "cm": {Units.IMPERIAL: "in"},
    "m": {Units.IMPERIAL: "ft"},
    "km/h": {Units.IMPERIAL: "mph", Units.SI: "m/s"},
}


def allowed_parameters(granularity: Granularity) -> list[str]:
    """
    The parameters which can be requested for a granularity
    """
    return PARAMETERS[granularity] + CALCULATED.get(granularity, [])


def parameter_spec(parameter: str, granularity: Granularity) -> ParameterSpec | None:
    """
    Get the library's definition of a parameter
    """
    return parameter_service.get_parameter(parameter, granularity)  # type: ignore[arg-type]


def unit(parameter: str, granularity: Granularity, units: Units) -> str | None:
    """
    Get the unit of a parameter in a unit system
    """
    spec = parameter_spec(parameter, granularity)
    if spec is None or spec.unit is None:
        return None
    metric = str(spec.unit)
    return UNIT_LABELS.get(metric, {}).get(units, metric)


def units_of(
    parameters: list[str], granularity: Granularity, units: Units
) -> dict[str, str]:
    """
    Get the units of several parameters, leaving out unitless ones
    """
    result = {}
    for parameter in parameters:
        label = unit(parameter, granularity, units)
        if label is not None:
            result[parameter] = label
    return result


def data_type(dtype: str) -> str:
    """
    Simplify a pandas data type, e.g. Float64 -> float, UInt16 -> integer
    """
    lower = dtype.lower()
    if "int" in lower:
        return "integer"
    if "float" in lower:
        return "float"
    return "string"


def grade(value: int | None) -> str | None:
    """
    The name of a provider's quality grade, e.g. "record"
    """
    return Grade(value).name.lower() if value else None


def providers() -> list[ProviderSpec]:
    """
    The library's data providers
    """
    return list(provider_service.providers)


def provider(provider_id: str) -> ProviderSpec | None:
    """
    Get a data provider by ID
    """
    return provider_service.get_provider(provider_id)


def converter(
    parameter: str, granularity: Granularity, units: Units
) -> Callable[[Any], Any] | None:
    """
    The library's function which converts a metric value of a parameter to
    another unit system, if any
    """
    spec = parameter_spec(parameter, granularity)
    if spec is None or spec.unit is None or units is Units.METRIC:
        return None
    mapping = CONVERSION_MAPPINGS.get(spec.unit, {})
    return mapping.get(units)


def scale(parameter: str, granularity: Granularity, units: Units) -> float:
    """
    The factor which converts a difference between two metric values of a
    parameter, e.g. 1.8 from °C to °F
    """
    convert = converter(parameter, granularity, units)
    if convert is None:
        return 1.0
    # Conversions are rounded
    return (convert(100000) - convert(0)) / 100000


def is_integer(parameter: str, granularity: Granularity) -> bool:
    """
    Whether a parameter's values are integers (in metric units)
    """
    spec = parameter_spec(parameter, granularity)
    return spec is not None and data_type(spec.dtype) == "integer"


# Labels of coded values: weather condition codes
CODES: dict[str, dict[str, str]] = {
    "coco": {str(code): str(to_condition(code)) for code in range(1, 28)},
}
