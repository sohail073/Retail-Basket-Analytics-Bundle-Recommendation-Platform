from pathlib import Path
import sys

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
from utils.data_loader import (
    load_user_data,
    process_user_data,
    MAX_UPLOAD_SIZE_MB,
    MAX_UPLOAD_ROWS,
)
from utils.job_manager import clear_job, get_job_state, submit_job
from data_validator import DataValidationError
from components.bundle_explorer import render_bundle_explorer
from components.store_snapshot import render_store_snapshot
from components.product_explorer import render_product_explorer
from components.hidden_oppurtunity import render_hidden_opportunity
import time

# Must be the first Streamlit command
st.set_page_config(page_title="BasketWise", page_icon="🧺", layout="wide", initial_sidebar_state="collapsed")

# Inject Premium SaaS CSS with Top-Space Fix
st.markdown("""
    <style>
    :root {
        --primary: #F1F5F9;
        --accent: #E2E8F0;
        --bg: #F8FAFC;
        --card-bg: #FFFFFF;
        --text: #0F172A;
        --text-muted: #475569;
        --border: #E2E8F0;
        --surface-2: #FFFFFF;
        --chip: rgba(203, 213, 225, 0.16);
    }

    /* 1. FIX: Remove top padding and shift content up */
    .block-container {
        padding-top: 0rem !important;
        padding-bottom: 2rem !important;
        padding-left: 1.25rem !important;
        padding-right: 1.25rem !important;
        margin-top: 0px;
        max-width: 100% !important;
        width: 100% !important;
    }

    @media (min-width: 1200px) {
        .block-container {
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }
    }

    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
        }
    }

    /* Hide default Streamlit elements */
    #MainMenu {display: none !important;}
    footer {display: none !important;}
    header {display: none !important;}
    [data-testid="stHeader"] {display: none !important;}
    [data-testid="stToolbar"] {display: none !important;}

    /* App Background */
    .stApp {
        background-color: #F8FAFC;
    }

    /* Premium Metric Cards */
    div[data-testid="metric-container"] {
        background: var(--card-bg);
        border: 1px solid var(--border);
        padding: 20px;
        border-radius: 14px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
    }
    div[data-testid="metric-container"] label,
    div[data-testid="metric-container"] p,
    div[data-testid="metric-container"] span,
    div[data-testid="metric-container"] [data-testid="stMetricLabel"],
    div[data-testid="metric-container"] [data-testid="stMetricValue"],
    div[data-testid="metric-container"] [data-testid="stMetricDelta"] {
        color: #0F172A !important;
    }
    div[data-testid="metric-container"] [data-testid="stMetricLabel"] {
        font-weight: 600 !important;
    }
    div[data-testid="metric-container"] [data-testid="stMetricValue"] {
        font-weight: 700 !important;
    }

    /* Typography */
    h1, h2, h3 { color: var(--text); font-family: 'Inter', sans-serif; font-weight: 600; margin-top: 0px !important; }
    p, span, label { color: var(--text-muted); }

    /* Tabs Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
        background: transparent;
        border: none;
        padding: 0;
        border-radius: 0;
        box-shadow: none;
        border-bottom: 1px solid #E2E8F0;
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--text-muted);
        background: transparent;
        border-radius: 0;
        border: none;
        padding: 12px 0;
        border-bottom: 3px solid transparent;
    }
    .stTabs [aria-selected="true"] {
        color: var(--text) !important;
        background: transparent !important;
        border-bottom: 3px solid #E67E22 !important;
    }

    /* Button styling */
    div[data-testid="stButton"] button {
        background: #0F172A !important;
        color: #FFFFFF !important;
        border: 1px solid #0F172A !important;
        border-radius: 999px !important;
        padding: 12px 24px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
        margin-top: 20px !important;
        box-shadow: 0 8px 20px rgba(15, 23, 42, 0.12) !important;
    }
    div[data-testid="stButton"] button *,
    div[data-testid="stButton"] button p,
    div[data-testid="stButton"] button span {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    div[data-testid="stButton"] button:hover {
        transform: translateY(-1px) !important;
        background: #1E293B !important;
        border-color: #1E293B !important;
        box-shadow: 0 10px 24px rgba(15, 23, 42, 0.16) !important;
    }

    /* Upload page */
    .stMarkdown p,
    .stMarkdown li,
    .stMarkdown h1,
    .stMarkdown h2,
    .stMarkdown h3,
    .stMarkdown span,
    .stFileUploader label,
    [data-testid="stFileUploaderDropzoneInstructions"] span,
    [data-testid="stFileUploaderDropzoneInstructions"] p {
        color: var(--text-muted) !important;
    }

    /* File uploader drop zone */
    [data-testid="stFileUploaderDropzone"] {
        background: var(--surface-2) !important;
        border: 1.5px dashed #CBD5E1 !important;
        border-radius: 14px !important;
    }

    /* Hide Streamlit's built-in upload size line to avoid mixed limit messaging */
    [data-testid="stFileUploaderDropzoneInstructions"] {
        display: none !important;
    }

    /* Browse files button */
    [data-testid="baseButton-secondary"],
    [data-testid="stFileUploaderDropzone"] button {
        background: #F8FAFC !important;
        color: var(--text) !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 999px !important;
        font-weight: 600 !important;
        margin-top: 0 !important;
    }
    [data-testid="baseButton-secondary"]:hover,
    [data-testid="stFileUploaderDropzone"] button:hover {
        background: #E2E8F0 !important;
        color: var(--text) !important;
    }
    [data-testid="baseButton-secondary"] *,
    [data-testid="stFileUploaderDropzone"] button * {
        color: #0F172A !important;
        fill: #0F172A !important;
    }

    /* Dataframe shell */
    [data-testid="stDataFrame"] {
        background: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 14px;
        overflow: hidden;
    }

    /* Info cards */
    .info-card {
        background: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 1.2rem 1.4rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
    }
    .info-card h4 {
        color: var(--text) !important;
        font-size: 0.78rem;
        font-weight: 700;
        margin: 0 0 0.5rem 0;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        border-bottom: 1px solid #E2E8F0;
        padding-bottom: 0.4rem;
    }
    .info-card ul { margin: 0.4rem 0 0 0; padding-left: 1rem; }
    .info-card li { color: var(--text-muted) !important; font-size: 0.86rem; line-height: 1.75; }
    .info-card li small { color: var(--text-muted) !important; opacity: 0.9; }
    .badge { font-size: 0.68rem; padding: 1px 8px; border-radius: 999px; font-weight: 600; margin-left: 5px; vertical-align: middle; }
    .badge-req { background: #DBEAFE; color: #1E40AF !important; }
    .badge-opt { background: #D1FAE5; color: #065F46 !important; }
    .badge-fmt { background: #FEF3C7; color: #92400E !important; }
    .panel-title { color: var(--text) !important; font-size: 1rem; font-weight: 700; margin-bottom: 0.75rem; display: block; }
    .app-shell-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
        padding: 0.1rem 0 0.6rem 0;
        margin-bottom: 0.6rem;
        border-bottom: 1px solid #E2E8F0;
    }
    .app-shell-brand {
        display: flex;
        flex-direction: column;
        gap: 0.2rem;
    }
    .app-shell-logo {
        font-size: 1.6rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1;
    }
    .app-shell-tagline {
        color: #64748B !important;
        font-size: 0.95rem;
    }
    .app-shell-header-actions {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }
    .app-shell-action {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 0.8rem 1.25rem;
        border-radius: 999px;
        background: #0F172A;
        color: #FFFFFF !important;
        text-decoration: none;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    .app-shell-action:hover {
        background: #1E293B;
    }
    .dashboard-intro {
        margin-bottom: 1.1rem;
    }
    .dashboard-title {
        color: #0F172A !important;
        font-size: 1.9rem;
        font-weight: 700;
        margin: 0 0 0.35rem 0 !important;
    }
    .dashboard-subtitle {
        color: #64748B !important;
        font-size: 1rem;
        margin: 0 !important;
    }
    .custom-service-card {
        margin: 1.4rem auto 0 auto;
        max-width: 560px;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 18px;
        padding: 1.4rem 1.5rem;
        text-align: center;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
    }
    .custom-service-card h4 {
        color: #0F172A !important;
        font-size: 1.1rem;
        font-weight: 700;
        margin: 0 0 0.5rem 0;
    }
    .custom-service-card p {
        color: #475569 !important;
        margin: 0 auto 1rem auto;
        max-width: 460px;
        line-height: 1.65;
    }
    .custom-service-link {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 0.8rem 1.3rem;
        border-radius: 999px;
        background: #0F172A;
        color: #FFFFFF !important;
        text-decoration: none;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    .custom-service-link:hover {
        background: #1E293B;
    }
    div[role="dialog"] > div {
        background: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
    }
    div[role="dialog"] h1,
    div[role="dialog"] h2,
    div[role="dialog"] h3,
    div[role="dialog"] [data-testid="stDialogHeader"] *,
    div[role="dialog"] [aria-label="dialog"] * {
        color: #0F172A !important;
    }
    div[role="dialog"] button[kind="header"],
    div[role="dialog"] button[kind="header"] * {
        color: #0F172A !important;
        fill: #0F172A !important;
    }
    div[role="dialog"] div[data-testid="stButton"] button {
        background: #0F172A !important;
        color: #FFFFFF !important;
        border: 1px solid #0F172A !important;
        box-shadow: 0 8px 20px rgba(15, 23, 42, 0.12) !important;
    }
    div[role="dialog"] div[data-testid="stButton"] button *,
    div[role="dialog"] div[data-testid="stButton"] button p,
    div[role="dialog"] div[data-testid="stButton"] button span {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    div[role="dialog"] div[data-testid="stButton"] button:hover {
        background: #1E293B !important;
        border-color: #1E293B !important;
    }
    .stDialog [data-testid="stDialog"] {
        background: #FFFFFF !important;
    }
    .stDialog [data-testid="stDialog"] *,
    div[role="dialog"] *,
    div[role="dialog"] p,
    div[role="dialog"] li,
    div[role="dialog"] span,
    div[role="dialog"] strong,
    div[role="dialog"] em {
        color: #0F172A !important;
    }
    .stDialog [data-testid="stDialog"] [data-testid="stDialogHeader"],
    div[role="dialog"] [data-testid="stDialogHeader"] {
        background: #0F172A !important;
        border-bottom: 1px solid #1E293B !important;
    }
    .stDialog [data-testid="stDialog"] [data-testid="stDialogHeader"] *,
    div[role="dialog"] [data-testid="stDialogHeader"] *,
    div[role="dialog"] h1,
    div[role="dialog"] h2 {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    div[role="dialog"] button[aria-label="Close"] {
        color: #FFFFFF !important;
    }
    div[role="dialog"] button *,
    div[role="dialog"] button p,
    div[role="dialog"] button span {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    
    /* Input fields */
    input, textarea {
        border-color: #CBD5E1 !important;
        border-radius: 8px !important;
    }
    input:focus, textarea:focus {
        border-color: #CBD5E1 !important;
        box-shadow: 0 0 0 3px rgba(203, 213, 225, 0.1) !important;
    }
    </style>
""", unsafe_allow_html=True)


def render_app_header(title="BasketWise", subtitle="Retail Intelligence for smarter product and bundle decisions"):
    """Render a shared header across upload, processing, and dashboard views."""
    st.markdown(f"""
    <div class="app-shell-header">
        <div class="app-shell-brand">
            <div class="app-shell-logo">{title}</div>
            <div class="app-shell-tagline">{subtitle}</div>
        </div>
        <div class="app-shell-header-actions">
            <a class="app-shell-action" href="mailto:contact@basket-wise.app?subject=Request%20Custom%20Service">
                Request Custom Service
            </a>
        </div>
    </div>
    """, unsafe_allow_html=True)

@st.dialog("📊 Demo Dataset Information")
def show_demo_description():
    st.markdown("""
<style>
.demo-dialog-shell {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 1.25rem;
}
.dataset-info,
.dataset-info li,
.dataset-info strong,
.dataset-info em,
.dataset-info span {
    color: #0F172A !important;
}
.header-top {
    text-align: center;
    padding-bottom: 1rem;
    margin-bottom: 1rem;
    border-bottom: 1px solid #E2E8F0;
}
.header-top h3,
.header-top p {
    color: #0F172A !important;
}
.dataset-info {
    color: #0F172A !important;
}
div[role="dialog"] div[data-testid="stButton"] > button {
    background: #FFFFFF !important;
    color: #0F172A !important;
    border: 1px solid #E2E8F0 !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06) !important;
}
div[role="dialog"] div[data-testid="stButton"] > button:hover {
    background: #F8FAFC !important;
    border-color: #CBD5E1 !important;
}
div[role="dialog"] div[data-testid="stButton"] > button *,
div[role="dialog"] div[data-testid="stButton"] > button p,
div[role="dialog"] div[data-testid="stButton"] > button span {
    color: #0F172A !important;
    fill: #0F172A !important;
}
</style>
<div class="demo-dialog-shell">
  <div class="dataset-info">
    <p><strong>UCI Online Retail Dataset</strong></p>
    <p><em>UK-based dataset containing unique all-occasion gifts.</em></p>
    <p><strong>Dataset Size:</strong> 1,641 Transaction.</p>
    <p><strong>Attributes:</strong></p>
    <ul>
      <li><strong>InvoiceNo:</strong> Unique 6-digit number.</li>
      <li><strong>StockCode:</strong> Unique 5-digit product code.</li>
      <li><strong>Description:</strong> Product name.</li>
      <li><strong>Quantity:</strong> Number of items per transaction.</li>
      <li><strong>InvoiceDate:</strong> Date and time of transaction.</li>
      <li><strong>UnitPrice:</strong> Price per unit.</li>
      <li><strong>CustomerID:</strong> Unique 5-digit identifier.</li>
    </ul>
  </div>
</div>
""", unsafe_allow_html=True)
    if st.button("🚀 Proceed to Analysis", width="stretch"):
        reset_loaded_state()
        st.session_state.data_source = "demo"
        st.rerun()


def reset_loaded_state():
    """Reset the active session's loaded dataset state."""
    st.session_state.data_loaded = False
    st.session_state.run_id = None
    st.session_state.product_df = None
    st.session_state.bundle_df = None
    st.session_state.upload_success = None


def reset_processing_state():
    """Clear the current background job tracking state."""
    clear_job(st.session_state.processing_job_id)
    st.session_state.processing_job_id = None
    st.session_state.processing_kind = None
    st.session_state.processing_error = None
    st.session_state.processing_message = None
    st.session_state.processing_warnings = []


def begin_upload_processing(df_clean, validation_warnings):
    """Submit an upload processing job for the current session."""
    reset_loaded_state()
    reset_processing_state()
    st.session_state.processing_job_id = submit_job(process_user_data, df_clean)
    st.session_state.processing_kind = "upload"
    st.session_state.processing_message = "Processing your uploaded dataset..."
    st.session_state.processing_warnings = validation_warnings or []


def begin_demo_processing():
    """Submit a demo processing job for the current session."""
    reset_loaded_state()
    reset_processing_state()
    st.session_state.processing_job_id = submit_job(load_and_process_demo_data)
    st.session_state.processing_kind = "demo"
    st.session_state.processing_message = "Preparing the demo dataset..."
    st.session_state.processing_warnings = []


def render_processing_state():
    """Render status for the active background processing job."""
    state = get_job_state(st.session_state.processing_job_id)

    for warning in st.session_state.processing_warnings:
        st.warning(f"⚠️ {warning}")

    if state["status"] == "completed":
        if st.session_state.processing_kind == "demo":
            product_df, bundle_df, run_id, success_msg = state["result"]
            st.session_state.demo_product_df = product_df
            st.session_state.demo_bundle_df = bundle_df
            st.session_state.demo_run_id = run_id
        else:
            product_df, bundle_df, run_id = state["result"]
            success_msg = "Data processed successfully!"

        st.session_state.product_df = product_df
        st.session_state.bundle_df = bundle_df
        st.session_state.run_id = run_id
        st.session_state.data_loaded = True
        st.session_state.upload_success = success_msg
        reset_processing_state()
        st.rerun()

    if state["status"] == "failed":
        st.session_state.processing_error = state.get("error", "Unknown processing error.")
        st.error(f"❌ {st.session_state.processing_error}")
        if st.button("⬅️ Back to Data Selection", key="processing_back_btn"):
            reset_processing_state()
            reset_loaded_state()
            st.session_state.data_source = None
            st.rerun()
        return False

    st.info(st.session_state.processing_message or "Processing data...")
    st.caption("This run is happening in the background so other sessions can keep working.")
    time.sleep(1)
    st.rerun()
    return False

def show_data_selection_modal():
    """Show modal for data source selection."""
    st.markdown("""
        <h2 style="color: #0F172A; text-align: center; margin-bottom: 0.25rem;">🧺 Welcome to BasketWise</h2>
        <p style="text-align: center; color: #475569; margin-bottom: 2rem; font-size: 1rem;">
        Choose your data source to get started with retail analytics
        </p>
    """, unsafe_allow_html=True)

    col_left, col_content, col_right = st.columns([1, 2, 1])
    with col_content:
        sub_col1, sub_col2 = st.columns(2, gap="small")
        with sub_col1:
            if st.button("📊 Demo Dataset", key="demo_btn", width="stretch"):
                show_demo_description()
        with sub_col2:
            if st.button("📤 Upload Data", key="upload_btn", width="stretch"):
                reset_loaded_state()
                reset_processing_state()
                st.session_state.data_source = "upload"
                st.rerun()
        st.markdown("""
        <div class="custom-service-card">
            <h4>Need Custom Service?</h4>
            <p>
                Multi-product bundles, custom reports, tailored dataset support,
                and store-specific analysis are available on request.
            </p>
            <a
                class="custom-service-link"
                href="mailto:contact@basket-wise.app?subject=Request%20Custom%20Service"
            >
                Request Custom Service
            </a>
        </div>
        """, unsafe_allow_html=True)


def show_upload_interface():
    """Show file upload interface — columns info always visible, side by side with uploader."""
    st.markdown("<h3 style='color:#0F172A; margin-bottom:1.5rem;'>📤 Upload Your Dataset</h3>", unsafe_allow_html=True)
    st.info("🔐 Privacy Notice: Your data never leaves your session. We don't store it, sell it, or see it..")

    left_col, right_col = st.columns([1.15, 1], gap="large")

    # ── LEFT: always-visible required columns info ──────────────────────────
    with left_col:
        st.markdown("<span class='panel-title'>📋 Required Columns &amp; Format</span>", unsafe_allow_html=True)

        st.markdown("""
        <div class="info-card">
            <h4>Required Columns</h4>
            <ul>
                <li>
                    <strong>Description</strong>
                    <span class="badge badge-req">Required</span><br>
                    <small>Product name/description (text)</small>
                </li>
                <li>
                    <strong>Quantity</strong>
                    <span class="badge badge-req">Required</span><br>
                    <small>Number of items purchased (positive numbers only)</small>
                </li>
                <li>
                    <strong>UnitPrice</strong>
                    <span class="badge badge-req">Required</span><br>
                    <small>Price per unit item (positive numbers only)</small>
                </li>
                <li>
                    <strong>InvoiceDate</strong>
                    <span class="badge badge-req">Required</span><br>
                    <small>Date/time of transaction (must be parseable as date)</small>
                </li>
            </ul>
        </div>

        <div class="info-card">
            <h4>Optional Columns</h4>
            <ul>
                <li>
                    <strong>InvoiceNo</strong>
                    <span class="badge badge-opt">Optional</span><br>
                    <small>Invoice or transaction number (text/numbers)</small>
                </li>
                <li>
                    <strong>CustomerID</strong>
                    <span class="badge badge-opt">Optional</span><br>
                    <small>Customer identifier (text/numbers)</small>
                </li>
            </ul>
        </div>

        <div class="info-card">
            <h4>File Formats &amp; Notes</h4>
            <ul>
                <li>
                    <span class="badge badge-fmt">CSV</span>
                    Preferred for best performance
                </li>
                <li>
                    <span class="badge badge-fmt">XLSX / XLS</span>
                    Converted to CSV internally
                </li>
                <li>All required columns must be present</li>
                <li>Data types auto-corrected where possible</li>
                <li>Invalid rows (negative qty, missing dates) are filtered</li>
                <li>Minimum <strong>100 transactions</strong> for meaningful analysis</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    # ── RIGHT: file uploader ─────────────────────────────────────────────────
    with right_col:
        st.markdown("<span class='panel-title'>📂 Upload File</span>", unsafe_allow_html=True)
        st.caption(
            f"Free Limit: up to {MAX_UPLOAD_ROWS:,} rows (CSV, XLSX, XLS)."
        )

        uploaded_file = st.file_uploader(
            "Choose a CSV or XLSX file",
            type=["csv", "xlsx", "xls"],
            help="Upload your transaction data. CSV files are preferred for better performance.",
            label_visibility="collapsed"
        )

        if uploaded_file is not None:
            if (
                st.session_state.processing_job_id is not None and
                st.session_state.processing_kind == "upload"
            ):
                return render_processing_state()

            try:
                upload_size_mb = uploaded_file.size / (1024 * 1024)
                if upload_size_mb > MAX_UPLOAD_SIZE_MB:
                    raise DataValidationError(
                        f"Uploaded file is {upload_size_mb:.1f} MB. Demo limit is {MAX_UPLOAD_SIZE_MB} MB."
                    )

                with st.spinner("⏳ Validating and queueing your dataset..."):
                    df_clean, validation_info = load_user_data(uploaded_file=uploaded_file)

                if len(df_clean) > MAX_UPLOAD_ROWS:
                    raise DataValidationError(
                        f"This dataset has {len(df_clean):,} rows after validation. "
                        f"Limit is {MAX_UPLOAD_ROWS:,} rows."
                    )

                begin_upload_processing(
                    df_clean,
                    validation_info.get('warnings', []),
                )
                st.rerun()

            except DataValidationError as e:
                st.error(f"❌ Data Validation Error: {str(e)}")
                st.info(
                    "Need full-scale analysis for larger datasets? "
                    "Contact us at contact@basket-wise.app for a custom run."
                )
                return False
            except Exception as e:
                st.error(f"❌ Unexpected Error: {str(e)}")
                st.error("Please check your data format and try again.")
                return False

    if st.button("⬅️ Back to Data Selection"):
        reset_processing_state()
        reset_loaded_state()
        st.session_state.data_source = None
        st.rerun()

    return False

def load_and_process_demo_data():
    """Load the bundled demo CSV and process it through the pipeline."""
    try:
        df_clean, _ = load_user_data(use_demo=True)
        product_df, bundle_df, run_id = process_user_data(df_clean)
        return product_df, bundle_df, run_id, "Demo data loaded successfully!"
    except Exception as e:
        raise DataValidationError(f"Error processing demo data: {str(e)}")

def load_demo_data():
    """Load and process demo data with session state caching/background jobs."""
    if (
        'demo_product_df' in st.session_state and
        'demo_bundle_df' in st.session_state and
        st.session_state.demo_run_id is not None
    ):
        st.session_state.product_df = st.session_state.demo_product_df
        st.session_state.bundle_df = st.session_state.demo_bundle_df
        st.session_state.run_id = st.session_state.demo_run_id
        st.session_state.data_loaded = True
        st.session_state.upload_success = "Demo data loaded successfully!"
        return True

    if (
        st.session_state.processing_job_id is not None and
        st.session_state.processing_kind == "demo"
    ):
        return render_processing_state()

    begin_demo_processing()
    return render_processing_state()


def render_footer():
    """Render footer matching landing page design."""
    st.markdown("""
        <style>
        .footer-container {
            text-align: center;
            padding: 3rem 0;
            margin-top: 4rem;
            color: #475569;
            border-top: 1px solid #E2E8F0;
        }
        .footer-logo {
            font-size: 1.5rem;
            font-weight: 800;
            color: #0F172A;
            margin-bottom: 0.5rem;
            display: block;
        }
        .footer-text {
            color: #475569;
            font-size: 0.9rem;
        }
        </style>
        <div class="footer-container">
            <span class="footer-logo">BasketWise</span>
            <p class="footer-text">
                <a href="mailto:contact@basket-wise.app" style="color: #0F172A; text-decoration: none;">
                    contact@basket-wise.app
                </a>
            </p>
            <p class="footer-text">&copy; 2026 BasketWise Intelligence. Built for high-growth retail.</p>
        </div>
    """, unsafe_allow_html=True)


# Main app logic
def main():
    if 'data_loaded' not in st.session_state:
        st.session_state.data_loaded = False
    if 'data_source' not in st.session_state:
        st.session_state.data_source = None
    if 'run_id' not in st.session_state:
        st.session_state.run_id = None
    if 'demo_run_id' not in st.session_state:
        st.session_state.demo_run_id = None
    if 'processing_job_id' not in st.session_state:
        st.session_state.processing_job_id = None
    if 'processing_kind' not in st.session_state:
        st.session_state.processing_kind = None
    if 'processing_error' not in st.session_state:
        st.session_state.processing_error = None
    if 'processing_message' not in st.session_state:
        st.session_state.processing_message = None
    if 'processing_warnings' not in st.session_state:
        st.session_state.processing_warnings = []
    if 'product_df' not in st.session_state:
        st.session_state.product_df = None
    if 'bundle_df' not in st.session_state:
        st.session_state.bundle_df = None
    if 'upload_success' not in st.session_state:
        st.session_state.upload_success = None

    if st.session_state.data_source is None:
        show_data_selection_modal()
        render_footer()
        return

    if st.session_state.data_source == "demo" and not st.session_state.data_loaded:
        render_app_header("BasketWise", "Analyze the demo dataset or request a tailored setup")
        if not load_demo_data():
            render_footer()
            return

    if st.session_state.data_source == "upload" and not st.session_state.data_loaded:
        render_app_header("Upload Retail Data", "Bring your own transaction dataset into BasketWise")
        if not show_upload_interface():
            render_footer()
            return

    if st.session_state.data_loaded:
        show_main_app()

    render_footer()

def show_main_app():
    """Show the main BasketWise application."""
    try:
        render_app_header("BasketWise", "Retail Decision Engine")
        # st.markdown("""
        # <div class="dashboard-intro">
        #     <h1 class="dashboard-title">Dashboard Overview</h1>
        #     <p class="dashboard-subtitle">Explore what is driving demand, cross-sell strength, and growth opportunities across your catalog.</p>
        # </div>
        # """, unsafe_allow_html=True)

        product_df = st.session_state.product_df
        bundle_df = st.session_state.bundle_df

        render_store_snapshot(product_df, bundle_df)

        st.write("")

        tab1, tab2, tab3 = st.tabs(["🔗 Bundle Explorer", "📦 Product Explorer", "✨ Hidden Opportunities"])

        with tab1:
            render_bundle_explorer(bundle_df)

        with tab2:
            render_product_explorer(product_df, bundle_df)

        with tab3:
            render_hidden_opportunity(product_df)

    except Exception as e:
        st.error(f"❌ Application Error: {str(e)}")
        st.error("Please try refreshing the page or re-uploading your data.")

if __name__ == "__main__":
    main()
