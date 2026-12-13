"""
Data sources

The core reads all data through small interfaces (``StationSource``,
``TimeSeriesSource``). The default implementations use the Meteostat Python
library. Extensions can replace them:

    app = create_app(sources=Sources(stations=MyStationSource()))
"""

from dataclasses import dataclass

from meteostat_api.sources.base import (
    InventoryRecord,
    Interpolation,
    Loadable,
    PointRequest,
    StationPage,
    StationQuery,
    StationRecord,
    StationSource,
    TimeSeriesData,
    TimeSeriesRequest,
    TimeSeriesSource,
)


@dataclass
class Sources:
    """
    The data sources of an app

    Sources which aren't given use the default implementations.
    """

    stations: StationSource = None  # type: ignore[assignment]
    timeseries: TimeSeriesSource = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        from meteostat_api.sources import library

        if self.stations is None:
            self.stations = library.LibraryStationSource()
        if self.timeseries is None:
            self.timeseries = library.LibraryTimeSeriesSource()

    def loadable(self) -> list[Loadable]:
        """
        The sources which load data at startup
        """
        sources = [self.stations, self.timeseries]
        return [s for s in sources if isinstance(s, Loadable)]


__all__ = [
    "InventoryRecord",
    "Interpolation",
    "Loadable",
    "PointRequest",
    "Sources",
    "StationPage",
    "StationQuery",
    "StationRecord",
    "StationSource",
    "TimeSeriesData",
    "TimeSeriesRequest",
    "TimeSeriesSource",
]
