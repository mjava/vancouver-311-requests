"""Explore: viewer-driven. Linked charts respond to the trend brush and to each other;
details on demand at the bottom."""

import altair as alt
import pandas as pd
import streamlit as st

from . import charts
from .config import (
    AREA_PICK, CHANNEL_COLOURS, CHANNEL_COLOURS_ACCESSIBLE, DAY_BUCKETS, GROUP_PICK, MODES, TYPE_PICK,
)
from .filters import ChartKeys, Filters
from .ui import show

N_TYPES = 10


def render(scope: pd.DataFrame, selected: pd.DataFrame, f: Filters, keys: ChartKeys):
    """scope = rows matching the sidebar; selected = scope with the chart picks applied too."""
    st.caption(
        "Click a neighbourhood, a request type or a closure reason to filter the whole dashboard, including the KPIs and the "
        "trend above (shift-click for more than one). Combine with a date range dragged on the trend and the "
        "filters in the sidebar."
    )
    c_areas, c_types = st.columns(2)
    with c_areas:
        _neighbourhoods(f.by_charts(scope, skip="areas"), keys.areas)
    with c_types:
        _request_types(f.by_charts(scope, skip="types"), keys.types)
    _closure_groups(f.by_charts(scope, skip="groups"), keys.groups)
    _close_time(selected[selected["is_closed"]])
    _records(selected)


def _neighbourhoods(d: pd.DataFrame, key: str):
    areas = d["local_area"].value_counts().rename_axis("local_area").reset_index(name="requests")
    pick = alt.selection_point(name=AREA_PICK, fields=["local_area"], on="click")
    show(
        charts.pick_bars(
            areas, "local_area", "Neighbourhood", pick,
            "Neighbourhoods", "Click a bar to focus · 'Unspecified' = no location recorded",
        ),
        key=key, on_select="rerun", selection_mode=AREA_PICK,
    )


def _request_types(d: pd.DataFrame, key: str):
    counts = d["request_type"].value_counts()
    types = counts.head(N_TYPES).rename_axis("request_type").reset_index(name="requests")
    pick = alt.selection_point(name=TYPE_PICK, fields=["request_type"], on="click")
    show(
        charts.pick_bars(
            types, "request_type", "Request type", pick,
            f"Top {len(types)} request types",
            f"Top {len(types)} of {len(counts)} request types in this selection · click a bar to focus",
        ),
        key=key, on_select="rerun", selection_mode=TYPE_PICK,
    )


def _closure_groups(d: pd.DataFrame, key: str):
    pick = alt.selection_point(name=GROUP_PICK, fields=["group"], on="click")
    show(
        charts.closure_bars(
            d[d["is_closed"]], "Closure reason",
            "Closed requests in this selection, by closure group · click a bar to focus", pick=pick,
        ),
        key=key, on_select="rerun", selection_mode=GROUP_PICK,
    )


def _close_time(closed: pd.DataFrame):
    """Closed requests by time to close, stacked by channel, with the colour-blind-safe toggle."""
    dist = (
        closed.assign(mode=closed["channel_group"].map(MODES))
        .groupby(["close_bucket", "mode"], observed=True).size().rename("requests").reset_index()
    )
    dist["stack"] = dist["mode"].map({m: i for i, m in enumerate(MODES.values())})
    totals = dist.groupby("close_bucket", observed=True)["requests"].sum().reindex(DAY_BUCKETS, fill_value=0)
    totals = totals.rename_axis("close_bucket").reset_index(name="requests")

    c_chart, c_toggle = st.columns([4, 1], vertical_alignment="top")
    with c_toggle:
        accessible = st.toggle("Colour-blind safe", key="a11y_colours")
    with c_chart:
        show(charts.close_time_by_channel(
            dist, totals, CHANNEL_COLOURS_ACCESSIBLE if accessible else CHANNEL_COLOURS,
            "How long they took to close",
            "Closed requests in this selection, by how they came in. Labels show the total for each bar.",
        ))


def _records(selected: pd.DataFrame):
    """Details on demand: the rows behind the charts, with a CSV download.
    The table (up to ~8 MB) is only built and sent to the browser while the expander is open,
    and the CSV is only written when the download button is clicked."""
    details = st.expander(f"Details: the {len(selected):,} records in this selection", key="details", on_change="rerun")
    if not details.open:
        return
    with details:
        records = selected[["opened", "request_type", "department", "local_area", "channel", "status", "closure_reason", "days_to_close"]]
        st.dataframe(
            records.sort_values("opened", ascending=False),
            hide_index=True,
            width="stretch",
            height=320,
            column_config={
                "opened": st.column_config.DatetimeColumn("Opened", format="MMM D, h:mm a"),
                "request_type": "Request type",
                "department": "Department",
                "local_area": "Neighbourhood",
                "channel": "Channel",
                "status": "Status",
                "closure_reason": "Closure reason",
                "days_to_close": st.column_config.NumberColumn("Days to close", format="%d"),
            },
        )
        st.download_button(
            "Download these records (CSV)", lambda: records.to_csv(index=False).encode("utf-8"),
            file_name="vancouver_311_selection.csv", mime="text/csv",
        )
