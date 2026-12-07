from __future__ import annotations

import webbrowser
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio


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

BASELINE_CONTROLLER = "Rule-based"


def _ordered(dataframe: pd.DataFrame) -> pd.DataFrame:
    result = dataframe.copy()
    if "controller" in result.columns:
        result["controller"] = pd.Categorical(
            result["controller"],
            categories=CONTROLLER_ORDER,
            ordered=True,
        )
    if "scenario" in result.columns:
        result["scenario"] = pd.Categorical(
            result["scenario"],
            categories=SCENARIO_ORDER,
            ordered=True,
        )
    sort_columns = [
        column
        for column in ["scenario", "controller"]
        if column in result.columns
    ]
    if sort_columns:
        result = result.sort_values(sort_columns)
    return result


def _presentation_layout(figure, title: str, y_title: str | None = None):
    figure.update_layout(
        template="plotly_white",
        title={
            "text": title,
            "x": 0.5,
            "xanchor": "center",
        },
        font={"size": 14},
        legend_title_text="Controller",
        hovermode="x unified",
        margin={"l": 70, "r": 30, "t": 90, "b": 80},
    )
    if y_title:
        figure.update_yaxes(title_text=y_title)
    figure.update_xaxes(title_text="Energy scenario")
    return figure


def _save_figure(
    figure,
    interactive_dir: Path,
    static_dir: Path,
    filename: str,
) -> Path:
    interactive_dir.mkdir(parents=True, exist_ok=True)
    static_dir.mkdir(parents=True, exist_ok=True)

    html_path = interactive_dir / f"{filename}.html"
    figure.write_html(
        str(html_path),
        include_plotlyjs=True,
        full_html=True,
        auto_open=False,
    )

    try:
        figure.write_image(
            str(static_dir / f"{filename}.png"),
            width=1500,
            height=850,
            scale=2,
        )
    except Exception as exc:
        print(
            f"[Notice] PNG export skipped for {filename}. "
            f"Interactive HTML was still created. Details: {exc}"
        )

    print(f"[Created] {html_path}")
    return html_path


def _calculate_percentage_comparisons(
    summary: pd.DataFrame,
) -> pd.DataFrame:
    """
    Calculate percentage changes relative to the Rule-based controller.

    Positive percentages always mean improvement:
    - lower energy, discomfort, switches and peak demand are improvements;
    - higher compliance is an improvement.
    """
    metric_specs = {
        "Energy saving": ("energy_kwh_mean", "lower"),
        "Discomfort reduction": ("discomfort_mean", "lower"),
        "Switching reduction": ("switches_mean", "lower"),
        "Peak-demand reduction": ("peak_kw_mean", "lower"),
        "Critical-zone compliance improvement": (
            "critical_compliance_pct",
            "higher",
        ),
    }

    rows = []

    for scenario, group in summary.groupby(
        "scenario",
        observed=False,
        dropna=False,
    ):
        baseline_rows = group[group["controller"] == BASELINE_CONTROLLER]

        if baseline_rows.empty:
            continue

        baseline = baseline_rows.iloc[0]

        for metric_name, (column, direction) in metric_specs.items():
            if column not in group.columns:
                continue

            baseline_value = pd.to_numeric(
                pd.Series([baseline[column]]),
                errors="coerce",
            ).iloc[0]

            if pd.isna(baseline_value) or baseline_value == 0:
                continue

            for _, row in group.iterrows():
                controller_value = pd.to_numeric(
                    pd.Series([row[column]]),
                    errors="coerce",
                ).iloc[0]

                if pd.isna(controller_value):
                    continue

                if direction == "lower":
                    improvement = (
                        (baseline_value - controller_value)
                        / baseline_value
                    ) * 100
                else:
                    improvement = (
                        (controller_value - baseline_value)
                        / baseline_value
                    ) * 100

                rows.append(
                    {
                        "scenario": str(scenario),
                        "controller": str(row["controller"]),
                        "metric": metric_name,
                        "baseline_controller": BASELINE_CONTROLLER,
                        "baseline_value": baseline_value,
                        "controller_value": controller_value,
                        "improvement_pct": improvement,
                    }
                )

    return pd.DataFrame(rows)


def _create_html_dashboard(
    figures: list[tuple[str, go.Figure]],
    output_path: Path,
) -> Path:
    cards = []

    for title, figure in figures:
        fragment = pio.to_html(
            figure,
            include_plotlyjs=False,
            full_html=False,
            config={
                "displaylogo": False,
                "responsive": True,
                "toImageButtonOptions": {
                    "format": "png",
                    "filename": title.lower().replace(" ", "_"),
                    "scale": 2,
                },
            },
        )
        cards.append(
            f"""
            <section class="card">
                <h2>{title}</h2>
                {fragment}
            </section>
            """
        )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Mauritius Smart-Lighting Results Dashboard</title>
    <script src="https://cdn.plot.ly/plotly-3.0.1.min.js"></script>
    <style>
        body {{
            margin: 0;
            padding: 0;
            font-family: Arial, Helvetica, sans-serif;
            background: #f4f7fb;
            color: #18324a;
        }}
        header {{
            padding: 28px 40px;
            background: linear-gradient(120deg, #0b4f6c, #4b3f8f);
            color: white;
        }}
        header h1 {{
            margin: 0 0 8px 0;
            font-size: 30px;
        }}
        header p {{
            margin: 0;
            opacity: 0.92;
        }}
        main {{
            display: flex;
            flex-direction: column;
            gap: 24px;
            padding: 24px;
            max-width: 1600px;
            margin: 0 auto;
        }}

        .card {{
            background: white;
            border-radius: 16px;
            padding: 16px;
            width: 100%;
            box-shadow: 0 8px 28px rgba(25, 54, 82, 0.10);
        }}
        .card h2 {{
            margin: 4px 8px 6px 8px;
            font-size: 18px;
        }}
        footer {{
            padding: 18px 30px 30px 30px;
            text-align: center;
            color: #5d7185;
        }}
    </style>
</head>
<body>
    <header>
        <h1>Crisis-Aware Smart Office Lighting — Mauritius</h1>
        <p>
            Interactive experiment results covering energy, comfort,
            switching, safety compliance and reinforcement-learning performance.
        </p>
    </header>
    <main>
        {''.join(cards)}
    </main>
    <footer>
        Generated automatically from summary_results.csv,
        training_history.csv and sample_timeline.csv.
    </footer>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")
    return output_path


def generate_plotly_outputs(
    project_root: Path,
    auto_open: bool = False,
) -> Path:
    results_dir = project_root / "results"
    interactive_dir = project_root / "interactive_charts"
    static_dir = project_root / "figures" / "plotly"

    summary = _ordered(
        pd.read_csv(results_dir / "summary_results.csv")
    )
    training = pd.read_csv(results_dir / "training_history.csv")
    timeline = pd.read_csv(results_dir / "sample_timeline.csv")

    comparison = _calculate_percentage_comparisons(summary)
    comparison.to_csv(
        results_dir / "percentage_comparison.csv",
        index=False,
    )

    figures: list[tuple[str, go.Figure]] = []

    # 1. Energy consumption
    energy_figure = px.bar(
        summary[summary["controller"].isin(CONTROLLER_ORDER[1:])],
        x="scenario",
        y="energy_kwh_mean",
        color="controller",
        barmode="group",
        text_auto=".3f",
        category_orders={
            "scenario": SCENARIO_ORDER,
            "controller": CONTROLLER_ORDER,
        },
        labels={
            "scenario": "Energy scenario",
            "energy_kwh_mean": "Mean daily lighting energy (kWh)",
            "controller": "Controller",
        },
    )
    _presentation_layout(
        energy_figure,
        "Lighting Energy Consumption by Controller and Scenario",
        "Mean daily lighting energy (kWh)",
    )
    energy_figure.update_traces(
        textposition="outside",
        cliponaxis=False,
    )
    _save_figure(
        energy_figure,
        interactive_dir,
        static_dir,
        "energy_consumption",
    )
    figures.append(("Energy Consumption", energy_figure))

    # 2. Energy saving percentage
    energy_saving = summary[
        summary["controller"].isin(
            ["Fixed curtailment", "Standard hybrid", "Crisis-aware hybrid"]
        )
    ].copy()

    energy_saving_figure = px.bar(
        energy_saving,
        x="scenario",
        y="energy_saving_vs_rule_pct",
        color="controller",
        barmode="group",
        text_auto=".1f",
        category_orders={
            "scenario": SCENARIO_ORDER,
            "controller": CONTROLLER_ORDER,
        },
        labels={
            "scenario": "Energy scenario",
            "energy_saving_vs_rule_pct": (
                "Energy saving relative to Rule-based (%)"
            ),
            "controller": "Controller",
        },
    )
    _presentation_layout(
        energy_saving_figure,
        "Percentage Energy Saving Relative to the Rule-Based Baseline",
        "Energy saving (%)",
    )
    energy_saving_figure.add_hline(y=0, line_width=1)
    energy_saving_figure.update_traces(
        texttemplate="%{y:.1f}%",
        textposition="outside",
        cliponaxis=False,
    )
    _save_figure(
        energy_saving_figure,
        interactive_dir,
        static_dir,
        "energy_saving_percentage",
    )
    figures.append(("Energy-Saving Percentage", energy_saving_figure))

    # 3. Percentage comparison across multiple performance metrics
    comparison_plot = comparison[
        comparison["controller"].isin(
            ["Fixed curtailment", "Pure Q-learning",
             "Standard hybrid", "Crisis-aware hybrid"]
        )
    ].copy()

    percentage_figure = px.bar(
        comparison_plot,
        x="controller",
        y="improvement_pct",
        color="scenario",
        facet_col="metric",
        facet_col_wrap=2,
        barmode="group",
        text_auto=".1f",
        category_orders={
            "scenario": SCENARIO_ORDER,
            "controller": CONTROLLER_ORDER,
        },
        labels={
            "controller": "Controller",
            "improvement_pct": "Improvement relative to Rule-based (%)",
            "scenario": "Energy scenario",
            "metric": "Metric",
        },
        height=1050,
    )
    percentage_figure.update_layout(
        template="plotly_white",
        title={
            "text": "Percentage Performance Improvement Relative to Rule-Based Control",
            "x": 0.5,
            "xanchor": "center",
        },
        legend_title_text="Energy scenario",
        margin={"l": 70, "r": 30, "t": 100, "b": 100},
    )
    percentage_figure.update_yaxes(matches=None)
    percentage_figure.update_traces(
        texttemplate="%{y:.1f}%",
        textposition="outside",
        cliponaxis=False,
    )
    percentage_figure.for_each_annotation(
        lambda annotation: annotation.update(
            text=annotation.text.split("=")[-1]
        )
    )
    _save_figure(
        percentage_figure,
        interactive_dir,
        static_dir,
        "percentage_performance_comparison",
    )
    figures.append(("Percentage Performance Comparison", percentage_figure))

    # 4. Critical-zone compliance
    critical_figure = px.bar(
        summary[
            summary["scenario"].isin(
                ["Severe restriction", "Emergency restriction"]
            )
            & summary["controller"].isin(CONTROLLER_ORDER[1:])
        ],
        x="scenario",
        y="critical_compliance_pct",
        color="controller",
        barmode="group",
        text_auto=".1f",
        category_orders={
            "scenario": SCENARIO_ORDER,
            "controller": CONTROLLER_ORDER,
        },
        labels={
            "scenario": "Energy scenario",
            "critical_compliance_pct": "Critical-zone compliance (%)",
            "controller": "Controller",
        },
    )
    _presentation_layout(
        critical_figure,
        "Critical-Zone Lighting Compliance",
        "Critical-zone compliance (%)",
    )
    critical_figure.update_yaxes(range=[90, 101])
    critical_figure.update_traces(
        texttemplate="%{y:.1f}%",
        textposition="outside",
        cliponaxis=False,
    )
    _save_figure(
        critical_figure,
        interactive_dir,
        static_dir,
        "critical_zone_compliance",
    )
    figures.append(("Critical-Zone Compliance", critical_figure))

    # 5. Switching behaviour
    switching_figure = px.bar(
        summary[summary["controller"].isin(CONTROLLER_ORDER[1:])],
        x="scenario",
        y="switches_mean",
        color="controller",
        barmode="group",
        text_auto=".1f",
        category_orders={
            "scenario": SCENARIO_ORDER,
            "controller": CONTROLLER_ORDER,
        },
        labels={
            "scenario": "Energy scenario",
            "switches_mean": "Mean switches per simulated day",
            "controller": "Controller",
        },
    )
    _presentation_layout(
        switching_figure,
        "Lighting Switching Behaviour",
        "Mean switches per simulated day",
    )
    switching_figure.update_traces(
        textposition="outside",
        cliponaxis=False,
    )
    _save_figure(
        switching_figure,
        interactive_dir,
        static_dir,
        "switching_behaviour",
    )
    figures.append(("Switching Behaviour", switching_figure))

    # 6. Training history with 100-episode moving average
    training_long = training.melt(
        id_vars="episode",
        var_name="controller",
        value_name="reward",
    )
    training_long["moving_average_reward"] = (
        training_long
        .groupby("controller", observed=False)["reward"]
        .transform(
            lambda series: series.rolling(
                100,
                min_periods=1,
            ).mean()
        )
    )
    training_figure = px.line(
        training_long,
        x="episode",
        y="moving_average_reward",
        color="controller",
        category_orders={"controller": CONTROLLER_ORDER},
        labels={
            "episode": "Training episode",
            "moving_average_reward": "100-episode moving-average reward",
            "controller": "Controller",
        },
    )
    training_figure.update_layout(
        template="plotly_white",
        title={
            "text": "Reinforcement-Learning Training Progress",
            "x": 0.5,
            "xanchor": "center",
        },
        legend_title_text="Controller",
        hovermode="x unified",
    )
    _save_figure(
        training_figure,
        interactive_dir,
        static_dir,
        "training_progress",
    )
    figures.append(("RL Training Progress", training_figure))

    # 7. Workspace timeline
    timeline_selection = timeline[
        (timeline["scenario"] == "Emergency restriction")
        & (timeline["zone"] == "Open-plan workspace")
        & timeline["controller"].isin(
            ["Rule-based", "Fixed curtailment", "Crisis-aware hybrid"]
        )
    ].copy()

    timeline_figure = px.line(
        timeline_selection,
        x="hour",
        y="total_lux",
        color="controller",
        line_shape="hv",
        markers=True,
        category_orders={"controller": CONTROLLER_ORDER},
        labels={
            "hour": "Time of day",
            "total_lux": "Total illuminance (lux)",
            "controller": "Controller",
        },
    )

    daylight_reference = timeline_selection[
        timeline_selection["controller"] == "Rule-based"
    ]
    timeline_figure.add_scatter(
        x=daylight_reference["hour"],
        y=daylight_reference["daylight_lux"],
        mode="lines",
        line={"dash": "dash"},
        name="Daylight",
    )
    timeline_figure.update_layout(
        template="plotly_white",
        title={
            "text": "Emergency-Scenario Workspace Illuminance",
            "x": 0.5,
            "xanchor": "center",
        },
        hovermode="x unified",
        xaxis_title="Time of day",
        yaxis_title="Illuminance (lux)",
    )
    _save_figure(
        timeline_figure,
        interactive_dir,
        static_dir,
        "workspace_timeline",
    )
    figures.append(("Workspace Timeline", timeline_figure))

    dashboard_path = _create_html_dashboard(
        figures,
        interactive_dir / "presentation_dashboard.html",
    )

    if auto_open:
        try:
            import os
    
            print(f"[Opening] {dashboard_path}")
            os.startfile(dashboard_path)
    
        except Exception as exc:
            print(
                f"[Notice] Dashboard was created but not auto-opened: {exc}"
            )

    return dashboard_path
