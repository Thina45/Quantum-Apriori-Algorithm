# quantum_runner.py (improved)
import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
import os
import shutil
import pandas as pd
import traceback
import time
import uuid

def run_quantum_notebook(notebook_path, uploaded_csv_path, timeout=3600):
    """
    Execute the notebook (notebook_path) after copying uploaded_csv_path into the notebook dir.
    Returns (df_results, diagnostics)
      - df_results: pandas.DataFrame or None if quantum_results.csv not found
      - diagnostics: dict with logs, executed_notebook_path, results_path, error (if any)
    """
    diagnostics = {
        "notebook_path": notebook_path,
        "uploaded_csv_path": uploaded_csv_path,
        "copied_dataset_path": None,
        "executed_notebook_path": None,
        "results_path": None,
        "error": None,
        "elapsed_seconds": None
    }

    notebook_dir = os.path.dirname(os.path.abspath(notebook_path)) or "."
    # create unique temp dataset filename to avoid concurrency clobbering
    unique_suffix = uuid.uuid4().hex[:8]
    dest_csv = os.path.join(notebook_dir, f"temp_dataset_{unique_suffix}.csv")
    try:
        shutil.copyfile(uploaded_csv_path, dest_csv)
        diagnostics["copied_dataset_path"] = dest_csv
        # Export env var so notebook can pick it if coded to use it
        os.environ["NOTEBOOK_INPUT_PATH"] = dest_csv

        # Read notebook
        with open(notebook_path, 'r', encoding='utf-8') as f:
            nb = nbformat.read(f, as_version=4)

        # Execute in notebook directory (so relative writes are predictable)
        ep = ExecutePreprocessor(timeout=3600, kernel_name='Thina_Qiskit')  # use default/current kernel if None
        t0 = time.time()
        try:
            ep.preprocess(nb, {'metadata': {'path': notebook_dir}})
        except Exception as run_exc:
            # Save executed notebook for inspection (with outputs/traceback)
            executed_nb_path = os.path.join(notebook_dir, f"executed_{os.path.basename(notebook_path)}")
            with open(executed_nb_path, 'w', encoding='utf-8') as f:
                nbformat.write(nb, f)
            diagnostics["executed_notebook_path"] = executed_nb_path
            diagnostics["error"] = traceback.format_exc()
            diagnostics["elapsed_seconds"] = time.time() - t0
            return None, diagnostics

        diagnostics["elapsed_seconds"] = time.time() - t0
        # Save executed notebook copy for logs
        executed_nb_path = os.path.join(notebook_dir, f"executed_{os.path.basename(notebook_path)}")
        with open(executed_nb_path, 'w', encoding='utf-8') as f:
            nbformat.write(nb, f)
        diagnostics["executed_notebook_path"] = executed_nb_path

        # Look for results in notebook_dir
        results_path = os.path.join(notebook_dir, "quantum_results.csv")
        if os.path.exists(results_path):
            diagnostics["results_path"] = results_path
            df = pd.read_csv(results_path)
            return df, diagnostics
        else:
            # Not found — include listing of notebook_dir for debugging
            diagnostics["error"] = f"quantum_results.csv not found in {notebook_dir}. Files present: {os.listdir(notebook_dir)}"
            return None, diagnostics

    except Exception:
        diagnostics["error"] = traceback.format_exc()
        return None, diagnostics
