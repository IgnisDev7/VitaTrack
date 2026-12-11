
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path
from datetime import date, timedelta

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="VitaTrack | Activity Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# 2. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
PAGES_DIR = BASE_DIR / "pages"

ACTIVITY_FILE = DATA_DIR / "activities.csv"
GOALS_FILE = DATA_DIR / "goals.csv"
SETTINGS_FILE = DATA_DIR / "settings.csv"

# --------------------------------------------------
# 3. INITIALIZE CSV FILES
# --------------------------------------------------

def initialize_files():

    DATA_DIR.mkdir(exist_ok=True)

    if not ACTIVITY_FILE.exists():
        pd.DataFrame(columns=[
            "date",
            "activity_name",
            "category",
            "duration",
            "distance",
            "notes"
        ]).to_csv(ACTIVITY_FILE, index=False)

    if not GOALS_FILE.exists():
        pd.DataFrame(columns=[
            "goal_type",
            "target_value",
            "target_period"
        ]).to_csv(GOALS_FILE, index=False)

    if not SETTINGS_FILE.exists():
        pd.DataFrame({
            "setting": ["theme"],
            "value": ["dark"]
        }).to_csv(SETTINGS_FILE, index=False)


initialize_files()

# --------------------------------------------------
# 4. LOAD ACTIVITY DATA
# --------------------------------------------------

def load_activities():

    try:
        df = pd.read_csv(ACTIVITY_FILE)

        if not df.empty:
            df["date"] = pd.to_datetime(
                df["date"], errors="coerce"
            ).dt.date

            df["duration"] = pd.to_numeric(
                df["duration"], errors="coerce"
            ).fillna(0)

            df["distance"] = pd.to_numeric(
                df["distance"], errors="coerce"
            ).fillna(0)

        return df

    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=[
            "date", "activity_name", "category",
            "duration", "distance", "notes"
        ])


# --------------------------------------------------
# 5. DARK THEME AND CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>

.stApp {
    background-color: #0B1220;
    color: #F1F5F9;
}

[data-testid="stSidebar"] {
    background-color: #111C2D;
    border-right: 1px solid #26364B;
}

[data-testid="stHeader"] {
    background-color: #0B1220;
}

h1, h2, h3, h4 {
    color: #F1F5F9 !important;
}

p, label, span {
    color: #CBD5E1;
}

.vita-title {
    font-size: 34px;
    font-weight: 800;
    color: #42D6B0;
    letter-spacing: 1px;
}

.vita-subtitle {
    color: #94A3B8;
    font-size: 15px;
}

.metric-card {
    background: #172438;
    padding: 22px;
    border-radius: 14px;
    border: 1px solid #26364B;
    margin-bottom: 10px;
}

.metric-label {
    color: #94A3B8;
    font-size: 14px;
}

.metric-value {
    color: #42D6B0;
    font-size: 29px;
    font-weight: 750;
}

.section-card {
    background: #172438;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #26364B;
}

.stButton button {
    background-color: #42D6B0;
    color: #0B1220;
    border-radius: 9px;
    border: none;
    font-weight: 700;
}

.stButton button:hover {
    background-color: #A3E635;
    color: #0B1220;
}

hr {
    border-color: #26364B;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# 6. SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        '<div class="vita-title">VitaTrack</div>',
        unsafe_allow_html=True
    )

    st.caption("PERSONAL DAILY ACTIVITY ANALYZER")

    st.divider()

    selected_page = st.radio(
        "MAIN MENU",
        [
            "Dashboard",
            "Add Activity",
            "Analytics",
            "Reports",
            "Goals",
            "Predictions",
            "Export Data"
        ],
        index=0
    )

    st.divider()

    st.markdown("### About VitaTrack")
    st.caption(
        "Track your daily activities, "
        "understand your progress and "
        "analyse your activity patterns."
    )

    st.caption("Version 1.0 | Python + Streamlit")


# --------------------------------------------------
# 7. DASHBOARD
# --------------------------------------------------

if selected_page == "Dashboard":

    st.markdown(
        '<div class="vita-title">Dashboard</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="vita-subtitle">'
        'Your daily activity overview and progress.'
        '</div>',
        unsafe_allow_html=True
    )

    st.write("")

    activities = load_activities()

    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    if not activities.empty:

        total_minutes = int(activities["duration"].sum())
        total_distance = float(activities["distance"].sum())
        activity_count = len(activities)
        active_days = activities[
            activities["duration"] > 0
        ]["date"].nunique()

        weekly_data = activities[
            (activities["date"] >= week_start) &
            (activities["date"] <= today)
        ]

        weekly_minutes = int(weekly_data["duration"].sum())

        consistency = round(
            (active_days / 7) * 100, 1
        )

    else:

        total_minutes = 0
        total_distance = 0
        activity_count = 0
        weekly_minutes = 0
        consistency = 0

    # ---------------- METRIC CARDS ----------------

    st.markdown("### Activity Summary")

    c1, c2, c3, c4 = st.columns(4)

    metrics = [
        (c1, "Total Active Minutes", f"{total_minutes} min"),
        (c2, "Total Distance", f"{total_distance:.2f} km"),
        (c3, "Activities Recorded", str(activity_count)),
        (c4, "Weekly Active Minutes", f"{weekly_minutes} min")
    ]

    for col, label, value in metrics:

        with col:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("")

    # ---------------- WEEKLY ACTIVITY CHART ----------------

    st.markdown("### Weekly Activity Overview")

    week_dates = [
        week_start + timedelta(days=i)
        for i in range(7)
    ]

    weekly_chart = pd.DataFrame({
        "Date": week_dates,
        "Minutes": [0] * 7
    })

    if not activities.empty:

        for i, day in enumerate(week_dates):

            weekly_chart.loc[i, "Minutes"] = activities[
                activities["date"] == day
            ]["duration"].sum()

    fig = px.bar(
        weekly_chart,
        x="Date",
        y="Minutes",
        title="Daily Active Minutes",
        color="Minutes",
        color_continuous_scale=["#60A5FA", "#42D6B0"]
    )

    fig.update_layout(
        paper_bgcolor="#172438",
        plot_bgcolor="#172438",
        font_color="#F1F5F9",
        title_font_color="#42D6B0",
        coloraxis_showscale=False,
        margin=dict(l=20, r=20, t=55, b=20)
    )

    st.plotly_chart(fig, use_container_width=True)

    # ---------------- ADDITIONAL INFORMATION ----------------

    left, right = st.columns(2)

    with left:

        st.markdown("### Weekly Goal Progress")

        weekly_goal = 300

        progress = min(
            weekly_minutes / weekly_goal, 1.0
        )

        st.progress(progress)

        st.write(
            f"{weekly_minutes} / {weekly_goal} minutes"
        )

        st.caption(
            "Illustrative default goal. "
            "You can customise it on the Goals page."
        )

    with right:

        st.markdown("### Activity Consistency")

        st.metric(
            "Active Days",
            f"{active_days if not activities.empty else 0} / 7"
        )

        st.progress(consistency / 100)

        st.caption(
            "Based on the number of days with recorded activity."
        )

    # ---------------- RECENT ACTIVITIES ----------------

    st.markdown("### Recent Activities")

    if not activities.empty:

        recent = activities.sort_values(
            "date", ascending=False
        ).head(5)

        st.dataframe(
            recent,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No activities recorded yet. "
            "Open Add Activity to record your first activity."
        )


# --------------------------------------------------
# 8. OTHER PAGE NAVIGATION
# --------------------------------------------------

page_files = {
    "Add Activity": "02_Add_Activity.py",
    "Analytics": "03_Analytics.py",
    "Reports": "04_Reports.py",
    "Goals": "05_Goals.py",
    "Predictions": "06_Predictions.py",
    "Export Data": "07_Export_Data.py"
}

if selected_page in page_files:

    selected_file = PAGES_DIR / page_files[selected_page]

    if selected_file.exists():

        st.switch_page(str(selected_file))

    else:

        st.error(
            f"The page file {page_files[selected_page]} "
            "has not been created yet."
        )
