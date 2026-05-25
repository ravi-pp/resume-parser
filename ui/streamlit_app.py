"""
Streamlit frontend for the Resume Parser.
Provides a clean UI for uploading resumes and viewing extracted data.
"""
import requests
import streamlit as st

# ── Config ─────────────────────────────────────────────────────────────────────
API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="Resume Parser",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header { font-size:2.4rem; font-weight:700; color:#1a1a2e; margin-bottom:0.2rem; }
    .sub-header { color:#6c757d; font-size:1rem; margin-bottom:2rem; }
    .section-card {
        background:#f8f9fa; border-radius:12px; padding:1.2rem 1.5rem;
        margin-bottom:1rem; border-left:4px solid #4f46e5;
    }
    .tag {
        display:inline-block; background:#e0e7ff; color:#3730a3;
        border-radius:20px; padding:2px 12px; font-size:0.85rem; margin:3px;
    }
    .doc-id {
        font-family:monospace; background:#f1f5f9; padding:4px 10px;
        border-radius:6px; font-size:0.85rem; color:#475569;
    }
</style>
""", unsafe_allow_html=True)


# ── Helper: render resume ──────────────────────────────────────────────────────
def _render_resume(resume: dict) -> None:
    """Render a parsed resume dict as nicely formatted Streamlit sections."""
    st.divider()
    st.subheader("📋 Extracted Information")

    # Contact Info
    contact = resume.get("contact_info") or {}
    if any(v for v in contact.values() if v):
        st.markdown("### 👤 Contact Information")
        with st.container():
            st.markdown('<div class="section-card">', unsafe_allow_html=True)
            cols = st.columns(2)
            fields = [
                ("Name", contact.get("name")),
                ("Email", contact.get("email")),
                ("Phone", contact.get("phone")),
                ("Location", contact.get("location")),
                ("LinkedIn", contact.get("linkedin")),
                ("GitHub", contact.get("github")),
                ("Website", contact.get("website")),
            ]
            for i, (label, value) in enumerate(fields):
                if value:
                    cols[i % 2].markdown(f"**{label}:** {value}")
            st.markdown("</div>", unsafe_allow_html=True)

    # Summary
    summary = resume.get("professional_summary")
    if summary:
        st.markdown("### 📝 Professional Summary")
        st.markdown(f'<div class="section-card">{summary}</div>', unsafe_allow_html=True)

    # Work Experience
    work_exp = resume.get("work_experience", [])
    if work_exp:
        st.markdown("### 💼 Work Experience")
        for job in work_exp:
            title = f"**{job.get('role', 'Role')}** at {job.get('company', 'Company')} — {job.get('duration', '')}"
            with st.expander(title):
                c1, c2 = st.columns(2)
                c1.markdown(f"**Company:** {job.get('company', 'N/A')}")
                c1.markdown(f"**Role:** {job.get('role', 'N/A')}")
                c2.markdown(f"**Start:** {job.get('start_date', 'N/A')}")
                c2.markdown(f"**End:** {job.get('end_date', 'N/A')}")
                responsibilities = job.get("responsibilities", [])
                if responsibilities:
                    st.markdown("**Responsibilities:**")
                    for r in responsibilities:
                        st.markdown(f"- {r}")

    # Education
    education = resume.get("education", [])
    if education:
        st.markdown("### 🎓 Education")
        for edu in education:
            title = f"**{edu.get('degree', 'Degree')}** — {edu.get('institution', 'Institution')}"
            with st.expander(title):
                c1, c2 = st.columns(2)
                c1.markdown(f"**Degree:** {edu.get('degree', 'N/A')}")
                c1.markdown(f"**Field:** {edu.get('field_of_study', 'N/A')}")
                c2.markdown(f"**Institution:** {edu.get('institution', 'N/A')}")
                c2.markdown(f"**Year:** {edu.get('year', 'N/A')}")
                if edu.get("gpa"):
                    st.markdown(f"**GPA:** {edu['gpa']}")

    # Skills
    skills = resume.get("skills") or {}
    if any(v for v in skills.values() if v):
        st.markdown("### 🛠️ Skills")
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        for category, label in [
            ("technical", "Technical"), ("tools", "Tools"),
            ("soft", "Soft Skills"), ("languages", "Languages"),
        ]:
            items = skills.get(category, [])
            if items:
                st.markdown(f"**{label}:**")
                tags_html = " ".join(f'<span class="tag">{s}</span>' for s in items)
                st.markdown(tags_html, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Certifications
    certs = resume.get("certifications", [])
    if certs:
        st.markdown("### 🏆 Certifications")
        for cert in certs:
            st.markdown(
                f'<div class="section-card">📜 <strong>{cert.get("name", "")}</strong>'
                f' — {cert.get("issuer", "")} {cert.get("year", "")}</div>',
                unsafe_allow_html=True,
            )

    # Raw JSON
    with st.expander("🔧 View raw JSON"):
        st.json(resume)


# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">📄 Resume Parser</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">Upload a PDF or DOCX resume and extract structured information using Claude AI.</div>',
    unsafe_allow_html=True,
)

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_upload, tab_lookup = st.tabs(["⬆️  Upload & Parse", "🔍  Lookup by ID"])

with tab_upload:
    uploaded_file = st.file_uploader(
        "Choose a resume file",
        type=["pdf", "docx"],
        help="Supported formats: PDF, DOCX. Max size: 10 MB.",
    )

    if uploaded_file:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.info(f"**{uploaded_file.name}** — {uploaded_file.size / 1024:.1f} KB")
        with col2:
            extract_btn = st.button("✨ Extract", type="primary", use_container_width=True)

        if extract_btn:
            with st.spinner("Sending to LLM for extraction..."):
                try:
                    response = requests.post(
                        f"{API_BASE}/api/upload",
                        files={"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)},
                        timeout=60,
                    )
                    if response.status_code == 200:
                        data = response.json()
                        st.success("Resume parsed successfully!")
                        st.markdown(
                            f'Document ID: <span class="doc-id">{data["document_id"]}</span>'
                            f' <small>(save this to retrieve later)</small>',
                            unsafe_allow_html=True,
                        )
                        st.session_state["last_resume"] = data["resume"]
                    else:
                        error = response.json()
                        st.error(f"Error {response.status_code}: {error.get('detail', 'Unknown error')}")
                except requests.exceptions.ConnectionError:
                    st.error("Could not connect to the API. Make sure the FastAPI server is running on port 8000.")
                except Exception as e:
                    st.error(f"Unexpected error: {e}")

    if "last_resume" in st.session_state:
        _render_resume(st.session_state["last_resume"])

with tab_lookup:
    doc_id_input = st.text_input("Enter Document ID", placeholder="e.g. 3f2a1b4c-...")
    if st.button("🔎 Fetch Resume", type="primary") and doc_id_input.strip():
        with st.spinner("Fetching..."):
            try:
                response = requests.get(f"{API_BASE}/api/resume/{doc_id_input.strip()}", timeout=10)
                if response.status_code == 200:
                    _render_resume(response.json())
                elif response.status_code == 404:
                    st.warning("No resume found with that ID.")
                else:
                    st.error(f"Error {response.status_code}: {response.text}")
            except requests.exceptions.ConnectionError:
                st.error("Could not connect to the API.")
