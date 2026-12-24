from unittest.mock import MagicMock

import pandas as pd

from meteostat.providers.noaa.ghcnd import dly_to_df

STATION = "USW00013897"


def dly_line(year: int, month: int, element: str, values: list[tuple[int, str]]):
    """
    Build one fixed-width .dly line: 11 chars station ID, 4 year, 2 month,
    4 element, then 31 days of a 5 char value and 3 flags (M, Q, S)
    """
    days = [f"{value:>5}" + f" {quality:1} " for value, quality in values]
    days += [f"{-9999:>5}   "] * (31 - len(days))
    return f"{STATION}{year:04}{month:02}{element}" + "".join(days)


def mock_ftp(lines: list[str]) -> MagicMock:
    ftp = MagicMock()
    ftp.retrlines.side_effect = lambda _cmd, callback: [
        callback(line) for line in lines
    ]
    return ftp


def test_dly_to_df_skips_element_without_usable_values():
    """
    It should ignore an element whose values are all missing or failed NOAA's
    quality checks, instead of failing the whole station

    Its columns are empty lists, which pandas types as float64, so building
    the date index from them raised "ufunc 'add' did not contain a loop" and
    no data was returned for the station at all.
    """
    df = dly_to_df(
        mock_ftp(
            [
                dly_line(2024, 1, "TMAX", [(105, ""), (98, "")]),
                dly_line(2024, 1, "SNWD", [(-9999, ""), (20, "X")]),
            ]
        ),
        STATION,
    )

    assert "SNWD" not in df
    assert df["TMAX"].tolist() == [105.0, 98.0]
    assert df.index.tolist() == ["2024-01-01", "2024-01-02"]


def test_dly_to_df_returns_empty_frame_without_any_usable_values():
    """
    It should return an empty frame when no element has a usable value
    """
    df = dly_to_df(
        mock_ftp([dly_line(2024, 1, "PRCP", [(5, "X")])]),
        STATION,
    )

    assert isinstance(df, pd.DataFrame)
    assert df.empty
    assert df.index.name == "MM/DD/YYYY"
