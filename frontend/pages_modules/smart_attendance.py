"""
Page 4: Smart Attendance Module (CORE FEATURE)

Features:
- Select workshop and attendance date
- Search registered students by name or USN (+ dept filter)
- Mark individual attendance (Present / Absent toggle buttons)
- Select & mark multiple students at once
- One-click "Mark All Present" (with duplicate prevention / upsert)
- Live Present / Absent / Unmarked totals
- Exact attendance timestamps
- Attractive table:
  Sl. No. | Student Name | USN | Department | Semester | Status | Time | Action
- Green badges for PRESENT and red badges for ABSENT
"""

from datetime import date, datetime
from html import escape

import streamlit as st

from frontend import api_client
from frontend.ui_components import (
    DEPARTMENTS,
    render_backend_offline_banner,
    render_hero,
    render_kpi_card,
    set_flash,
    show_flash_message,
    status_badge_html,
)


def _parse_date(date_str: str) -> date:
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return date.today()


def render_smart_attendance() -> None:
    render_hero(
        "✅ Smart Attendance Module",
        "Fast, duplicate-safe attendance marking with live counters, bulk actions, and instant timestamps.",
        badge="CORE MODULE • NO DUPLICATES",
    )
    show_flash_message()

    try:
        workshops = api_client.get_workshops()
        all_students = api_client.get_students()
    except api_client.APIError as exc:
        render_backend_offline_banner(exc.message)
        return

    if not workshops:
        st.warning("No workshops found. Please create a workshop first in **Workshop Management**.")
        return

    if not all_students:
        st.warning("No students registered yet. Please register students first in **Student Management**.")
        return

    # -------------------------------------------------------------------------
    # CONTROLS: Workshop selector, Date selector, Search, Dept Filter
    # -------------------------------------------------------------------------
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([2.2, 1.1, 1.5, 1])
        with c1:
            ws_map = {
                f"#{w['workshop_id']} — {w['title']} ({w['status']})": w for w in workshops
            }
            selected_ws_label = st.selectbox("🎓 Select Workshop", list(ws_map.keys()), key="sa_ws_select")
            selected_ws = ws_map[selected_ws_label]
            workshop_id = selected_ws["workshop_id"]

        with c2:
            att_date = st.date_input(
                "📅 Attendance Date",
                value=_parse_date(selected_ws["workshop_date"]),
                key=f"sa_date_{workshop_id}",
            )
            att_date_str = att_date.strftime("%Y-%m-%d")

        with c3:
            search_term = st.text_input(
                "🔍 Search Student",
                placeholder="Name or USN...",
                key="sa_search",
            )

        with c4:
            dept_filter = st.selectbox("🏛️ Dept", ["All"] + DEPARTMENTS, key="sa_dept")

        st.caption(
            f"🎤 Speaker: **{selected_ws['speaker']}**  •  "
            f"⏰ {selected_ws['start_time']}–{selected_ws['end_time']}  •  "
            f"📍 Venue: **{selected_ws['venue']}**  •  "
            f"Cap: {selected_ws['max_participants']}"
        )

    # Fetch existing attendance for this workshop and filtered students
    try:
        existing_records = api_client.get_attendance(workshop_id=workshop_id)
        filtered_students = api_client.get_students(
            search=search_term or None,
            department=dept_filter,
        )
    except api_client.APIError as exc:
        render_backend_offline_banner(exc.message)
        return

    existing_by_student = {r["student_id"]: r for r in existing_records}

    # Live KPI totals for this workshop (all students, not just filtered)
    present_total = sum(1 for r in existing_records if r["attendance_status"] == "Present")
    absent_total = sum(1 for r in existing_records if r["attendance_status"] == "Absent")
    unmarked_total = max(0, len(all_students) - len(existing_records))
    marked_total = present_total + absent_total
    rate_pct = (present_total / marked_total * 100.0) if marked_total > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Registered Students", str(len(all_students)), f"Showing {len(filtered_students)} filtered", "👥", "navy")
    with k2:
        render_kpi_card("Present Total", str(present_total), "Green indicator", "✅", "green")
    with k3:
        render_kpi_card("Absent Total", str(absent_total), "Red indicator", "❌", "red")
    with k4:
        render_kpi_card("Unmarked / Rate", f"{rate_pct:.1f}%", f"{unmarked_total} student(s) pending", "⏳", "violet")

    st.markdown("<div style='height: 12px'></div>", unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # ACTION BAR: Mark All Present + Bulk Save Selected
    # -------------------------------------------------------------------------
    if not filtered_students:
        st.info("No students match your current search/department filter.")
        return

    act1, act2, act3, act4 = st.columns([1.4, 1.4, 1.4, 1.6])
    with act1:
        if st.button("✅ Mark All Present", type="primary", use_container_width=True, key="sa_mark_all_present"):
            try:
                target_ids = [s["student_id"] for s in filtered_students]
                res = api_client.mark_all_present(
                    workshop_id=workshop_id,
                    attendance_date=att_date_str,
                    student_ids=target_ids,
                )
                set_flash("success", f"All {len(target_ids)} displayed students marked PRESENT! ({res['message']})")
                st.rerun()
            except api_client.APIError as exc:
                st.error(exc.message)

    with act2:
        if st.button("☑️ Mark Selected Present", use_container_width=True, key="sa_bulk_present"):
            selected_ids = [
                s["student_id"]
                for s in filtered_students
                if st.session_state.get(f"sa_chk_{workshop_id}_{s['student_id']}", False)
            ]
            if not selected_ids:
                st.warning("Select at least one student checkbox below.")
            else:
                try:
                    res = api_client.bulk_mark_attendance(
                        {
                            "workshop_id": workshop_id,
                            "attendance_date": att_date_str,
                            "update_existing": True,
                            "records": [
                                {"student_id": sid, "attendance_status": "Present"}
                                for sid in selected_ids
                            ],
                        }
                    )
                    for sid in selected_ids:
                        st.session_state[f"sa_chk_{workshop_id}_{sid}"] = False
                    set_flash("success", res["message"])
                    st.rerun()
                except api_client.APIError as exc:
                    st.error(exc.message)

    with act3:
        if st.button("🚫 Mark Selected Absent", use_container_width=True, key="sa_bulk_absent"):
            selected_ids = [
                s["student_id"]
                for s in filtered_students
                if st.session_state.get(f"sa_chk_{workshop_id}_{s['student_id']}", False)
            ]
            if not selected_ids:
                st.warning("Select at least one student checkbox below.")
            else:
                try:
                    res = api_client.bulk_mark_attendance(
                        {
                            "workshop_id": workshop_id,
                            "attendance_date": att_date_str,
                            "update_existing": True,
                            "records": [
                                {"student_id": sid, "attendance_status": "Absent"}
                                for sid in selected_ids
                            ],
                        }
                    )
                    for sid in selected_ids:
                        st.session_state[f"sa_chk_{workshop_id}_{sid}"] = False
                    set_flash("success", res["message"])
                    st.rerun()
                except api_client.APIError as exc:
                    st.error(exc.message)

    with act4:
        if st.button("💾 Save Unmarked as Absent", use_container_width=True, key="sa_save_unmarked_absent"):
            unmarked_ids = [
                s["student_id"]
                for s in filtered_students
                if s["student_id"] not in existing_by_student
            ]
            if not unmarked_ids:
                st.info("Every displayed student is already marked.")
            else:
                try:
                    res = api_client.bulk_mark_attendance(
                        {
                            "workshop_id": workshop_id,
                            "attendance_date": att_date_str,
                            "update_existing": False,
                            "records": [
                                {"student_id": sid, "attendance_status": "Absent"}
                                for sid in unmarked_ids
                            ],
                        }
                    )
                    set_flash("success", res["message"])
                    st.rerun()
                except api_client.APIError as exc:
                    st.error(exc.message)

    st.markdown("<div style='height: 10px'></div>", unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # INTERACTIVE ATTENDANCE TABLE
    # Sl. No. | Student Name | USN | Department | Semester | Status | Time | Action
    # -------------------------------------------------------------------------
    st.markdown(
        """
        <div class="war-table-header">
            <div style="display:grid; grid-template-columns: 0.55fr 1.65fr 1.1fr 0.7fr 0.55fr 1.05fr 1.3fr 1.5fr; gap:8px; align-items:center;">
                <span>Sl.</span>
                <span>Student Name</span>
                <span>USN</span>
                <span>Dept</span>
                <span>Sem</span>
                <span>Status</span>
                <span>Time</span>
                <span style="text-align:center;">Action</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for idx, student in enumerate(filtered_students, start=1):
        sid = student["student_id"]
        rec = existing_by_student.get(sid)
        curr_status = rec["attendance_status"] if rec else "Unmarked"
        curr_time = rec["attendance_time"] if rec else "—"

        row_cols = st.columns([0.55, 1.65, 1.1, 0.7, 0.55, 1.05, 1.3, 0.75, 0.75])
        with row_cols[0]:
            st.checkbox(
                f"{idx}",
                key=f"sa_chk_{workshop_id}_{sid}",
                label_visibility="visible",
            )
        with row_cols[1]:
            st.markdown(
                f"<div style='padding-top:8px;font-weight:600;color:#0F172A;'>{escape(student['name'])}</div>",
                unsafe_allow_html=True,
            )
        with row_cols[2]:
            st.markdown(
                f"<div style='padding-top:8px;font-family:monospace;font-size:0.86rem;color:#334155;'>{escape(student['usn'])}</div>",
                unsafe_allow_html=True,
            )
        with row_cols[3]:
            st.markdown(
                f"<div style='padding-top:8px;color:#475569;font-size:0.88rem;'>{escape(student['department'])}</div>",
                unsafe_allow_html=True,
            )
        with row_cols[4]:
            st.markdown(
                f"<div style='padding-top:8px;color:#475569;font-size:0.88rem;'>{student['semester']}</div>",
                unsafe_allow_html=True,
            )
        with row_cols[5]:
            st.markdown(
                f"<div style='padding-top:6px;'>{status_badge_html(curr_status)}</div>",
                unsafe_allow_html=True,
            )
        with row_cols[6]:
            st.markdown(
                f"<div style='padding-top:8px;font-size:0.8rem;color:#64748B;'>{escape(curr_time)}</div>",
                unsafe_allow_html=True,
            )
        with row_cols[7]:
            if st.button(
                "P",
                key=f"sa_p_{workshop_id}_{sid}",
                help=f"Mark {student['name']} Present",
                type="primary" if curr_status == "Present" else "secondary",
                use_container_width=True,
            ):
                try:
                    if rec:
                        api_client.update_attendance(
                            rec["attendance_id"],
                            {"attendance_status": "Present", "attendance_date": att_date_str},
                        )
                    else:
                        api_client.mark_attendance(
                            {
                                "workshop_id": workshop_id,
                                "student_id": sid,
                                "attendance_status": "Present",
                                "attendance_date": att_date_str,
                            }
                        )
                    set_flash("success", f"{student['name']} marked PRESENT.")
                    st.rerun()
                except api_client.APIError as exc:
                    st.error(exc.message)

        with row_cols[8]:
            if st.button(
                "A",
                key=f"sa_a_{workshop_id}_{sid}",
                help=f"Mark {student['name']} Absent",
                use_container_width=True,
            ):
                try:
                    if rec:
                        api_client.update_attendance(
                            rec["attendance_id"],
                            {"attendance_status": "Absent", "attendance_date": att_date_str},
                        )
                    else:
                        api_client.mark_attendance(
                            {
                                "workshop_id": workshop_id,
                                "student_id": sid,
                                "attendance_status": "Absent",
                                "attendance_date": att_date_str,
                            }
                        )
                    set_flash("warning", f"{student['name']} marked ABSENT.")
                    st.rerun()
                except api_client.APIError as exc:
                    st.error(exc.message)

        st.markdown("<hr style='margin:0.2rem 0;border:none;border-top:1px solid #E2E8F0;'/>", unsafe_allow_html=True)

    # Helpful batch commit note
    st.caption(
        "💡 **Duplicate Protection Active:** Clicking **P** or **A** automatically creates a new record "
        "if unmarked, or updates the existing record via `PUT /attendance/{id}` if already saved. "
        "The SQLite database also enforces `UNIQUE(workshop_id, student_id)`."
    )
