"""Slotwise – Teacher Availability & Lecture Scheduling System."""

import html
from typing import Any

import pandas as pd
import streamlit as st

from config import (
    APP_NAME,
    APP_TAGLINE,
    CLASS_NAME,
    CSV_COLUMNS,
    DATA_FILE,
    HISTORY_FILE,
    STYLE_FILE,
    SUBJECT_REQUIREMENTS,
    SUBJECTS,
    TIME_SLOTS,
    TOTAL_REQUIRED_LECTURES,
    VALID_AVAILABILITY,
    WORKING_DAYS,
)
from scheduler import (
    clear_lecture_history,
    ensure_csv_exists,
    ensure_history_exists,
    generate_timetable,
    get_week_monday,
    read_csv_records,
    read_lecture_history,
    save_csv_records,
    save_lecture_history,
    validate_availability,
)

PAGES = [
    "Dashboard",
    "Teacher Availability",
    "Availability Records",
    "Generate Timetable",
    "About",
]


def load_custom_css() -> None:
    """Inject custom CSS from assets/style.css."""
    if STYLE_FILE.exists():
        css = STYLE_FILE.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent SaaS-style page header."""
    safe_title = html.escape(title)
    safe_subtitle = html.escape(subtitle)
    st.markdown(
        f"""
        <div class="page-header">
            <h2>{safe_title}</h2>
            <p>{safe_subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: Any, variant: str = "") -> None:
    """Render a single KPI metric card."""
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    variant_class = f" {variant}" if variant else ""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{safe_label}</div>
            <div class="metric-value{variant_class}">{safe_value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_validation_errors(errors: list[str]) -> None:
    """Display CSV validation errors in a clear, readable block."""
    if not errors:
        return
    with st.expander(f"Data Validation Issues ({len(errors)})", expanded=True):
        for err in errors:
            st.error(err)


def check_record_conflicts(
    df: pd.DataFrame,
    teacher: str,
    subject: str,
    day: str,
    time_slot: str,
    exclude_index: int | None = None,
) -> str | None:
    """Validate a single UI entry against existing records before saving."""
    if not teacher.strip():
        return "Teacher name cannot be empty."

    teacher_lower = teacher.strip().lower()
    for idx, row in df.iterrows():
        if exclude_index is not None and int(idx) == exclude_index:
            continue
        existing_teacher = str(row["teacher_name"]).strip().lower()
        existing_subject = str(row["subject"]).strip()
        existing_day = str(row["day"]).strip()
        existing_slot = str(row["time_slot"]).strip()

        if existing_teacher == teacher_lower:
            if existing_subject != subject:
                return (
                    f"Teacher '{teacher.strip()}' is already assigned to '{existing_subject}'. "
                    "Each teacher can only teach one subject."
                )
            if existing_day == day and existing_slot == time_slot:
                return (
                    f"A record for '{teacher.strip()}' on {day} ({time_slot}) already exists."
                )

    return None


def render_dashboard() -> None:
    """Page A: Dashboard with live CSV and scheduling statistics."""
    render_page_header(
        "Dashboard",
        f"Weekly overview for {CLASS_NAME} based on live availability data.",
    )

    result = generate_timetable(DATA_FILE)
    summary = result["summary"]
    errors = result["errors"]
    pending_df = result["pending_df"]

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        render_metric_card("Total Teachers", summary["total_teachers"], "primary")
    with col2:
        render_metric_card("Availability Records", summary["total_records"])
    with col3:
        render_metric_card("Required Lectures", summary["total_required"])
    with col4:
        render_metric_card("Scheduled Lectures", summary["total_scheduled"], "success")
    with col5:
        pending_variant = "warning" if summary["total_pending"] > 0 else "success"
        render_metric_card("Pending Lectures", summary["total_pending"], pending_variant)

    st.markdown("<br>", unsafe_allow_html=True)
    show_validation_errors(errors)

    if summary["total_records"] == 0:
        st.info(
            "No teacher availability records found in `data.csv` yet. "
            "Go to **Teacher Availability** in the sidebar to add your first record."
        )
        return

    left_col, right_col = st.columns([1.2, 1])
    with left_col:
        st.subheader("Subject-Wise Scheduling Status")
        st.dataframe(pending_df, use_container_width=True, hide_index=True)

    with right_col:
        st.subheader("Weekly Rules Summary")
        st.markdown(
            f"""
            <div class="section-card">
                <p><strong>Class:</strong> {CLASS_NAME}</p>
                <p><strong>Working Days:</strong> Monday, Tuesday, Thursday, Friday, Saturday, Sunday</p>
                <p><strong>Holiday:</strong> Wednesday (no lectures)</p>
                <p><strong>Time Slots:</strong> 4:00-5:30 PM, 5:30-7:00 PM (1.5 hrs each)</p>
                <p><strong>Concurrency:</strong> Maximum 1 lecture per time slot</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_teacher_availability() -> None:
    """Page B: Add (manual per-day slots or CSV import), view, edit, and delete records."""
    render_page_header(
        "Teacher Availability",
        "Add availability manually (per-day time slots) or import from a CSV file.",
    )

    raw_df, read_errors = read_csv_records(DATA_FILE)
    if read_errors:
        show_validation_errors(read_errors)

    manual_tab, csv_tab = st.tabs(["Manual Entry (By Day & Slot)", "Import from CSV"])

    with manual_tab:
        st.subheader("Add Teacher Availability")
        st.caption(
            "Select different time slots for each working day (e.g. 4:00-5:30 PM on Monday, "
            "5:30-7:00 PM on Tuesday)."
        )
        with st.form("add_availability_form", clear_on_submit=True):
            c1, c2, c3 = st.columns([1.5, 1.2, 0.9])
            with c1:
                teacher_name = st.text_input("Teacher Name", placeholder="e.g. Teacher A")
            with c2:
                subject = st.selectbox("Subject", SUBJECTS)
            with c3:
                availability = st.selectbox("Available?", VALID_AVAILABILITY)

            st.markdown("**Select Available Time Slots Per Day:**")
            day_slot_selections: dict[str, dict[str, bool]] = {}
            for day in WORKING_DAYS:
                d_col, s1_col, s2_col = st.columns([1.2, 1.2, 1.2])
                with d_col:
                    st.markdown(f"**{day}**")
                with s1_col:
                    slot1_checked = st.checkbox(
                        TIME_SLOTS[0], key=f"add_{day}_slot0"
                    )
                with s2_col:
                    slot2_checked = st.checkbox(
                        TIME_SLOTS[1], key=f"add_{day}_slot1"
                    )
                day_slot_selections[day] = {
                    TIME_SLOTS[0]: slot1_checked,
                    TIME_SLOTS[1]: slot2_checked,
                }

            submitted = st.form_submit_button("Save Record(s)", type="primary")
            if submitted:
                cleaned_name = teacher_name.strip()
                selected_pairs = [
                    (day, slot)
                    for day in WORKING_DAYS
                    for slot in TIME_SLOTS
                    if day_slot_selections[day][slot]
                ]

                if not cleaned_name:
                    st.error("Teacher name cannot be empty.")
                elif not selected_pairs:
                    st.error("Please select at least one day and time slot.")
                else:
                    new_rows: list[dict[str, str]] = []
                    skipped_messages: list[str] = []
                    subject_error: str | None = None

                    working_df = raw_df.copy()
                    for day, time_slot in selected_pairs:
                        conflict = check_record_conflicts(
                            working_df, cleaned_name, subject, day, time_slot
                        )
                        if conflict:
                            if "already assigned to" in conflict:
                                subject_error = conflict
                                break
                            skipped_messages.append(conflict)
                        else:
                            row_dict = {
                                "teacher_name": cleaned_name,
                                "subject": subject,
                                "day": day,
                                "time_slot": time_slot,
                                "availability": availability,
                            }
                            new_rows.append(row_dict)
                            working_df = pd.concat(
                                [working_df, pd.DataFrame([row_dict], columns=CSV_COLUMNS)],
                                ignore_index=True,
                            )

                    if subject_error:
                        st.error(subject_error)
                    elif not new_rows:
                        st.warning(
                            "No new records were added because all selected day/slot combinations already exist."
                        )
                    else:
                        save_csv_records(working_df, DATA_FILE)
                        st.success(
                            f"Saved {len(new_rows)} availability record(s) for {cleaned_name}."
                        )
                        if skipped_messages:
                            st.info(
                                f"Skipped {len(skipped_messages)} duplicate day/slot combination(s)."
                            )
                        st.rerun()

    with csv_tab:
        st.subheader("Add Records via CSV Upload")
        st.caption(
            "Upload a CSV file with columns: `teacher_name, subject, day, time_slot, availability`."
        )
        sample_csv = pd.DataFrame(
            [
                {
                    "teacher_name": "Teacher A",
                    "subject": "Mathematics",
                    "day": "Monday",
                    "time_slot": "4:00-5:30 PM",
                    "availability": "Yes",
                },
                {
                    "teacher_name": "Teacher A",
                    "subject": "Mathematics",
                    "day": "Tuesday",
                    "time_slot": "5:30-7:00 PM",
                    "availability": "Yes",
                },
            ],
            columns=CSV_COLUMNS,
        ).to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Sample CSV Template",
            data=sample_csv,
            file_name="slotwise_sample_template.csv",
            mime="text/csv",
        )

        uploaded_file = st.file_uploader(
            "Choose a CSV file", type=["csv"], key="csv_upload_widget"
        )
        if uploaded_file is not None:
            try:
                upload_df = pd.read_csv(uploaded_file, dtype=str, keep_default_na=False)
                upload_df.columns = [str(col).strip() for col in upload_df.columns]
                missing_cols = [col for col in CSV_COLUMNS if col not in upload_df.columns]
                if missing_cols:
                    st.error(
                        f"Uploaded CSV is missing required column(s): {', '.join(missing_cols)}."
                    )
                else:
                    upload_df = upload_df[CSV_COLUMNS].copy()
                    for col in CSV_COLUMNS:
                        upload_df[col] = upload_df[col].astype(str).str.strip()

                    valid_upload_df, upload_errors = validate_availability(upload_df)
                    show_validation_errors(upload_errors)

                    if not valid_upload_df.empty:
                        st.write("Valid records ready to import:")
                        st.dataframe(
                            valid_upload_df, use_container_width=True, hide_index=True
                        )

                        if st.button("Import & Save CSV Records", type="primary"):
                            working_df = raw_df.copy()
                            added_count = 0
                            skipped_count = 0
                            conflict_errors: list[str] = []

                            for _, row in valid_upload_df.iterrows():
                                conflict = check_record_conflicts(
                                    working_df,
                                    row["teacher_name"],
                                    row["subject"],
                                    row["day"],
                                    row["time_slot"],
                                )
                                if conflict:
                                    if "already assigned to" in conflict:
                                        conflict_errors.append(conflict)
                                    else:
                                        skipped_count += 1
                                else:
                                    working_df = pd.concat(
                                        [
                                            working_df,
                                            pd.DataFrame([row.to_dict()], columns=CSV_COLUMNS),
                                        ],
                                        ignore_index=True,
                                    )
                                    added_count += 1

                            if conflict_errors:
                                for err in dict.fromkeys(conflict_errors):
                                    st.error(err)
                            if added_count > 0:
                                save_csv_records(working_df, DATA_FILE)
                                st.success(
                                    f"Imported {added_count} record(s) into data.csv."
                                )
                                if skipped_count > 0:
                                    st.info(
                                        f"Skipped {skipped_count} duplicate record(s)."
                                    )
                                st.rerun()
                            elif skipped_count > 0 and not conflict_errors:
                                st.warning(
                                    "All uploaded records already exist in data.csv."
                                )
            except Exception as exc:
                st.error(f"Could not process uploaded CSV: {exc}")

    st.markdown("---")
    st.subheader("Existing Records")

    if raw_df.empty:
        st.info("No availability records yet. Use the form above to add a record.")
        return

    st.dataframe(raw_df, use_container_width=True, hide_index=True)

    record_options = {
        idx: (
            f"#{idx + 1} | {row['teacher_name']} | {row['subject']} | "
            f"{row['day']} | {row['time_slot']} | {row['availability']}"
        )
        for idx, row in raw_df.iterrows()
    }

    edit_tab, delete_tab = st.tabs(["Edit Record", "Delete Record"])

    with edit_tab:
        selected_edit_idx = st.selectbox(
            "Select a record to edit",
            options=list(record_options.keys()),
            format_func=lambda idx: record_options[idx],
            key="edit_select_idx",
        )
        selected_row = raw_df.loc[selected_edit_idx]

        with st.form("edit_availability_form"):
            ec1, ec2, ec3, ec4, ec5 = st.columns([1.5, 1.2, 1.2, 1.2, 0.9])
            with ec1:
                edit_name = st.text_input(
                    "Teacher Name", value=str(selected_row["teacher_name"])
                )
            with ec2:
                subj_idx = (
                    SUBJECTS.index(selected_row["subject"])
                    if selected_row["subject"] in SUBJECTS
                    else 0
                )
                edit_subject = st.selectbox("Subject", SUBJECTS, index=subj_idx)
            with ec3:
                day_idx = (
                    WORKING_DAYS.index(selected_row["day"])
                    if selected_row["day"] in WORKING_DAYS
                    else 0
                )
                edit_day = st.selectbox("Day", WORKING_DAYS, index=day_idx)
            with ec4:
                slot_idx = (
                    TIME_SLOTS.index(selected_row["time_slot"])
                    if selected_row["time_slot"] in TIME_SLOTS
                    else 0
                )
                edit_slot = st.selectbox("Time Slot", TIME_SLOTS, index=slot_idx)
            with ec5:
                avail_idx = (
                    VALID_AVAILABILITY.index(selected_row["availability"])
                    if selected_row["availability"] in VALID_AVAILABILITY
                    else 0
                )
                edit_avail = st.selectbox(
                    "Available?", VALID_AVAILABILITY, index=avail_idx
                )

            save_edit = st.form_submit_button("Update Record", type="primary")
            if save_edit:
                cleaned_edit_name = edit_name.strip()
                conflict = check_record_conflicts(
                    raw_df,
                    cleaned_edit_name,
                    edit_subject,
                    edit_day,
                    edit_slot,
                    exclude_index=int(selected_edit_idx),
                )
                if conflict:
                    st.error(conflict)
                else:
                    updated_df = raw_df.copy()
                    updated_df.loc[selected_edit_idx] = {
                        "teacher_name": cleaned_edit_name,
                        "subject": edit_subject,
                        "day": edit_day,
                        "time_slot": edit_slot,
                        "availability": edit_avail,
                    }
                    save_csv_records(updated_df, DATA_FILE)
                    st.success("Record updated successfully.")
                    st.rerun()

    with delete_tab:
        selected_del_idx = st.selectbox(
            "Select a record to delete",
            options=list(record_options.keys()),
            format_func=lambda idx: record_options[idx],
            key="delete_select_idx",
        )
        if st.button("Delete Selected Record", type="secondary"):
            updated_df = raw_df.drop(index=selected_del_idx).reset_index(drop=True)
            save_csv_records(updated_df, DATA_FILE)
            st.success("Record deleted successfully.")
            st.rerun()


def render_availability_records() -> None:
    """Page C: Search, filter, view, and download availability records."""
    render_page_header(
        "Availability Records",
        "Search, filter, and export all teacher availability records from data.csv.",
    )

    raw_df, read_errors = read_csv_records(DATA_FILE)
    _, validation_errors = validate_availability(raw_df)
    show_validation_errors(read_errors + validation_errors)

    if raw_df.empty:
        st.info("`data.csv` is currently empty. Add records under **Teacher Availability**.")
        return

    f1, f2, f3 = st.columns([1.5, 1, 1])
    with f1:
        search_teacher = st.text_input(
            "Search by Teacher", placeholder="Type teacher name..."
        )
    with f2:
        subject_filter = st.selectbox("Filter by Subject", ["All"] + SUBJECTS)
    with f3:
        day_filter = st.selectbox("Filter by Day", ["All"] + WORKING_DAYS)

    filtered_df = raw_df.copy()
    if search_teacher.strip():
        query = search_teacher.strip().lower()
        filtered_df = filtered_df[
            filtered_df["teacher_name"].str.lower().str.contains(query, na=False)
        ]
    if subject_filter != "All":
        filtered_df = filtered_df[filtered_df["subject"] == subject_filter]
    if day_filter != "All":
        filtered_df = filtered_df[filtered_df["day"] == day_filter]

    st.caption(f"Showing {len(filtered_df)} of {len(raw_df)} records")
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)

    csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Availability Records (CSV)",
        data=csv_bytes,
        file_name="slotwise_availability_records.csv",
        mime="text/csv",
    )


def render_generate_timetable() -> None:
    """Page D: Generate fresh weekly timetable, log weekly dates, show pending lectures, and export CSV."""
    render_page_header(
        "Generate Timetable",
        f"Automatically schedule {TOTAL_REQUIRED_LECTURES} weekly lectures for {CLASS_NAME} and track lecture dates by week.",
    )

    w_col1, w_col2 = st.columns([1, 2])
    with w_col1:
        selected_date = st.date_input(
            "Select Any Date in Target Week",
            value=get_week_monday(),
        )
    week_monday = get_week_monday(selected_date)
    week_sunday = week_monday + pd.Timedelta(days=6)
    with w_col2:
        st.markdown("<br>", unsafe_allow_html=True)
        st.info(
            f"Target Week: **{week_monday.isoformat()} to {week_sunday.isoformat()}** "
            "(Monday–Sunday, Wednesday Holiday)"
        )

    if st.button("Generate Weekly Timetable", type="primary"):
        st.session_state.pop("generated_result", None)
        fresh_result = generate_timetable(DATA_FILE, week_start_date=week_monday)
        st.session_state["generated_result"] = fresh_result
        if not fresh_result["timetable_df"].empty:
            save_lecture_history(
                fresh_result["timetable_df"],
                fresh_result["week_start"],
                fresh_result["week_label"],
                HISTORY_FILE,
            )

    result = st.session_state.get("generated_result")
    if result is not None:
        errors = result["errors"]
        summary = result["summary"]
        timetable_df = result["timetable_df"]
        pending_df = result["pending_df"]

        show_validation_errors(errors)

        c1, c2, c3 = st.columns(3)
        with c1:
            render_metric_card("Total Lectures Required", summary["total_required"])
        with c2:
            render_metric_card("Total Lectures Scheduled", summary["total_scheduled"], "success")
        with c3:
            pending_variant = "warning" if summary["total_pending"] > 0 else "success"
            render_metric_card("Total Pending Lectures", summary["total_pending"], pending_variant)

        st.markdown("<br>", unsafe_allow_html=True)

        if summary["total_records"] == 0:
            st.warning(
                "No availability records found in `data.csv`. "
                "All 12 weekly lectures are currently pending."
            )
        elif summary["total_pending"] == 0:
            st.success(
                f"All 12 weekly lectures for {result['week_label']} have been successfully scheduled!"
            )
        else:
            st.warning(
                f"Scheduled {summary['total_scheduled']} of {summary['total_required']} lectures "
                f"for {result['week_label']}. {summary['total_pending']} lecture(s) remain pending "
                "due to insufficient teacher availability or slot conflicts."
            )

        st.subheader(f"Weekly Timetable ({result['week_label']})")
        if timetable_df.empty:
            st.info("No valid lectures could be scheduled with the current availability data.")
        else:
            st.dataframe(timetable_df, use_container_width=True, hide_index=True)

            # Weekly Grid View (Monday - Sunday with Wednesday marked as Holiday)
            all_week_days = [
                ("Monday", 0),
                ("Tuesday", 1),
                ("Wednesday", 2),
                ("Thursday", 3),
                ("Friday", 4),
                ("Saturday", 5),
                ("Sunday", 6),
            ]
            monday_dt = pd.to_datetime(result["week_start"]).date()
            grid_rows = []
            for day_name, offset in all_week_days:
                day_date = (monday_dt + pd.Timedelta(days=offset)).isoformat()
                row_data: dict[str, str] = {"Date": day_date, "Day": day_name}
                for slot_name in TIME_SLOTS:
                    if day_name == "Wednesday":
                        row_data[slot_name] = "Holiday"
                    else:
                        match = timetable_df[
                            (timetable_df["Day"] == day_name)
                            & (timetable_df["Time"] == slot_name)
                        ]
                        if match.empty:
                            row_data[slot_name] = "Unassigned"
                        else:
                            rec = match.iloc[0]
                            row_data[slot_name] = f"{rec['Subject']} ({rec['Teacher']})"
                grid_rows.append(row_data)

            st.subheader("Weekly Grid View")
            st.dataframe(pd.DataFrame(grid_rows), use_container_width=True, hide_index=True)

            timetable_csv = timetable_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download Timetable (CSV)",
                data=timetable_csv,
                file_name=f"slotwise_timetable_{result['week_start']}.csv",
                mime="text/csv",
            )

        st.markdown("---")
        st.subheader("Unassigned & Subject-Wise Pending Lectures")
        unassigned_only = pending_df[pending_df["Pending"] > 0]
        if unassigned_only.empty:
            st.markdown(
                '<span class="badge-success">0 Pending Lectures — All Subjects Fully Scheduled</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<span class="badge-pending">{summary["total_pending"]} Pending Lecture(s)</span>',
                unsafe_allow_html=True,
            )
        st.markdown("<br>", unsafe_allow_html=True)
        st.dataframe(pending_df, use_container_width=True, hide_index=True)
    else:
        st.info(
            "Select the target week above and click **Generate Weekly Timetable** to read "
            "`data.csv`, generate a fresh schedule, and record the lecture dates."
        )

    st.markdown("---")
    st.subheader("Teacher Lecture History (Recorded Weeks & Dates)")
    history_df = read_lecture_history(HISTORY_FILE)
    if history_df.empty:
        st.info("No weekly lectures recorded yet. Generate a timetable to record its dates here.")
    else:
        h1, h2 = st.columns(2)
        with h1:
            teachers_list = ["All"] + sorted(history_df["teacher_name"].unique().tolist())
            hist_teacher = st.selectbox("Filter History by Teacher", teachers_list)
        with h2:
            weeks_list = ["All"] + sorted(history_df["week_label"].unique().tolist(), reverse=True)
            hist_week = st.selectbox("Filter History by Week", weeks_list)

        filtered_hist = history_df.copy()
        if hist_teacher != "All":
            filtered_hist = filtered_hist[filtered_hist["teacher_name"] == hist_teacher]
        if hist_week != "All":
            filtered_hist = filtered_hist[filtered_hist["week_label"] == hist_week]

        teacher_counts = (
            filtered_hist.groupby(["teacher_name", "subject"], as_index=False)
            .size()
            .rename(columns={"teacher_name": "Teacher", "subject": "Subject", "size": "Total Lectures"})
        )
        st.caption("Total Lectures per Teacher (Selected Scope)")
        st.dataframe(teacher_counts, use_container_width=True, hide_index=True)

        st.caption(f"Detailed Lecture Log ({len(filtered_hist)} record(s))")
        st.dataframe(filtered_hist, use_container_width=True, hide_index=True)

        dl_col, clr_col = st.columns([1, 1])
        with dl_col:
            hist_csv = filtered_hist.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download Lecture History (CSV)",
                data=hist_csv,
                file_name="slotwise_lecture_history.csv",
                mime="text/csv",
            )
        with clr_col:
            if st.button("Clear Lecture History", type="secondary"):
                clear_lecture_history(HISTORY_FILE)
                st.success("Lecture history cleared.")
                st.rerun()


def render_about() -> None:
    """Page E: Project overview, technologies used, and CSV scheduling explanation."""
    render_page_header(
        "About Slotwise",
        APP_TAGLINE,
    )

    st.markdown(
        """
        <div class="section-card">
            <h3>Project Overview</h3>
            <p>
                <strong>Slotwise</strong> is a lightweight, CSV-based teacher availability
                and weekly lecture scheduling application built for coaching institutes.
                It helps receptionists record teacher availability and automatically build
                a conflict-free weekly timetable for <strong>Class 10 CBSE</strong>.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            """
            <div class="section-card">
                <h4>Technologies Used</h4>
                <ul>
                    <li><strong>Python</strong> – Core scheduling logic and validation</li>
                    <li><strong>Streamlit</strong> – Interactive web dashboard</li>
                    <li><strong>Pandas</strong> – CSV reading, filtering, and processing</li>
                    <li><strong>CSV</strong> – Simple, portable local data storage (<code>data.csv</code>)</li>
                    <li><strong>Custom CSS</strong> – Clean SaaS-style interface</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            """
            <div class="section-card">
                <h4>How CSV-Based Scheduling Works</h4>
                <ol>
                    <li>Teacher availability is saved in <code>data.csv</code>.</li>
                    <li>Slotwise validates every row (subjects, working days, time slots, duplicates, and single-subject-per-teacher rule).</li>
                    <li>Wednesday is excluded as a weekly holiday, leaving 12 valid 1.5-hour slots across 6 working days.</li>
                    <li>The scheduler matches required subject lectures to available slots without overlapping any two lectures.</li>
                    <li>Any lecture without a valid available slot is clearly reported as pending.</li>
                </ol>
            </div>
            """,
            unsafe_allow_html=True,
        )


def main() -> None:
    """Configure Streamlit app, render sidebar navigation, and route pages."""
    st.set_page_config(
        page_title=f"{APP_NAME} – {APP_TAGLINE}",
        page_icon="📅",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    ensure_csv_exists(DATA_FILE)
    ensure_history_exists(HISTORY_FILE)
    load_custom_css()

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-brand">
                <h1>{APP_NAME}</h1>
                <p>{APP_TAGLINE}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio("Navigation", PAGES, label_visibility="visible")

        st.markdown(
            f"""
            <div class="sidebar-meta">
                <strong>Batch:</strong> {CLASS_NAME}<br>
                <strong>Weekly Target:</strong> {TOTAL_REQUIRED_LECTURES} Lectures<br>
                <strong>Holiday:</strong> Wednesday<br>
                <strong>Storage:</strong> <code>data.csv</code>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if selected_page == "Dashboard":
        render_dashboard()
    elif selected_page == "Teacher Availability":
        render_teacher_availability()
    elif selected_page == "Availability Records":
        render_availability_records()
    elif selected_page == "Generate Timetable":
        render_generate_timetable()
    elif selected_page == "About":
        render_about()


if __name__ == "__main__":
    main()
