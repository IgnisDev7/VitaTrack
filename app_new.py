from pathlib import Path
from datetime import date, timedelta

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="VitaTrack | Activity Analyzer",
    page_icon="🏃",
    layout="wide"
)

# =====================================================
# PATHS AND FILES
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

ACTIVITY_FILE = DATA_DIR / "activities.csv"
GOALS_FILE = DATA_DIR / "goals.csv"
GOAL_COLUMNS = ["goal_type", "target_value"]

COLUMNS = [
    "date",
    "activity_name",
    "category",
    "duration",
    "distance",
    "notes"
]

# =====================================================
# CSV STORAGE
# =====================================================

def initialize_csv():
    if not ACTIVITY_FILE.exists():
        pd.DataFrame(columns=COLUMNS).to_csv(
            ACTIVITY_FILE, index=False
        )


def load_data():
    initialize_csv()

    try:
        df = pd.read_csv(ACTIVITY_FILE)
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        df = pd.DataFrame(columns=COLUMNS)

    for column in COLUMNS:
        if column not in df.columns:
            df[column] = ""

    df["date"] = pd.to_datetime(
        df["date"], errors="coerce"
    )

    df["duration"] = pd.to_numeric(
        df["duration"], errors="coerce"
    ).fillna(0)

    df["distance"] = pd.to_numeric(
        df["distance"], errors="coerce"
    ).fillna(0)

    df["activity_name"] = df["activity_name"].fillna("")
    df["category"] = df["category"].fillna("Other")
    df["notes"] = df["notes"].fillna("")

    return df.dropna(subset=["date"])


def save_activity(activity):
    df = load_data()

    new_row = pd.DataFrame([activity])
    df = pd.concat([df, new_row], ignore_index=True)

    df.to_csv(ACTIVITY_FILE, index=False)


def initialize_goals_csv():
    if not GOALS_FILE.exists():
        pd.DataFrame(columns=GOAL_COLUMNS).to_csv(GOALS_FILE, index=False)


def load_goals():
    initialize_goals_csv()
    try:
        goals = pd.read_csv(GOALS_FILE)
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        goals = pd.DataFrame(columns=GOAL_COLUMNS)

    for column in GOAL_COLUMNS:
        if column not in goals.columns:
            goals[column] = 0

    goals["goal_type"] = goals["goal_type"].fillna("")
    goals["target_value"] = pd.to_numeric(
        goals["target_value"], errors="coerce"
    ).fillna(0)
    return goals


def save_goals(daily_minutes, weekly_minutes, weekly_distance):
    goals = pd.DataFrame([
        {"goal_type": "daily_minutes", "target_value": daily_minutes},
        {"goal_type": "weekly_minutes", "target_value": weekly_minutes},
        {"goal_type": "weekly_distance", "target_value": weekly_distance},
    ])
    goals.to_csv(GOALS_FILE, index=False)


def get_goal_value(goals, goal_type, default):
    matching = goals.loc[goals["goal_type"] == goal_type, "target_value"]
    if matching.empty or matching.iloc[-1] <= 0:
        return default
    return float(matching.iloc[-1])


# =====================================================
# DARK THEME
# =====================================================

st.markdown("""
<style>
.stApp {
    background-color: #0B1220;
    color: #F1F5F9;
}

[data-testid="stSidebar"] {
    background-color: #111C2D;
}

/* Hide Streamlit automatic multipage navigation; use VitaTrack menu below. */
[data-testid="stSidebarNav"] {
    display: none;
}

[data-testid="stMetric"] {
    background-color: #172438;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #26364B;
}

h1, h2, h3 {
    color: #F1F5F9;
}

p, label {
    color: #94A3B8;
}

div.stButton > button,
div.stFormSubmitButton > button {
    background-color: #42D6B0;
    color: #0B1220;
    border-radius: 8px;
    border: none;
    font-weight: bold;
}

div.stButton > button:hover,
div.stFormSubmitButton > button:hover {
    background-color: #A3E635;
    color: #0B1220;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# LOAD DATA
# =====================================================

df = load_data()


# =====================================================
# SIDEBAR NAVIGATION
# =====================================================

st.sidebar.title("🏃 VitaTrack")
st.sidebar.caption("PERSONAL DAILY ACTIVITY ANALYZER")
st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Add Activity",
        "Analytics",
        "Reports",
        "Goals"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Track your activity. Understand your progress.")


# =====================================================
# DASHBOARD
# =====================================================

if page == "Dashboard":

    st.title("📊 Dashboard")
    st.caption("Your personal activity overview")

    today = pd.Timestamp(date.today())
    week_start = today - pd.Timedelta(days=6)

    weekly_df = df[
        (df["date"] >= week_start) &
        (df["date"] < today + pd.Timedelta(days=1))
    ]

    total_minutes = int(df["duration"].sum())
    total_distance = round(df["distance"].sum(), 2)
    total_activities = len(df)
    weekly_minutes = int(weekly_df["duration"].sum())

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Active Minutes", f"{total_minutes} min")
    col2.metric("Total Distance", f"{total_distance} km")
    col3.metric("Activities Recorded", total_activities)
    col4.metric("This Week", f"{weekly_minutes} min")

    st.divider()

    st.subheader("📈 Weekly Activity")

    last_seven_days = pd.date_range(
        end=today.normalize(),
        periods=7
    )

    graph_df = pd.DataFrame({
        "Date": last_seven_days
    })

    daily_totals = (
        weekly_df.groupby(weekly_df["date"].dt.date)["duration"]
        .sum()
    )

    graph_df["Minutes"] = graph_df["Date"].dt.date.map(
        daily_totals
    ).fillna(0)

    fig = px.bar(
        graph_df,
        x="Date",
        y="Minutes",
        title="Daily Active Minutes",
        color_discrete_sequence=["#42D6B0"]
    )

    fig.update_layout(
        paper_bgcolor="#0B1220",
        plot_bgcolor="#172438",
        font_color="#F1F5F9"
    )

    st.plotly_chart(fig, use_container_width=True)

    active_days = weekly_df["date"].dt.date.nunique()
    consistency = round((active_days / 7) * 100, 1)

    st.subheader("🎯 Weekly Consistency")
    st.progress(consistency / 100)
    st.write(
        f"{consistency}% — {active_days} active days out of 7"
    )

    st.divider()

    st.subheader("🕒 Recent Activities")

    if df.empty:
        st.info("No activities recorded yet.")
    else:
        recent = df.sort_values(
            "date", ascending=False
        ).head(5).copy()

        recent["date"] = recent["date"].dt.strftime(
            "%d %b %Y"
        )

        st.dataframe(
            recent[COLUMNS],
            use_container_width=True,
            hide_index=True
        )


# =====================================================
# ADD ACTIVITY
# =====================================================

elif page == "Add Activity":

    st.title("➕ Add New Activity")
    st.caption("Record your daily activities")

    with st.form("activity_form"):

        activity_date = st.date_input(
            "Activity Date",
            value=date.today(),
            max_value=date.today()
        )

        activity_name = st.text_input(
            "Activity Name",
            placeholder="Walking, Running, Cricket..."
        )

        category = st.selectbox(
            "Category",
            [
                "Cardio",
                "Sports",
                "Strength",
                "Flexibility",
                "Other"
            ]
        )

        col1, col2 = st.columns(2)

        with col1:
            duration = st.number_input(
                "Duration (minutes)",
                min_value=1,
                max_value=1440,
                value=30
            )

        with col2:
            distance = st.number_input(
                "Distance (km)",
                min_value=0.0,
                max_value=1000.0,
                value=0.0,
                step=0.5
            )

        notes = st.text_area(
            "Notes (Optional)",
            placeholder="Write a short note..."
        )

        submitted = st.form_submit_button(
            "Save Activity",
            use_container_width=True
        )

        if submitted:

            if not activity_name.strip():
                st.error("Please enter an activity name.")

            else:
                activity = {
                    "date": activity_date,
                    "activity_name": activity_name.strip(),
                    "category": category,
                    "duration": duration,
                    "distance": distance,
                    "notes": notes.strip()
                }

                save_activity(activity)

                st.success("Activity saved successfully!")
                st.balloons()

    st.divider()

    st.subheader("📋 Recent Activity Records")

    updated_df = load_data()

    if updated_df.empty:
        st.info("Your saved activities will appear here.")
    else:
        recent = updated_df.sort_values(
            "date", ascending=False
        ).head(5).copy()

        recent["date"] = recent["date"].dt.strftime(
            "%d %b %Y"
        )

        st.dataframe(
            recent[COLUMNS],
            use_container_width=True,
            hide_index=True
        )


# =====================================================
# ANALYTICS
# =====================================================

elif page == "Analytics":

    st.title("📈 Activity Analytics")
    st.caption("Understand and compare your recorded activities")

    if df.empty:
        st.warning(
            "No activity data available. Add some activities first "
            "to view analytics."
        )

    else:

        # DATE FILTER

        st.subheader("📅 Select Date Range")

        min_date = df["date"].min().date()
        max_date = df["date"].max().date()

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Start Date",
                value=min_date,
                min_value=min_date,
                max_value=max_date
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                value=max_date,
                min_value=min_date,
                max_value=max_date
            )

        if start_date > end_date:
            st.error("Start date cannot be after end date.")
            filtered_df = pd.DataFrame(columns=df.columns)

        else:
            filtered_df = df[
                (df["date"].dt.date >= start_date) &
                (df["date"].dt.date <= end_date)
            ].copy()

        if filtered_df.empty:

            st.info("No activities found in this date range.")

        else:

            # SUMMARY

            st.divider()
            st.subheader("📌 Selected Period Summary")

            total_duration = int(
                filtered_df["duration"].sum()
            )

            total_distance = round(
                filtered_df["distance"].sum(), 2
            )

            activity_count = len(filtered_df)

            average_duration = round(
                filtered_df["duration"].mean(), 1
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Total Duration", f"{total_duration} min")
            c2.metric("Total Distance", f"{total_distance} km")
            c3.metric("Activities", activity_count)
            c4.metric("Average Duration", f"{average_duration} min")

            st.divider()

            # DAILY / WEEKLY / MONTHLY COMPARISON

            st.subheader("📊 Activity Comparison")

            comparison = st.selectbox(
                "Choose comparison",
                ["Daily", "Weekly", "Monthly"]
            )

            if comparison == "Daily":
                filtered_df["Period"] = (
                    filtered_df["date"].dt.strftime("%d %b %Y")
                )

            elif comparison == "Weekly":
                filtered_df["Period"] = (
                    filtered_df["date"].dt.to_period("W")
                    .astype(str)
                )

            else:
                filtered_df["Period"] = (
                    filtered_df["date"].dt.strftime("%b %Y")
                )

            period_data = (
                filtered_df.groupby("Period", as_index=False)
                ["duration"].sum()
            )

            fig = px.bar(
                period_data,
                x="Period",
                y="duration",
                title=f"{comparison} Activity Duration",
                color_discrete_sequence=["#42D6B0"]
            )

            fig.update_layout(
                paper_bgcolor="#0B1220",
                plot_bgcolor="#172438",
                font_color="#F1F5F9",
                xaxis_title=comparison,
                yaxis_title="Duration (minutes)"
            )

            st.plotly_chart(fig, use_container_width=True)

            st.divider()

            # CATEGORY PIE CHART

            st.subheader("🍩 Category Distribution")

            category_data = (
                filtered_df.groupby("category", as_index=False)
                ["duration"].sum()
            )

            fig = px.pie(
                category_data,
                names="category",
                values="duration",
                hole=0.45,
                title="Activity Duration by Category"
            )

            fig.update_layout(
                paper_bgcolor="#0B1220",
                font_color="#F1F5F9"
            )

            st.plotly_chart(fig, use_container_width=True)

            st.divider()

            # HISTOGRAM

            st.subheader("📉 Duration Distribution")

            fig = px.histogram(
                filtered_df,
                x="duration",
                nbins=10,
                title="Distribution of Activity Duration",
                color_discrete_sequence=["#60A5FA"]
            )

            fig.update_layout(
                paper_bgcolor="#0B1220",
                plot_bgcolor="#172438",
                font_color="#F1F5F9",
                xaxis_title="Duration (minutes)",
                yaxis_title="Number of Activities"
            )

            st.plotly_chart(fig, use_container_width=True)

            st.divider()

            # DURATION VS DISTANCE

            st.subheader("🚴 Duration vs Distance")

            distance_df = filtered_df[
                filtered_df["distance"] > 0
            ]

            if distance_df.empty:

                st.info(
                    "No distance records available for this period. "
                    "Enter distance while adding activities to view this chart."
                )

            else:

                fig = px.scatter(
                    distance_df,
                    x="duration",
                    y="distance",
                    color="category",
                    hover_name="activity_name",
                    title="Activity Duration and Distance"
                )

                fig.update_layout(
                    paper_bgcolor="#0B1220",
                    plot_bgcolor="#172438",
                    font_color="#F1F5F9",
                    xaxis_title="Duration (minutes)",
                    yaxis_title="Distance (km)"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            st.divider()

            # ACTIVITY TABLE

            st.subheader("📋 Analytics Data")

            display_df = filtered_df.copy()
            display_df["date"] = display_df["date"].dt.strftime(
                "%d %b %Y"
            )

            st.dataframe(
                display_df[COLUMNS],
                use_container_width=True,
                hide_index=True
            )



# =====================================================
# REPORTS
# =====================================================

elif page == "Reports":

    st.title("📑 Activity Reports")
    st.caption("Generate daily, weekly and monthly activity reports")

    if df.empty:
        st.warning(
            "No activity records found. Add activities first "
            "to generate reports."
        )

    else:
        st.subheader("📅 Report Settings")

        report_type = st.selectbox(
            "Select Report Type",
            ["Daily", "Weekly", "Monthly"]
        )

        report_date = st.date_input(
            "Select Date",
            value=date.today(),
            max_value=date.today(),
            key="report_date"
        )

        selected_date = pd.Timestamp(report_date)

        # Calculate the selected report period.
        if report_type == "Daily":
            start = selected_date.normalize()
            end = start + pd.Timedelta(days=1)

        elif report_type == "Weekly":
            start = (
                selected_date
                - pd.Timedelta(days=selected_date.weekday())
            ).normalize()
            end = start + pd.Timedelta(days=7)

        else:
            start = selected_date.replace(day=1).normalize()

            if selected_date.month == 12:
                end = selected_date.replace(
                    year=selected_date.year + 1,
                    month=1,
                    day=1
                ).normalize()
            else:
                end = selected_date.replace(
                    month=selected_date.month + 1,
                    day=1
                ).normalize()

        # Do not include future dates in a report.
        today_end = (
            pd.Timestamp(date.today()).normalize()
            + pd.Timedelta(days=1)
        )
        effective_end = min(end, today_end)

        report_df = df[
            (df["date"] >= start) &
            (df["date"] < effective_end)
        ].copy()

        period_days = max(
            1,
            (effective_end.normalize() - start).days
        )

        st.divider()
        st.subheader("📊 Report Summary")

        st.write(
            f"Report period: **{start.strftime('%d %b %Y')}** "
            f"to **{(effective_end - pd.Timedelta(days=1)).strftime('%d %b %Y')}**"
        )

        if report_df.empty:
            st.info("No activities were recorded during this period.")

        else:
            total_duration = int(report_df["duration"].sum())
            total_distance = round(report_df["distance"].sum(), 2)
            total_activities = len(report_df)
            average_daily = round(total_duration / period_days, 1)

            activity_counts = report_df["activity_name"].str.strip()
            activity_counts = activity_counts[activity_counts != ""]
            most_frequent = (
                activity_counts.value_counts().index[0]
                if not activity_counts.empty
                else "Not available"
            )

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Total Duration", f"{total_duration} min")
            col2.metric("Total Distance", f"{total_distance} km")
            col3.metric("Activities Recorded", total_activities)
            col4.metric("Average Daily Activity", f"{average_daily} min")

            st.divider()
            st.subheader("🏆 Most Frequent Activity")
            st.success(f"Most frequently recorded: **{most_frequent}**")

            st.subheader("📌 Category-wise Report")

            category_report = (
                report_df.groupby("category", as_index=False)
                .agg(
                    Total_Minutes=("duration", "sum"),
                    Activity_Count=("activity_name", "count"),
                    Total_Distance=("distance", "sum")
                )
            )
            category_report["Total_Distance"] = (
                category_report["Total_Distance"].round(2)
            )

            st.dataframe(
                category_report,
                use_container_width=True,
                hide_index=True
            )

            st.divider()
            st.subheader("📈 Daily Activity During Report Period")

            daily_report = (
                report_df.groupby(report_df["date"].dt.date)["duration"]
                .sum()
                .reset_index()
            )
            daily_report.columns = ["Date", "Minutes"]

            fig = px.bar(
                daily_report,
                x="Date",
                y="Minutes",
                title=f"{report_type} Report - Daily Activity",
                color_discrete_sequence=["#42D6B0"]
            )
            fig.update_layout(
                paper_bgcolor="#0B1220",
                plot_bgcolor="#172438",
                font_color="#F1F5F9",
                xaxis_title="Date",
                yaxis_title="Duration (minutes)"
            )
            st.plotly_chart(fig, use_container_width=True)

            st.divider()
            st.subheader("📋 Detailed Activity Records")

            display_df = report_df[COLUMNS].copy()
            display_df["date"] = display_df["date"].dt.strftime("%d %b %Y")

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )

            # Download only the records in the selected report period.
            csv_data = report_df[COLUMNS].copy()
            csv_data["date"] = csv_data["date"].dt.strftime("%Y-%m-%d")

            st.download_button(
                label="⬇️ Download Report as CSV",
                data=csv_data.to_csv(index=False).encode("utf-8"),
                file_name=(
                    f"VitaTrack_{report_type}_Report_{report_date}.csv"
                ),
                mime="text/csv",
                use_container_width=True
            )



# =====================================================
# GOALS
# =====================================================

elif page == "Goals":

    st.title("🎯 Activity Goals")
    st.caption("Set simple targets and track your recorded progress.")

    goals = load_goals()

    st.subheader("⚙️ Set Your Targets")

    current_daily = int(get_goal_value(goals, "daily_minutes", 30))
    current_weekly = int(get_goal_value(goals, "weekly_minutes", 150))
    current_distance = float(get_goal_value(goals, "weekly_distance", 10))

    with st.form("goals_form"):
        goal_col1, goal_col2, goal_col3 = st.columns(3)

        with goal_col1:
            daily_target = st.number_input(
                "Daily activity goal (minutes)",
                min_value=1,
                max_value=1440,
                value=current_daily,
                step=5
            )

        with goal_col2:
            weekly_target = st.number_input(
                "Weekly activity goal (minutes)",
                min_value=1,
                max_value=10080,
                value=current_weekly,
                step=15
            )

        with goal_col3:
            distance_target = st.number_input(
                "Weekly distance goal (km)",
                min_value=0.5,
                max_value=1000.0,
                value=current_distance,
                step=0.5
            )

        save_targets = st.form_submit_button(
            "Save Goals",
            use_container_width=True
        )

        if save_targets:
            save_goals(daily_target, weekly_target, distance_target)
            st.success("Your goals have been saved!")
            st.rerun()

    st.divider()
    st.subheader("📊 Goal Progress")

    today = pd.Timestamp(date.today()).normalize()
    today_start = today
    tomorrow = today + pd.Timedelta(days=1)
    week_start = today - pd.Timedelta(days=today.weekday())
    next_week = week_start + pd.Timedelta(days=7)

    today_df = df[
        (df["date"] >= today_start) &
        (df["date"] < tomorrow)
    ]
    week_df = df[
        (df["date"] >= week_start) &
        (df["date"] < next_week)
    ]

    daily_done = float(today_df["duration"].sum())
    weekly_done = float(week_df["duration"].sum())
    distance_done = float(week_df["distance"].sum())

    progress_items = [
        ("Today's Activity", daily_done, current_daily, "min"),
        ("This Week's Activity", weekly_done, current_weekly, "min"),
        ("This Week's Distance", distance_done, current_distance, "km"),
    ]

    for label, achieved, target, unit in progress_items:
        percentage = min(achieved / target, 1.0) if target > 0 else 0
        st.markdown(f"**{label}**")
        st.progress(percentage)
        st.write(
            f"{achieved:g} / {target:g} {unit} "
            f"({(achieved / target * 100) if target > 0 else 0:.1f}% completed)"
        )

    st.caption(
        "Progress is calculated from activities saved in your CSV file. "
        "Weekly goals run from Monday to Sunday."
    )

# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "VitaTrack | Personal Daily Activity Analyzer | "
    "Educational Project"
)