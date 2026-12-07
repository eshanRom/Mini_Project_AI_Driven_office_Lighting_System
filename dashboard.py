from __future__ import annotations

from pathlib import Path
import html

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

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


st.set_page_config(
    page_title="Mauritius Smart-Lighting Monitor",
    page_icon="💡",
    layout="wide",
)


@st.cache_data
def load_data():
    summary = pd.read_csv(RESULTS / "summary_results.csv")
    daily = pd.read_csv(RESULTS / "daily_results.csv")
    training = pd.read_csv(RESULTS / "training_history.csv")
    timeline = pd.read_csv(RESULTS / "sample_timeline.csv")

    percentage_path = RESULTS / "percentage_comparison.csv"
    percentage = (
        pd.read_csv(percentage_path)
        if percentage_path.exists()
        else pd.DataFrame()
    )
    return summary, daily, training, timeline, percentage


def percentage_change(
    baseline: float,
    current: float,
    lower_is_better: bool = True,
) -> float:
    if baseline == 0:
        return 0.0
    if lower_is_better:
        return ((baseline - current) / baseline) * 100
    return ((current - baseline) / baseline) * 100



ZONE_ORDER = [
    "Open-plan workspace",
    "Meeting room",
    "Reception/corridor",
    "Decorative/display",
]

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


def format_hour(decimal_hour: float) -> str:
    hour = int(decimal_hour)
    minute = int(round((decimal_hour - hour) * 60))
    if minute == 60:
        hour += 1
        minute = 0
    return f"{hour:02d}:{minute:02d}"


def zone_colour(total_lux: float, occupied: bool) -> tuple[str, str]:
    if not occupied and total_lux < 120:
        return "#e9eef4", "#284154"
    if total_lux < 150:
        return "#dce5ee", "#284154"
    if total_lux < 300:
        return "#fff2bf", "#5b4600"
    if total_lux < 500:
        return "#ffe08a", "#563f00"
    if total_lux < 700:
        return "#ffc85a", "#493100"
    return "#ffae32", "#3f2700"


def render_zone_grid(snapshot: pd.DataFrame, heading: str) -> None:
    """Render the 2×2 office layout as HTML inside a Streamlit component."""
    ordered = (
        snapshot.set_index("zone")
        .reindex(ZONE_ORDER)
        .reset_index()
    )

    cards = []

    for _, row in ordered.iterrows():
        zone = str(row["zone"])
        occupied = bool(row["occupied"])
        total_lux = float(row["total_lux"])
        daylight_lux = float(row["daylight_lux"])
        artificial_lux = float(row["artificial_lux"])
        action = int(row["action"])
        normalized_power = action / 3 if action > 0 else 0.0
        background, foreground = zone_colour(total_lux, occupied)

        occupancy_label = (
            "🧑‍💻 Occupied"
            if occupied
            else "○ Unoccupied"
        )

        cards.append(
            f"""
            <article class="zone-card"
                style="background:{background};color:{foreground};">
                <div class="zone-title">
                    <span>{ZONE_ICONS.get(zone, "💡")}</span>
                    <span>{html.escape(zone)}</span>
                </div>

                <div class="lux-value">
                    {total_lux:.0f}
                    <span>lux</span>
                </div>

                <div class="status-line">
                    <span>{occupancy_label}</span>
                    <span class="action-badge">
                        {ACTION_LABELS.get(action, action)}
                    </span>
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
                        <strong>{normalized_power:.2f}</strong>
                        <span>Normalised power</span>
                    </div>
                </div>
            </article>
            """
        )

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
                {html.escape(heading)}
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


def qualitative_observations(
    snapshot: pd.DataFrame,
    previous_snapshot: pd.DataFrame | None,
) -> list[str]:
    observations = []

    vacant_lit = snapshot[
        (~snapshot["occupied"]) & (snapshot["action"] > 0)
    ]
    occupied_under_300 = snapshot[
        snapshot["occupied"] & (snapshot["total_lux"] < 300)
    ]
    daylight_harvesting = snapshot[
        snapshot["occupied"]
        & (snapshot["daylight_lux"] >= 250)
        & (snapshot["action"] <= 1)
    ]
    decorative_active = snapshot[
        (snapshot["zone"] == "Decorative/display")
        & (snapshot["stress"] >= 2)
        & (snapshot["action"] > 0)
    ]

    if vacant_lit.empty:
        observations.append(
            "No vacant zone is unnecessarily illuminated at this time step."
        )
    else:
        observations.append(
            "Lighting remains active in vacant zone(s): "
            + ", ".join(vacant_lit["zone"].tolist())
            + "."
        )

    if occupied_under_300.empty:
        observations.append(
            "All occupied zones meet the 300-lux qualitative comfort reference."
        )
    else:
        observations.append(
            "Possible under-lighting appears in occupied zone(s): "
            + ", ".join(occupied_under_300["zone"].tolist())
            + "."
        )

    if not daylight_harvesting.empty:
        observations.append(
            "Daylight harvesting is visible in: "
            + ", ".join(daylight_harvesting["zone"].tolist())
            + "."
        )

    if int(snapshot["stress"].iloc[0]) >= 2:
        if decorative_active.empty:
            observations.append(
                "Decorative/display lighting is successfully curtailed during the restriction."
            )
        else:
            observations.append(
                "Decorative/display lighting remains active during a high-stress restriction."
            )

    if previous_snapshot is not None and not previous_snapshot.empty:
        merged = snapshot[["zone", "action"]].merge(
            previous_snapshot[["zone", "action"]],
            on="zone",
            suffixes=("_current", "_previous"),
        )
        changed = merged[
            merged["action_current"] != merged["action_previous"]
        ]["zone"].tolist()

        if changed:
            observations.append(
                "Lighting actions changed in: "
                + ", ".join(changed)
                + "."
            )
        else:
            observations.append(
                "No lighting action changed from the previous step, indicating stable control."
            )

    return observations


summary, daily, training, timeline, percentage = load_data()

st.title("💡 Crisis-Aware Smart Office Lighting — Mauritius")
st.caption(
    "Interactive monitoring of energy consumption, visual comfort, "
    "switching behaviour, safety compliance and RL training."
)

st.sidebar.header("Dashboard filters")

scenario = st.sidebar.selectbox(
    "Energy scenario",
    options=SCENARIO_ORDER,
    index=SCENARIO_ORDER.index("Severe restriction"),
)

available_controllers = [
    controller
    for controller in CONTROLLER_ORDER
    if controller in summary["controller"].unique()
]

focus_controller = st.sidebar.selectbox(
    "Focus controller",
    options=available_controllers,
    index=(
        available_controllers.index("Crisis-aware hybrid")
        if "Crisis-aware hybrid" in available_controllers
        else 0
    ),
)

comparison_controllers = st.sidebar.multiselect(
    "Controllers shown in charts",
    options=available_controllers,
    default=available_controllers,
)

filtered_summary = summary[
    (summary["scenario"] == scenario)
    & summary["controller"].isin(comparison_controllers)
].copy()

focus_row = summary[
    (summary["scenario"] == scenario)
    & (summary["controller"] == focus_controller)
]

baseline_row = summary[
    (summary["scenario"] == scenario)
    & (summary["controller"] == "Rule-based")
]

if focus_row.empty or baseline_row.empty:
    st.error(
        "The selected focus controller or Rule-based baseline "
        "is missing for this scenario."
    )
    st.stop()

focus_row = focus_row.iloc[0]
baseline_row = baseline_row.iloc[0]

energy_saving = percentage_change(
    baseline_row["energy_kwh_mean"],
    focus_row["energy_kwh_mean"],
    lower_is_better=True,
)
discomfort_reduction = percentage_change(
    baseline_row["discomfort_mean"],
    focus_row["discomfort_mean"],
    lower_is_better=True,
)
switching_reduction = percentage_change(
    baseline_row["switches_mean"],
    focus_row["switches_mean"],
    lower_is_better=True,
)
peak_reduction = percentage_change(
    baseline_row["peak_kw_mean"],
    focus_row["peak_kw_mean"],
    lower_is_better=True,
)

(
    overview_tab,
    percentage_tab,
    daily_tab,
    timeline_tab,
    training_tab,
    qualitative_demo_tab,
    data_tab,
) = st.tabs(
    [
        "Executive overview",
        "Percentage comparison",
        "Daily monitoring",
        "Zone timeline",
        "RL training",
        "🎬 Qualitative demo",
        "Data tables",
    ]
)

with overview_tab:
    st.subheader(f"{focus_controller} under {scenario}")

    metric_columns = st.columns(5)
    metric_columns[0].metric(
        "Mean energy",
        f"{focus_row['energy_kwh_mean']:.3f} kWh",
        f"{energy_saving:+.1f}% vs Rule-based",
    )
    metric_columns[1].metric(
        "Visual discomfort",
        f"{focus_row['discomfort_mean']:.3f}",
        f"{discomfort_reduction:+.1f}% improvement",
    )
    metric_columns[2].metric(
        "Mean switches",
        f"{focus_row['switches_mean']:.1f}",
        f"{switching_reduction:+.1f}% improvement",
    )
    metric_columns[3].metric(
        "Peak demand",
        f"{focus_row['peak_kw_mean']:.3f} kW",
        f"{peak_reduction:+.1f}% reduction",
    )
    metric_columns[4].metric(
        "Critical compliance",
        f"{focus_row['critical_compliance_pct']:.1f}%",
    )

    left, right = st.columns(2)

    with left:
        energy_fig = px.bar(
            filtered_summary,
            x="controller",
            y="energy_kwh_mean",
            color="controller",
            text_auto=".3f",
            category_orders={"controller": CONTROLLER_ORDER},
            title=f"Energy consumption — {scenario}",
            labels={
                "controller": "Controller",
                "energy_kwh_mean": "Mean daily energy (kWh)",
            },
        )
        energy_fig.update_layout(
            template="plotly_white",
            showlegend=False,
        )
        st.plotly_chart(energy_fig, use_container_width=True)

    with right:
        compliance_fig = px.bar(
            filtered_summary,
            x="controller",
            y="critical_compliance_pct",
            color="controller",
            text_auto=".1f",
            category_orders={"controller": CONTROLLER_ORDER},
            title=f"Critical-zone compliance — {scenario}",
            labels={
                "controller": "Controller",
                "critical_compliance_pct": "Compliance (%)",
            },
        )
        compliance_fig.update_layout(
            template="plotly_white",
            showlegend=False,
        )
        compliance_fig.update_yaxes(range=[90, 101])
        st.plotly_chart(compliance_fig, use_container_width=True)

    tradeoff_fig = px.scatter(
        filtered_summary,
        x="energy_kwh_mean",
        y="discomfort_mean",
        size="switches_mean",
        color="controller",
        text="controller",
        title="Energy–comfort trade-off",
        labels={
            "energy_kwh_mean": "Mean daily energy (kWh)",
            "discomfort_mean": "Mean visual discomfort",
            "switches_mean": "Switches",
            "controller": "Controller",
        },
    )
    tradeoff_fig.update_traces(textposition="top center")
    tradeoff_fig.update_layout(template="plotly_white")
    st.plotly_chart(tradeoff_fig, use_container_width=True)

with percentage_tab:
    st.subheader("Percentage improvement relative to Rule-based control")

    if percentage.empty:
        st.warning(
            "percentage_comparison.csv has not been generated. "
            "Run `python main.py` once."
        )
    else:
        percentage_filtered = percentage[
            (percentage["scenario"] == scenario)
            & percentage["controller"].isin(comparison_controllers)
            & (percentage["controller"] != "Rule-based")
        ].copy()

        percentage_fig = px.bar(
            percentage_filtered,
            x="metric",
            y="improvement_pct",
            color="controller",
            barmode="group",
            text_auto=".1f",
            category_orders={"controller": CONTROLLER_ORDER},
            title=f"Performance improvement under {scenario}",
            labels={
                "metric": "Performance metric",
                "improvement_pct": "Improvement (%)",
                "controller": "Controller",
            },
        )
        percentage_fig.add_hline(y=0, line_width=1)
        percentage_fig.update_traces(
            texttemplate="%{y:.1f}%",
            textposition="outside",
        )
        percentage_fig.update_layout(
            template="plotly_white",
            xaxis_tickangle=-20,
        )
        st.plotly_chart(percentage_fig, use_container_width=True)

        st.dataframe(
            percentage_filtered.round(3),
            use_container_width=True,
            hide_index=True,
        )

with daily_tab:
    st.subheader("Daily experiment monitoring")

    daily_selection = daily[
        (daily["scenario"] == scenario)
        & daily["controller"].isin(comparison_controllers)
    ].copy()

    selected_metric = st.selectbox(
        "Daily metric",
        options=[
            "energy_kwh",
            "mean_discomfort",
            "switches",
            "peak_kw",
            "critical_compliance_pct",
            "nonessential_compliance_pct",
        ],
        format_func=lambda value: {
            "energy_kwh": "Energy consumption (kWh)",
            "mean_discomfort": "Mean visual discomfort",
            "switches": "Lighting switches",
            "peak_kw": "Peak demand (kW)",
            "critical_compliance_pct": "Critical-zone compliance (%)",
            "nonessential_compliance_pct": "Non-essential compliance (%)",
        }[value],
    )

    daily_fig = px.line(
        daily_selection,
        x="day",
        y=selected_metric,
        color="controller",
        markers=True,
        category_orders={"controller": CONTROLLER_ORDER},
        title=f"Daily {selected_metric.replace('_', ' ')} — {scenario}",
        labels={
            "day": "Simulated day",
            selected_metric: selected_metric.replace("_", " ").title(),
            "controller": "Controller",
        },
    )
    daily_fig.update_layout(
        template="plotly_white",
        hovermode="x unified",
    )
    st.plotly_chart(daily_fig, use_container_width=True)

with timeline_tab:
    st.subheader("Zone-level lighting timeline")

    timeline_controller = st.selectbox(
        "Timeline controller",
        options=available_controllers,
        index=(
            available_controllers.index(focus_controller)
            if focus_controller in available_controllers
            else 0
        ),
    )
    zone = st.selectbox(
        "Office zone",
        options=timeline["zone"].drop_duplicates().tolist(),
    )

    timeline_selection = timeline[
        (timeline["scenario"] == scenario)
        & (timeline["controller"] == timeline_controller)
        & (timeline["zone"] == zone)
    ].copy()

    timeline_long = timeline_selection.melt(
        id_vars=["hour", "occupied"],
        value_vars=[
            "daylight_lux",
            "artificial_lux",
            "total_lux",
        ],
        var_name="lighting_component",
        value_name="illuminance_lux",
    )

    timeline_long["lighting_component"] = timeline_long[
        "lighting_component"
    ].replace(
        {
            "daylight_lux": "Daylight",
            "artificial_lux": "Artificial light",
            "total_lux": "Total illuminance",
        }
    )

    timeline_fig = px.line(
        timeline_long,
        x="hour",
        y="illuminance_lux",
        color="lighting_component",
        markers=True,
        title=f"{zone} — {timeline_controller} — {scenario}",
        labels={
            "hour": "Time of day",
            "illuminance_lux": "Illuminance (lux)",
            "lighting_component": "Lighting component",
        },
    )
    timeline_fig.update_layout(
        template="plotly_white",
        hovermode="x unified",
    )
    st.plotly_chart(timeline_fig, use_container_width=True)

    action_fig = px.step(
        timeline_selection,
        x="hour",
        y="action",
        title="Selected lighting action over time",
        labels={
            "hour": "Time of day",
            "action": "Action: 0=OFF, 1=DIM, 2=MEDIUM, 3=BRIGHT",
        },
    ) if hasattr(px, "step") else px.line(
        timeline_selection,
        x="hour",
        y="action",
        line_shape="hv",
        markers=True,
        title="Selected lighting action over time",
        labels={
            "hour": "Time of day",
            "action": "Action: 0=OFF, 1=DIM, 2=MEDIUM, 3=BRIGHT",
        },
    )
    action_fig.update_layout(template="plotly_white")
    st.plotly_chart(action_fig, use_container_width=True)

with training_tab:
    st.subheader("Reinforcement-learning training progress")

    training_long = training.melt(
        id_vars="episode",
        var_name="controller",
        value_name="reward",
    )

    smoothing_window = st.slider(
        "Moving-average window",
        min_value=10,
        max_value=250,
        value=100,
        step=10,
    )

    training_long["moving_average_reward"] = (
        training_long
        .groupby("controller", observed=False)["reward"]
        .transform(
            lambda series: series.rolling(
                smoothing_window,
                min_periods=1,
            ).mean()
        )
    )

    training_fig = px.line(
        training_long,
        x="episode",
        y="moving_average_reward",
        color="controller",
        category_orders={"controller": CONTROLLER_ORDER},
        title="RL moving-average reward",
        labels={
            "episode": "Training episode",
            "moving_average_reward": (
                f"{smoothing_window}-episode moving-average reward"
            ),
            "controller": "Controller",
        },
    )
    training_fig.update_layout(
        template="plotly_white",
        hovermode="x unified",
    )
    st.plotly_chart(training_fig, use_container_width=True)


with qualitative_demo_tab:
    st.subheader("Interactive qualitative analysis demo")
    st.caption(
        "Use the controls to inspect the 2×2 office layout and compare "
        "how controllers react to occupancy, daylight and energy-security restrictions."
    )

    demo_col1, demo_col2, demo_col3 = st.columns([1.2, 1.2, 1])

    with demo_col1:
        demo_scenario = st.selectbox(
            "Demo scenario",
            options=SCENARIO_ORDER,
            index=SCENARIO_ORDER.index("Severe restriction"),
            key="demo_scenario",
        )

    with demo_col2:
        demo_controller = st.selectbox(
            "Primary demo controller",
            options=available_controllers,
            index=(
                available_controllers.index("Crisis-aware hybrid")
                if "Crisis-aware hybrid" in available_controllers
                else 0
            ),
            key="demo_controller",
        )

    with demo_col3:
        compare_mode = st.checkbox(
            "Compare with Rule-based",
            value=True,
            key="demo_compare_mode",
        )

    demo_data = timeline[
        (timeline["scenario"] == demo_scenario)
        & (timeline["controller"] == demo_controller)
    ].copy()

    demo_steps = sorted(demo_data["step"].unique().tolist())

    if not demo_steps:
        st.warning("No timeline data are available for the selected combination.")
    else:
        selection_signature = (
            demo_scenario,
            demo_controller,
            compare_mode,
        )

        if st.session_state.get("demo_selection_signature") != selection_signature:
            st.session_state.demo_selection_signature = selection_signature
            st.session_state.demo_step_index = 0

        if "demo_step_index" not in st.session_state:
            st.session_state.demo_step_index = 0

        st.session_state.demo_step_index = max(
            0,
            min(st.session_state.demo_step_index, len(demo_steps) - 1),
        )

        control_cols = st.columns([1, 1, 1, 5])

        with control_cols[0]:
            if st.button("⏮ Previous", key="demo_previous"):
                st.session_state.demo_step_index = max(
                    0,
                    st.session_state.demo_step_index - 1,
                )
                st.rerun()

        with control_cols[1]:
            if st.button("Next ⏭", key="demo_next"):
                st.session_state.demo_step_index = min(
                    len(demo_steps) - 1,
                    st.session_state.demo_step_index + 1,
                )
                st.rerun()

        with control_cols[2]:
            if st.button("↺ Reset", key="demo_reset"):
                st.session_state.demo_step_index = 0
                st.rerun()

        selected_step_index = st.slider(
            "Simulation step",
            min_value=0,
            max_value=len(demo_steps) - 1,
            value=st.session_state.demo_step_index,
            key="demo_step_slider",
        )

        if selected_step_index != st.session_state.demo_step_index:
            st.session_state.demo_step_index = selected_step_index

        current_step = demo_steps[st.session_state.demo_step_index]
        snapshot = demo_data[
            demo_data["step"] == current_step
        ].copy()

        previous_snapshot = None
        if st.session_state.demo_step_index > 0:
            previous_step = demo_steps[
                st.session_state.demo_step_index - 1
            ]
            previous_snapshot = demo_data[
                demo_data["step"] == previous_step
            ].copy()

        current_hour = float(snapshot["hour"].iloc[0])
        stress = int(snapshot["stress"].iloc[0])
        relative_load = (
            snapshot["action"].sum()
            / (3 * len(snapshot))
            * 100
        )

        metric_cols = st.columns(5)
        metric_cols[0].metric("Time", format_hour(current_hour))
        metric_cols[1].metric(
            "Energy-security status",
            STRESS_LABELS.get(stress, str(stress)),
        )
        metric_cols[2].metric(
            "Occupied zones",
            f"{int(snapshot['occupied'].sum())} / 4",
        )
        metric_cols[3].metric(
            "Relative lighting load",
            f"{relative_load:.1f}%",
        )
        metric_cols[4].metric(
            "Mean illuminance",
            f"{snapshot['total_lux'].mean():.0f} lux",
        )

        if compare_mode and "Rule-based" in available_controllers:
            comparison_data = timeline[
                (timeline["scenario"] == demo_scenario)
                & (timeline["controller"] == "Rule-based")
                & (timeline["step"] == current_step)
            ].copy()

            left_demo, right_demo = st.columns(2)

            with left_demo:
                render_zone_grid(
                    snapshot,
                    f"Primary: {demo_controller}",
                )

            with right_demo:
                render_zone_grid(
                    comparison_data,
                    "Comparison: Rule-based",
                )
        else:
            render_zone_grid(
                snapshot,
                f"{demo_controller} — {demo_scenario}",
            )

        history = demo_data[
            demo_data["step"] <= current_step
        ].copy()

        history_fig = px.line(
            history,
            x="hour",
            y="total_lux",
            color="zone",
            line_shape="hv",
            markers=True,
            category_orders={"zone": ZONE_ORDER},
            title="Zone illuminance up to the selected time",
            labels={
                "hour": "Time of day",
                "total_lux": "Total illuminance (lux)",
                "zone": "Office zone",
            },
        )
        history_fig.add_hline(
            y=300,
            line_dash="dot",
            annotation_text="300-lux reference",
        )
        history_fig.update_layout(
            template="plotly_white",
            hovermode="x unified",
        )
        st.plotly_chart(history_fig, use_container_width=True)

        st.markdown("#### Qualitative observations")
        for item in qualitative_observations(
            snapshot,
            previous_snapshot,
        ):
            st.markdown(f"- {item}")

        st.info(
            "Use Previous, Next or the simulation-step slider during the presentation "
            "to demonstrate how lighting decisions change throughout the working day."
        )


with data_tab:
    st.subheader("Experiment data tables")

    table_name = st.selectbox(
        "Select a table",
        options=[
            "Summary results",
            "Daily results",
            "Training history",
            "Sample timeline",
            "Percentage comparison",
        ],
    )

    tables = {
        "Summary results": summary,
        "Daily results": daily,
        "Training history": training,
        "Sample timeline": timeline,
        "Percentage comparison": percentage,
    }

    selected_table = tables[table_name]
    st.dataframe(
        selected_table,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        label=f"Download {table_name} as CSV",
        data=selected_table.to_csv(index=False).encode("utf-8"),
        file_name=table_name.lower().replace(" ", "_") + ".csv",
        mime="text/csv",
    )
