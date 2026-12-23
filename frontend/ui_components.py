"""
Reusable UI Components & Theme Helpers for Streamlit Frontend.
"""

from html import escape
from pathlib import Path
from typing import Optional

import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
DEPARTMENTS = ["CSE", "ISE", "AIML", "DS", "ECE", "EEE", "ME", "Civil", "Other"]
WORKSHOP_STATUSES = ["Upcoming", "Ongoing", "Completed"]


def load_custom_css() -> None:
    """Inject the custom Navy, White & Violet SaaS stylesheet."""
    css_path = ASSETS_DIR / "styles.css"
    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_hero(title: str, subtitle: str, badge: Optional[str] = None) -> None:
    """Render a sleek dark-navy & violet gradient page header."""
    badge_html = (
        f'<div class="war-hero-badge">{escape(badge)}</div>' if badge else ""
    )
    st.markdown(
        f"""
        <div class="war-hero">
            <div>
                <h1>{escape(title)}</h1>
                <p>{escape(subtitle)}</p>
            </div>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str = "",
    icon: str = "📊",
    variant: str = "violet",
) -> None:
    """Render a rounded KPI card with top accent bar."""
    st.markdown(
        f"""
        <div class="war-kpi war-kpi-{escape(variant)}">
            <div class="war-kpi-top">
                <span class="war-kpi-label">{escape(label)}</span>
                <span class="war-kpi-icon">{icon}</span>
            </div>
            <div class="war-kpi-value">{escape(str(value))}</div>
            <div class="war-kpi-sub">{escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge_html(status_text: str) -> str:
    """Return colored pill badge HTML for workshop or attendance statuses."""
    key = (status_text or "").strip().lower()
    if key == "present":
        return '<span class="war-badge badge-present">● PRESENT</span>'
    if key == "absent":
        return '<span class="war-badge badge-absent">● ABSENT</span>'
    if key == "upcoming":
        return '<span class="war-badge badge-upcoming">📅 Upcoming</span>'
    if key == "ongoing":
        return '<span class="war-badge badge-ongoing">⚡ Ongoing</span>'
    if key == "completed":
        return '<span class="war-badge badge-completed">✅ Completed</span>'
    return '<span class="war-badge badge-unmarked">○ UNMARKED</span>'


def render_backend_offline_banner(message: str) -> None:
    """Render a helpful banner when FastAPI is not running."""
    st.error(f"🔌 **Backend Connection Error:** {message}")
    st.code(
        "uvicorn main:app --reload --port 8000",
        language="powershell",
    )
    st.info(
        "Open a second terminal inside your project folder with the virtual environment activated, "
        "run the command above, and refresh this page."
    )


def show_flash_message() -> None:
    """Display and clear any persisted toast/banner message across reruns."""
    flash = st.session_state.pop("flash_msg", None)
    if flash:
        level, text = flash
        if level == "success":
            st.success(text)
            st.toast(text, icon="✅")
        elif level == "error":
            st.error(text)
            st.toast(text, icon="❌")
        elif level == "warning":
            st.warning(text)
            st.toast(text, icon="⚠️")
        else:
            st.info(text)


def set_flash(level: str, text: str) -> None:
    """Store a message to display immediately after st.rerun()."""
    st.session_state["flash_msg"] = (level, text)
