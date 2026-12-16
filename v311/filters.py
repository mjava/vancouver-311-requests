"""Everything that narrows the data: the sidebar widgets and the clickable charts.

There are two kinds of filter:
* Sidebar: date range, departments, request types, channels. The date slider and the trend brush are two
  views of one filter: dragging across the trend writes the dates into the slider (see
  on_brush), and the brush is drawn from the slider's range, so it can be moved, resized
  or cleared with a click.
* Chart picks: clicked request types, neighbourhoods and closure groups (brushing and linking).
  Every chart is filtered by the selections made in the other charts, but not by its own,
  so a selection never hides the bars you would click to change it:
    trend          <- request types + neighbourhoods + closure reason
    request types  <- trend brush + neighbourhoods + closure reason
    neighbourhoods <- trend brush + request types + closure reason
    closure reason <- trend brush + request types + neighbourhoods
    KPIs, close-time chart, records <- everything
  Picking a closure reason leaves out open requests, which have none yet.

Session state used here:
  f_dates, f_depts, f_types, f_channels  sidebar widget values
  nonce        bumped by "Clear all filters": new chart keys = every chart selection forgotten
  trend_nonce  bumped when the slider moves: a fresh trend chart, so an old brush can't win
"""

from dataclasses import dataclass, field

import pandas as pd
import streamlit as st

from .config import AREA_PICK, CLOSURE_GROUPS, DATE_BRUSH, GROUP_PICK, MODES, TYPE_PICK
from .data import date_bounds
from .format import to_day


@dataclass(frozen=True)
class ChartKeys:
    """Widget keys of the four filtering charts. They change when the filters are reset."""
    trend: str
    types: str
    areas: str
    groups: str


@dataclass
class Filters:
    full_range: tuple  # first and last day in the data
    dates: tuple
    depts: list
    request_types: list  # chosen in the sidebar
    channels: list
    types: list = field(default_factory=list)   # clicked in the Explore tab
    areas: list = field(default_factory=list)
    groups: list = field(default_factory=list)

    @property
    def all_dates(self) -> bool:
        return self.dates == self.full_range

    def by_sidebar(self, df: pd.DataFrame, dates: bool = True) -> pd.DataFrame:
        """Rows matching the sidebar's departments, request types and channels (and dates, unless dates=False)."""
        mask = pd.Series(True, index=df.index)
        if self.depts:
            mask &= df["department"].isin(self.depts)
        if self.request_types:
            mask &= df["request_type"].isin(self.request_types)
        if self.channels:
            mask &= df["channel_group"].isin(self.channels)
        if dates:
            mask &= df["open_date"].dt.date.between(*self.dates)
        return df[mask]

    def by_charts(self, d: pd.DataFrame, skip: str | None = None) -> pd.DataFrame:
        """Rows matching the clicked types, neighbourhoods and closure groups.
        skip = "types", "areas" or "groups" leaves that chart's own pick out."""
        if skip != "types" and self.types:
            d = d[d["request_type"].isin(self.types)]
        if skip != "areas" and self.areas:
            d = d[d["local_area"].isin(self.areas)]
        if skip != "groups" and self.groups:
            d = d[d["closure_group"].isin(self.groups)]
        return d

    def read_chart_picks(self, keys: ChartKeys, scope: pd.DataFrame):
        """Fill in the chart picks, keeping only values still present in scope."""
        self.types = [t for t in _picked(keys.types, TYPE_PICK, "request_type") if t in set(scope["request_type"])]
        self.areas = [a for a in _picked(keys.areas, AREA_PICK, "local_area") if a in set(scope["local_area"])]
        self.groups = [g for g in _picked(keys.groups, GROUP_PICK, "group") if g in CLOSURE_GROUPS]

    def describe(self) -> list[str]:
        """One markdown phrase per active filter, for the "Focused on" line."""
        parts = []
        if not self.all_dates:
            parts.append(f"**{self.dates[0]:%b %d} – {self.dates[1]:%b %d}**")
        if self.depts:
            parts.append("handled by **" + ", ".join(self.depts) + "**")
        if self.channels:
            parts.append("via **" + ", ".join(MODES[m] for m in self.channels) + "**")
        # A type clicked in the chart is always one of the sidebar's types, so show the narrower list.
        if types := self.types or self.request_types:
            parts.append("**" + ", ".join(types) + "**")
        if self.areas:
            parts.append("in **" + ", ".join(self.areas) + "**")
        if self.groups:
            parts.append("closed as **" + ", ".join(self.groups) + "**")
        return parts


# ---------------------------------------------------------------------------
# Chart selections in session state
# ---------------------------------------------------------------------------
def _selection(key: str, param: str):
    """A chart's selection from session state (set by on_select)."""
    state = st.session_state.get(key)
    if not state:
        return None
    try:
        return state["selection"][param] or None
    except (KeyError, TypeError):
        return None


def _picked(key: str, param: str, field_name: str) -> list:
    sel = _selection(key, param)
    return [d[field_name] for d in sel if field_name in d] if isinstance(sel, list) else []


def chart_keys() -> ChartKeys:
    n = st.session_state.nonce
    return ChartKeys(f"trend_{n}_{st.session_state.trend_nonce}", f"types_{n}", f"areas_{n}", f"groups_{n}")


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
def _on_dates_change():
    """Slider moved: start the trend chart fresh so an old brush can't overwrite the new dates."""
    st.session_state.trend_nonce += 1


def on_brush(trend_key: str, full_range: tuple):
    """Callback for the trend chart: copy the brushed dates into the slider."""
    def callback():
        sel = (st.session_state.get(trend_key) or {}).get("selection", {}).get(DATE_BRUSH) or {}
        if sel.get("date"):
            lo, hi = (to_day(v).date() for v in sel["date"][:2])
            lo, hi = max(lo, full_range[0]), min(hi, full_range[1])
            if lo <= hi:
                st.session_state.f_dates = (lo, hi)
        else:  # clicked outside the brush: back to every date
            st.session_state.f_dates = full_range
    return callback


def clear_all(full_range: tuple):
    """Reset every filter: sidebar widgets and chart selections."""
    st.session_state.f_dates = full_range
    st.session_state.f_depts = []
    st.session_state.f_types = []
    st.session_state.f_channels = []
    st.session_state.nonce += 1
    st.session_state.trend_nonce += 1


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def sidebar(df: pd.DataFrame) -> tuple[Filters, ChartKeys]:
    """Draw the sidebar filters and return their values (chart picks come later, see read_chart_picks)."""
    full_range = date_bounds(df)
    for k, v in {"f_dates": full_range, "f_depts": [], "f_types": [], "f_channels": [], "nonce": 0, "trend_nonce": 0}.items():
        st.session_state.setdefault(k, v)

    st.sidebar.header("Filter the requests")
    dates = st.sidebar.slider(
        "Date opened", min_value=full_range[0], max_value=full_range[1], format="MMM D", key="f_dates",
        on_change=_on_dates_change,
    )
    depts = st.sidebar.multiselect(
        "Department", df["department"].value_counts().index.tolist(), placeholder="All departments",
        key="f_depts",
    )
    request_types = st.sidebar.multiselect(
        "Request type", df["request_type"].value_counts().index.tolist(), placeholder="All request types",
        key="f_types",
    )
    channels = st.sidebar.multiselect(
        "Channel", list(MODES), format_func=MODES.get, placeholder="All channels",
        key="f_channels",
    )
    st.sidebar.caption(
        "Filters apply to the overview and the **Explore** tab. **The story** always uses every request.\n\n"
        "Source: City of Vancouver Open Data Portal, dataset *311 service requests*, pulled through the "
        "Opendatasoft API and stored in Amazon S3."
    )
    return Filters(full_range, dates, depts, request_types, channels), chart_keys()
