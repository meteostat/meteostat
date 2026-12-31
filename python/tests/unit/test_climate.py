"""
Test the climate functions: anomalies, climate class, latest normals, trends

The code is licensed under the MIT license.
"""

import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat import Granularity
from meteostat.core.normals import find_latest

STATIONS = pd.DataFrame(
    {"latitude": [50.0], "longitude": [8.0], "elevation": [100]},
    index=pd.Index(["A"], name="id"),
)


def _ts(granularity, index, stations=STATIONS, ids=("A",), multi=False, **columns):
    """A time series with the same values for each station"""
    df = pd.DataFrame(
        {k: pd.array(v, dtype="Float64") for k, v in columns.items()}, index=index
    )
    df = pd.concat([df] * len(ids), keys=list(ids), names=["station", "time"])
    df["source"] = "dwd_monthly"
    df = df.set_index("source", append=True)
    return ms.TimeSeries(granularity, stations, df, multi_station=multi)


def _normals(latitude=50.0, **columns):
    stations = STATIONS.assign(latitude=latitude)
    return _ts(Granularity.NORMALS, range(1, 13), stations, **columns)


def _annual(years, values, **options):
    index = pd.to_datetime([f"{y}-01-01" for y in years])
    return _ts(Granularity.ANNUAL, index, temp=values, **options)


class TestAnomalies:
    NORMALS = dict(temp=list(range(1, 13)), prcp=[31.0] * 12, txmx=[30.0] * 12)

    def test_monthly(self):
        index = pd.to_datetime(["2024-02-01", "2024-03-01"])
        ts = _ts(
            Granularity.MONTHLY,
            index,
            temp=[4.5, None],
            prcp=[11, 41],
            txmx=[1, 2],
            wspd=[1, 1],
        )
        df = ms.anomalies(ts, _normals(**self.NORMALS))

        assert df is not None
        assert df["temp_normal"].tolist() == [2, 3]
        assert df["temp_anomaly"].iloc[0] == 2.5
        assert pd.isna(df["temp_anomaly"].iloc[1])
        assert df["prcp_anomaly"].tolist() == [-20, 10]
        # Extremes and parameters without normals can't be compared
        assert not {"txmx_normal", "wspd_normal"} & set(df.columns)

    def test_annual(self):
        ts = _ts(
            Granularity.ANNUAL, pd.to_datetime(["2024-01-01"]), temp=[7], prcp=[400]
        )
        df = ms.anomalies(ts, _normals(**self.NORMALS))
        assert df is not None
        assert df["temp_normal"].iloc[0] == 6.5
        assert df["prcp_normal"].iloc[0] == 372
        assert df["prcp_anomaly"].iloc[0] == 28

    def test_annual_needs_all_months(self):
        ts = _ts(Granularity.ANNUAL, pd.to_datetime(["2024-01-01"]), temp=[7])
        df = ms.anomalies(ts, _normals(temp=[None] + [1] * 11))
        assert df is not None
        assert df["temp_normal"].isna().all()

    def test_daily_is_interpolated_between_months(self):
        index = pd.to_datetime(["2023-01-31", "2023-02-01", "2023-06-15", "2023-12-31"])
        ts = _ts(Granularity.DAILY, index, temp=[0] * 4, prcp=[2] * 4)
        temp = [0, 10, 20, 20, 20, 20, 20, 20, 20, 20, 20, 10]
        df = ms.anomalies(ts, _normals(temp=temp, prcp=[31.0] * 12))
        assert df is not None
        january, february, june, december = df["temp_normal"]
        assert january == pytest.approx(5, abs=0.3)
        assert february == pytest.approx(5, abs=0.3)
        assert june == 20
        # Wraps around at the end of the year
        assert december == pytest.approx(5, abs=0.3)
        assert df["prcp_normal"].iloc[0] == 1

    def test_shares_of_a_month_add_up(self):
        index = pd.date_range("2023-01-01", "2023-01-31")
        ts = _ts(Granularity.DAILY, index, prcp=[0] * 31)
        df = ms.anomalies(ts, _normals(prcp=[44.0] * 12))
        assert df is not None
        assert df["prcp_normal"].sum() == pytest.approx(44, abs=0.05)

    def test_hourly_totals(self):
        index = pd.date_range("2023-01-15", periods=2, freq="h", tz="Europe/Berlin")
        ts = _ts(Granularity.HOURLY, index, prcp=[1, 1])
        df = ms.anomalies(ts, _normals(prcp=[744.0] * 12))
        assert df is not None
        assert df["prcp_normal"].tolist() == [1, 1]

    def test_multiple_stations(self):
        stations = pd.concat([STATIONS, STATIONS.rename(index={"A": "B"})])
        options = dict(stations=stations, ids=("A", "B"), multi=True)
        ts = _annual([2020, 2021], [1, 2], **options)
        normals = _ts(Granularity.NORMALS, range(1, 13), temp=[1] * 12, **options)
        df = ms.anomalies(ts, normals)
        assert df is not None
        assert df["temp_anomaly"].tolist() == [0, 1, 0, 1]

    def test_normals_of_a_single_station_apply_to_a_point(self):
        point = STATIONS.rename(index={"A": "$0001"})
        ts = _annual([2020], [7], stations=point, ids=("$0001",))
        normals = _ts(Granularity.NORMALS, range(1, 13), temp=[1] * 12, multi=True)
        df = ms.anomalies(ts, normals)
        assert df is not None
        assert df["temp_anomaly"].tolist() == [6]

    def test_adjusts_normals_to_other_stations(self):
        # The normals are those of a mountain, 10 degrees colder and twice as wet
        index = pd.date_range("2023-01-01", periods=12, freq="MS")
        valley = _ts(Granularity.MONTHLY, index, temp=[11, 13] * 6, prcp=[50] * 12)
        mountain = _ts(Granularity.MONTHLY, index, temp=[1, 3] * 6, prcp=[100] * 12)
        normals = _normals(temp=[1] * 12, prcp=[80] * 12)
        df = ms.anomalies(valley, normals, reference=mountain)
        assert df is not None
        assert df["temp_normal"].tolist() == [11] * 12
        assert df["temp_anomaly"].tolist() == [0, 2] * 6
        assert df["prcp_normal"].tolist() == [40] * 12

    def test_ratios_of_totals_need_a_year(self):
        index = pd.date_range("2023-01-01", periods=2, freq="MS")
        ts = _ts(Granularity.MONTHLY, index, prcp=[1, 1])
        reference = _ts(Granularity.MONTHLY, index, prcp=[100, 100])
        df = ms.anomalies(ts, _normals(prcp=[80] * 12), reference=reference)
        assert df is not None
        assert df["prcp_normal"].tolist() == [80, 80]

    @pytest.mark.parametrize("missing,normal", [(1, 1), (36, 1), (40, 2)])
    def test_ratios_of_totals_allow_gaps(self, missing, normal, caplog):
        index = pd.date_range("2023-01-01", periods=365)
        prcp = [None] * missing + [1] * (365 - missing)
        ts = _ts(Granularity.DAILY, index, prcp=prcp)
        reference = _ts(Granularity.DAILY, index, prcp=[2] * 365)
        normals = _normals(prcp=[31 * 2] * 12)
        df = ms.anomalies(ts, normals, reference=reference)
        assert df is not None
        assert df["prcp_normal"].iloc[-1] == normal
        assert ("can't be adjusted" in caplog.text) == (normal == 2)

    def test_no_anomalies_without_common_data(self):
        ts = _annual([2020], [7])
        normals = _normals(temp=[1] * 12)
        for years, values in ([2019], [7]), ([2020], [None]):
            df = ms.anomalies(ts, normals, reference=_annual(years, values))
            assert df is not None
            assert df["temp_normal"].isna().all()

    def test_without_data(self):
        empty = ms.TimeSeries(Granularity.NORMALS, STATIONS, None)
        ts = _annual([2020], [1])
        df = ms.anomalies(ts, empty)
        assert df is not None and list(df.columns) == ["temp"]
        none = ms.TimeSeries(Granularity.DAILY, STATIONS, None)
        assert ms.anomalies(none, _normals(temp=[1] * 12)) is None

    def test_granularities(self):
        with pytest.raises(ValueError):
            ms.anomalies(_annual([2020], [1]), _annual([2020], [1]))
        with pytest.raises(ValueError):
            ms.anomalies(_normals(temp=[1] * 12), _normals(temp=[1] * 12))


class TestTrend:
    YEARS = np.arange(1950, 2026)
    NOISE = np.sin(YEARS * 7.3) * 0.5

    def test_warming(self):
        trend = ms.trend(
            _annual(self.YEARS, 10 + (self.YEARS - 1950) * 0.03 + self.NOISE)
        )
        assert trend is not None
        assert (trend.start, trend.end) == (1950, 2025)
        assert trend.slope == pytest.approx(0.3, abs=0.05)
        assert trend.start_value == pytest.approx(10, abs=0.3)
        assert trend.change == pytest.approx(trend.slope * 7.5)
        assert trend.significant is True

    def test_random_variations(self):
        trend = ms.trend(_annual(self.YEARS, 10 + self.NOISE))
        assert trend is not None
        assert trend.significant is False

    def test_autocorrelation_widens_the_uncertainty(self):
        # Slow variations look like a trend if the years count as independent
        slow = 10 + np.sin((self.YEARS - 1950) / 76 * 2 * np.pi)
        trend = ms.trend(_annual(self.YEARS, slow))
        assert trend is not None
        assert trend.significant is False

    def test_gaps_do_not_count_as_consecutive_years(self):
        years = np.concatenate([np.arange(1950, 1980), np.arange(2000, 2026, 2)])
        values = 10 + (years - 1950) * 0.03 + np.sin(years * 7.3) * 0.5
        trend = ms.trend(_annual(years, values))
        assert trend is not None
        assert trend.significant is True

    def test_t_quantile(self):
        from meteostat.api.trend import _t_quantile

        for degrees, expected in (5, 2.571), (10, 2.228), (28, 2.048), (100, 1.984):
            assert _t_quantile(degrees) == pytest.approx(expected, abs=0.02)

    def test_needs_30_years(self):
        assert ms.trend(_annual(range(1997, 2026), [1.0] * 29)) is None
        assert ms.trend(_annual(range(1996, 2026), [1.0] * 30)) is not None

    def test_ignores_isolated_years(self):
        years = [1890, 1891, *range(1950, 2000)]
        trend = ms.trend(_annual(years, [30.0, 30.0] + [10.0] * 50))
        assert trend is not None
        assert trend.start == 1950
        assert trend.slope == pytest.approx(0)

    def test_ignores_isolated_years_after_the_record(self):
        years = [*range(1900, 1935), 2020]
        trend = ms.trend(_annual(years, [10.0] * 35 + [20.0]))
        assert trend is not None
        assert (trend.start, trend.end) == (1900, 1934)
        assert trend.slope == pytest.approx(0)
        assert trend.significant is False

    def test_keeps_recent_years_after_a_gap(self):
        years = [*range(1950, 2000), *range(2010, 2026)]
        trend = ms.trend(_annual(years, [10.0] * 66))
        assert trend is not None
        assert (trend.start, trend.end) == (1950, 2025)

    def test_missing_parameter(self):
        assert ms.trend(_annual(self.YEARS, self.NOISE), "prcp") is None

    def test_requires_annual_data_of_a_station(self):
        with pytest.raises(ValueError):
            ms.trend(_normals(temp=[1] * 12))
        stations = pd.concat([STATIONS, STATIONS.rename(index={"A": "B"})])
        with pytest.raises(ValueError):
            ms.trend(_annual([2020], [1], stations=stations))


class TestLatestNormals:
    BOTH = ("temp", "prcp")

    @staticmethod
    def _find(fetch, parameters=BOTH):
        """The first year of the period, and all periods which were checked"""
        periods = []
        found = {}

        def record(start, end):
            assert end == start + 29
            periods.append(start)
            columns = fetch(start)
            ts = _normals(**columns) if columns else None
            found[id(ts)] = start
            return ts

        ts = find_latest(record, parameters)
        return (found[id(ts)] if ts is not None else None), periods

    def test_goes_back_to_the_latest_period_with_data(self):
        def fetch(start):
            temp = [1.0 if start <= 1971 else None] * 12
            return dict(temp=temp, txmx=[30.0] * 12)

        assert self._find(fetch) == (1971, [1991, 1981, 1971])

    def test_prefers_complete_years(self):
        def fetch(start):
            months = 12 if start <= 1981 else 6
            return dict(temp=[1.0] * months + [None] * (12 - months))

        assert self._find(fetch)[0] == 1981

    def test_gaps_in_precipitation_do_not_matter(self):
        def fetch(start):
            return dict(temp=[1.0] * 12, prcp=[None if start > 1951 else 1] + [1] * 11)

        assert self._find(fetch) == (1991, [1991])

    def test_precipitation_decides_without_temperature(self):
        def fetch(start):
            return dict(temp=[None] * 12, prcp=[50 if start <= 1981 else None] * 12)

        assert self._find(fetch)[0] == 1981

    def test_other_parameters_do_not_replace_temperature(self):
        def fetch(start):
            pres = dict(pres=[1000] * 12)
            return pres if start > 1981 else dict(temp=[1] * 12, **pres)

        assert self._find(fetch, ("temp", "pres"))[0] == 1981

    def test_other_parameters_have_to_be_complete(self):
        def fetch(start):
            months = 12 if start <= 1961 else 6
            tmax = [1.0] * months + [None] * (12 - months)
            return dict(tmax=tmax, txmx=[30.0] * 12)

        assert self._find(fetch, ("txmx", "tmax"))[0] == 1961

    def test_absolute_extremes_do_not_decide(self):
        def fetch(start):
            columns = dict(txmx=[30.0] * 12)
            return columns if start > 1961 else dict(tmax=[1] * 12, **columns)

        assert self._find(fetch, ("tmax", "txmx"))[0] == 1961
        # Unless there's nothing else
        assert self._find(fetch, ("txmx",)) == (1991, [1991])

    def test_incomplete_normals_are_better_than_none(self):
        assert self._find(lambda s: dict(temp=[1.0] * 6 + [None] * 6))[0] == 1991
        assert self._find(lambda s: dict(pres=[1000] * 12))[0] == 1991

    def test_none(self):
        start, periods = self._find(lambda s: None)
        assert start is None
        assert periods[-1] == 1881


class TestKoppen:
    @pytest.mark.parametrize(
        "expected,temp,prcp,latitude",
        [
            pytest.param(
                "Cfb",
                [2, 3, 7, 11, 15, 19, 21, 20, 16, 11, 6, 3],
                [44, 39, 39, 37, 60, 55, 64, 61, 48, 50, 47, 55],
                50,
                id="Frankfurt",
            ),
            pytest.param(
                "Af",
                [27, 27, 28, 28, 29, 29, 28, 28, 28, 28, 27, 27],
                [222, 105, 151, 164, 164, 136, 145, 143, 127, 168, 253, 334],
                1,
                id="Singapore",
            ),
            pytest.param(
                "Aw",
                [24, 25, 27, 29, 30, 29, 28, 27, 28, 29, 28, 26],
                [0, 0, 0, 0, 10, 540, 800, 500, 340, 80, 10, 5],
                19,
                id="Mumbai",
            ),
            pytest.param(
                "BWh",
                [14, 15, 18, 22, 25, 28, 29, 29, 27, 24, 20, 15],
                [5, 4, 4, 1, 0, 0, 0, 0, 0, 1, 4, 6],
                30,
                id="Cairo",
            ),
            pytest.param(
                "BSk",
                [0, 1, 5, 9, 14, 20, 24, 23, 18, 11, 5, 0],
                [10, 11, 23, 43, 55, 43, 53, 41, 34, 25, 16, 9],
                40,
                id="Denver",
            ),
            pytest.param(
                "Csb",
                [11, 12, 13, 13, 14, 15, 15, 16, 17, 16, 13, 11],
                [112, 105, 78, 41, 17, 5, 1, 2, 2, 24, 60, 126],
                38,
                id="San Francisco",
            ),
            pytest.param(
                "Dfb",
                [-6, -6, -1, 7, 13, 17, 20, 18, 12, 6, 0, -5],
                [53, 44, 39, 37, 61, 78, 84, 78, 66, 70, 52, 51],
                56,
                id="Moscow",
            ),
            pytest.param(
                "Dwa",
                [-3, 1, 8, 15, 21, 25, 27, 26, 21, 14, 5, -1],
                [2, 6, 9, 24, 36, 71, 175, 140, 62, 29, 13, 2],
                40,
                id="Beijing",
            ),
            pytest.param(
                "ET",
                [-8, -8, -8, -3, 1, 5, 7, 7, 4, 0, -3, -6],
                [60, 50, 50, 50, 50, 60, 80, 90, 90, 70, 70, 60],
                64,
                id="Nuuk",
            ),
            pytest.param(
                "EF",
                [-32, -44, -58, -65, -66, -65, -67, -68, -66, -57, -43, -32],
                [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2],
                -78,
                id="Vostok",
            ),
            pytest.param(
                "Cfa",
                [23, 23, 22, 19, 16, 14, 13, 14, 17, 19, 20, 22],
                [91, 131, 117, 114, 100, 142, 80, 75, 63, 67, 90, 73],
                -34,
                id="Sydney",
            ),
            pytest.param(
                "Csb",
                [21, 20, 18, 15, 12, 9, 9, 10, 12, 15, 17, 20],
                [0, 1, 3, 15, 50, 90, 60, 50, 25, 12, 6, 3],
                -33,
                id="Santiago",
            ),
        ],
    )
    def test_classes(self, expected, temp, prcp, latitude):
        assert ms.koppen(_normals(latitude, temp=temp, prcp=prcp)) == expected

    def test_summer_is_the_warmer_half_year(self):
        # At 4° N: October to March is warmer, most rain falls in the other half
        temp = [28, 28, 28, 26, 26, 26, 26, 26, 26, 28, 28, 28]
        prcp = [30, 29, 29, 88, 88, 87, 87, 87, 88, 29, 29, 29]
        assert ms.koppen(_normals(4, temp=temp, prcp=prcp)) == "Aw"
        # Without a difference, the latitude decides
        temp = [27] * 12
        assert ms.koppen(_normals(4, temp=temp, prcp=prcp)) == "BSh"
        assert ms.koppen(_normals(-4, temp=temp, prcp=prcp)) == "Aw"

    def test_needs_all_months(self):
        normals = _normals(temp=[None] + [1] * 11, prcp=[1] * 12)
        assert ms.koppen(normals) is None
        assert ms.koppen(_normals(temp=[1] * 12)) is None

    def test_requires_normals_of_a_single_location(self):
        with pytest.raises(ValueError):
            ms.koppen(_annual([2020], [1]))
        stations = pd.concat([STATIONS, STATIONS.rename(index={"A": "B"})])
        with pytest.raises(ValueError):
            ms.koppen(_ts(Granularity.NORMALS, [1], stations, temp=[1], prcp=[1]))
