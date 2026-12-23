"""
Page 6: Reports and Analytics
- Workshop-wise attendance report
- Student-wise attendance report
- Date-wise report
- Present/Absent totals & percentage formula: (Present / Total) * 100
- CSV & formatted PDF downloads via FastAPI backend
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend import api_client
from frontend.ui_components import (
    render_backend_offline_banner,
    render_hero,
    render_kpi_card,
)


def render_reports() -> None:
    render_hero(
        "📈 Reports & Analytics",
        "Export-ready workshop, student, and date-wise attendance reports in CSV and PDF formats.",
        badge="CSV + PDF EXPORTS",
    )

    try:
        dashboard = api_client.get_dashboard_stats()
        workshops = api_client.get_workshops()
        students = api_client.get_students()
        date_wise = api_client.get_date_wise_report()
    except api_client.APIError as exc:
        render_backend_offline_banner(exc.message)
        return

    # Overall formula banner
    st.info(
        f"**Formula Used:** Attendance Percentage = `(Present Records / Total Attendance Records) × 100`  "
        f"→  `({dashboard['total_present']} / {dashboard['total_attendance_records']}) × 100` "
        f"= **{dashboard['overall_attendance_percentage']:.2f}%**"
    )

    tab_ws, tab_stu, tab_date, tab_export = st.tabs(
        ["🎓 Workshop-wise", "👩‍🎓 Student-wise", "📅 Date-wise", "⬇️ Export Center (CSV / PDF)"]
    )

    # -------------------------------------------------------------------------
    # TAB 1: WORKSHOP-WISE REPORT
    # -------------------------------------------------------------------------
    with tab_ws:
        if not workshops:
            st.info("No workshops available.")
        else:
            df_ws = pd.DataFrame(
                [
                    {
                        "Workshop ID": w["workshop_id"],
                        "Title": w["title"],
                        "Department": w["department"],
                        "Date": w["workshop_date"],
                        "Status": w["status"],
                        "Present": w["present_count"],
                        "Absent": w["absent_count"],
                        "Total Records": w["total_marked"],
                        "Attendance %": w["attendance_percentage"],
                    }
                    for w in workshops
                ]
            )
            st.dataframe(
                df_ws.style.format({"Attendance %": "{:.2f}%"}),
                use_container_width=True,
                hide_index=True,
            )

            marked_df = df_ws[df_ws["Total Records"] > 0]
            if not marked_df.empty:
                fig = px.bar(
                    marked_df,
                    x="Title",
                    y="Attendance %",
                    text="Attendance %",
                    color="Attendance %",
                    color_continuous_scale=["#FCA5A5", "#6C5CE7", "#10B981"],
                )
                fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                fig.update_layout(
                    height=340,
                    yaxis=dict(range=[0, 118], gridcolor="#E2E8F0"),
                    xaxis=dict(showgrid=False, title=""),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                    coloraxis_showscale=False,
                )
                st.plotly_chart(fig, use_container_width=True)

            st.markdown("#### Detailed Single Workshop Export")
            ws_map = {f"#{w['workshop_id']} — {w['title']}": w["workshop_id"] for w in workshops}
            ws_sel = st.selectbox("Choose workshop", list(ws_map.keys()), key="rep_ws_sel")
            wid = ws_map[ws_sel]
            try:
                dl1, dl2, _ = st.columns([1.2, 1.2, 3])
                with dl1:
                    st.download_button(
                        "📄 Download Workshop CSV",
                        data=api_client.export_csv(workshop_id=wid),
                        file_name=f"workshop_{wid}_attendance.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
                with dl2:
                    st.download_button(
                        "📕 Download Workshop PDF",
                        data=api_client.export_pdf(workshop_id=wid),
                        file_name=f"workshop_{wid}_attendance.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
            except api_client.APIError as exc:
                st.error(exc.message)

    # -------------------------------------------------------------------------
    # TAB 2: STUDENT-WISE REPORT
    # -------------------------------------------------------------------------
    with tab_stu:
        if not students:
            st.info("No students registered yet.")
        else:
            rows = []
            for s in students:
                rep = api_client.get_student_report(s["student_id"])
                rows.append(
                    {
                        "Student ID": s["student_id"],
                        "Name": s["name"],
                        "USN": s["usn"],
                        "Department": s["department"],
                        "Semester": s["semester"],
                        "Present": rep["present_count"],
                        "Absent": rep["absent_count"],
                        "Total Records": rep["total_records"],
                        "Attendance %": rep["attendance_percentage"],
                    }
                )
            df_stu = pd.DataFrame(rows).sort_values(by="Attendance %", ascending=False)
            st.dataframe(
                df_stu.style.format({"Attendance %": "{:.2f}%"}),
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("#### Individual Student Export")
            stu_map = {f"{s['usn']} — {s['name']}": s["student_id"] for s in students}
            stu_sel = st.selectbox("Choose student", list(stu_map.keys()), key="rep_stu_sel")
            sid = stu_map[stu_sel]
            try:
                dl1, dl2, _ = st.columns([1.2, 1.2, 3])
                with dl1:
                    st.download_button(
                        "📄 Download Student CSV",
                        data=api_client.export_csv(student_id=sid),
                        file_name=f"student_{sid}_attendance.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
                with dl2:
                    st.download_button(
                        "📕 Download Student PDF",
                        data=api_client.export_pdf(student_id=sid),
                        file_name=f"student_{sid}_attendance.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
            except api_client.APIError as exc:
                st.error(exc.message)

    # -------------------------------------------------------------------------
    # TAB 3: DATE-WISE REPORT
    # -------------------------------------------------------------------------
    with tab_date:
        if not date_wise:
            st.info("No date-wise attendance data yet.")
        else:
            df_d = pd.DataFrame(
                [
                    {
                        "Date": item["attendance_date"],
                        "Workshops": item["workshops_count"],
                        "Present": item["present_count"],
                        "Absent": item["absent_count"],
                        "Total Records": item["total_records"],
                        "Attendance %": item["attendance_percentage"],
                    }
                    for item in date_wise
                ]
            )
            st.dataframe(
                df_d.style.format({"Attendance %": "{:.2f}%"}),
                use_container_width=True,
                hide_index=True,
            )

            fig_line = px.line(
                df_d.sort_values("Date"),
                x="Date",
                y="Attendance %",
                markers=True,
                line_shape="spline",
                title="Attendance Percentage Trend by Date",
            )
            fig_line.update_traces(line_color="#6C5CE7", marker=dict(size=9, color="#0F172A"))
            fig_line.update_layout(
                height=320,
                yaxis=dict(range=[0, 108], gridcolor="#E2E8F0"),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
            )
            st.plotly_chart(fig_line, use_container_width=True)

    # -------------------------------------------------------------------------
    # TAB 4: EXPORT CENTER
    # -------------------------------------------------------------------------
    with tab_export:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Total Records", str(dashboard["total_attendance_records"]), "Exportable rows", "🗂️", "navy")
        with c2:
            render_kpi_card("Present", str(dashboard["total_present"]), "Verified marks", "✅", "green")
        with c3:
            render_kpi_card("Absent", str(dashboard["total_absent"]), "Missed marks", "❌", "red")
        with c4:
            render_kpi_card("Overall %", f"{dashboard['overall_attendance_percentage']:.2f}%", "Dynamic calculation", "📈", "violet")

        st.markdown("<div style='height: 16px'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("### 📦 Download Complete Attendance Report")
            st.write(
                "Generate an official snapshot of **all** attendance records across every workshop "
                "directly from the FastAPI backend."
            )
            try:
                all_csv = api_client.export_csv()
                all_pdf = api_client.export_pdf()
                ec1, ec2, _ = st.columns([1.3, 1.3, 2.5])
                with ec1:
                    st.download_button(
                        "📄 Download Full CSV Report",
                        data=all_csv,
                        file_name="workshop_attendance_full_report.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
                with ec2:
                    st.download_button(
                        "📕 Download Full PDF Report",
                        data=all_pdf,
                        file_name="workshop_attendance_full_report.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
            except api_client.APIError as exc:
                st.error(f"Export failed: {exc.message}")
