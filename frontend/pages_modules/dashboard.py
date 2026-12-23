"""
Page 1: Dashboard
Dynamically displays all KPIs, upcoming workshops, recent activities,
workshop statistics, and interactive Plotly analytics from the FastAPI backend.
"""

from html import escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend import api_client
from frontend.ui_components import (
    render_backend_offline_banner,
    render_hero,
    render_kpi_card,
    status_badge_html,
)


def render_dashboard() -> None:
    render_hero(
        "📊 Executive Dashboard",
        "Real-time attendance insights, workshop schedules, and student participation metrics.",
        badge="LIVE • SQLite + FastAPI",
    )

    try:
        stats = api_client.get_dashboard_stats()
    except api_client.APIError as exc:
        render_backend_offline_banner(exc.message)
        return

    # Row 1: Five dynamic KPI cards
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card(
            "Total Workshops",
            str(stats["total_workshops"]),
            f"{stats['upcoming_workshops_count']} Upcoming • {stats['ongoing_workshops_count']} Ongoing",
            icon="🎓",
            variant="navy",
        )
    with c2:
        render_kpi_card(
            "Registered Students",
            str(stats["total_students"]),
            "Unique USNs verified",
            icon="👩‍🎓",
            variant="blue",
        )
    with c3:
        render_kpi_card(
            "Present Records",
            str(stats["total_present"]),
            f"Of {stats['total_attendance_records']} total marks",
            icon="✅",
            variant="green",
        )
    with c4:
        render_kpi_card(
            "Absent Records",
            str(stats["total_absent"]),
            "Tracked dynamically",
            icon="❌",
            variant="red",
        )
    with c5:
        render_kpi_card(
            "Attendance Rate",
            f"{stats['overall_attendance_percentage']:.1f}%",
            "(Present / Total) × 100",
            icon="📈",
            variant="violet",
        )

    st.markdown("<div style='height: 18px'></div>", unsafe_allow_html=True)

    # Row 2: Interactive Plotly charts
    col_chart1, col_chart2 = st.columns([1.45, 1])

    with col_chart1:
        st.markdown('<div class="war-section-title">📊 Attendance by Workshop</div>', unsafe_allow_html=True)
        ws_stats = stats.get("workshop_statistics", [])
        ws_with_data = [w for w in ws_stats if w["total_marked"] > 0]
        if ws_with_data:
            df_ws = pd.DataFrame(
                [
                    {
                        "Workshop": w["title"][:28] + ("…" if len(w["title"]) > 28 else ""),
                        "Full Title": w["title"],
                        "Present": w["present_count"],
                        "Absent": w["absent_count"],
                        "Rate (%)": w["attendance_percentage"],
                    }
                    for w in ws_with_data
                ]
            )
            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    name="Present",
                    x=df_ws["Workshop"],
                    y=df_ws["Present"],
                    marker_color="#10B981",
                    hovertemplate="<b>%{x}</b><br>Present: %{y}<extra></extra>",
                )
            )
            fig.add_trace(
                go.Bar(
                    name="Absent",
                    x=df_ws["Workshop"],
                    y=df_ws["Absent"],
                    marker_color="#EF4444",
                    hovertemplate="<b>%{x}</b><br>Absent: %{y}<extra></extra>",
                )
            )
            fig.update_layout(
                barmode="group",
                height=340,
                margin=dict(l=16, r=16, t=24, b=40),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                font=dict(family="Inter, sans-serif", color="#0F172A"),
                xaxis=dict(showgrid=False),
                yaxis=dict(gridcolor="#E2E8F0", title="Students"),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No attendance records yet. Mark attendance in Smart Attendance to see workshop analytics.")

    with col_chart2:
        st.markdown('<div class="war-section-title">🎯 Present vs Absent Split</div>', unsafe_allow_html=True)
        if stats["total_attendance_records"] > 0:
            fig_pie = px.pie(
                names=["Present", "Absent"],
                values=[stats["total_present"], stats["total_absent"]],
                hole=0.58,
                color=["Present", "Absent"],
                color_discrete_map={"Present": "#10B981", "Absent": "#EF4444"},
            )
            fig_pie.update_traces(
                textinfo="percent+label",
                textfont_size=13,
                marker=dict(line=dict(color="#FFFFFF", width=3)),
            )
            fig_pie.update_layout(
                height=340,
                margin=dict(l=12, r=12, t=24, b=16),
                paper_bgcolor="#FFFFFF",
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=-0.05, xanchor="center", x=0.5),
                annotations=[
                    dict(
                        text=f"<b>{stats['overall_attendance_percentage']:.1f}%</b><br>Rate",
                        x=0.5,
                        y=0.5,
                        font_size=16,
                        showarrow=False,
                        font_color="#0F172A",
                    )
                ],
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("Overall split will appear once attendance is recorded.")

    # Row 3: Department analytics + Workshop status breakdown
    col_dept, col_status = st.columns([1.45, 1])

    with col_dept:
        st.markdown('<div class="war-section-title">🏛️ Department-wise Attendance Rate</div>', unsafe_allow_html=True)
        dept_data = stats.get("department_distribution", [])
        if dept_data:
            df_dept = pd.DataFrame(dept_data)
            fig_dept = px.bar(
                df_dept,
                x="department",
                y="attendance_percentage",
                text="attendance_percentage",
                color="attendance_percentage",
                color_continuous_scale=["#818CF8", "#6C5CE7", "#4C1D95"],
                labels={"department": "Department", "attendance_percentage": "Attendance %"},
            )
            fig_dept.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            fig_dept.update_layout(
                height=290,
                margin=dict(l=16, r=16, t=20, b=30),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                coloraxis_showscale=False,
                yaxis=dict(range=[0, 115], gridcolor="#E2E8F0"),
                xaxis=dict(showgrid=False),
            )
            st.plotly_chart(fig_dept, use_container_width=True)
        else:
            st.info("Department breakdown will populate after attendance entries are saved.")

    with col_status:
        st.markdown('<div class="war-section-title">📌 Workshop Status Overview</div>', unsafe_allow_html=True)
        status_data = stats.get("status_distribution", [])
        if any(item["count"] > 0 for item in status_data):
            df_status = pd.DataFrame(status_data)
            fig_status = px.bar(
                df_status,
                x="status",
                y="count",
                color="status",
                text="count",
                color_discrete_map={
                    "Upcoming": "#3B82F6",
                    "Ongoing": "#F59E0B",
                    "Completed": "#6C5CE7",
                },
                labels={"status": "Status", "count": "Workshops"},
            )
            fig_status.update_traces(textposition="outside")
            fig_status.update_layout(
                height=290,
                margin=dict(l=16, r=16, t=20, b=30),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                showlegend=False,
                yaxis=dict(gridcolor="#E2E8F0", dtick=1),
                xaxis=dict(showgrid=False),
            )
            st.plotly_chart(fig_status, use_container_width=True)
        else:
            st.info("Add your first workshop to view status distribution.")

    st.markdown("<div style='height: 10px'></div>", unsafe_allow_html=True)

    # Row 4: Upcoming workshops & Recent activities
    col_up, col_act = st.columns(2)

    with col_up:
        st.markdown('<div class="war-section-title">📅 Upcoming Workshops</div>', unsafe_allow_html=True)
        upcoming = stats.get("upcoming_workshops", [])
        if upcoming:
            for ws in upcoming:
                st.markdown(
                    f"""
                    <div class="war-list-item">
                        <div>
                            <div class="war-list-item-title">{escape(ws['title'])}</div>
                            <div class="war-list-item-meta">
                                📅 {escape(ws['workshop_date'])} • ⏰ {escape(ws['start_time'])}–{escape(ws['end_time'])}
                                • 📍 {escape(ws['venue'])}<br/>
                                🎤 {escape(ws['speaker'])} • 🏛️ {escape(ws['department'])} • Cap: {ws['max_participants']}
                            </div>
                        </div>
                        {status_badge_html(ws['status'])}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No upcoming workshops scheduled right now.")

    with col_act:
        st.markdown('<div class="war-section-title">⚡ Recent Attendance Activities</div>', unsafe_allow_html=True)
        activities = stats.get("recent_activities", [])
        if activities:
            for act in activities[:6]:
                st.markdown(
                    f"""
                    <div class="war-list-item">
                        <div>
                            <div class="war-list-item-title">
                                {escape(act.get('student_name') or 'Student')}
                                <span style="color:#64748B; font-weight:500; font-size:0.82rem;">({escape(act.get('usn') or '')})</span>
                            </div>
                            <div class="war-list-item-meta">
                                🎓 {escape((act.get('workshop_title') or '')[:42])}<br/>
                                🕒 {escape(act.get('attendance_time') or '')}
                            </div>
                        </div>
                        {status_badge_html(act.get('attendance_status') or '')}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No recent activity recorded yet.")

    # Row 5: Workshop Statistics Table
    st.markdown("<div style='height: 12px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="war-section-title">📋 Workshop Statistics Summary</div>', unsafe_allow_html=True)
    ws_stats = stats.get("workshop_statistics", [])
    if ws_stats:
        df_summary = pd.DataFrame(
            [
                {
                    "ID": w["workshop_id"],
                    "Workshop Title": w["title"],
                    "Speaker": w["speaker"],
                    "Dept": w["department"],
                    "Date": w["workshop_date"],
                    "Status": w["status"],
                    "Present": w["present_count"],
                    "Absent": w["absent_count"],
                    "Total Marked": w["total_marked"],
                    "Attendance %": f"{w['attendance_percentage']:.2f}%",
                }
                for w in ws_stats
            ]
        )
        st.dataframe(df_summary, use_container_width=True, hide_index=True)
