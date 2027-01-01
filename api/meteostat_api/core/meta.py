"""
Meta information: parameters, providers, units, attribution and licenses
"""

from collections.abc import Iterable

import pandas as pd

from meteostat_api.core import caching, catalog, validation
from meteostat_api.core.catalog import Granularity, Units
from meteostat_api.core.context import Context
from meteostat_api.core.models import (
    DataMeta,
    EmptyMeta,
    License,
    Parameter,
    ParametersResponse,
    Provider,
    ProviderLicense,
    ProvidersResponse,
)

# Meteostat is always attributed
METEOSTAT = "Meteostat"


def list_parameters(context: Context, units: str | None = None) -> ParametersResponse:
    """
    List the meteorological parameters with their units in a unit system

    A parameter is listed once per granularity which offers it, as its name
    and data type can differ (e.g. daily ``temp`` is the mean temperature).
    """
    system = validation.units(units)
    data = []
    for granularity in catalog.PARAMETERS:
        for parameter in catalog.allowed_parameters(granularity):
            spec = catalog.parameter_spec(parameter, granularity)
            assert spec is not None
            item = Parameter(
                id=parameter,
                granularity=str(granularity),
                name=spec.name,
                unit=catalog.unit(parameter, granularity, system),
                type=catalog.data_type(spec.dtype),
            )
            if parameter in catalog.CODES:
                item.codes = catalog.CODES[parameter]
            data.append(item)
    return ParametersResponse(meta=EmptyMeta(), data=data).cache(caching.META)


def list_providers(context: Context) -> ProvidersResponse:
    """
    List the data providers with their license and coverage
    """
    data = []
    for spec in catalog.providers():
        license = None
        if spec.license is not None:
            license = ProviderLicense(
                name=spec.license.name,
                url=spec.license.url,
                commercial=spec.license.commercial,
                attribution=spec.license.attribution,
            )
        data.append(
            Provider(
                id=str(spec.id),
                name=spec.name,
                granularity=str(spec.granularity),
                grade=catalog.grade(spec.grade),
                license=license,
                start=spec.start.isoformat(),
                end=spec.end.isoformat() if spec.end else None,
                countries=list(spec.countries) if spec.countries else None,
                parameters=[str(p) for p in spec.parameters],
                # getattr: ProviderSpec.requires is new in the meteostat library
                requires=[
                    list(r) if isinstance(r, tuple) else r
                    for r in getattr(spec, "requires", [])
                ],
            )
        )
    return ProvidersResponse(meta=EmptyMeta(), data=data).cache(caching.META)


def providers_of(df: pd.DataFrame | None) -> list[str]:
    """
    The providers that contributed to a DataFrame, from its source columns

    Combined sources (e.g. ``"dwd_hourly metar"``) count for each provider.
    """
    if df is None or df.empty:
        return []
    found: set[str] = set()
    for column in df.columns:
        if str(column).endswith("_source"):
            for value in df[column].dropna().unique():
                found.update(str(value).split())
    return sorted(found)


def data_meta(
    parameters: list[str],
    granularity: Granularity,
    units: Units,
    providers: Iterable[str],
) -> DataMeta:
    """
    Build the meta data of a data response: units, attribution and licenses
    """
    attributions: list[str] = []
    licenses: list[License] = []
    for provider_id in providers:
        spec = catalog.provider(provider_id)
        if spec is None or spec.license is None:
            continue
        attribution = spec.license.attribution
        if attribution and attribution not in attributions:
            attributions.append(attribution)
        if not spec.license.name and not spec.license.url:
            continue
        license = License(
            name=spec.license.name,
            url=spec.license.url,
            commercial=spec.license.commercial,
        )
        if license not in licenses:
            licenses.append(license)
    return DataMeta(
        units=catalog.units_of(parameters, granularity, units),
        attribution=", ".join([METEOSTAT, *attributions]),
        licenses=licenses,
    )
