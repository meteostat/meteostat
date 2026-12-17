"""
Test SchemaService

The code is licensed under the MIT license.
"""

import pandas as pd

from meteostat.core.schema import schema_service
from meteostat.enumerations import Granularity, Parameter


class TestSchemaServiceFormat:
    """Test SchemaService.format function"""

    def test_format_handles_unconvertible_dtype(self):
        """Test that format() silently skips columns that cannot be cast"""
        # Simulate a column with non-numeric strings that cannot be cast to Float64
        df = pd.DataFrame(
            {Parameter.TEMP: ["not-a-number", "also-invalid"]},
            index=pd.DatetimeIndex(["2024-01-01", "2024-01-02"], name="time"),
        )

        # Should not raise; the except (TypeError, ValueError) branch keeps original values
        result = schema_service.format(df, Granularity.DAILY)
        assert isinstance(result, pd.DataFrame)
        assert Parameter.TEMP in result.columns

    def test_format_rounds_to_parameter_decimals(self):
        """Test that format() rounds floats to each parameter's decimal places"""
        df = pd.DataFrame(
            {Parameter.TEMP: [12.345], Parameter.SGHI: [5.1449]},
            index=pd.DatetimeIndex(["2024-01-01"], name="time"),
        )

        result = schema_service.format(df, Granularity.DAILY)
        assert result[Parameter.TEMP].iloc[0] == 12.3  # default: 1 decimal
        assert result[Parameter.SGHI].iloc[0] == 5.14  # MJ/m²: 2 decimals

        hourly = schema_service.format(df, Granularity.HOURLY)
        assert hourly[Parameter.SGHI].iloc[0] == 5.1  # W/m²: default
