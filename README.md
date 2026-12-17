# Slotwise

**Smarter Scheduling. Less Coordination.**

Slotwise is a simple CSV-based teacher availability and weekly lecture scheduling tool built for **R.B. Singh (Owner)** and the receptionist at **Global Tutorials**, Shah Heritage, Seawoods, Navi Mumbai (fieldwork conducted on **17 December 2026**).

It reads teacher availability stored in `data.csv` and automatically generates a conflict-free weekly lecture timetable for **Class 10 CBSE**.

## Problem

Global Tutorials collects teacher availability through individual phone calls and records the responses manually in a notebook with a pen. This takes time and effort and makes it difficult to track everyone's availability.

## Features

- Reads, validates, adds, edits, and deletes teacher availability records in `data.csv` (with per-day slot selection and CSV upload/download).
- Searches and filters availability records by teacher, subject, and day.
- Generates a weekly lecture timetable for Class 10 CBSE (Monday–Sunday, with Wednesday as a holiday and two 1.5-hour slots per working day: `4:00-5:30 PM` and `5:30-7:00 PM`).
- Prevents two lectures from being scheduled simultaneously and never assigns teachers marked `No`.
- Balances load when multiple teachers of the same subject are available for the same slot.
- Displays pending (unassigned) lectures by subject when availability is insufficient.
- Logs scheduled weekly lectures with exact dates in `lecture_history.csv`.
- Catches invalid or missing CSV data (missing names/subjects, Wednesday entries, invalid slots, duplicates, or a teacher assigned to multiple subjects) with clear messages.

## Technologies Used

- Python
- Streamlit
- Pandas
- CSV
- Custom CSS

## Project Structure

```text
Slotwise_New/
├── app.py
├── scheduler.py
├── config.py
├── data.csv
├── lecture_history.csv
├── requirements.txt
├── README.md
├── research.md
├── fieldwork.md
├── data_collection.md
├── reflection.md
├── assets/
│   └── style.css
├── fieldwork/
│   ├── global_tutorials_entrance.jpg
│   └── handwritten_schedule.jpg
└── ai-chats/
```

## How to Run

1. Install Python (3.10+).
2. Download or clone this repository.
3. Open the project folder in PowerShell or Terminal.
4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Run the application:

```bash
python -m streamlit run app.py
```

6. Open the local URL displayed in the terminal (typically `http://localhost:8501`).

## Actual Output

Running Slotwise on the 20 collected records in `data.csv` (6 teachers, 0 validation errors) schedules all **12/12** required weekly lectures with **0** pending lectures:

| Date | Day | Time | Subject | Teacher | Class |
|---|---|---|---|---|---|
| 2026-12-14 | Monday | 4:00-5:30 PM | Mathematics | R.B. Singh | Class 10 CBSE |
| 2026-12-14 | Monday | 5:30-7:00 PM | SST | Mrudula Surve | Class 10 CBSE |
| 2026-12-15 | Tuesday | 4:00-5:30 PM | Physics | Neha Joshi | Class 10 CBSE |
| 2026-12-15 | Tuesday | 5:30-7:00 PM | Mathematics | R.B. Singh | Class 10 CBSE |
| 2026-12-17 | Thursday | 4:00-5:30 PM | Biology | Sanjay Kulkarni | Class 10 CBSE |
| 2026-12-17 | Thursday | 5:30-7:00 PM | Chemistry | Amit Patil | Class 10 CBSE |
| 2026-12-18 | Friday | 4:00-5:30 PM | SST | Mrudula Surve | Class 10 CBSE |
| 2026-12-18 | Friday | 5:30-7:00 PM | English | Priya Nair | Class 10 CBSE |
| 2026-12-19 | Saturday | 4:00-5:30 PM | Mathematics | R.B. Singh | Class 10 CBSE |
| 2026-12-19 | Saturday | 5:30-7:00 PM | Physics | Neha Joshi | Class 10 CBSE |
| 2026-12-20 | Sunday | 4:00-5:30 PM | Chemistry | Amit Patil | Class 10 CBSE |
| 2026-12-20 | Sunday | 5:30-7:00 PM | Biology | Sanjay Kulkarni | Class 10 CBSE |

## What It Gets Wrong & Limitations

- **Static weekly rules:** Fixed to one batch (`Class 10 CBSE`), 6 working days (Wednesday holiday), and two evening slots (`4:00-5:30 PM`, `5:30-7:00 PM`). It cannot handle parallel batches across multiple classrooms or exam-week/test-day overrides without editing `config.py`.
- **No automated outreach:** Does not contact teachers or collect availability via WhatsApp/SMS; availability must be entered into `data.csv`.
- **Last-minute changes:** If a teacher cancels on the day of the lecture, Slotwise cannot notify students or auto-reschedule in real time.
- **Human confirmation required:** The timetable depends on the accuracy of `data.csv` and should always be confirmed with teachers by the receptionist/owner before sharing with students.

## Demo Video

[Watch the 3-minute Slotwise demonstration](https://drive.google.com/file/d/1UQrXbyzj3Ocrxs2nwmekTwCXaYUhxKg4/view?usp=sharing)
