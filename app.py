"""Vancouver 311: City Requests.

IE 6600 Project 2. Reads a slice of the City of Vancouver 311 service request
data (June-September 2026) from S3 and presents it three ways:

* Overview: headline numbers and a brushable daily trend, driven by the filters.
* The story: an author-driven narrative that answers one question. Fixed order,
  one conclusion per chart, annotated, highlight-and-gray colour (Session 23).
* Explore: viewer-driven linked charts (brushing and linking, Session 22) with
  details on demand.

This file is the page layout only; the work happens in the v311 package.
"""

import streamlit as st

st.set_page_config(page_title="Vancouver 311: City Requests", page_icon="📞", layout="wide")

from v311 import data, explore, filters, overview, story, ui  # noqa: E402  (after set_page_config)

ui.inject_css()
df = data.load()
start, end = data.date_bounds(df)

# ---- Introduction + the question the story answers ----------------------------------
st.title("Vancouver 311: City Requests")
st.markdown(
    f"""
Every overflowing bin, illegally parked car, fallen branch and noisy party that a
Vancouver resident reports becomes a **311 service request**. Taken together, those
requests are a day-by-day record of everyday problems in the city and of how quickly
the city responds. This app looks at **{len(df):,} requests opened between
{start:%B} {start.day} and {end:%B} {end.day}, {end.year}**.
"""
)
st.info(
    "**The question:** What do Vancouver residents report most often, "
    "and how quickly do those requests get resolved?",
    icon="❓",
)

# ---- Filters: sidebar first, then the clicks on the Explore charts ----------------------
f, keys = filters.sidebar(df)
scope = f.by_sidebar(df)
if scope.empty:
    st.warning("No requests match these filters. Try widening the date range or clearing a filter.")
    st.stop()
f.read_chart_picks(keys, scope)
selected = f.by_charts(scope)

# ---- Overview, then the "Focused on" line ------------------------------------------
overview.render(df, scope, selected, f, keys)

# The focus row lives in a container that always exists, so the tabs below keep the same
# position on every rerun. (If the row only appeared after a click, Streamlit would treat the
# tabs as new and jump back to the first tab.)
focus_row = st.container()
if parts := f.describe():
    c_msg, c_btn = focus_row.columns([5, 1])
    c_msg.markdown(f"Focused on {len(selected):,} requests: " + " · ".join(parts))
    c_btn.button("Clear all filters", width="stretch", on_click=filters.clear_all, args=(f.full_range,))

# ---- The two tabs -------------------------------------------------------------------
tab_story, tab_explore = st.tabs(["📖  The story", "🔎  Explore the data"], key="main_tabs")
with tab_story:
    story.render(df)
with tab_explore:
    explore.render(scope, selected, f, keys)
