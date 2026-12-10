"""
Dataset Class

Base class for meteorological data which was fetched from one or more
providers. Provides the features which don't depend on the data's structure,
such as provider and license information.
"""

from itertools import chain
from typing import List, Optional

import pandas as pd

from meteostat.core.providers import provider_service
from meteostat.enumerations import Parameter
from meteostat.typing import License


class Dataset:
    """
    Base class for meteorological data with a ``source`` index level
    """

    _df: Optional[pd.DataFrame] = None
    _multi_station: bool = False

    def __len__(self) -> int:
        """
        Return number of rows in DataFrame
        """
        return len(self._df) if self._df is not None else 0

    def __str__(self) -> str:
        """
        Return a stringified version of the DataFrame
        """
        return self._df.__str__() if self._df is not None else "Empty dataset"

    @property
    def parameters(self) -> List[Parameter]:
        """
        Get parameters
        """
        return self._df.columns.to_list() if self._df is not None else []

    @property
    def empty(self) -> bool:
        """
        Is the dataset empty?
        """
        return True if self._df is None else self._df.empty

    @property
    def providers(self) -> List[str]:
        """
        Get included providers
        """
        if self._df is None:
            return []
        providers: List[str] = (
            self._df.index.get_level_values("source").unique().to_list()
        )
        return list(
            set(chain.from_iterable([provider.split(" ") for provider in providers]))
        )

    @property
    def licenses(self) -> List[License]:
        """
        Get licenses
        """
        providers = [
            provider
            for provider_id in self.providers
            if (provider := provider_service.get_provider(provider_id)) is not None
        ]

        return [
            provider.license for provider in providers if provider.license is not None
        ]

    @property
    def attribution(self) -> str:
        """
        Attribution string
        """
        attributions = [
            "Meteostat",
            *set(
                [
                    license.attribution
                    for license in self.licenses
                    if license.attribution
                ]
            ),
        ]

        return ", ".join(attributions)

    @property
    def commercial(self) -> bool:
        """
        Is commercial use allowed?
        """
        return all(license.commercial for license in self.licenses)
