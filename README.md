# Vancouver 311: City Requests

A Streamlit data story about 48,749 service requests made to the City of Vancouver's
311 line from June to September 2026: what residents ask for, where requests come
from, how fast departments close them, and when people reach out.

**Data:** City of Vancouver Open Data Portal, dataset `3-1-1-service-requests`, pulled
once through the Opendatasoft Explore API v2.1 with a date filter and stored in Amazon S3.
The app reads that file from S3 at runtime and caches it with `@st.cache_data`.

## Code layout

```
app.py            page layout only: intro, filters, overview, the two tabs
v311/
  config.py       S3 location, palette, channel and closure-reason groupings
  data.py         load the CSV from S3 (cached) and derive the columns the charts use
  format.py       small text and date helpers (pct, days, ...)
  charts.py       one function per chart: data in, Altair chart out (no Streamlit calls)
  ui.py           page CSS and show(), which draws a chart with the shared style
  filters.py      sidebar widgets, chart clicks, the Filters object and its callbacks
  overview.py     KPI cards and the daily trend with its date brush
  story.py        "The story" tab: story_stats() computes the numbers, render() words them
  explore.py      "Explore the data" tab: linked charts and the records table
```

`notebooks/IE6600_Final_Project_Vancouver_311_API.ipynb` pulled the data from the City's API, cleaned it
and uploaded it to S3. It ran once; the app does not use it at runtime.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

AWS credentials come from the standard environment variables or `~/.aws/credentials`.

## Deploy (Render)

- Build command: `pip install -r requirements.txt`
- Start command: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`
- Environment variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`
