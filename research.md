# Research – Slotwise

## 1. Problem Statement

1. Global Tutorials, located in Seawoods, Navi Mumbai, conducts weekly lectures for Class 10 students.
2. The institute collects teacher availability through individual phone calls.
3. The receptionist and owner, R.B. Singh, record the availability manually in a notebook using a pen.
4. This process takes time and effort, and tracking multiple teachers' availability becomes difficult.
5. Slotwise aims to digitize teacher availability collection and simplify the preparation of the weekly lecture timetable.

## 2. Existing Solutions

### Solution 1: FET – Free Timetabling Software

FET is an existing software application used to automatically generate timetables for schools, colleges and universities.

**Features:**
- Supports teacher availability and unavailability constraints.
- Prevents teachers from being assigned to multiple activities at the same time.
- Supports student groups, subjects, rooms and other scheduling constraints.
- Generates timetables automatically.

**Why it may not fully fit Global Tutorials:**

FET provides extensive scheduling features, but Global Tutorials' immediate problem starts before timetable generation: collecting teacher availability through individual phone calls and recording it manually.

Slotwise focuses on this smaller workflow by organizing availability records and generating a weekly timetable for one coaching batch.

### Solution 2: Manual Scheduling Using a Notebook and Phone Calls

This is the existing method observed at Global Tutorials.

**How it works:**
- The receptionist or owner calls each teacher.
- Each teacher shares their availability.
- The information is written in a notebook.
- The weekly timetable is prepared using the recorded information.

**Limitations observed:**
- Calling teachers individually takes time.
- Recording availability requires manual effort.
- Tracking multiple teachers' availability in handwritten notes is difficult.

**Why Slotwise is proposed:**

Slotwise provides a digital way to organize teacher availability, reduce manual timetable preparation effort and make the scheduling information easier to track.

## 3. Sources

### Source 1: FET – Free Timetabling Software

**Website:** https://lalescu.ro/liviu/fet/features.html

**Research notes:**
1. FET supports several scheduling constraints, including teacher unavailability and limits on teaching days.
2. It prevents a teacher from being assigned to multiple activities during the same time slot.
3. These features show how software can automate timetable generation. Slotwise focuses on a smaller coaching-centre workflow.

### Source 2: A Survey of the State-of-the-Art of Optimisation Methodologies in School Timetabling Problems

**Authors:** Joo Siang Tan, Say Leng Goh, Graham Kendall and Nasser R. Sabar.

**Published:** 2021, Expert Systems with Applications.

**Research paper:** https://www.sciencedirect.com/science/article/pii/S0957417420307314

**Research notes:**
1. The paper explains that school timetabling involves assigning teachers, classes, rooms and lessons to suitable time slots.
2. It discusses constraints such as teacher availability, workload, preferences and scheduling conflicts.
3. This research helped identify teacher availability and scheduling conflicts as important constraints to consider while designing Slotwise.

## 4. Proposed Solution

Slotwise is a Python and Streamlit-based weekly lecture scheduling tool.

It aims to:
- Store teacher availability digitally.
- Organize availability information in one place.
- Generate a weekly lecture timetable.
- Avoid assigning the same teacher to two lectures at the same time.
- Display lectures that could not be scheduled.

## 5. Scope and Limitations

- Designed initially for one coaching batch.
- Uses predefined subjects, lecture requirements and time slots.
- Depends on accurate teacher availability information.
- Does not automatically contact teachers or collect availability through WhatsApp.
- The generated timetable should be confirmed with teachers before implementation.
