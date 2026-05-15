import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from config import GROQ_API_KEY, TAVILY_API_KEY, GEMINI_API_KEY, MIN_RESUMES, MAX_RESUMES, APP_TITLE, APP_ICON
from ui.styles import inject_styles
from ui.components import (
    render_parameters_table,
    render_verdict_card,
    render_reasoning_expander,
    render_error,
    render_info,
    render_section_divider,
    render_progress_text,
)
from utils.validators import validate_file_count, validate_shortlist_count, validate_text_inputs
from core.pdf_extractor import validate_pdfs, extract_all_texts
from core.web_searcher import search_company_and_role
from core.parameter_generator import generate_parameters
from core.resume_scorer import score_all_resumes, score_resume
from core.result_builder import build_results, split_by_verdict
from core.excel_exporter import build_excel

# --- Page config ---
st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON, layout="wide")
inject_styles()

# --- API Key guard ---
missing_keys = []
if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
    missing_keys.append("GROQ_API_KEY")
if not TAVILY_API_KEY or TAVILY_API_KEY == "your_tavily_api_key_here":
    missing_keys.append("TAVILY_API_KEY")

if missing_keys:
    st.title(f"{APP_ICON} {APP_TITLE}")
    st.error(
        f"⚠️ Missing API keys in your `.env` file: **{', '.join(missing_keys)}**\n\n"
        "Please set the required API keys and restart the app."
    )
    st.stop()

# --- Session state init ---
def _init_state():
    defaults = {
        "pdf_errors": [],
        "extracted_resumes": [],
        "parameters": [],
        "scored_resumes": [],
        "final_results": [],
        "analysis_done": False,
        "excel_bytes": None,
        "excel_filename": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

# =========================================================
# SIDEBAR — Step 1 & Step 2
# =========================================================
with st.sidebar:
    # --- STEP 1: File Upload ---
    st.markdown("### Step 1 — Upload Resumes")
    render_info(f"Upload between {MIN_RESUMES} and {MAX_RESUMES} PDF resumes.")

    uploaded_files = st.file_uploader(
        "Upload PDF Resumes",
        type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    pdf_valid = False
    if uploaded_files:
        count_ok, count_msg = validate_file_count(len(uploaded_files))
        if not count_ok:
            render_error(count_msg)
        else:
            with st.spinner("Validating PDFs..."):
                all_valid, validation_results = validate_pdfs(uploaded_files)

            if not all_valid:
                for r in validation_results:
                    if not r["valid"]:
                        render_error(f"**{r['filename']}**: {r['message']}")
                render_error("Fix all invalid files before proceeding.")
            else:
                st.success(f"✅ {len(uploaded_files)} valid PDFs uploaded.")
                pdf_valid = True
                st.session_state["_validated_results"] = validation_results

    render_section_divider()

    # --- STEP 2: Job Details ---
    st.markdown("### Step 2 — Job Details")

    company_name = st.text_input("Company Name", placeholder="e.g. Google")
    job_profile = st.text_input("Job Profile", placeholder="e.g. Software Engineer")
    shortlist_count = st.number_input(
        "Number to Shortlist",
        min_value=1,
        max_value=MAX_RESUMES - 1,
        value=1,
        step=1,
    )

    # Dynamic validation
    shortlist_valid = False
    inputs_valid = False

    if uploaded_files and pdf_valid:
        sc_ok, sc_msg = validate_shortlist_count(int(shortlist_count), len(uploaded_files))
        if not sc_ok:
            render_error(sc_msg)
        else:
            shortlist_valid = True

    text_ok, text_msg = validate_text_inputs(company_name, job_profile)
    if not text_ok and (company_name or job_profile):
        render_error(text_msg)
    elif text_ok:
        inputs_valid = True

    all_inputs_ready = pdf_valid and shortlist_valid and inputs_valid

    render_section_divider()

    # --- Analyze button ---
    analyze_clicked = st.button(
        "🚀 Analyze Resumes",
        disabled=not all_inputs_ready,
        use_container_width=True,
    )

    # --- Reset ---
    if st.button("🔄 Reset / Start Over", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()


# =========================================================
# MAIN AREA — Title + Results
# =========================================================
st.title(f"{APP_ICON} {APP_TITLE}")
st.markdown("Intelligently shortlist resumes using AI-powered evaluation tailored to your company and role.")
render_section_divider()

# =========================================================
# STEP 3-9 — Analysis pipeline
# =========================================================
if analyze_clicked and all_inputs_ready:
    st.session_state["analysis_done"] = False
    st.session_state["scored_resumes"] = []
    st.session_state["final_results"] = []
    st.session_state["parameters"] = []
    st.session_state["excel_bytes"] = None

    # --- Unified pipeline progress bar ---
    progress_bar = st.progress(0, text="Starting analysis...")
    status_text = st.empty()

    # --- STEP 3: Web Search ---
    progress_bar.progress(5, text="🔍 Searching web for company & role info...")
    try:
        web_summary = search_company_and_role(company_name, job_profile)
        progress_bar.progress(20, text="✅ Web research complete.")
    except Exception as e:
        render_error(f"Web search failed: {e}")
        st.stop()

    # --- STEP 4: Parameter Generation ---
    progress_bar.progress(25, text="⚙️ Generating evaluation parameters...")
    try:
        parameters = generate_parameters(company_name, job_profile, web_summary)
        st.session_state["parameters"] = parameters
        progress_bar.progress(45, text=f"✅ {len(parameters)} parameters generated.")
    except Exception as e:
        render_error(f"Parameter generation failed: {e}")
        st.stop()

    # --- STEP 5: PDF Extraction ---
    progress_bar.progress(50, text="📄 Extracting text from resumes...")
    try:
        extracted = extract_all_texts(st.session_state["_validated_results"])
        progress_bar.progress(60, text=f"✅ Text extracted from {len(extracted)} resumes.")
    except Exception as e:
        render_error(f"PDF text extraction failed: {e}")
        st.stop()

    # --- STEP 6-7: Scoring (Batch) ---
    total = len(extracted)
    progress_bar.progress(65, text=f"📊 Comparing all {total} resumes across {len(parameters)} parameters...")
    try:
        scored = score_all_resumes(extracted, parameters, company_name, job_profile, web_summary)
        progress_bar.progress(90, text=f"✅ All {total} resumes scored.")
    except Exception as e:
        render_error(f"Scoring failed: {e}")
        st.stop()

    progress_bar.progress(100, text="✅ Analysis complete!")
    status_text.empty()

    st.subheader("⚙️ Evaluation Parameters Used")
    render_parameters_table(parameters)
    render_section_divider()

    st.subheader("📊 Section 1 — Scoring Verdicts")
    st.markdown(
        f'<div class="info-box">✅ Scoring complete — <strong>{total}/{total}</strong> resumes scored across <strong>{len(parameters)}</strong> parameters.</div>',
        unsafe_allow_html=True,
    )

    # --- Build final results ---
    final_results = build_results(scored, int(shortlist_count))
    st.session_state["scored_resumes"] = scored
    st.session_state["final_results"] = final_results
    st.session_state["analysis_done"] = True

    for r in final_results:
        render_verdict_card(r)

    render_section_divider()

    render_section_divider()

    # --- STEP 8: Reasoning ---
    st.subheader("📋 Section 2 — Detailed Reasoning")
    selected, rejected = split_by_verdict(final_results)
    for r in selected:
        render_reasoning_expander(r)
    for r in rejected:
        render_reasoning_expander(r)

    render_section_divider()

    # --- STEP 9: Excel Export ---
    excel_bytes, excel_filename = build_excel(final_results, company_name, job_profile)
    st.session_state["excel_bytes"] = excel_bytes
    st.session_state["excel_filename"] = excel_filename

# --- Persist results across reruns ---
elif st.session_state.get("analysis_done"):
    final_results = st.session_state["final_results"]
    parameters = st.session_state["parameters"]

    if parameters:
        st.subheader("⚙️ Evaluation Parameters Used")
        render_parameters_table(parameters)
        render_section_divider()

    st.subheader("📊 Section 1 — Scoring Verdicts")
    for r in final_results:
        render_verdict_card(r)
    render_section_divider()

    st.subheader("📋 Section 2 — Detailed Reasoning")
    selected, rejected = split_by_verdict(final_results)
    for r in selected:
        render_reasoning_expander(r)
    for r in rejected:
        render_reasoning_expander(r)
    render_section_divider()

else:
    st.markdown(
        '<div class="info-box">👈 Upload resumes and fill in job details in the sidebar, then click <strong>Analyze Resumes</strong> to begin.</div>',
        unsafe_allow_html=True,
    )

# --- Excel Download ---
if st.session_state.get("excel_bytes"):
    st.download_button(
        label="📥 Download Results as Excel",
        data=st.session_state["excel_bytes"],
        file_name=st.session_state["excel_filename"],
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
