"""
Page 3: Student Management (Registration, View, Edit, Delete, Search & Filter).
Prevents duplicate USN entries via FastAPI + SQLite UNIQUE constraint.
"""

import pandas as pd
import streamlit as st

from frontend import api_client
from frontend.ui_components import (
    DEPARTMENTS,
    render_backend_offline_banner,
    render_hero,
    set_flash,
    show_flash_message,
)


def render_students() -> None:
    render_hero(
        "👩‍🎓 Student Management",
        "Register students, manage profiles, search by name or USN, and prevent duplicate USNs.",
        badge="UNIQUE USN ENFORCED",
    )
    show_flash_message()

    tab_list, tab_register = st.tabs(["📋 Student Directory", "➕ Register Student"])

    # -------------------------------------------------------------------------
    # TAB 1: SEARCH, FILTER, VIEW, EDIT, DELETE
    # -------------------------------------------------------------------------
    with tab_list:
        c1, c2, c3 = st.columns([2.2, 1, 1])
        with c1:
            search = st.text_input(
                "Search Students",
                placeholder="Search by student name, USN, or email...",
                key="stu_search",
            )
        with c2:
            dept_filter = st.selectbox("Department", ["All"] + DEPARTMENTS, key="stu_dept_filter")
        with c3:
            sem_label = st.selectbox(
                "Semester",
                ["All"] + [f"Semester {i}" for i in range(1, 9)],
                key="stu_sem_filter",
            )
            sem_val = None if sem_label == "All" else int(sem_label.split()[-1])

        try:
            students = api_client.get_students(
                search=search or None,
                department=dept_filter,
                semester=sem_val,
            )
        except api_client.APIError as exc:
            render_backend_offline_banner(exc.message)
            return

        st.caption(f"Showing **{len(students)}** registered student(s)")

        if not students:
            st.info("No students found matching your criteria.")
        else:
            df = pd.DataFrame(
                [
                    {
                        "Sl. No.": idx,
                        "Student ID": s["student_id"],
                        "Name": s["name"],
                        "USN": s["usn"],
                        "Department": s["department"],
                        "Semester": s["semester"],
                        "Email": s["email"],
                        "Contact Number": s["phone"],
                    }
                    for idx, s in enumerate(students, start=1)
                ]
            )
            st.dataframe(df, use_container_width=True, hide_index=True)

            st.markdown("---")
            st.markdown('<div class="war-section-title">✏️ Edit or Delete a Student</div>', unsafe_allow_html=True)

            student_options = {
                f"{s['usn']} — {s['name']} (ID #{s['student_id']})": s for s in students
            }
            selected_label = st.selectbox(
                "Select a student to manage",
                list(student_options.keys()),
                key="stu_manage_select",
            )
            selected_student = student_options[selected_label]
            sid = selected_student["student_id"]

            col_edit, col_del = st.columns([2.2, 1])

            with col_edit:
                with st.form(f"edit_student_form_{sid}"):
                    ec1, ec2 = st.columns(2)
                    with ec1:
                        e_name = st.text_input("Full Name *", value=selected_student["name"])
                        e_usn = st.text_input("USN *", value=selected_student["usn"])
                        dept_idx = (
                            DEPARTMENTS.index(selected_student["department"])
                            if selected_student["department"] in DEPARTMENTS
                            else len(DEPARTMENTS) - 1
                        )
                        e_dept = st.selectbox("Department *", DEPARTMENTS, index=dept_idx)
                    with ec2:
                        e_sem = st.selectbox(
                            "Semester *",
                            list(range(1, 9)),
                            index=max(0, int(selected_student["semester"]) - 1),
                        )
                        e_email = st.text_input("Email *", value=selected_student["email"])
                        e_phone = st.text_input("Contact Number *", value=selected_student["phone"])

                    if st.form_submit_button("💾 Update Student", type="primary"):
                        try:
                            api_client.update_student(
                                sid,
                                {
                                    "name": e_name,
                                    "usn": e_usn,
                                    "department": e_dept,
                                    "semester": int(e_sem),
                                    "email": e_email,
                                    "phone": e_phone,
                                },
                            )
                            set_flash("success", f"Updated student '{e_name}' ({e_usn.upper()}) successfully!")
                            st.rerun()
                        except api_client.APIError as exc:
                            st.error(f"Update failed: {exc.message}")

            with col_del:
                with st.container(border=True):
                    st.markdown("#### ⚠️ Danger Zone")
                    st.write(
                        f"Delete **{selected_student['name']}** (`{selected_student['usn']}`) "
                        "and all their linked attendance records?"
                    )
                    confirm = st.checkbox(
                        "I confirm deleting this student",
                        key=f"confirm_del_stu_chk_{sid}",
                    )
                    if st.button(
                        "🗑️ Delete Student",
                        key=f"del_stu_btn_{sid}",
                        disabled=not confirm,
                        use_container_width=True,
                    ):
                        try:
                            res = api_client.delete_student(sid)
                            set_flash("success", res["message"])
                            st.rerun()
                        except api_client.APIError as exc:
                            st.error(exc.message)

    # -------------------------------------------------------------------------
    # TAB 2: REGISTER NEW STUDENT
    # -------------------------------------------------------------------------
    with tab_register:
        st.markdown('<div class="war-section-title">➕ Register a New Student</div>', unsafe_allow_html=True)
        with st.form("register_student_form"):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Student Full Name *", placeholder="e.g., Aarav Sharma")
                usn = st.text_input("USN (Unique) *", placeholder="e.g., 1RV23CS099")
                department = st.selectbox("Department *", DEPARTMENTS, index=0)
            with c2:
                semester = st.selectbox("Semester *", list(range(1, 9)), index=4)
                email = st.text_input("Email Address *", placeholder="e.g., aarav@college.edu")
                phone = st.text_input("Contact Number *", placeholder="e.g., 9876543210")

            submitted = st.form_submit_button("✅ Register Student", type="primary")
            if submitted:
                payload = {
                    "name": name,
                    "usn": usn,
                    "department": department,
                    "semester": int(semester),
                    "email": email,
                    "phone": phone,
                }
                try:
                    created = api_client.create_student(payload)
                    set_flash(
                        "success",
                        f"Student '{created['name']}' ({created['usn']}) registered with ID #{created['student_id']}!",
                    )
                    st.rerun()
                except api_client.APIError as exc:
                    if exc.status_code == 409:
                        st.error(f"🚫 Duplicate USN Blocked: {exc.message}")
                    else:
                        st.error(f"Validation/API Error: {exc.message}")
