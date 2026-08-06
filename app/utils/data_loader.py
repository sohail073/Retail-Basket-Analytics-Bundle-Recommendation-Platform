import pandas as pd
from pathlib import Path
import sys
import shutil
import uuid

APP_DIR = Path(__file__).resolve().parent.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import data_validator

RUNS_PATH = Path(__file__).parent.parent.parent / "src" / "runs"
MAX_RUN_AGE_HOURS = 0.25
MAX_UPLOAD_SIZE_MB = 8
MAX_UPLOAD_ROWS = 5000


def cleanup_old_runs():
    """Remove stale run folders from the isolated runs workspace."""
    if not RUNS_PATH.exists():
        return

    cutoff = pd.Timestamp.now() - pd.Timedelta(hours=MAX_RUN_AGE_HOURS)
    for run_dir in RUNS_PATH.iterdir():
        if not run_dir.is_dir():
            continue
        modified_at = pd.Timestamp(run_dir.stat().st_mtime, unit="s")
        if modified_at < cutoff:
            shutil.rmtree(run_dir, ignore_errors=True)

def load_user_data(uploaded_file=None, use_demo=False):
    """
    Load and validate user-uploaded data or demo data.

    Parameters
    ----------
    uploaded_file : streamlit.UploadedFile, optional
        Uploaded file from Streamlit
    use_demo : bool
        Whether to use demo data

    Returns
    -------
    tuple
        (pd.DataFrame, dict) - Cleaned transaction data and validation info
    """
    if use_demo:
        df = data_validator.load_demo_data()
        return df, {"success": True, "warnings": [], "errors": []}
    elif uploaded_file is not None:
        df, validation_info = data_validator.validate_and_load_data(uploaded_file)
        return df, validation_info
    else:
        raise ValueError("Either provide uploaded_file or set use_demo=True")

def process_user_data(df_clean):
    """
    Process the cleaned user data through the BasketWise pipeline by calling src/main.py.

    Parameters
    ----------
    df_clean : pd.DataFrame
        Cleaned transaction data

    Returns
    -------
    tuple
        (product_df, bundle_df, job_id) - processed dataframes and run ID
    """
    temp_input_path = None
    run_dir = None
    try:
        cleanup_old_runs()

        # Add src directory to path
        src_path = Path(__file__).parent.parent.parent / "src"
        sys.path.insert(0, str(src_path))

        # Import and run the pipeline
        from main import run_pipeline

        # Create a unique per-run workspace so concurrent users do not
        # overwrite each other's input/output files.
        job_id = uuid.uuid4().hex
        run_dir = RUNS_PATH / job_id
        run_dir.mkdir(parents=True, exist_ok=True)

        # Save the cleaned data to a temporary CSV for the pipeline
        temp_input_path = run_dir / "temp_input.csv"
        df_clean.to_csv(temp_input_path, index=False)

        # Run the pipeline and keep all outputs inside this run directory
        results = run_pipeline(str(temp_input_path), output_dir=str(run_dir))

        return (
            results['product_action_table'],
            results['bundle_action_table'],
            job_id,
        )

    except Exception as e:
        raise RuntimeError(f"Error processing data through pipeline: {str(e)}")
    finally:
        if temp_input_path is not None and temp_input_path.exists():
            temp_input_path.unlink()
