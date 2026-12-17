"""Configuration and fixed scheduling rules for Slotwise."""

from pathlib import Path

APP_NAME = "Slotwise"
APP_TAGLINE = "Smarter Scheduling. Less Coordination."
CLASS_NAME = "Class 10 CBSE"

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data.csv"
HISTORY_FILE = BASE_DIR / "lecture_history.csv"
STYLE_FILE = BASE_DIR / "assets" / "style.css"

CSV_COLUMNS = ["teacher_name", "subject", "day", "time_slot", "availability"]
HISTORY_COLUMNS = [
    "week_label",
    "week_start",
    "date",
    "day",
    "time_slot",
    "subject",
    "teacher_name",
    "class_name",
]

WORKING_DAYS = [
    "Monday",
    "Tuesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

HOLIDAY_DAYS = ["Wednesday"]

TIME_SLOTS = [
    "4:00-5:30 PM",
    "5:30-7:00 PM",
]

VALID_AVAILABILITY = ["Yes", "No"]

SUBJECT_REQUIREMENTS = {
    "Mathematics": 3,
    "SST": 2,
    "Physics": 2,
    "Biology": 2,
    "Chemistry": 2,
    "English": 1,
}

SUBJECTS = list(SUBJECT_REQUIREMENTS.keys())
TOTAL_REQUIRED_LECTURES = sum(SUBJECT_REQUIREMENTS.values())
