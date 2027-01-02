"""
Test SchemaService

The code is licensed under the MIT license.
"""

import pandas as pd

from meteostat.core.schema import schema_service
from meteostat.core.validator import Validator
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


class TestSchemaServiceClean:
    """Test SchemaService.clean function"""

    INDEX = pd.MultiIndex.from_product(
        [["A", "B"], pd.date_range("2024-01-01", periods=2)], names=["station", "time"]
    )

    def test_removes_invalid_values_only(self):
        df = pd.DataFrame(
            {
                "temp": pd.array([10.0, None, 999.0, -999.0], dtype="Float64"),
                "temp_source": ["a", "b", "c", "d"],
            },
            index=self.INDEX,
        )
        result = schema_service.clean(df, Granularity.DAILY)

        assert result["temp"].isna().tolist() == [False, True, True, True]
        assert result["temp"].dtype == "Float64"
        assert result["temp_source"].tolist() == ["a", "b", "c", "d"]
        # The original data is unchanged
        assert df["temp"].isna().sum() == 1

    def test_keeps_valid_data(self):
        df = pd.DataFrame({"temp": [1.0, 2.0, 3.0, 4.0]}, index=self.INDEX)
        result = schema_service.clean(df, Granularity.DAILY)
        pd.testing.assert_frame_equal(result, df)

    def test_removes_impossible_temperatures(self):
        """Placeholders and broken sensors, but not the world records"""
        for parameter in (Parameter.TXMN, Parameter.TXMX):
            df = pd.DataFrame({parameter: [-99.9, -89.2, 56.7, 65.0]})
            result = schema_service.clean(df, Granularity.MONTHLY)
            assert result[parameter].dropna().tolist() == [-89.2, 56.7]

    def test_only_missing_values(self):
        values = pd.array([None] * 4, dtype="Float64")
        df = pd.DataFrame({"temp": values}, index=self.INDEX)
        assert schema_service.clean(df, Granularity.DAILY)["temp"].isna().all()

    def test_relational_validator_skips_missing_results(self):
        """Test that rows without a validation result are treated as valid"""
        validator = Validator(
            lambda series, df, _: series <= df["tmax"],
            ignore_na=True,
            is_relational=True,
        )
        df = pd.DataFrame(
            {
                "tmin": pd.array([1.0, 5.0, 9.0, None], dtype="Float64"),
                "tmax": pd.array([3.0, None, 4.0, 5.0], dtype="Float64"),
            },
            index=self.INDEX,
        )
        result = schema_service._apply_validator(validator, df, "tmin")
        assert result.tolist() == [True, True, False, True]
