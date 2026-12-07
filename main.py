from pathlib import Path
import runpy

from src.simulation import run_experiment
from src.plotly_outputs import generate_plotly_outputs


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent
    results_dir = project_root / "results"

    print("1/3 Running smart-lighting experiment...")
    run_experiment(results_dir)

    print("2/3 Regenerating static Matplotlib figures...")
    runpy.run_path(
        str(project_root / "src" / "make_figures.py"),
        run_name="__main__",
    )

    print("3/3 Generating interactive Plotly charts and percentage comparisons...")
    dashboard_path = generate_plotly_outputs(
        project_root=project_root,
        auto_open=True,
    )

    print("\nExperiment and visualisation generation completed.")
    import subprocess
    import sys
    import time
    import webbrowser
    
    print("\nLaunching Streamlit dashboard...")
    
    subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(project_root / "dashboard.py"),
        ]
    )
    
    time.sleep(5)
    
    webbrowser.open("http://localhost:8501")
    print(f"Interactive presentation dashboard: {dashboard_path}")
    print(
        "Live monitoring dashboard command:\n"
        f'  streamlit run "{project_root / "dashboard.py"}"'
    )
