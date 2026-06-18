# Energy-Resilient Smart Office Lighting for Mauritius

## Overview

This project investigates the use of reinforcement learning and hybrid control techniques to improve the energy resilience of office lighting systems during periods of electricity constraint.

A simulated four-zone Mauritian office environment is used to evaluate six lighting-control strategies under four energy conditions:

* Normal Operation
* Conservation Alert
* Severe Restriction
* Emergency Restriction

The proposed Crisis-Aware Hybrid Controller combines Q-learning with rule-based safety constraints, zone-priority management, and awareness of energy-restriction levels to balance energy efficiency, occupant comfort, operational stability, and safety.

For assessment purposes, the recommended entry point is **main.py**. Running this file reproduces all datasets, figures, visualisations and dashboards used in the dissertation.

---

# Controllers Evaluated

The study compares the following controllers:

1. Always-On Controller
2. Rule-Based Occupancy and Daylight Controller
3. Fixed-Curtailment Controller
4. Pure Tabular Q-Learning Controller
5. Standard Hybrid Rule + Q-Learning Controller
6. Crisis-Aware Hybrid Rule + Q-Learning Controller (Proposed Method)

---

# System Requirements

## Software

* Python 3.10 or later

## Required Packages

All required packages are listed in:

```text
requirements.txt
```

Main dependencies include:

* numpy
* pandas
* matplotlib
* plotly
* streamlit
* kaleido

---

# Project Structure

```text
📁 Smart_Lighting_Mauritius_Plotly_Dashboard/
│
├── 🐍 main.py
├── 🐍 dashboard.py
├── 📝 requirements.txt
├── 📘 README.md
│
├── 📁 pages/
│   └── 🐍 2_Qualitative_Demo.py
│
├── 📁 src/
│   ├── 🐍 simulation.py
│   ├── 🐍 make_figures.py
│   ├── 🐍 architecture_diagram.py
│   └── 🐍 plotly_outputs.py
│
├── 📁 results/
├── 📁 figures/
└── 📁 interactive_charts/
```

Some folders may not exist initially and will be created automatically when the experiment is executed.

---

# Installation

## Step 1: Extract the Project

Download and extract the ZIP archive to any folder on your computer.

Example:

```text
Smart_Lighting_Mauritius_Plotly_Dashboard/
```

Open a Command Prompt (Windows) or Terminal (Linux/macOS) and navigate to the extracted project folder.

Example:

```cmd
cd Smart_Lighting_Mauritius_Plotly_Dashboard
```

---

## Step 2: Create a Virtual Environment

```cmd
python -m venv venv
```

---

## Step 3: Activate the Virtual Environment

### Windows

```cmd
venv\Scripts\activate
```

### Linux / macOS

```bash
source venv/bin/activate
```

---

## Step 4: Install Dependencies

```cmd
pip install -r requirements.txt
```

---

# Reproducing the Complete Study

The entire experiment can be reproduced using a single command:

```cmd
python main.py
```

This command automatically:

1. Runs the smart-lighting simulation.
2. Trains the reinforcement-learning agents.
3. Evaluates all six controllers.
4. Generates all datasets used in the dissertation.
5. Recreates the figures.
6. Generates interactive Plotly visualisations.
7. Creates performance-comparison datasets.
8. Opens the standalone Plotly presentation dashboard.
9. Launches the Streamlit dashboard.
10. Opens the Streamlit dashboard in the default web browser.

---

# Expected Console Output

Successful execution should display messages similar to:

```text
1/3 Running smart-lighting experiment...
2/3 Regenerating static Matplotlib figures...
3/3 Generating interactive Plotly charts and percentage comparisons...

Experiment and visualisation generation completed.
Launching Streamlit dashboard...
```

Execution time depends on computer specifications but is typically a few minutes.

---

# Dashboards

The project provides two complementary dashboard interfaces.

## 1. Plotly Presentation Dashboard

The Plotly presentation dashboard is generated automatically and opened after the experiment completes.

Location:
```text
interactive_charts/presentation_dashboard.html
```
This dashboard provides:

* Interactive figures used in the study
* Energy-consumption comparisons
* Energy-saving analysis
* Compliance analysis
* Switching behaviour analysis
* Reinforcement-learning training curves
* Workspace illumination timelines

If the dashboard does not open automatically, it can be opened manually:
```tetxt
start interactive_charts\presentation_dashboard.html
```

## 2. Streamlit Monitoring Dashboard

The Streamlit dashboard is launched automatically after the experiment completes.

If required, it can also be started manually:
```text
streamlit run dashboard.py
```
or
```text
python -m streamlit run dashboard.py
```
The dashboard is available at:
```text
http://localhost:8501
```
The Streamlit dashboard provides:

* Executive KPI summaries
* Controller comparisons
* Energy-consumption analysis
* Comfort metrics
* Switching analysis
* Critical-zone compliance monitoring
* Scenario filtering
* Downloadable result tables
* Interactive visualisations
* Qualitative controller demonstrations
* Qualitative Demonstration

The Streamlit application includes a dedicated Qualitative Demo page located in:
```text
pages/2_Qualitative_Demo.py
```
After launching the Streamlit dashboard, select:
```text
Qualitative Demo
```
from the sidebar.

The demonstration includes:

* Animated simulation playback
* Scenario selection
* Controller selection
* Side-by-side controller comparison
* Four-zone office visualisation
* Occupancy status display
* Daylight contribution
* Artificial-light contribution
* Total illumination levels
* OFF, DIM, MEDIUM and BRIGHT action display
* Lighting power utilisation
* Energy-restriction status
* Timeline visualisations
* Automatically generated observations

This feature complements the quantitative analysis by illustrating how each controller behaves under different operating conditions.

---

# Generated Results

Running `main.py` creates the following datasets:

```text
📁 results/
│
├── 📈 training_history.csv
├── 📈 daily_results.csv
├── 📈 summary_results.csv
├── 📈 sample_timeline.csv
├── ⚙️ experiment_metadata.json
└── 📈 percentage_comparison.csv
```

## File Descriptions

| File                      | Description                                                   |
| ------------------------- | ------------------------------------------------------------- |
| training_history.csv      | Reinforcement-learning training rewards                       |
| daily_results.csv         | Daily controller performance                                  |
| summary_results.csv       | Aggregated experimental results                               |
| sample_timeline.csv       | Example zone-level behaviour                                  |
| experiment_metadata.json  | Experiment settings and configuration                         |
| percentage_comparison.csv | Percentage improvements relative to the Rule-Based Controller |

---

# Generated Figures

The following figures are generated automatically:

```text
📁 figures/
│
├── system_architecture.png
│
└── 📁 plotly/
    ├── 🎨 energy_consumption.png
    ├── 🎨 energy_saving_percentage.png
    ├── 🎨 percentage_performance_comparison.png
    ├── 🎨 critical_zone_compliance.png
    ├── 🎨 switching_behaviour.png
    ├── 🎨 training_progress.png
    └── 🎨 workspace_timeline.png
```

PNG exports require Kaleido to be installed successfully.

---

# Generated HTML Visualisations

The project also creates standalone Plotly visualisations:

```text
📁 interactive_charts/
│
├── 🌐 presentation_dashboard.html
├── 🌐 energy_consumption.html
├── 🌐 energy_saving_percentage.html
├── 🌐 percentage_performance_comparison.html
├── 🌐 critical_zone_compliance.html
├── 🌐 switching_behaviour.html
├── 🌐 training_progress.html
└── 🌐 workspace_timeline.html
```

These files are supplementary outputs and may be opened independently in any modern web browser.

---

# Experimental Configuration

The default experiment uses:

| Parameter                    | Value                   |
| ---------------------------- | ----------------------- |
| Random seed                  | 42                      |
| Training episodes            | 1,500                   |
| Evaluation days per scenario | 80                      |
| Time step                    | 15 minutes              |
| Operating hours              | 08:00-18:00             |
| Number of zones              | 4                       |
| Energy scenarios             | 4                       |
| Lighting actions             | 0, 200, 400 and 600 lux |

The same occupancy, daylight and scenario profiles are reused across controllers to ensure fair comparison.

---

# Evaluation Metrics

Controllers are assessed using:

* Daily lighting energy consumption (kWh)
* Energy saving relative to Rule-Based control (%)
* Peak-demand reduction (%)
* Visual discomfort
* Switching frequency
* Critical-zone compliance (%)
* Non-essential lighting compliance (%)

These metrics provide a balanced assessment of energy efficiency, occupant comfort, operational stability and safety.

---

# Quick Reproduction Summary

After extracting the ZIP archive:

```cmd
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

These commands reproduce all datasets, figures, visualisations and dashboards reported in the dissertation.

---

# Reproducibility

The experiment uses:

* Fixed random seed (42)
* Common office profiles across controllers
* Identical evaluation conditions

These design choices ensure that results are reproducible and that controller comparisons remain fair.

All figures, tables and performance measures reported in the dissertation can be regenerated directly from the supplied source code.

---

# Important Limitation

The energy-restriction levels used in this study are research scenarios developed for simulation purposes and do not represent official electricity-supply classifications.

Similarly, the illuminance targets, office configuration and operating assumptions are simulation-based and should be validated against applicable workplace lighting and safety standards before deployment in a real building.

---

# Authors

**Mungralee Syed Hossen**

**Eshan Romjon**

MSc Artificial Intelligence with Machine Learning

University of Technology, Mauritius

2026
