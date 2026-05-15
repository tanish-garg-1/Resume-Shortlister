import streamlit as st


def render_parameters_table(parameters: list[dict]):
    st.markdown("#### Evaluation Parameters")
    rows = "".join(
        f"<tr><td>{p['name']}</td><td>{p['weight']}%</td><td>{p['description']}</td></tr>"
        for p in parameters
    )
    html = f"""
    <table class="param-table">
        <thead><tr><th>Parameter</th><th>Weight</th><th>Description</th></tr></thead>
        <tbody>{rows}</tbody>
    </table>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_verdict_card(resume: dict):
    is_selected = resume["verdict"] == "Selected"
    card_class = "card-selected" if is_selected else "card-rejected"
    icon = "✓" if is_selected else "✗"
    badge_class = "badge-selected" if is_selected else "badge-rejected"
    icon_color = "#00C853" if is_selected else "#FF3D57"
    score_color = "#00C853" if is_selected else "#FF3D57"

    html = f"""
    <div class="card {card_class}">
        <span style="font-size:1.3em; color:{icon_color}; font-weight:bold;">{icon}</span>
        &nbsp;
        <strong style="font-size:1em; color:#FFFFFF;">{resume['display_name']}</strong>
        <span style="color:#888; font-size:0.82em;"> ({resume['filename']})</span>
        &nbsp;&nbsp;
        <span style="color:{score_color}; font-weight:bold; font-size:0.95em;">{resume['score']:.0f}/100</span>
        &nbsp;&nbsp;
        <span class="{badge_class}">{resume['verdict']}</span>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_reasoning_expander(resume: dict):
    is_selected = resume["verdict"] == "Selected"
    icon = "✓" if is_selected else "✗"
    badge = "Selected" if is_selected else "Rejected"
    label = f"{icon} {resume['display_name']} ({resume['filename']}) — {badge}"
    strengths = resume.get("strengths", [])
    gaps = resume.get("gaps", [])

    with st.expander(label, expanded=False):
        if is_selected:
            st.markdown("**Why Selected**")
            for point in strengths:
                st.markdown(f"- {point}")
        else:
            if strengths:
                st.markdown("**Plus Points**")
                for point in strengths:
                    st.markdown(f"- {point}")
            if gaps:
                st.markdown("**Why Rejected**")
                for point in gaps:
                    st.markdown(f"- {point}")


def render_error(message: str):
    st.markdown(
        f'<div class="error-box">⚠️ {message}</div>',
        unsafe_allow_html=True,
    )


def render_info(message: str):
    st.markdown(
        f'<div class="info-box">ℹ️ {message}</div>',
        unsafe_allow_html=True,
    )


def render_section_divider():
    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)


def render_progress_text(current: int, total: int):
    st.markdown(
        f'<div class="info-box">⏳ Scoring resumes... <strong>{current}/{total}</strong> complete</div>',
        unsafe_allow_html=True,
    )
