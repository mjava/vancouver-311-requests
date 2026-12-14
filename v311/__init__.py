"""Vancouver 311: City Requests. The modules behind app.py.

config    data source, palette, groupings, selection names
data      load from S3 and derive columns
format    text and date helpers
charts    Altair chart builders (no Streamlit calls)
ui        global CSS and show()
filters   sidebar widgets, chart picks, the Filters object and callbacks
overview  KPIs and the daily trend
story     the narrative tab
explore   the linked-charts tab
"""
