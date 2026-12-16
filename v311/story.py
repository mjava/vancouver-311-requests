"""The story: author-driven, linear, annotated.

Uses all requests and is not affected by the filters, so the argument stays fixed.
Chapters answer the question in order: what is most common, how requests end, and how
quickly they are resolved. story_stats() computes every number; the render functions
only word them and draw the charts.
"""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from . import charts
from .config import CLOSURE_GROUPS, SANITATION, SERVICE
from .data import period_label
from .format import days, pct
from .ui import show

N_TOP_TYPES = 10
N_DEPTS = 10
OTHER_REASON = "Any other reason"


@dataclass
class StoryStats:
    period: str
    # Chapter 1: what is most common
    top10: pd.DataFrame
    n_types: int
    n_san: int
    san_share: float
    dept_counts: pd.Series
    # Chapter 2: how requests end
    closed: pd.DataFrame
    resolved: pd.DataFrame        # closed with "Service provided"
    svc_share: float
    handoff_share: float
    sameday_svc: float
    pie: pd.DataFrame
    n_same_day: int
    # Chapter 3: how quickly
    speed: pd.DataFrame           # resolved requests of the N_DEPTS busiest departments, with a label
    order: list                   # department labels, slowest first
    dept_cover: float
    n_fast: int                   # departments with a median of a day or less
    slowest: str
    slowest_med: float
    slowest_p75: float
    slowest_n: int
    city_med: float
    x_max: int


def story_stats(df: pd.DataFrame) -> StoryStats:
    # ---- Chapter 1 ----
    top10 = (
        df.groupby("request_type")
        .agg(requests=("request_type", "size"), dept=("department", lambda s: s.mode().iat[0]))
        .nlargest(N_TOP_TYPES, "requests")
        .reset_index()
    )
    top10["group"] = top10["dept"].eq(SANITATION).map({True: "Sanitation Services", False: "Other departments"})

    # ---- Chapter 2 ----
    # "Closed" is not the same as "resolved": many requests are closed because the work was passed on.
    # Chapter 3 therefore uses only requests closed with "Service provided".
    closed = df[df["is_closed"]]
    resolved = closed[closed["closure_reason"] == SERVICE]
    same_day_closed = closed[closed["same_day"]]
    pie = (
        same_day_closed["closure_reason"].eq(SERVICE).map({True: SERVICE, False: OTHER_REASON})
        .value_counts().reindex([SERVICE, OTHER_REASON], fill_value=0)
        .rename_axis("outcome").reset_index(name="requests")
    )
    pie["share"] = pie["requests"] / pie["requests"].sum()
    pie["pct"] = pie["share"].map(pct)
    pie["name"] = pie["outcome"].map({SERVICE: "Service provided", OTHER_REASON: "Other reasons"})
    pie["order"] = range(len(pie))

    # ---- Chapter 3 ----
    top_depts = resolved["department"].value_counts().head(N_DEPTS).index
    speed = resolved[resolved["department"].isin(top_depts)].copy()
    meds = speed.groupby("department")["days_to_close"].agg(
        median="median",
        p75=lambda s: s.quantile(0.75),
        requests="size",
    ).reset_index()
    # Slowest at the top: sort by median, then by the upper quartile to break ties.
    meds = meds.sort_values(["median", "p75"], ascending=False, kind="stable")
    # Short labels: drop the "ENG - " style prefix and show how many requests each box is built from.
    meds["label"] = [f"{d.split(' - ', 1)[-1]} (n={n:,})" for d, n in zip(meds["department"], meds["requests"])]
    # Keep only what the box plot draws: the chart sends every row to the browser.
    speed = speed.merge(meds[["department", "label"]], on="department")[["department", "label", "days_to_close"]]
    slowest = meds.iloc[0]

    # The axis runs to the end of the longest whisker (furthest request within Q3 + 1.5 x IQR),
    # rounded up to a whole week, so every whisker fits. With this data that is 84 days.
    def whisker_end(d: pd.Series) -> float:
        q1, q3 = d.quantile([0.25, 0.75])
        return d[d <= q3 + 1.5 * (q3 - q1)].max()

    x_max = int(-(-speed.groupby("department")["days_to_close"].apply(whisker_end).max() // 7) * 7)
    dept_counts = df["department"].value_counts()

    return StoryStats(
        period=period_label(df),
        top10=top10,
        n_types=df["request_type"].nunique(),
        n_san=int((top10["group"] == "Sanitation Services").sum()),
        san_share=(df["department"] == SANITATION).mean(),
        dept_counts=dept_counts,
        closed=closed,
        resolved=resolved,
        svc_share=len(resolved) / len(closed),
        handoff_share=closed["closure_reason"].isin(CLOSURE_GROUPS["Passed on"]).mean(),
        sameday_svc=(same_day_closed["closure_reason"] == SERVICE).mean(),
        pie=pie,
        n_same_day=len(same_day_closed),
        speed=speed,
        order=meds["label"].tolist(),
        dept_cover=len(speed) / len(resolved),
        n_fast=int((meds["median"] <= 1).sum()),
        slowest=slowest["department"],
        slowest_med=slowest["median"],
        slowest_p75=slowest["p75"],
        slowest_n=int(slowest["requests"]),
        city_med=resolved["days_to_close"].median(),
        x_max=x_max,
    )


def render(df: pd.DataFrame):
    s = story_stats(df)
    _chapter_most_common(s)
    _chapter_how_requests_end(s)
    _chapter_how_quickly(s)
    _answer(s)


def _chapter_most_common(s: StoryStats):
    st.subheader(f"1. The most common requests: garbage and bins make up {s.n_san} of the top 10")
    st.markdown(
        f"Parking enforcement is the single most common request type, but **Sanitation Services** "
        f"owns the list. It handles {pct(s.san_share)} of all requests, which is more than the next two "
        f"departments combined ({s.dept_counts.iloc[0]:,} requests vs {s.dept_counts.iloc[1] + s.dept_counts.iloc[2]:,})."
    )
    show(charts.top_request_types(
        s.top10, f"Requests by type, {s.period}", f"Top {N_TOP_TYPES} of {s.n_types} request types",
    ))


def _chapter_how_requests_end(s: StoryStats):
    st.subheader(f"2. Closed doesn't always mean fixed: only {pct(s.svc_share)} of closed requests had the service provided")
    st.markdown(
        f"Every closed request has a closure reason. **{SERVICE}** is the only one that clearly means the City dealt "
        f"with the problem. {pct(s.handoff_share)} were closed because the work was passed on (further action "
        f"planned, sent to a service group, assigned to an inspector, referred or dispatched), and the rest were "
        f"reviewed with no action, couldn't be found, or fell outside the City's responsibility. Quick closures are "
        f"the most misleading: only {pct(s.sameday_svc)} of requests closed the same day had the service provided."
    )
    col_bar, col_pie = st.columns([3, 2], gap="large")
    with col_bar:
        show(charts.closure_bars(
            s.closed, f"Closure reason, {s.period}", f"All {len(s.closed):,} closed requests, grouped",
        ))
        st.caption(
            "Closure reasons were grouped by the following: " + " ".join(
                f"**{group}**: {', '.join(reasons)}." for group, reasons in CLOSURE_GROUPS.items() if reasons != [group]
            )
        )
    with col_pie:
        show(
            charts.same_day_pie(
                s.pie, OTHER_REASON, "Requests closed the same day", f"{s.n_same_day:,} requests, by closure reason",
            ),
            width="content",
        )


def _chapter_how_quickly(s: StoryStats):
    st.subheader(f"3. Half of service provided requests are fixed within {days(s.city_med)}, but some wait weeks")
    st.markdown(
        f"{s.n_fast} of the {N_DEPTS} busiest departments resolve a typical request within a day. "
        f"**{s.slowest}** is the clear exception, with a median of {days(s.slowest_med)} across "
        f"{s.slowest_n:,} resolved requests, and a quarter of its requests take more than {days(s.slowest_p75)}."
    )
    show(charts.days_to_close_boxplot(
        s.speed[["label", "days_to_close"]], s.order, s.city_med, s.x_max,
        title=f"Days to resolve a request, {N_DEPTS} busiest departments",
        subtitle=f"'{SERVICE}' requests only; these departments handle {pct(s.dept_cover)} of them",
    ))
    st.caption(
        "n is the number of resolved requests behind each box. The box covers the middle half of requests and "
        "the line inside it is the median. Whiskers reach the furthest request within 1.5× the box width; "
        "slower requests aren't drawn. Close dates are "
        "recorded by day, so 0 means resolved the same day."
    )


def _answer(s: StoryStats):
    st.divider()
    st.subheader("The answer")
    st.markdown(
        f"""
**What do residents report most often?** Routine upkeep. Garbage and bins make up {s.n_san} of the 10 most
common request types, and Sanitation Services alone handles {pct(s.san_share)} of all requests. Parking
enforcement is the single most common type.

**How quickly are requests resolved?** Fewer are truly resolved than the closed count suggests: only
{pct(s.svc_share)} of closed requests had the service provided. Those are usually fixed quickly. Half
are resolved within {days(s.city_med)} and {pct(s.resolved['same_day'].mean())} the same day. Speed is uneven,
though. {s.slowest} takes a median of {days(s.slowest_med)}, and a quarter of its requests wait more than
{days(s.slowest_p75)}.

Use the **Explore** tab and the filters to check whether these answers hold for your own neighbourhood
or a specific type of request.
"""
    )
