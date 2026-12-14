"""Page-level Streamlit helpers: global CSS and drawing a chart with the shared style."""

import streamlit as st

from .charts import style
from .config import TEXT, TEXT_2


def inject_css():
    """Streamlit draws captions at 60% opacity (4.49:1 on the sidebar, just under WCAG AA) and the
    slider's date labels in the theme blue (4.3:1 under simulated protanopia). Darken both."""
    st.markdown(
        f"""<style>
        [data-testid="stCaptionContainer"] {{ opacity: 1 !important; }}
        [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: {TEXT_2} !important; }}
        [data-testid="stSliderThumbValue"] {{ color: {TEXT} !important; }}
        </style>""",
        unsafe_allow_html=True,
    )


def show(chart, width="stretch", **kwargs):
    """Draw an Altair chart with the shared style. kwargs go to st.altair_chart (key, on_select, ...)."""
    return st.altair_chart(style(chart), width=width, theme=None, **kwargs)
