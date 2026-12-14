"""Loading the 311 requests from S3 and deriving the columns the charts use."""

import boto3
import pandas as pd
import streamlit as st

from .config import BUCKET_NAME, CHANNELS, DAY_BINS, DAY_BUCKETS, FILE_KEY, REASON_GROUP, TZ


# Read once from S3 and cached, so widget changes never re-download.
# boto3 reads AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY / AWS_DEFAULT_REGION
# from environment variables; no credentials live in this code.
@st.cache_data(show_spinner="Loading 311 requests from S3...")
def load_requests() -> pd.DataFrame:
    s3 = boto3.client("s3")
    obj = s3.get_object(Bucket=BUCKET_NAME, Key=FILE_KEY)
    df = pd.read_csv(obj["Body"])

    # Derive the date fields here from the raw timestamps, so the app works whether
    # or not the notebook's cleaning step (Part D) ran before the upload.
    df = df.drop(columns=[c for c in ["geom", "address", "geo_point_2d"] if c in df.columns])
    df["opened"] = pd.to_datetime(df["service_request_open_timestamp"], utc=True).dt.tz_convert(TZ)
    df["open_date"] = df["opened"].dt.tz_localize(None).dt.normalize()
    df["open_hour"] = df["opened"].dt.hour
    df["open_weekday"] = df["opened"].dt.day_name()
    closed_on = pd.to_datetime(df["service_request_close_date"], errors="coerce")
    df["days_to_close"] = (closed_on - df["open_date"]).dt.days
    df["local_area"] = df["local_area"].fillna("Unspecified")
    df["closure_reason"] = df["closure_reason"].fillna("Not recorded")
    df["request_type"] = df["service_request_type"].str.removesuffix(" Case")
    channel = df["channel"].replace({"WEB": "Web"})
    df["channel_group"] = channel.where(channel.isin(CHANNELS), "Other")
    df["digital"] = df["channel_group"].isin(["Web", "Mobile App"])
    df["is_closed"] = df["status"].eq("Close")
    df["same_day"] = df["days_to_close"].eq(0)
    df["close_bucket"] = pd.cut(df["days_to_close"], bins=DAY_BINS, labels=DAY_BUCKETS)
    return df


def load() -> pd.DataFrame:
    """The cached requests plus their closure group."""
    df = load_requests()
    # Closure groups are added outside the cached loader so editing CLOSURE_GROUPS takes effect
    # immediately. Any reason not listed counts as "Other"; open requests have no group.
    df["closure_group"] = df["closure_reason"].map(REASON_GROUP).fillna("Other").where(df["is_closed"])
    return df


def date_bounds(df: pd.DataFrame):
    """First and last day a request was opened, as dates."""
    return df["open_date"].min().date(), df["open_date"].max().date()


def period_label(df: pd.DataFrame) -> str:
    """'June–September 2026'."""
    start, end = date_bounds(df)
    return f"{start:%B}–{end:%B} {end.year}"
