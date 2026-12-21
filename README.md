## Phase 1 - Database core and first-stage genetic algorithm
- SQLite schema (universities, majors, courses, curriculum, students, transcripts, users...) in course_selector/db.py
- Embedded sample data (course_selector/seed_data.py, seed.py): 3 students, 7 instructors, 2 admins, 64 courses, 85 offerings
- Curriculum and transcripts are loaded from the database (loaders.py) instead of txt files
- First-stage genetic algorithm selects curriculum courses for the next semester
---------------


## Phase 2 - Second-stage genetic algorithm and registration rules
- schedule_ga.py: picks one concrete class per chosen course (minimum number of days, no class/exam conflicts, prefers free capacity)
- pipeline.py: connects stage 1 and stage 2 and writes the weekly schedule report
- registration.py: registration rules (permission, capacity, prerequisites, unit limit, conflicts)
---------------


## Phase 3 - Dark-theme UI, login and admin management forms
- Login, student/admin registration, permission-based sidebar
- Generic CRUD form (search, insert, update, delete) used for universities, majors, instructors, students,
  admins, courses, curriculum, semesters and offerings
- Per-major project and internship course settings
---------------


## Phase 4 - Student features
- Smart suggestion page (two-stage GA, weekly timetable, final registration)
- Course registration page with all checks
- Transcript entry form stored in the database
---------------


**Completed Phase:**


**Run Guide**
=========
1) Install requirements:   pip install -r requirements.txt
2) Run:                    python main.py

All application data is read entirely from the SQLite database (`university.db`), and no input `.txt` file is required.
To fully reset the sample data, delete `university.db` so that it will be recreated on the next run.

## Sample Accounts

- **Senior admin (full access):** `admin / admin123`
- **Education officer (limited access):** `edu / edu123`
- **Students:** `401220101`, `401220102`, `401220103` — password: `123456`
- **New admin registration code:** `ADMIN-2026` — can be changed in the Settings section
- **Project and Internship course code:** defined separately for each major in the "Majors" section

## Structure

- `main.py` — Main application shell (login, sidebar menu, pages)
- `course_selector/db.py` — Table schema, connection, authentication, and access level
- `course_selector/seed.py` — Insert sample data
- `course_selector/loaders.py` — Convert database records to algorithm models
- `course_selector/genetic_algorithm.py` — Stage 1 genetic algorithm (selecting curriculum courses)
- `course_selector/schedule_ga.py` — Stage 2 genetic algorithm (selecting class/group, minimum days, no conflicts, available capacity)
- `course_selector/pipeline.py` — Connect the two stages and generate reports
- `course_selector/registration.py` — Course registration and drop rules
- `course_selector/ui_*.py` — tkinter forms
