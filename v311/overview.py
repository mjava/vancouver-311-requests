"""Overview: headline numbers for the current selection, then the daily trend with its date brush."""

import pandas as pd
import streamlit as st

from . import charts
from .config import DATE_BRUSH
from .filters import ChartKeys, Filters, on_brush
from .format import pct, week_start
from .ui import show


def render(df: pd.DataFrame, scope: pd.DataFrame, selected: pd.DataFrame, f: Filters, keys: ChartKeys):
    """scope = rows matching the sidebar; selected = scope with the chart picks applied too."""
    st.subheader("Overview")
    _kpis(df, scope, selected, f)
    st.markdown("#### Requests opened each day")
    st.markdown(trend_description(df))
    daily = daily_counts(f.by_charts(f.by_sidebar(df, dates=False)), f.full_range)
    show(
        charts.trend(daily, brush_dates=None if f.all_dates else f.dates),
        key=keys.trend, on_select=on_brush(keys.trend, f.full_range), selection_mode=DATE_BRUSH,
    )


def _kpis(df: pd.DataFrame, scope: pd.DataFrame, selected: pd.DataFrame, f: Filters):
    """Four metrics; when anything is filtered, each is compared with all requests."""
    closed_all = df[df["is_closed"]]
    closed = selected[selected["is_closed"]]
    focus = len(scope) < len(df) or f.types or f.areas or f.groups
    n_days = (f.dates[1] - f.dates[0]).days + 1
    same_day_all = closed_all["same_day"].mean()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Requests", f"{len(selected):,}",
              delta=f"{len(selected) / len(df):.0%} of all requests" if focus else None,
              delta_color="off", delta_arrow="off")
    k2.metric("Per day, on average", f"{len(selected) / n_days:,.0f}")
    if closed.empty:
        k3.metric("Closed the same day", "–")
        k4.metric("Median days to close", "–")
        return
    sd = closed["same_day"].mean()
    k3.metric(
        "Closed the same day", pct(sd),
        delta=f"{(sd - same_day_all) * 100:+.0f} pts vs all" if focus and round((sd - same_day_all) * 100) else None,
        delta_arrow="off",
    )
    med = closed["days_to_close"].median()
    med_diff = round(med - closed_all["days_to_close"].median())
    k4.metric(
        "Median days to close", f"{med:.0f}",
        delta=f"{med_diff:+d} vs all" if focus and med_diff else None, delta_color="inverse", delta_arrow="off",
    )


def trend_description(df: pd.DataFrame) -> str:
    """What the trend shows, from all requests, so the story behind the line stays fixed."""
    all_daily = df.groupby("open_date").size()
    is_weekend = all_daily.index.dayofweek >= 5
    weekend_avg, weekday_avg = all_daily[is_weekend].mean(), all_daily[~is_weekend].mean()
    all_weekly = all_daily.groupby(week_start(all_daily.index.to_series())).mean()
    peak_week, peak_avg = all_weekly.idxmax(), all_weekly.max()
    hearing = df[df["request_type"] == "Public Hearing Feedback"]
    hearing_weekly = hearing.groupby(week_start(hearing["open_date"])).size()
    monthly = all_daily.groupby(all_daily.index.month).mean()
    return f"""
**Weekends are quiet.** Saturdays and Sundays average about {weekend_avg:,.0f} requests a day,
compared with {weekday_avg:,.0f} on weekdays. **July had the busiest weeks**, peaking at about
{peak_avg:,.0f} requests a day in the week of {peak_week:%B} {peak_week.day}. Most of that rise came from
Public Hearing Feedback, which jumped to {hearing_weekly.max():,} requests in a single week. The surge
also overlapped with the 2026 FIFA World Cup, which Vancouver co-hosted. **September dipped slightly**,
to about {monthly.get(9, float('nan')):,.0f} requests a day compared with {monthly.get(8, float('nan')):,.0f} in August.
"""


def daily_counts(d: pd.DataFrame, full_range: tuple) -> pd.DataFrame:
    """Requests per day over the whole period (missing days = 0), with a 7-day rolling average."""
    daily = (
        d.groupby("open_date").size()
        .reindex(pd.date_range(*full_range, freq="D"), fill_value=0)
        .rename_axis("day").reset_index(name="requests")
    )
    daily["avg7"] = daily["requests"].rolling(7, min_periods=7).mean().round(0)  # this day + the 6 before; starts on day 7
    # Tooltip text: a number formatter would show the missing first six days as 0.
    daily["avg7_text"] = daily["avg7"].map(lambda v: "– (needs 7 days)" if pd.isna(v) else f"{v:,.0f}")
    daily["date"] = daily["day"].dt.strftime("%Y-%m-%d")  # date-only ISO = UTC in the browser
    daily["label"] = daily["day"].dt.strftime("%a %b %d")
    return daily
