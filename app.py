"""
WORKSHOP ATTENDANCE RECORDER — Main Streamlit Frontend Entry Point.

Communicates exclusively with the FastAPI backend through REST APIs.
Run from the project root directory with:
    streamlit run app.py
"""

import streamlit as st

st.set_page_config(
    page_title="Workshop Attendance Recorder",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

from frontend import api_client  # noqa: E402
from frontend.pages_modules.attendance_records import render_attendance_records  # noqa: E402
from frontend.pages_modules.dashboard import render_dashboard  # noqa: E402
from frontend.pages_modules.reports import render_reports  # noqa: E402
from frontend.pages_modules.smart_attendance import render_smart_attendance  # noqa: E402
from frontend.pages_modules.students import render_students  # noqa: E402
from frontend.pages_modules.workshops import render_workshops  # noqa: E402
from frontend.ui_components import load_custom_css  # noqa: E402

load_custom_css()

NAV_OPTIONS = [
    "📊 Dashboard",
    "🎓 Workshops",
    "👩‍🎓 Students",
    "✅ Smart Attendance",
    "🗂️ Attendance Records",
    "📈 Reports & Analytics",
]

with st.sidebar:
    st.markdown(
        """
        <div class="war-brand">
            <div class="war-brand-icon">🎓</div>
            <div>
                <div class="war-brand-title">WORKSHOP<br/>ATTENDANCE</div>
                <div class="war-brand-sub">Smart Recorder • Skill Lab</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    is_online, health_label = api_client.check_backend_health()
    pill_cls = "war-api-online" if is_online else "war-api-offline"
    dot_cls = "war-dot-green" if is_online else "war-dot-red"
    st.markdown(
        f'<div class="war-api-pill {pill_cls}"><span class="war-dot {dot_cls}"></span>{health_label}</div>',
        unsafe_allow_html=True,
    )

    st.markdown("---")

    selected_page = st.radio(
        "Navigation",
        NAV_OPTIONS,
        label_visibility="collapsed",
        key="sidebar_nav",
    )

    st.markdown("---")
    st.markdown(
        """
        <div style="font-size:0.78rem; color:#94A3B8; line-height:1.55;">
            <strong style="color:#E2E8F0;">Quick Links</strong><br/>
            • Swagger Docs: <a href="http://127.0.0.1:8000/docs" target="_blank" style="color:#A5B4FC;">/docs</a><br/>
            • Architecture: Streamlit → REST → FastAPI → SQLite<br/>
            • Theme: Navy • White • Violet
        </div>
        """,
        unsafe_allow_html=True,
    )

# Route to selected module
if selected_page == "📊 Dashboard":
    render_dashboard()
elif selected_page == "🎓 Workshops":
    render_workshops()
elif selected_page == "👩‍🎓 Students":
    render_students()
elif selected_page == "✅ Smart Attendance":
    render_smart_attendance()
elif selected_page == "🗂️ Attendance Records":
    render_attendance_records()
elif selected_page == "📈 Reports & Analytics":
    render_reports()
