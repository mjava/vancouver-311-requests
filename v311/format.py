"""Small text and date helpers used in titles, captions and callbacks."""

import pandas as pd


def pct(x: float) -> str:
    """0.374 -> '37%'."""
    return f"{x:.0%}"


def days(x: float) -> str:
    """3 -> '3 days', 1 -> '1 day'."""
    return f"{x:.0f} day" + ("" if round(x) == 1 else "s")


def to_day(value) -> pd.Timestamp:
    """A date from a chart selection (epoch ms or ISO string) -> midnight of that day."""
    if isinstance(value, (int, float)):
        return pd.to_datetime(value, unit="ms").normalize()
    return pd.to_datetime(value).tz_localize(None).normalize()


def week_start(dates: pd.Series) -> pd.Series:
    """Sunday that starts each date's Sunday-Saturday week."""
    return dates - pd.to_timedelta((dates.dt.dayofweek + 1) % 7, unit="D")
