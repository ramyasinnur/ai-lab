"""
Page 5: Attendance Records
- View all attendance with search & multi-filter
- Toggle status or delete individual records
- Individual student attendance history
- Workshop-wise attendance view
"""

from datetime import date

import pandas as pd
import streamlit as st

from frontend import api_client
from frontend.ui_components import (
    render_backend_offline_banner,
    render_hero,
    render_kpi_card,
    set_flash,
    show_flash_message,
)


def _style_status_cell(val: str) -> str:
    if val == "Present":
        return "background-color: #DCFCE7; color: #166534; font-weight: 700;"
    if val == "Absent":
        return "background-color: #FEE2E2; color: #991B1B; font-weight: 700;"
    return ""


def render_attendance_records() -> None:
    render_hero(
        "🗂️ Attendance Records",
        "Inspect all logs, search by name or USN, filter by workshop/date/status, and view histories.",
        badge="AUDIT & HISTORY",
    )
    show_flash_message()

    try:
        workshops = api_client.get_workshops()
        students = api_client.get_students()
    except api_client.APIError as exc:
        render_backend_offline_banner(exc.message)
        return

    tab_all, tab_student, tab_workshop = st.tabs(
        ["📋 All Records & Filters", "👤 Student Attendance History", "🎓 Workshop-wise View"]
    )

    # -------------------------------------------------------------------------
    # TAB 1: ALL RECORDS WITH FILTERS + EDIT/DELETE
    # -------------------------------------------------------------------------
    with tab_all:
        f1, f2, f3, f4 = st.columns([1.8, 1.5, 1, 1.2])
        with f1:
            search = st.text_input(
                "Search Name or USN",
                placeholder="e.g., Aarav or 1RV23CS001",
                key="ar_search",
            )
        with f2:
            ws_choices = {"All Workshops": None}
            for w in workshops:
                ws_choices[f"#{w['workshop_id']} — {w['title'][:30]}"] = w["workshop_id"]
            ws_label = st.selectbox("Workshop", list(ws_choices.keys()), key="ar_ws")
            ws_filter_id = ws_choices[ws_label]
        with f3:
            status_filter = st.selectbox("Status", ["All", "Present", "Absent"], key="ar_status")
        with f4:
            use_date = st.checkbox("Filter Date", key="ar_use_date")
            date_filter = (
                st.date_input("Date", value=date.today(), key="ar_date").strftime("%Y-%m-%d")
                if use_date
                else None
            )

        try:
            records = api_client.get_attendance(
                workshop_id=ws_filter_id,
                search=search or None,
                status=status_filter,
                date_filter=date_filter,
            )
        except api_client.APIError as exc:
            render_backend_offline_banner(exc.message)
            return

        present_c = sum(1 for r in records if r["attendance_status"] == "Present")
        absent_c = len(records) - present_c
        st.caption(
            f"Found **{len(records)}** record(s) — "
            f"🟢 Present: **{present_c}**  |  🔴 Absent: **{absent_c}**"
        )

        if not records:
            st.info("No attendance records match your selected filters.")
        else:
            df = pd.DataFrame(
                [
                    {
                        "Sl. No.": idx,
                        "ID": r["attendance_id"],
                        "Student Name": r.get("student_name", ""),
                        "USN": r.get("usn", ""),
                        "Dept": r.get("department", ""),
                        "Sem": r.get("semester", ""),
                        "Workshop": r.get("workshop_title", ""),
                        "Status": r["attendance_status"],
                        "Attendance Time": r["attendance_time"],
                    }
                    for idx, r in enumerate(records, start=1)
                ]
            )
            styled_df = df.style.map(_style_status_cell, subset=["Status"])
            st.dataframe(styled_df, use_container_width=True, hide_index=True)

            # Quick record edit / delete panel
            st.markdown("---")
            st.markdown('<div class="war-section-title">🔧 Modify or Delete an Entry</div>', unsafe_allow_html=True)
            rec_options = {
                f"ID #{r['attendance_id']} | {r.get('usn')} — {r.get('student_name')} | "
                f"{(r.get('workshop_title') or '')[:28]} ({r['attendance_status']})": r
                for r in records
            }
            chosen_label = st.selectbox("Select record", list(rec_options.keys()), key="ar_edit_select")
            chosen = rec_options[chosen_label]

            mc1, mc2, mc3 = st.columns([1.2, 1.2, 2.5])
            with mc1:
                new_status = "Absent" if chosen["attendance_status"] == "Present" else "Present"
                if st.button(f"🔄 Flip to {new_status}", type="primary", use_container_width=True):
                    try:
                        api_client.update_attendance(
                            chosen["attendance_id"],
                            {"attendance_status": new_status},
                        )
                        set_flash("success", f"Attendance #{chosen['attendance_id']} changed to {new_status}.")
                        st.rerun()
                    except api_client.APIError as exc:
                        st.error(exc.message)
            with mc2:
                if st.button("🗑️ Delete Record", use_container_width=True):
                    try:
                        res = api_client.delete_attendance(chosen["attendance_id"])
                        set_flash("success", res["message"])
                        st.rerun()
                    except api_client.APIError as exc:
                        st.error(exc.message)

    # -------------------------------------------------------------------------
    # TAB 2: INDIVIDUAL STUDENT ATTENDANCE HISTORY
    # -------------------------------------------------------------------------
    with tab_student:
        if not students:
            st.info("No students registered yet.")
        else:
            stu_map = {f"{s['usn']} — {s['name']} ({s['department']})": s["student_id"] for s in students}
            chosen_stu = st.selectbox("Select Student", list(stu_map.keys()), key="ar_stu_hist")
            stu_id = stu_map[chosen_stu]

            try:
                report = api_client.get_student_report(stu_id)
            except api_client.APIError as exc:
                st.error(exc.message)
                return

            s_info = report["student"]
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_kpi_card("Total Sessions", str(report["total_records"]), f"{s_info['department']} • Sem {s_info['semester']}", "📚", "navy")
            with k2:
                render_kpi_card("Present", str(report["present_count"]), "Attended workshops", "✅", "green")
            with k3:
                render_kpi_card("Absent", str(report["absent_count"]), "Missed workshops", "❌", "red")
            with k4:
                render_kpi_card("Attendance %", f"{report['attendance_percentage']:.2f}%", s_info["usn"], "📈", "violet")

            st.markdown("<div style='height: 12px'></div>", unsafe_allow_html=True)
            if report["records"]:
                df_s = pd.DataFrame(
                    [
                        {
                            "Sl. No.": idx,
                            "Workshop": r.get("workshop_title", ""),
                            "Workshop Date": r.get("workshop_date", ""),
                            "Status": r["attendance_status"],
                            "Marked Time": r["attendance_time"],
                        }
                        for idx, r in enumerate(report["records"], start=1)
                    ]
                )
                st.dataframe(df_s.style.map(_style_status_cell, subset=["Status"]), use_container_width=True, hide_index=True)
            else:
                st.info("No attendance records exist for this student yet.")

    # -------------------------------------------------------------------------
    # TAB 3: WORKSHOP-WISE ATTENDANCE VIEW
    # -------------------------------------------------------------------------
    with tab_workshop:
        if not workshops:
            st.info("No workshops available yet.")
        else:
            ws_map = {f"#{w['workshop_id']} — {w['title']} ({w['workshop_date']})": w["workshop_id"] for w in workshops}
            chosen_ws = st.selectbox("Select Workshop", list(ws_map.keys()), key="ar_ws_hist")
            wid = ws_map[chosen_ws]

            try:
                report = api_client.get_workshop_report(wid)
            except api_client.APIError as exc:
                st.error(exc.message)
                return

            w_info = report["workshop"]
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_kpi_card("Total Marked", str(report["total_records"]), f"{report['unmarked_count']} unmarked", "📝", "navy")
            with k2:
                render_kpi_card("Present", str(report["present_count"]), f"Cap: {w_info['max_participants']}", "✅", "green")
            with k3:
                render_kpi_card("Absent", str(report["absent_count"]), f"Dept: {w_info['department']}", "❌", "red")
            with k4:
                render_kpi_card("Attendance %", f"{report['attendance_percentage']:.2f}%", w_info["status"], "📈", "violet")

            st.markdown("<div style='height: 12px'></div>", unsafe_allow_html=True)
            if report["records"]:
                df_w = pd.DataFrame(
                    [
                        {
                            "Sl. No.": idx,
                            "Student Name": r.get("student_name", ""),
                            "USN": r.get("usn", ""),
                            "Department": r.get("department", ""),
                            "Semester": r.get("semester", ""),
                            "Status": r["attendance_status"],
                            "Time": r["attendance_time"],
                        }
                        for idx, r in enumerate(report["records"], start=1)
                    ]
                )
                st.dataframe(df_w.style.map(_style_status_cell, subset=["Status"]), use_container_width=True, hide_index=True)
            else:
                st.info("No attendance records exist for this workshop yet.")
