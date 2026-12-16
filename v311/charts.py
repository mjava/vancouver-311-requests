"""Chart builders: each takes prepared data and returns an Altair chart.

No Streamlit calls here, so every chart can be built and checked on its own.
Drawing them on the page is ui.show()'s job.
"""

import altair as alt
import pandas as pd

from .config import (
    BLUE, CLOSURE_GROUPS, DATE_BRUSH, DAY_BUCKETS, GRAY, GRID, LIGHT_BLUE, MODES, SERVICE, TEXT, TEXT_2,
)
from .format import days, pct


def style(chart):
    """Shared, recessive chrome: no chart borders, light grid, gray axis text."""
    return (
        chart.configure_view(stroke=None)
        .configure_axis(
            labelColor=TEXT_2,
            titleColor=TEXT_2,
            gridColor=GRID,
            domain=False,
            ticks=False,
            labelFontSize=12,
            titleFontSize=12,
            titleFontWeight="normal",
            labelLimit=320,
            labelPadding=6,
        )
        .configure_title(fontSize=15, color=TEXT, anchor="start", subtitleColor=TEXT_2, subtitleFontSize=12)
        .configure_legend(labelColor=TEXT, titleColor=TEXT_2, orient="top", labelFontSize=12)
    )


# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------
def trend(daily: pd.DataFrame, brush_dates=None):
    """Daily requests and their 7-day average, with a date brush.

    daily needs: date (ISO day), label, requests, avg7, avg7_text.
    brush_dates: (start, end) to draw the brush at, or None for no brush.
    """
    series = ["Daily count", "7-day average"]
    series_color = alt.Color(
        "series:N",
        scale=alt.Scale(domain=series, range=[LIGHT_BLUE, BLUE]),
        legend=alt.Legend(title=None, orient="top", direction="horizontal", symbolType="stroke", symbolStrokeWidth=3),
    )
    brush_init = {}
    if brush_dates:  # draw the slider's range as the brush
        brush_init = {"value": {"x": [alt.DateTime(year=d.year, month=d.month, date=d.day, utc=True) for d in brush_dates]}}
    date_brush = alt.selection_interval(name=DATE_BRUSH, encodings=["x"], **brush_init)
    hover = alt.selection_point(name="hover", fields=["date"], nearest=True, on="pointerover", empty=False)
    x = alt.X(
        "date:T", title=None, scale=alt.Scale(type="utc"),
        axis=alt.Axis(format="%b %d", grid=False, tickCount="week", labelOverlap=True),
    )
    return alt.layer(
        alt.Chart(daily.assign(series=series[0])).mark_line(strokeWidth=1.5).encode(
            x=x, y=alt.Y("requests:Q", title="Requests per day", axis=alt.Axis(tickCount=4)), color=series_color
        ),
        alt.Chart(daily.assign(series=series[1])).mark_line(strokeWidth=2.5).encode(
            x=x, y="avg7:Q", color=series_color
        ),
        alt.Chart(daily).mark_rule(color=TEXT_2).encode(
            x=x,
            opacity=alt.when(hover).then(alt.value(0.6)).otherwise(alt.value(0)),
            tooltip=[
                alt.Tooltip("label:N", title="Date"),
                alt.Tooltip("requests:Q", title="Requests that day", format=","),
                alt.Tooltip("avg7_text:N", title="7-day average"),
            ],
        ).add_params(hover, date_brush),
    ).properties(height=260)


# ---------------------------------------------------------------------------
# The story
# ---------------------------------------------------------------------------
def top_request_types(top10: pd.DataFrame, title: str, subtitle: str):
    """Chapter 1: horizontal bars, Sanitation Services in blue. top10 needs request_type, requests, dept, group."""
    base = alt.Chart(top10).encode(
        y=alt.Y("request_type:N", sort=top10.sort_values("requests", ascending=False)["request_type"].tolist(), title=None),
        x=alt.X("requests:Q", axis=None, scale=alt.Scale(domain=[0, top10["requests"].max() * 1.12])),
    )
    return alt.layer(
        base.mark_bar(cornerRadiusEnd=3, height=20).encode(
            color=alt.Color(
                "group:N",
                scale=alt.Scale(domain=["Sanitation Services", "Other departments"], range=[BLUE, LIGHT_BLUE]),
                legend=alt.Legend(title=None, orient="top", direction="horizontal"),
            ),
            tooltip=[
                alt.Tooltip("request_type:N", title="Request type"),
                alt.Tooltip("requests:Q", title="Requests", format=","),
                alt.Tooltip("dept:N", title="Handled by"),
            ],
        ),
        base.mark_text(align="left", dx=5, color=TEXT, fontSize=12).encode(text=alt.Text("requests:Q", format=",")),
    ).properties(height=alt.Step(30), title=alt.Title(title, subtitle=subtitle))


def closure_bars(closed: pd.DataFrame, title: str, subtitle: str, pick=None):
    """Horizontal bars of closed requests by closure group, labelled with count and share.
    With pick (a selection_point on "group"), the bars are clickable and unpicked bars turn gray."""
    g = closed["closure_group"].value_counts().reindex(list(CLOSURE_GROUPS), fill_value=0)
    g = g.rename_axis("group").reset_index(name="requests")
    g["share"] = g["requests"] / max(len(closed), 1)
    g["label"] = g["requests"].map("{:,}".format) + "  (" + g["share"].map(pct) + ")"
    base = alt.Chart(g).encode(
        y=alt.Y("group:N", sort=list(CLOSURE_GROUPS), title=None),
        x=alt.X("requests:Q", axis=None, scale=alt.Scale(domain=[0, max(g["requests"].max(), 1) * 1.5])),
    )
    bars = base.mark_bar(height=20, cornerRadiusEnd=3, color=BLUE, cursor="pointer" if pick else "default").encode(
        tooltip=[
            alt.Tooltip("group:N", title="Closure group"),
            alt.Tooltip("requests:Q", title="Requests", format=","),
            alt.Tooltip("share:Q", title="Share of closed", format=".1%"),
        ],
    )
    if pick is not None:
        bars = bars.encode(color=alt.when(pick).then(alt.value(BLUE)).otherwise(alt.value(GRAY))).add_params(pick)
    return alt.layer(
        bars,
        base.mark_text(align="left", dx=5, color=TEXT, fontSize=12).encode(text="label:N"),
    ).properties(height=alt.Step(34), title=alt.Title(title, subtitle=subtitle))


def same_day_pie(pie: pd.DataFrame, other: str, title: str, subtitle: str):
    """Chapter 2: same-day closures, Service provided vs `other`.
    pie needs outcome, requests, share, pct (label), name (short label), order."""
    colours = alt.Scale(domain=[SERVICE, other], range=[BLUE, LIGHT_BLUE])
    base = alt.Chart(pie).encode(theta=alt.Theta("requests:Q", stack=True), order=alt.Order("order:Q"))
    label_color = alt.Color("outcome:N", scale=alt.Scale(domain=[SERVICE, other], range=["white", TEXT]), legend=None)
    return alt.layer(
        base.mark_arc(outerRadius=105, stroke="white", strokeWidth=2).encode(
            color=alt.Color("outcome:N", scale=colours, legend=None),
            tooltip=[
                alt.Tooltip("outcome:N", title="Closure reason"),
                alt.Tooltip("requests:Q", title="Requests", format=","),
                alt.Tooltip("share:Q", title="Share", format=".1%"),
            ],
        ),
        # Direct labels inside each slice: percentage, with the name underneath.
        base.mark_text(radius=58, fontSize=16, fontWeight="bold", dy=-8).encode(text="pct:N", color=label_color),
        base.mark_text(radius=58, fontSize=11, dy=9).encode(text="name:N", color=label_color),
    ).resolve_scale(color="independent").properties(
        width=260,
        height=290,  # total size, title included (autosize "fit" below)
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding={"left": 5, "right": 5, "top": 5, "bottom": 5},
        title=alt.Title(title, subtitle=subtitle),
    )


def days_to_close_boxplot(speed: pd.DataFrame, order: list, city_med: float, x_max: int, title: str, subtitle: str):
    """Chapter 3: a standard Tukey box plot per department (box = Q1 to Q3, line = median,
    whiskers to 1.5 x IQR, outliers not drawn), with a dashed rule at the overall median.
    speed needs label (one per department) and days_to_close; order lists the labels top to bottom."""
    return alt.layer(
        alt.Chart(speed).mark_boxplot(
            extent=1.5,
            size=16,
            clip=True,
            color=BLUE,
            median=alt.MarkConfig(color="white", strokeWidth=2),
            ticks=alt.MarkConfig(color=TEXT_2, size=10),
            rule=alt.MarkConfig(color=TEXT_2),
            outliers=False,
        ).encode(
            x=alt.X(
                "days_to_close:Q",
                title="Days from opening to closing",
                scale=alt.Scale(domain=[0, x_max], nice=False),
                axis=alt.Axis(grid=True, values=list(range(0, x_max + 1, 7))),
            ),
            y=alt.Y("label:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)),
        ),
        alt.Chart(pd.DataFrame({"x": [city_med]})).mark_rule(color=TEXT_2, strokeDash=[4, 3]).encode(x="x:Q"),
        alt.Chart(pd.DataFrame({"x": [city_med], "t": [f"Median, all departments: {days(city_med)}"]}))
        .mark_text(align="left", dx=4, baseline="bottom", color=TEXT_2, fontSize=12)
        .encode(x="x:Q", y=alt.value(-4), text="t:N"),
    ).properties(
        height=alt.Step(28),
        padding={"left": 5, "right": 10, "top": 10, "bottom": 5},
        title=alt.Title(
            title,
            offset=26,  # leaves room for the "Median, all departments" label between subtitle and chart
            subtitle=subtitle,
        ),
    )


# ---------------------------------------------------------------------------
# Explore
# ---------------------------------------------------------------------------
def pick_bars(counts: pd.DataFrame, field: str, field_title: str, pick, title: str, subtitle: str):
    """Clickable horizontal bars, largest first: picked bars blue, the rest gray.
    counts needs `field` and requests; pick is a selection_point on `field`."""
    base = alt.Chart(counts).encode(
        y=alt.Y(f"{field}:N", sort="-x", title=None),
        x=alt.X("requests:Q", axis=None, scale=alt.Scale(domain=[0, counts["requests"].max() * 1.15])),
    )
    return alt.layer(
        base.mark_bar(cornerRadiusEnd=3, height=14, cursor="pointer").encode(
            color=alt.when(pick).then(alt.value(BLUE)).otherwise(alt.value(GRAY)),
            tooltip=[alt.Tooltip(f"{field}:N", title=field_title), alt.Tooltip("requests:Q", format=",")],
        ).add_params(pick),
        base.mark_text(align="left", dx=4, color=TEXT, fontSize=11).encode(text=alt.Text("requests:Q", format=",")),
    ).properties(
        height=alt.Step(24),  # same row spacing and bar thickness in every pick_bars chart
        title=alt.Title(title, subtitle=subtitle),
    )


def close_time_by_channel(dist: pd.DataFrame, totals: pd.DataFrame, colours: list, title: str, subtitle: str):
    """Closed requests per time-to-close bucket, stacked by channel, with the bar total on top.
    dist needs close_bucket, mode, stack, requests; totals needs close_bucket, requests."""
    x = alt.X("close_bucket:N", sort=DAY_BUCKETS, title=None, axis=alt.Axis(labelAngle=0))
    y_scale = alt.Scale(domain=[0, max(totals["requests"].max() * 1.15, 1)])
    return alt.layer(
        alt.Chart(dist).mark_bar(stroke="white", strokeWidth=1).encode(
            x=x,
            y=alt.Y("requests:Q", stack="zero", title="Closed requests", scale=y_scale, axis=alt.Axis(tickCount=4)),
            color=alt.Color(
                "mode:N", scale=alt.Scale(domain=list(MODES.values()), range=colours), title=None,
                legend=alt.Legend(orient="top", direction="horizontal"),
            ),
            order=alt.Order("stack:Q"),
            tooltip=[
                alt.Tooltip("close_bucket:N", title="Closed in"),
                alt.Tooltip("mode:N", title="Channel"),
                alt.Tooltip("requests:Q", title="Requests", format=","),
            ],
        ),
        alt.Chart(totals).mark_text(dy=-6, baseline="bottom", color=TEXT, fontSize=11).encode(
            x=x, y=alt.Y("requests:Q", scale=y_scale), text=alt.Text("requests:Q", format=","),
        ),
    ).properties(height=360, title=alt.Title(title, subtitle=subtitle))
