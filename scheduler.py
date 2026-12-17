"""CSV validation and weekly timetable scheduling logic for Slotwise."""

from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from config import (
    CLASS_NAME,
    CSV_COLUMNS,
    DATA_FILE,
    HISTORY_COLUMNS,
    HISTORY_FILE,
    HOLIDAY_DAYS,
    SUBJECT_REQUIREMENTS,
    SUBJECTS,
    TIME_SLOTS,
    TOTAL_REQUIRED_LECTURES,
    VALID_AVAILABILITY,
    WORKING_DAYS,
)

DAY_OFFSETS = {
    "Monday": 0,
    "Tuesday": 1,
    "Thursday": 3,
    "Friday": 4,
    "Saturday": 5,
    "Sunday": 6,
}


def get_week_monday(ref_date: date | None = None) -> date:
    """Return the Monday of the week containing ref_date (defaults to today)."""
    target = ref_date or date.today()
    return target - timedelta(days=target.weekday())


def ensure_csv_exists(csv_path: Path = DATA_FILE) -> None:
    """Create the availability CSV file with headers if it does not exist."""
    if not csv_path.exists():
        empty_df = pd.DataFrame(columns=CSV_COLUMNS)
        empty_df.to_csv(csv_path, index=False)


def read_csv_records(csv_path: Path = DATA_FILE) -> tuple[pd.DataFrame, list[str]]:
    """Read teacher availability records from CSV safely without crashing."""
    ensure_csv_exists(csv_path)
    errors: list[str] = []

    try:
        df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=CSV_COLUMNS), []
    except Exception as exc:
        errors.append(f"Could not read CSV file: {exc}")
        return pd.DataFrame(columns=CSV_COLUMNS), errors

    df.columns = [str(col).strip() for col in df.columns]
    missing_cols = [col for col in CSV_COLUMNS if col not in df.columns]
    if missing_cols:
        errors.append(
            f"CSV is missing required column(s): {', '.join(missing_cols)}."
        )
        return pd.DataFrame(columns=CSV_COLUMNS), errors

    df = df[CSV_COLUMNS].copy()
    for col in CSV_COLUMNS:
        df[col] = df[col].astype(str).str.strip()

    return df, errors


def save_csv_records(df: pd.DataFrame, csv_path: Path = DATA_FILE) -> None:
    """Save the availability DataFrame to CSV."""
    ordered_df = df[CSV_COLUMNS].copy() if not df.empty else pd.DataFrame(columns=CSV_COLUMNS)
    ordered_df.to_csv(csv_path, index=False)


def validate_availability(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Validate availability rows against all Slotwise rules.

    Returns a tuple of (valid_df, error_messages).
    """
    if df.empty:
        return pd.DataFrame(columns=CSV_COLUMNS), []

    errors: list[str] = []
    candidate_rows: list[dict[str, str]] = []
    seen_slots: set[tuple[str, str, str]] = set()
    teacher_subjects: dict[str, set[str]] = defaultdict(set)
    teacher_display_names: dict[str, str] = {}

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # +2 accounts for 0-based index and CSV header row
        teacher = str(row.get("teacher_name", "")).strip()
        subject = str(row.get("subject", "")).strip()
        day = str(row.get("day", "")).strip()
        time_slot = str(row.get("time_slot", "")).strip()
        availability = str(row.get("availability", "")).strip()

        row_errors: list[str] = []

        if not teacher:
            row_errors.append(f"Row {row_num}: Missing teacher name.")

        if not subject:
            row_errors.append(f"Row {row_num}: Missing subject.")
        elif subject not in SUBJECTS:
            row_errors.append(
                f"Row {row_num}: Invalid subject '{subject}'. Allowed: {', '.join(SUBJECTS)}."
            )

        if day in HOLIDAY_DAYS:
            row_errors.append(
                f"Row {row_num}: Wednesday is a holiday; availability is not allowed on Wednesday."
            )
        elif day not in WORKING_DAYS:
            row_errors.append(
                f"Row {row_num}: Invalid day '{day}'. Allowed: {', '.join(WORKING_DAYS)}."
            )

        if time_slot not in TIME_SLOTS:
            row_errors.append(
                f"Row {row_num}: Invalid time slot '{time_slot}'. Allowed: {', '.join(TIME_SLOTS)}."
            )

        if availability not in VALID_AVAILABILITY:
            row_errors.append(
                f"Row {row_num}: Invalid availability '{availability}'. Must be 'Yes' or 'No'."
            )

        if teacher and day and time_slot:
            slot_key = (teacher.lower(), day, time_slot)
            if slot_key in seen_slots:
                row_errors.append(
                    f"Row {row_num}: Duplicate record for '{teacher}' on {day} ({time_slot})."
                )
            else:
                seen_slots.add(slot_key)

        if row_errors:
            errors.extend(row_errors)
            continue

        teacher_key = teacher.lower()
        teacher_subjects[teacher_key].add(subject)
        teacher_display_names.setdefault(teacher_key, teacher)

        candidate_rows.append(
            {
                "teacher_name": teacher,
                "subject": subject,
                "day": day,
                "time_slot": time_slot,
                "availability": availability,
            }
        )

    conflicted_teachers = {
        t_key for t_key, subjects in teacher_subjects.items() if len(subjects) > 1
    }
    for t_key in sorted(conflicted_teachers):
        display_name = teacher_display_names[t_key]
        assigned = ", ".join(sorted(teacher_subjects[t_key]))
        errors.append(
            f"Teacher '{display_name}' is assigned to multiple subjects ({assigned}). "
            "Each teacher can only be assigned to one subject."
        )

    valid_rows = [
        row for row in candidate_rows if row["teacher_name"].lower() not in conflicted_teachers
    ]
    valid_df = (
        pd.DataFrame(valid_rows, columns=CSV_COLUMNS)
        if valid_rows
        else pd.DataFrame(columns=CSV_COLUMNS)
    )
    return valid_df, errors


def _build_weekly_slots() -> list[tuple[str, str]]:
    """Return all 12 valid (day, time_slot) pairs in chronological order."""
    return [(day, slot) for day in WORKING_DAYS for slot in TIME_SLOTS]


def _find_maximum_matching(
    lecture_subjects: list[str],
    slots: list[tuple[str, str]],
    available_teachers: dict[tuple[str, str, str], list[str]],
) -> dict[int, int]:
    """Use DFS-based bipartite matching to maximize scheduled lectures.

    Maps each matched slot_idx -> lecture_idx.
    """
    slot_to_lecture: dict[int, int] = {}

    def can_assign(lecture_idx: int, visited_slots: set[int]) -> bool:
        subject = lecture_subjects[lecture_idx]
        for slot_idx, (day, time_slot) in enumerate(slots):
            if slot_idx in visited_slots:
                continue
            if not available_teachers.get((subject, day, time_slot)):
                continue

            visited_slots.add(slot_idx)
            if slot_idx not in slot_to_lecture or can_assign(
                slot_to_lecture[slot_idx], visited_slots
            ):
                slot_to_lecture[slot_idx] = lecture_idx
                return True
        return False

    # Schedule subjects with fewer available slots first for cleaner deterministic results.
    lecture_order = sorted(
        range(len(lecture_subjects)),
        key=lambda idx: sum(
            1
            for day, time_slot in slots
            if available_teachers.get((lecture_subjects[idx], day, time_slot))
        ),
    )

    for lecture_idx in lecture_order:
        can_assign(lecture_idx, set())

    return slot_to_lecture


def generate_timetable(
    csv_path: Path = DATA_FILE, week_start_date: date | None = None
) -> dict[str, Any]:
    """Read availability CSV, validate records, and generate a fresh weekly timetable."""
    monday_date = get_week_monday(week_start_date)
    sunday_date = monday_date + timedelta(days=6)
    week_start_str = monday_date.isoformat()
    week_label = f"{week_start_str} to {sunday_date.isoformat()}"

    raw_df, read_errors = read_csv_records(csv_path)
    valid_df, validation_errors = validate_availability(raw_df)
    all_errors = read_errors + validation_errors

    slots = _build_weekly_slots()

    # Map (subject, day, time_slot) -> sorted list of available teachers ("Yes" only)
    available_teachers: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for _, row in valid_df.iterrows():
        if row["availability"] == "Yes":
            key = (row["subject"], row["day"], row["time_slot"])
            available_teachers[key].append(row["teacher_name"])

    for key in available_teachers:
        available_teachers[key].sort()

    # Build the 12 required lecture instances
    lecture_subjects: list[str] = []
    for subject, count in SUBJECT_REQUIREMENTS.items():
        lecture_subjects.extend([subject] * count)

    slot_to_lecture = _find_maximum_matching(
        lecture_subjects, slots, available_teachers
    )

    teacher_load: dict[str, int] = defaultdict(int)
    scheduled_rows: list[dict[str, str]] = []
    scheduled_counts: dict[str, int] = defaultdict(int)

    for slot_idx in sorted(slot_to_lecture.keys()):
        lecture_idx = slot_to_lecture[slot_idx]
        subject = lecture_subjects[lecture_idx]
        day, time_slot = slots[slot_idx]
        lecture_date = (monday_date + timedelta(days=DAY_OFFSETS[day])).isoformat()
        candidates = available_teachers[(subject, day, time_slot)]
        # Pick the available teacher with the fewest assigned lectures so far, then alphabetically
        chosen_teacher = min(candidates, key=lambda name: (teacher_load[name], name.lower()))
        teacher_load[chosen_teacher] += 1
        scheduled_counts[subject] += 1

        scheduled_rows.append(
            {
                "Date": lecture_date,
                "Day": day,
                "Time": time_slot,
                "Subject": subject,
                "Teacher": chosen_teacher,
                "Class": CLASS_NAME,
            }
        )

    tt_columns = ["Date", "Day", "Time", "Subject", "Teacher", "Class"]
    timetable_df = (
        pd.DataFrame(scheduled_rows, columns=tt_columns)
        if scheduled_rows
        else pd.DataFrame(columns=tt_columns)
    )

    pending_rows: list[dict[str, Any]] = []
    for subject, required in SUBJECT_REQUIREMENTS.items():
        scheduled = scheduled_counts.get(subject, 0)
        pending = required - scheduled
        pending_rows.append(
            {
                "Subject": subject,
                "Required": required,
                "Scheduled": scheduled,
                "Pending": pending,
            }
        )

    pending_df = pd.DataFrame(
        pending_rows, columns=["Subject", "Required", "Scheduled", "Pending"]
    )

    unique_teachers = {
        name.lower() for name in valid_df["teacher_name"].tolist() if name.strip()
    }

    total_scheduled = len(timetable_df)
    total_pending = TOTAL_REQUIRED_LECTURES - total_scheduled

    summary = {
        "total_teachers": len(unique_teachers),
        "total_records": len(raw_df),
        "valid_records": len(valid_df),
        "total_required": TOTAL_REQUIRED_LECTURES,
        "total_scheduled": total_scheduled,
        "total_pending": total_pending,
    }

    return {
        "raw_df": raw_df,
        "valid_df": valid_df,
        "timetable_df": timetable_df,
        "pending_df": pending_df,
        "summary": summary,
        "errors": all_errors,
        "week_start": week_start_str,
        "week_label": week_label,
    }


def ensure_history_exists(history_path: Path = HISTORY_FILE) -> None:
    """Create the lecture history CSV file with headers if it does not exist."""
    if not history_path.exists():
        pd.DataFrame(columns=HISTORY_COLUMNS).to_csv(history_path, index=False)


def read_lecture_history(history_path: Path = HISTORY_FILE) -> pd.DataFrame:
    """Read the recorded weekly lecture history CSV safely."""
    ensure_history_exists(history_path)
    try:
        df = pd.read_csv(history_path, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=HISTORY_COLUMNS)
    except Exception:
        return pd.DataFrame(columns=HISTORY_COLUMNS)

    for col in HISTORY_COLUMNS:
        if col not in df.columns:
            return pd.DataFrame(columns=HISTORY_COLUMNS)
    return df[HISTORY_COLUMNS].copy()


def save_lecture_history(
    timetable_df: pd.DataFrame,
    week_start: str,
    week_label: str,
    history_path: Path = HISTORY_FILE,
) -> pd.DataFrame:
    """Save a generated week's lectures to lecture_history.csv (replacing any prior log for that week)."""
    existing_df = read_lecture_history(history_path)
    if not existing_df.empty:
        existing_df = existing_df[existing_df["week_start"] != week_start].copy()

    if timetable_df.empty:
        existing_df.to_csv(history_path, index=False)
        return existing_df

    new_entries = pd.DataFrame(
        [
            {
                "week_label": week_label,
                "week_start": week_start,
                "date": row["Date"],
                "day": row["Day"],
                "time_slot": row["Time"],
                "subject": row["Subject"],
                "teacher_name": row["Teacher"],
                "class_name": row["Class"],
            }
            for _, row in timetable_df.iterrows()
        ],
        columns=HISTORY_COLUMNS,
    )

    updated_df = pd.concat([existing_df, new_entries], ignore_index=True)
    updated_df = updated_df.sort_values(by=["date", "time_slot"]).reset_index(drop=True)
    updated_df.to_csv(history_path, index=False)
    return updated_df


def clear_lecture_history(history_path: Path = HISTORY_FILE) -> None:
    """Clear all recorded lecture history, leaving only the CSV header."""
    pd.DataFrame(columns=HISTORY_COLUMNS).to_csv(history_path, index=False)
