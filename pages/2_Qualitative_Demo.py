from __future__ import annotations

import html
import time
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components


ROOT = Path(__file__).resolve().parents[1]
RESULTS_FILE = ROOT / "results" / "sample_timeline.csv"

CONTROLLER_ORDER = [
    "Always-on",
    "Rule-based",
    "Fixed curtailment",
    "Pure Q-learning",
    "Standard hybrid",
    "Crisis-aware hybrid",
]

SCENARIO_ORDER = [
    "Normal",
    "Conservation alert",
    "Severe restriction",
    "Emergency restriction",
]

ZONE_ORDER = [
    "Open-plan workspace",
    "Meeting room",
    "Reception/corridor",
    "Decorative/display",
]

ZONE_SHORT_NAMES = {
    "Open-plan workspace": "Open-plan workspace",
    "Meeting room": "Meeting room",
    "Reception/corridor": "Reception / corridor",
    "Decorative/display": "Decorative / display",
}

ZONE_ICONS = {
    "Open-plan workspace": "💼",
    "Meeting room": "👥",
    "Reception/corridor": "🏢",
    "Decorative/display": "✨",
}

ACTION_LABELS = {
    0: "OFF",
    1: "DIM",
    2: "MEDIUM",
    3: "BRIGHT",
}

STRESS_LABELS = {
    0: "Normal",
    1: "Conservation alert",
    2: "Severe restriction",
    3: "Emergency restriction",
}

STRESS_ICONS = {
    0: "🟢",
    1: "🟡",
    2: "🟠",
    3: "🔴",
}


st.set_page_config(
    page_title="Qualitative Smart-Lighting Demo",
    page_icon="🎬",
    layout="wide",
)


@st.cache_data
def load_timeline() -> pd.DataFrame:
    if not RESULTS_FILE.exists():
        raise FileNotFoundError(
            f"Missing result file: {RESULTS_FILE}. Run `python main.py` first."
        )

    data = pd.read_csv(RESULTS_FILE)

    required_columns = {
        "controller",
        "scenario",
        "step",
        "hour",
        "zone",
        "occupied",
        "daylight_lux",
        "artificial_lux",
        "total_lux",
        "action",
        "stress",
    }

    missing = required_columns.difference(data.columns)
    if missing:
        raise ValueError(
            "sample_timeline.csv is missing required columns: "
            + ", ".join(sorted(missing))
        )

    data["occupied"] = data["occupied"].astype(bool)
    data["action"] = data["action"].astype(int)
    data["stress"] = data["stress"].astype(int)
    data["step"] = data["step"].astype(int)
    return data


def format_hour(decimal_hour: float) -> str:
    hour = int(decimal_hour)
    minute = int(round((decimal_hour - hour) * 60))

    if minute == 60:
        hour += 1
        minute = 0

    return f"{hour:02d}:{minute:02d}"


def lux_colour(total_lux: float, occupied: bool) -> tuple[str, str]:
    """Return background and foreground colours for a zone card."""
    if not occupied and total_lux < 120:
        return "#e8edf3", "#365166"
    if total_lux < 150:
        return "#d9e2ec", "#263b4c"
    if total_lux < 300:
        return "#fff4c2", "#5a4810"
    if total_lux < 500:
        return "#ffe38a", "#594100"
    if total_lux < 700:
        return "#ffc857", "#4a3100"
    return "#ffb020", "#3d2700"


def zone_card(row: pd.Series) -> str:
    zone = str(row["zone"])
    occupied = bool(row["occupied"])
    total_lux = float(row["total_lux"])
    daylight_lux = float(row["daylight_lux"])
    artificial_lux = float(row["artificial_lux"])
    action = int(row["action"])
    normalised_power = action / 3 if action > 0 else 0.0

    background, foreground = lux_colour(total_lux, occupied)

    occupancy_text = "Occupied" if occupied else "Unoccupied"
    occupancy_icon = "🧑‍💻" if occupied else "○"

    return f"""
    <div class="zone-card" style="
        background:{background};
        color:{foreground};
        border:2px solid rgba(30, 55, 75, 0.14);
    ">
        <div class="zone-title">
            <span>{ZONE_ICONS.get(zone, "💡")}</span>
            <span>{html.escape(ZONE_SHORT_NAMES.get(zone, zone))}</span>
        </div>

        <div class="lux-value">{total_lux:.0f} <span>lux</span></div>

        <div class="status-line">
            <span>{occupancy_icon} {occupancy_text}</span>
            <span class="action-badge">{ACTION_LABELS.get(action, action)}</span>
        </div>

        <div class="zone-details">
            <div>
                <strong>{daylight_lux:.0f}</strong>
                <span>Daylight lux</span>
            </div>
            <div>
                <strong>{artificial_lux:.0f}</strong>
                <span>Artificial lux</span>
            </div>
            <div>
                <strong>{normalised_power:.2f}</strong>
                <span>Normalised power</span>
            </div>
        </div>
    </div>
    """


def render_office_grid(snapshot: pd.DataFrame, title: str) -> None:
    """Render the 2×2 office layout through a Streamlit HTML component."""
    snapshot = (
        snapshot.set_index("zone")
        .reindex(ZONE_ORDER)
        .reset_index()
    )

    cards = [zone_card(row) for _, row in snapshot.iterrows()]

    document = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1">

        <style>
            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                padding: 2px;
                background: transparent;
                font-family:
                    Inter, Arial, Helvetica, sans-serif;
            }}

            .office-panel {{
                background: #ffffff;
                border: 1px solid #dfe7ef;
                border-radius: 18px;
                padding: 14px;
                box-shadow:
                    0 8px 22px rgba(22, 56, 82, 0.08);
            }}

            .office-heading {{
                color: #173b54;
                font-size: 17px;
                font-weight: 750;
                margin: 2px 0 12px 3px;
            }}

            .office-grid {{
                display: grid;
                grid-template-columns:
                    repeat(2, minmax(0, 1fr));
                gap: 13px;
            }}

            .zone-card {{
                min-height: 205px;
                border-radius: 16px;
                padding: 16px;
                border:
                    1px solid rgba(35, 55, 75, 0.15);
                box-shadow:
                    0 7px 18px rgba(25, 50, 72, 0.08);
            }}

            .zone-title {{
                display: flex;
                align-items: center;
                gap: 8px;
                font-size: 17px;
                font-weight: 750;
            }}

            .lux-value {{
                font-size: 35px;
                line-height: 1;
                font-weight: 850;
                margin: 16px 0 12px 0;
            }}

            .lux-value span {{
                font-size: 13px;
                font-weight: 650;
            }}

            .status-line {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 8px;
                margin-bottom: 12px;
                font-size: 14px;
            }}

            .action-badge {{
                background:
                    rgba(255, 255, 255, 0.68);
                padding: 4px 9px;
                border-radius: 999px;
                font-weight: 800;
            }}

            .zone-details {{
                display: grid;
                grid-template-columns:
                    repeat(3, minmax(0, 1fr));
                gap: 8px;
                border-top:
                    1px solid rgba(35, 55, 75, 0.15);
                padding-top: 11px;
            }}

            .zone-details div {{
                display: flex;
                flex-direction: column;
                min-width: 0;
            }}

            .zone-details strong {{
                font-size: 16px;
            }}

            .zone-details span {{
                margin-top: 2px;
                font-size: 10px;
                opacity: 0.78;
                line-height: 1.2;
            }}

            @media (max-width: 650px) {{
                .office-grid {{
                    grid-template-columns: 1fr;
                }}
            }}
        </style>
    </head>

    <body>
        <section class="office-panel">
            <div class="office-heading">
                {html.escape(title)}
            </div>

            <div class="office-grid">
                {''.join(cards)}
            </div>
        </section>
    </body>
    </html>
    """

    components.html(
        document,
        height=505,
        scrolling=False,
    )


def snapshot_metrics(snapshot: pd.DataFrame) -> dict[str, float]:
    occupied_count = int(snapshot["occupied"].sum())
    mean_lux = float(snapshot["total_lux"].mean())
    total_artificial = float(snapshot["artificial_lux"].sum())
    load_percent = float(
        snapshot["action"].clip(lower=0, upper=3).sum()
        / (3 * len(snapshot))
        * 100
    )

    return {
        "occupied_count": occupied_count,
        "mean_lux": mean_lux,
        "total_artificial": total_artificial,
        "load_percent": load_percent,
    }


def qualitative_findings(
    snapshot: pd.DataFrame,
    previous_snapshot: pd.DataFrame | None,
) -> list[str]:
    findings: list[str] = []

    unoccupied_lit = snapshot[
        (~snapshot["occupied"])
        & (snapshot["action"] > 0)
    ]

    under_lit = snapshot[
        snapshot["occupied"]
        & (snapshot["total_lux"] < 300)
    ]

    daylight_harvesting = snapshot[
        snapshot["occupied"]
        & (snapshot["daylight_lux"] >= 250)
        & (snapshot["action"] <= 1)
    ]

    decorative_on = snapshot[
        (snapshot["zone"] == "Decorative/display")
        & (snapshot["stress"] >= 2)
        & (snapshot["action"] > 0)
    ]

    if unoccupied_lit.empty:
        findings.append(
            "Vacant-zone control is effective: no unoccupied zone is unnecessarily illuminated."
        )
    else:
        zones = ", ".join(unoccupied_lit["zone"].tolist())
        findings.append(
            f"Potential waste is visible because lighting remains active in: {zones}."
        )

    if under_lit.empty:
        findings.append(
            "All occupied zones remain at or above the 300-lux qualitative comfort threshold."
        )
    else:
        zones = ", ".join(under_lit["zone"].tolist())
        findings.append(
            f"Possible visual discomfort is present in occupied zone(s): {zones}."
        )

    if not daylight_harvesting.empty:
        zones = ", ".join(daylight_harvesting["zone"].tolist())
        findings.append(
            f"Daylight harvesting is visible in {zones}, where artificial lighting is kept low."
        )

    if decorative_on.empty and int(snapshot["stress"].iloc[0]) >= 2:
        findings.append(
            "The decorative/display zone is correctly curtailed during the high-stress condition."
        )
    elif not decorative_on.empty:
        findings.append(
            "The decorative/display zone remains active during a severe restriction, indicating a compliance weakness."
        )

    if previous_snapshot is not None and not previous_snapshot.empty:
        merged = snapshot[["zone", "action"]].merge(
            previous_snapshot[["zone", "action"]],
            on="zone",
            suffixes=("_current", "_previous"),
        )
        switching_zones = merged[
            merged["action_current"] != merged["action_previous"]
        ]["zone"].tolist()

        if switching_zones:
            findings.append(
                "Lighting action changed in "
                + ", ".join(switching_zones)
                + "; this supports qualitative assessment of switching stability."
            )
        else:
            findings.append(
                "No lighting action changed from the previous time step, indicating stable control."
            )

    return findings


def create_timeline_figure(
    filtered: pd.DataFrame,
    current_step: int,
    title: str,
) -> go.Figure:
    history = filtered[filtered["step"] <= current_step].copy()

    figure = px.line(
        history,
        x="hour",
        y="total_lux",
        color="zone",
        line_shape="hv",
        markers=True,
        category_orders={"zone": ZONE_ORDER},
        labels={
            "hour": "Time of day",
            "total_lux": "Total illuminance (lux)",
            "zone": "Office zone",
        },
        title=title,
    )

    current_hour = float(
        filtered.loc[filtered["step"] == current_step, "hour"].iloc[0]
    )

    figure.add_vline(
        x=current_hour,
        line_dash="dash",
        line_width=2,
        annotation_text="Current time",
        annotation_position="top",
    )
    figure.add_hline(
        y=300,
        line_dash="dot",
        annotation_text="300-lux reference",
        annotation_position="bottom right",
    )
    figure.update_layout(
        template="plotly_white",
        hovermode="x unified",
        legend_title_text="Office zone",
        margin={"l": 60, "r": 30, "t": 70, "b": 55},
    )
    return figure


def create_current_composition_figure(
    snapshot: pd.DataFrame,
    title: str,
) -> go.Figure:
    plot_data = snapshot.melt(
        id_vars=["zone"],
        value_vars=["daylight_lux", "artificial_lux"],
        var_name="component",
        value_name="lux",
    )

    plot_data["component"] = plot_data["component"].replace(
        {
            "daylight_lux": "Daylight",
            "artificial_lux": "Artificial lighting",
        }
    )

    figure = px.bar(
        plot_data,
        x="zone",
        y="lux",
        color="component",
        barmode="stack",
        category_orders={"zone": ZONE_ORDER},
        labels={
            "zone": "Office zone",
            "lux": "Illuminance contribution (lux)",
            "component": "Component",
        },
        title=title,
    )
    figure.update_layout(
        template="plotly_white",
        legend_title_text="Lighting component",
        margin={"l": 60, "r": 30, "t": 70, "b": 90},
    )
    figure.update_xaxes(tickangle=-18)
    return figure


st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 3rem;
        }

        .demo-banner {
            padding: 1.15rem 1.4rem;
            border-radius: 16px;
            background: linear-gradient(120deg, #0b4f6c, #51459a);
            color: white;
            margin-bottom: 1rem;
            box-shadow: 0 10px 28px rgba(22, 56, 82, 0.16);
        }

        .demo-banner h1 {
            margin: 0 0 0.35rem 0;
            font-size: 1.85rem;
        }

        .demo-banner p {
            margin: 0;
            opacity: 0.92;
        }

        .office-panel {
            background: #ffffff;
            border: 1px solid #dfe7ef;
            border-radius: 18px;
            padding: 1rem;
            box-shadow: 0 8px 24px rgba(22, 56, 82, 0.09);
            margin-bottom: 1rem;
        }

        .office-heading {
            font-size: 1.04rem;
            font-weight: 700;
            color: #173b54;
            margin: 0 0 0.8rem 0.2rem;
        }

        .office-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.85rem;
        }

        .zone-card {
            min-height: 215px;
            border-radius: 16px;
            padding: 1rem;
            box-sizing: border-box;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            box-shadow: inset 0 0 0 1px rgba(255,255,255,0.25);
        }

        .zone-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 22px rgba(35, 55, 72, 0.14);
        }

        .zone-title {
            display: flex;
            gap: 0.55rem;
            align-items: center;
            font-size: 1.05rem;
            font-weight: 700;
        }

        .lux-value {
            margin: 0.65rem 0 0.65rem 0;
            font-size: 2.25rem;
            font-weight: 800;
            line-height: 1;
        }

        .lux-value span {
            font-size: 0.85rem;
            font-weight: 600;
        }

        .status-line {
            display: flex;
            justify-content: space-between;
            gap: 0.7rem;
            align-items: center;
            font-size: 0.89rem;
            margin-bottom: 0.75rem;
        }

        .action-badge {
            background: rgba(255, 255, 255, 0.65);
            border-radius: 999px;
            padding: 0.22rem 0.55rem;
            font-weight: 800;
        }

        .zone-details {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 0.4rem;
            border-top: 1px solid rgba(30, 55, 75, 0.15);
            padding-top: 0.65rem;
        }

        .zone-details div {
            display: flex;
            flex-direction: column;
        }

        .zone-details strong {
            font-size: 1.03rem;
        }

        .zone-details span {
            font-size: 0.69rem;
            opacity: 0.78;
        }

        @media (max-width: 760px) {
            .office-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>

    <div class="demo-banner">
        <h1>🎬 Interactive Qualitative Lighting Demo</h1>
        <p>
            Inspect the four-zone office step by step, compare controller
            decisions and explain energy, comfort and stability behaviour
            during a live presentation.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)


try:
    timeline = load_timeline()
except (FileNotFoundError, ValueError) as exc:
    st.error(str(exc))
    st.stop()


st.sidebar.header("Demo controls")

scenario = st.sidebar.selectbox(
    "Energy scenario",
    options=[
        value
        for value in SCENARIO_ORDER
        if value in timeline["scenario"].unique()
    ],
    index=2,
)

view_mode = st.sidebar.radio(
    "Visualisation mode",
    options=["Single controller", "Compare two controllers"],
)

available_controllers = [
    value
    for value in CONTROLLER_ORDER
    if value in timeline["controller"].unique()
]

primary_controller = st.sidebar.selectbox(
    "Primary controller",
    options=available_controllers,
    index=(
        available_controllers.index("Crisis-aware hybrid")
        if "Crisis-aware hybrid" in available_controllers
        else 0
    ),
)

comparison_controller = None
if view_mode == "Compare two controllers":
    comparison_options = [
        value for value in available_controllers
        if value != primary_controller
    ]
    default_comparison = (
        comparison_options.index("Rule-based")
        if "Rule-based" in comparison_options
        else 0
    )
    comparison_controller = st.sidebar.selectbox(
        "Comparison controller",
        options=comparison_options,
        index=default_comparison,
    )

speed = st.sidebar.slider(
    "Playback speed (seconds)",
    min_value=0.3,
    max_value=2.0,
    value=0.8,
    step=0.1,
)

primary_data = timeline[
    (timeline["scenario"] == scenario)
    & (timeline["controller"] == primary_controller)
].copy()

steps = sorted(primary_data["step"].unique().tolist())
max_step_index = len(steps) - 1

selection_key = (
    scenario,
    primary_controller,
    comparison_controller,
    view_mode,
)

if st.session_state.get("demo_selection") != selection_key:
    st.session_state.demo_selection = selection_key
    st.session_state.demo_step_index = 0
    st.session_state.demo_playing = False

if "demo_step_index" not in st.session_state:
    st.session_state.demo_step_index = 0

if "demo_playing" not in st.session_state:
    st.session_state.demo_playing = False

st.session_state.demo_step_index = max(
    0,
    min(st.session_state.demo_step_index, max_step_index),
)

button_columns = st.columns([1, 1, 1, 1, 4])

with button_columns[0]:
    if st.button("⏮ Previous", use_container_width=True):
        st.session_state.demo_playing = False
        st.session_state.demo_step_index = max(
            0,
            st.session_state.demo_step_index - 1,
        )
        st.rerun()

with button_columns[1]:
    play_label = (
        "⏸ Pause"
        if st.session_state.demo_playing
        else "▶ Play"
    )
    if st.button(play_label, use_container_width=True):
        st.session_state.demo_playing = (
            not st.session_state.demo_playing
        )
        st.rerun()

with button_columns[2]:
    if st.button("Next ⏭", use_container_width=True):
        st.session_state.demo_playing = False
        st.session_state.demo_step_index = min(
            max_step_index,
            st.session_state.demo_step_index + 1,
        )
        st.rerun()

with button_columns[3]:
    if st.button("↺ Reset", use_container_width=True):
        st.session_state.demo_playing = False
        st.session_state.demo_step_index = 0
        st.rerun()

selected_step_index = st.slider(
    "Simulation step",
    min_value=0,
    max_value=max_step_index,
    value=st.session_state.demo_step_index,
)

st.session_state.demo_step_index = selected_step_index

current_step = steps[st.session_state.demo_step_index]
current_snapshot = primary_data[
    primary_data["step"] == current_step
].copy()

previous_snapshot = None
if st.session_state.demo_step_index > 0:
    previous_step = steps[st.session_state.demo_step_index - 1]
    previous_snapshot = primary_data[
        primary_data["step"] == previous_step
    ].copy()

current_hour = float(current_snapshot["hour"].iloc[0])
stress = int(current_snapshot["stress"].iloc[0])
primary_metrics = snapshot_metrics(current_snapshot)

metric_columns = st.columns(5)
metric_columns[0].metric("Time", format_hour(current_hour))
metric_columns[1].metric(
    "Energy-security status",
    f"{STRESS_ICONS[stress]} {STRESS_LABELS[stress]}",
)
metric_columns[2].metric(
    "Occupied zones",
    f"{primary_metrics['occupied_count']} / 4",
)
metric_columns[3].metric(
    "Relative lighting load",
    f"{primary_metrics['load_percent']:.1f}%",
)
metric_columns[4].metric(
    "Mean office illuminance",
    f"{primary_metrics['mean_lux']:.0f} lux",
)

if view_mode == "Single controller":
    render_office_grid(
        current_snapshot,
        f"{primary_controller} — {scenario}",
    )
else:
    comparison_data = timeline[
        (timeline["scenario"] == scenario)
        & (timeline["controller"] == comparison_controller)
    ].copy()

    comparison_snapshot = comparison_data[
        comparison_data["step"] == current_step
    ].copy()

    left, right = st.columns(2)

    with left:
        render_office_grid(
            current_snapshot,
            f"Primary: {primary_controller}",
        )

    with right:
        render_office_grid(
            comparison_snapshot,
            f"Comparison: {comparison_controller}",
        )

    comparison_metrics = snapshot_metrics(comparison_snapshot)

    difference_columns = st.columns(3)
    difference_columns[0].metric(
        "Relative load difference",
        f"{primary_metrics['load_percent'] - comparison_metrics['load_percent']:+.1f} pp",
        help=(
            "Primary controller minus comparison controller. "
            "Negative values mean the primary controller uses less lighting power."
        ),
    )
    difference_columns[1].metric(
        "Mean lux difference",
        f"{primary_metrics['mean_lux'] - comparison_metrics['mean_lux']:+.0f} lux",
    )
    difference_columns[2].metric(
        "Artificial-light difference",
        f"{primary_metrics['total_artificial'] - comparison_metrics['total_artificial']:+.0f} lux",
    )

chart_left, chart_right = st.columns([1.35, 1])

with chart_left:
    st.plotly_chart(
        create_timeline_figure(
            primary_data,
            current_step,
            f"{primary_controller}: illuminance up to {format_hour(current_hour)}",
        ),
        use_container_width=True,
    )

with chart_right:
    st.plotly_chart(
        create_current_composition_figure(
            current_snapshot,
            "Current daylight and artificial-light contribution",
        ),
        use_container_width=True,
    )

st.subheader("Qualitative observations")

for finding in qualitative_findings(
    current_snapshot,
    previous_snapshot,
):
    st.markdown(f"- {finding}")

with st.expander("View the current zone-level data"):
    display_columns = [
        "zone",
        "occupied",
        "daylight_lux",
        "artificial_lux",
        "total_lux",
        "action",
        "stress",
    ]
    display_data = current_snapshot[display_columns].copy()
    display_data["normalised_power"] = (
        display_data["action"] / 3
    ).round(2)
    display_data["action_label"] = display_data["action"].map(
        ACTION_LABELS
    )
    st.dataframe(
        display_data.round(2),
        use_container_width=True,
        hide_index=True,
    )

st.info(
    "Presentation interpretation: use the office grid to explain whether "
    "the controller turns off vacant zones, harvests daylight, protects "
    "occupied critical areas and curtails decorative lighting during "
    "severe or emergency energy restrictions."
)

if st.session_state.demo_playing:
    if st.session_state.demo_step_index < max_step_index:
        time.sleep(speed)

        next_step = min(
            max_step_index,
            st.session_state.demo_step_index + 1,
        )

        st.session_state["demo_step_index"] = next_step

        st.rerun()

    else:
        st.session_state.demo_playing = False
        st.success("The simulated working day has finished.")