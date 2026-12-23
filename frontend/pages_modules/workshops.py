"""
Page 2: Workshop Management (Complete CRUD + Search & Filters).
"""

from datetime import date, datetime
from html import escape

import streamlit as st

from frontend import api_client
from frontend.ui_components import (
    DEPARTMENTS,
    WORKSHOP_STATUSES,
    render_backend_offline_banner,
    render_hero,
    set_flash,
    show_flash_message,
    status_badge_html,
)


def _parse_date(date_str: str) -> date:
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return date.today()


def _parse_time(time_str: str):
    try:
        return datetime.strptime(time_str, "%H:%M").time()
    except ValueError:
        return datetime.strptime("10:00", "%H:%M").time()


def render_workshops() -> None:
    render_hero(
        "🎓 Workshop Management",
        "Create, update, search, filter, and manage all college workshops and lab sessions.",
        badge="CRUD • REST API",
    )
    show_flash_message()

    tab_view, tab_add = st.tabs(["📋 View & Manage Workshops", "➕ Add New Workshop"])

    # -------------------------------------------------------------------------
    # TAB 1: VIEW, SEARCH, FILTER, EDIT, DELETE
    # -------------------------------------------------------------------------
    with tab_view:
        f1, f2, f3, f4 = st.columns([2, 1, 1, 1])
        with f1:
            search = st.text_input(
                "Search Workshops",
                placeholder="Search by title, resource person, or venue...",
                key="ws_search",
            )
        with f2:
            dept_filter = st.selectbox("Department", ["All"] + DEPARTMENTS, key="ws_dept_filter")
        with f3:
            status_filter = st.selectbox("Status", ["All"] + WORKSHOP_STATUSES, key="ws_status_filter")
        with f4:
            use_date = st.checkbox("Filter by date", key="ws_use_date")
            date_val = (
                st.date_input("Date", value=date.today(), key="ws_date_filter").strftime("%Y-%m-%d")
                if use_date
                else None
            )

        try:
            workshops = api_client.get_workshops(
                search=search or None,
                department=dept_filter,
                status=status_filter,
                date_filter=date_val,
            )
        except api_client.APIError as exc:
            render_backend_offline_banner(exc.message)
            return

        st.caption(f"Showing **{len(workshops)}** workshop(s)")

        if not workshops:
            st.info("No workshops match your filters. Try clearing filters or add a new workshop.")
        else:
            for ws in workshops:
                wid = ws["workshop_id"]
                with st.container(border=True):
                    top_l, top_r = st.columns([3.5, 1.2])
                    with top_l:
                        st.markdown(
                            f"**#{wid} — {escape(ws['title'])}**",
                            unsafe_allow_html=False,
                        )
                        st.caption(
                            f"🎤 {ws['speaker']}  |  🏛️ {ws['department']}  |  "
                            f"📅 {ws['workshop_date']}  |  ⏰ {ws['start_time']} – {ws['end_time']}  |  "
                            f"📍 {ws['venue']}  |  👥 Max: {ws['max_participants']}"
                        )
                        if ws.get("description"):
                            st.write(ws["description"])
                    with top_r:
                        st.markdown(status_badge_html(ws["status"]), unsafe_allow_html=True)
                        st.markdown(
                            f"<div style='font-size:0.83rem;color:#475569;margin-top:6px;'>"
                            f"Marked: <b>{ws['total_marked']}</b> &nbsp;•&nbsp; "
                            f"<span style='color:#059669;'>P: {ws['present_count']}</span> &nbsp;•&nbsp; "
                            f"<span style='color:#DC2626;'>A: {ws['absent_count']}</span><br/>"
                            f"Rate: <b>{ws['attendance_percentage']:.1f}%</b></div>",
                            unsafe_allow_html=True,
                        )

                    btn_col1, btn_col2, _ = st.columns([1, 1, 4])
                    with btn_col1:
                        if st.button("✏️ Edit", key=f"edit_ws_btn_{wid}", use_container_width=True):
                            st.session_state["editing_workshop_id"] = wid
                    with btn_col2:
                        if st.button("🗑️ Delete", key=f"del_ws_btn_{wid}", use_container_width=True):
                            st.session_state["confirm_delete_ws_id"] = wid

                    # Delete confirmation
                    if st.session_state.get("confirm_delete_ws_id") == wid:
                        st.warning(
                            f"Confirm deleting **{ws['title']}**? This will also delete its "
                            f"{ws['total_marked']} attendance record(s)."
                        )
                        dc1, dc2, _ = st.columns([1.2, 1, 4])
                        with dc1:
                            if st.button("Yes, Delete", key=f"confirm_del_ws_{wid}", type="primary"):
                                try:
                                    res = api_client.delete_workshop(wid)
                                    st.session_state.pop("confirm_delete_ws_id", None)
                                    st.session_state.pop("editing_workshop_id", None)
                                    set_flash("success", res["message"])
                                    st.rerun()
                                except api_client.APIError as exc:
                                    st.error(exc.message)
                        with dc2:
                            if st.button("Cancel", key=f"cancel_del_ws_{wid}"):
                                st.session_state.pop("confirm_delete_ws_id", None)
                                st.rerun()

                    # Inline edit form
                    if st.session_state.get("editing_workshop_id") == wid:
                        st.markdown("---")
                        st.markdown(f"#### Edit Workshop #{wid}")
                        with st.form(key=f"edit_ws_form_{wid}"):
                            ec1, ec2 = st.columns(2)
                            with ec1:
                                e_title = st.text_input("Workshop Title *", value=ws["title"])
                                e_speaker = st.text_input("Resource Person *", value=ws["speaker"])
                                dept_idx = DEPARTMENTS.index(ws["department"]) if ws["department"] in DEPARTMENTS else len(DEPARTMENTS) - 1
                                e_dept = st.selectbox("Department *", DEPARTMENTS, index=dept_idx)
                                e_venue = st.text_input("Venue *", value=ws["venue"])
                            with ec2:
                                e_date = st.date_input("Workshop Date *", value=_parse_date(ws["workshop_date"]))
                                t_col1, t_col2 = st.columns(2)
                                with t_col1:
                                    e_start = st.time_input("Start Time *", value=_parse_time(ws["start_time"]))
                                with t_col2:
                                    e_end = st.time_input("End Time *", value=_parse_time(ws["end_time"]))
                                e_max = st.number_input("Max Participants *", min_value=1, max_value=2000, value=int(ws["max_participants"]))
                                s_idx = WORKSHOP_STATUSES.index(ws["status"]) if ws["status"] in WORKSHOP_STATUSES else 0
                                e_status = st.selectbox("Status *", WORKSHOP_STATUSES, index=s_idx)

                            e_desc = st.text_area("Description", value=ws.get("description") or "")

                            sc1, sc2, _ = st.columns([1.2, 1, 3.5])
                            with sc1:
                                save_clicked = st.form_submit_button("💾 Save Changes", type="primary", use_container_width=True)
                            with sc2:
                                cancel_clicked = st.form_submit_button("Cancel", use_container_width=True)

                            if cancel_clicked:
                                st.session_state.pop("editing_workshop_id", None)
                                st.rerun()

                            if save_clicked:
                                payload = {
                                    "title": e_title,
                                    "description": e_desc,
                                    "speaker": e_speaker,
                                    "department": e_dept,
                                    "workshop_date": e_date.strftime("%Y-%m-%d"),
                                    "start_time": e_start.strftime("%H:%M"),
                                    "end_time": e_end.strftime("%H:%M"),
                                    "venue": e_venue,
                                    "max_participants": int(e_max),
                                    "status": e_status,
                                }
                                try:
                                    api_client.update_workshop(wid, payload)
                                    st.session_state.pop("editing_workshop_id", None)
                                    set_flash("success", f"Workshop '{e_title}' updated successfully!")
                                    st.rerun()
                                except api_client.APIError as exc:
                                    st.error(f"Validation/API Error: {exc.message}")

    # -------------------------------------------------------------------------
    # TAB 2: ADD NEW WORKSHOP
    # -------------------------------------------------------------------------
    with tab_add:
        st.markdown('<div class="war-section-title">➕ Register a New Workshop</div>', unsafe_allow_html=True)
        with st.form("add_workshop_form", clear_on_submit=False):
            c1, c2 = st.columns(2)
            with c1:
                title = st.text_input("Workshop Title *", placeholder="e.g., Full Stack AI with FastAPI & Streamlit")
                speaker = st.text_input("Resource Person / Speaker *", placeholder="e.g., Dr. Arvind Kulkarni")
                department = st.selectbox("Department *", DEPARTMENTS, index=0)
                venue = st.text_input("Venue *", placeholder="e.g., CSE Seminar Hall 1")
            with c2:
                workshop_date = st.date_input("Workshop Date *", value=date.today())
                tc1, tc2 = st.columns(2)
                with tc1:
                    start_time = st.time_input("Start Time *", value=_parse_time("10:00"))
                with tc2:
                    end_time = st.time_input("End Time *", value=_parse_time("13:00"))
                max_participants = st.number_input("Maximum Participants *", min_value=1, max_value=2000, value=60, step=5)
                ws_status = st.selectbox("Status *", WORKSHOP_STATUSES, index=0)

            description = st.text_area(
                "Workshop Description",
                placeholder="Briefly describe topics, prerequisites, and hands-on outcomes...",
                height=95,
            )

            submitted = st.form_submit_button("✅ Create Workshop", type="primary")
            if submitted:
                payload = {
                    "title": title,
                    "description": description,
                    "speaker": speaker,
                    "department": department,
                    "workshop_date": workshop_date.strftime("%Y-%m-%d"),
                    "start_time": start_time.strftime("%H:%M"),
                    "end_time": end_time.strftime("%H:%M"),
                    "venue": venue,
                    "max_participants": int(max_participants),
                    "status": ws_status,
                }
                try:
                    created = api_client.create_workshop(payload)
                    set_flash(
                        "success",
                        f"Workshop '{created['title']}' created with ID #{created['workshop_id']}!",
                    )
                    st.rerun()
                except api_client.APIError as exc:
                    st.error(f"Could not create workshop: {exc.message}")
