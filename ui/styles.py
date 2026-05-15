DARK_THEME_CSS = """
<style>
    /* Base */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
        background-color: #0E1117;
        color: #E0E0E0;
        font-family: 'Segoe UI', sans-serif;
    }

    [data-testid="stSidebar"] {
        background-color: #1A1D2E;
    }

    /* Header */
    h1, h2, h3, h4 {
        color: #FFFFFF;
    }

    /* Cards */
    .card {
        background-color: #1A1D2E;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 12px;
        border: 1px solid #2A2D3E;
    }

    .card-selected {
        border-left: 4px solid #00C853;
    }

    .card-rejected {
        border-left: 4px solid #FF3D57;
    }

    /* Verdict badges */
    .badge-selected {
        background-color: #00C853;
        color: #000000;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.78em;
        font-weight: bold;
    }

    .badge-rejected {
        background-color: #FF3D57;
        color: #FFFFFF;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.78em;
        font-weight: bold;
    }

    /* Score chip */
    .score-chip {
        background-color: #2A2D3E;
        color: #4F8EF7;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.85em;
        font-weight: bold;
    }

    /* Parameter table */
    .param-table {
        width: 100%;
        border-collapse: collapse;
        margin-top: 10px;
    }

    .param-table th {
        background-color: #2A2D3E;
        color: #4F8EF7;
        text-align: left;
        padding: 8px 12px;
        font-size: 0.85em;
    }

    .param-table td {
        padding: 7px 12px;
        border-bottom: 1px solid #2A2D3E;
        font-size: 0.85em;
        color: #C0C0C0;
    }

    /* Error box */
    .error-box {
        background-color: #2D0A0A;
        border: 1px solid #FF3D57;
        border-radius: 8px;
        padding: 12px 16px;
        color: #FF8A80;
        margin-top: 8px;
    }

    /* Info box */
    .info-box {
        background-color: #0A1A2D;
        border: 1px solid #4F8EF7;
        border-radius: 8px;
        padding: 12px 16px;
        color: #90CAF9;
        margin-top: 8px;
    }

    /* Divider */
    .section-divider {
        border: none;
        border-top: 1px solid #2A2D3E;
        margin: 24px 0;
    }

    /* Streamlit overrides */
    .stButton > button {
        background-color: #4F8EF7;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 8px 20px;
        font-weight: bold;
    }

    .stButton > button:hover {
        background-color: #3A7BE0;
    }

    .stFileUploader {
        background-color: #1A1D2E;
        border-radius: 8px;
    }

    [data-testid="stExpander"] {
        background-color: #1A1D2E;
        border: 1px solid #2A2D3E;
        border-radius: 8px;
    }
</style>
"""


def inject_styles():
    import streamlit as st
    st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)
