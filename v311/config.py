"""Settings shared by the whole app: where the data lives, the palette and the category groupings."""

# ---- Data source -------------------------------------------------------------
BUCKET_NAME = "ie6600-javadi-2026"
FILE_KEY = "vancouver_311_service_requests_jun_sep.csv"
TZ = "America/Vancouver"

# ---------------------------------------------------------------------------
# Palette (Sessions 17-18). One meaning per colour, used the same way everywhere.
#   * Okabe-Ito blue = "the thing this chart is about" / the selected data.
#   * Light gray     = context that the eye should pass over.
#   * Channels (phone / app / website / other) use their own colours: a default palette, and a
#     colour-blind-safe one behind the accessibility toggle on the close-time chart.
# Checked with the course's deuteranopia/protanopia simulation and WCAG
# contrast functions. All text, including Streamlit's own captions, is at
# least 4.5:1 against its background, also under simulated colour blindness.
# ---------------------------------------------------------------------------
BLUE = "#0072B2"
LIGHT_BLUE = "#9cc8e6"  # context in the story charts and the daily count line, behind the main blue
GRAY = "#bdbdbd"
TEXT = "#191919"
TEXT_2 = "#5f5f5f"
GRID = "#ececec"

# ---- Channels: how a request came in --------------------------------------------
CHANNELS = ["Web", "Phone", "Mobile App"]  # everything else is grouped as "Other"
# Display names for channel_group, in legend order.
MODES = {"Phone": "Phone", "Mobile App": "Mobile app", "Web": "Website", "Other": "Other (e-mail, chat, mail)"}
# Channel colours avoid the blue and grays used everywhere else. Order: phone, app, website, other.
CHANNEL_COLOURS = ["#8f6bbf", "#59a14f", "#f28e2b", "#9c755f"]  # default: purple, green, orange, brown
# Accessible set, checked with Machado (2009) simulations: every pair is at least 25 OKLab units
# apart for normal vision and at least 12 under protanopia, deuteranopia and tritanopia; each is
# at least 12 from the other charts' blue/grays and at least 3:1 against white.
CHANNEL_COLOURS_ACCESSIBLE = ["#c91a6d", "#043726", "#ac8b26", "#5d05a4"]  # magenta, dark green, mustard, violet

# ---- Departments and closure reasons ---------------------------------------------
SANITATION = "ENG - Sanitation Services"
SERVICE = "Service provided"
# Closure reasons grouped by what actually happened to the request.
CLOSURE_GROUPS = {
    "Service provided": [SERVICE],
    "Passed on": [
        "Further action has been planned",
        "Closed automatically and sent to service group",
        "Assigned to inspector",
        "Referred to another service group",
        "Dispatched to Crew",
    ],
    "No action": [
        "Reviewed and no action planned",
        "Issue not found or inaccessible",
        "Contaminated (Sanitation)",
        "Outside of Parameters (Sanitation)",
    ],
    "Other": [
        "Alternate Service Required",
        "Customer unreachable",
        "Insufficient info",
        "Not a city provided service / jurisdiction",
        "Information received",
    ],
    "Unknown": ["Unknown"],
}
REASON_GROUP = {reason: group for group, reasons in CLOSURE_GROUPS.items() for reason in reasons}

# ---- Time to close ------------------------------------------------------------------
DAY_BUCKETS = ["Same day", "1 day", "2 days", "3 days", "4–7 days", "8–14 days", "15–30 days", "Over 30 days"]
DAY_BINS = [-1, 0, 1, 2, 3, 7, 14, 30, 10_000]  # upper edges of DAY_BUCKETS

# ---- Names of the chart selections (Altair params) that drive the filters --------------
DATE_BRUSH = "date_brush"
TYPE_PICK = "type_pick"
AREA_PICK = "area_pick"
GROUP_PICK = "group_pick"
