Phase 1 - Database core and first-stage genetic algorithm
- SQLite schema (universities, majors, courses, curriculum, students, transcripts, users...) in course_selector/db.py
- Embedded sample data (course_selector/seed_data.py, seed.py): 3 students, 7 instructors, 2 admins, 64 courses, 85 offerings
- Curriculum and transcripts are loaded from the database (loaders.py) instead of txt files
- First-stage genetic algorithm selects curriculum courses for the next semester



Phase 2 - Second-stage genetic algorithm and registration rules
- schedule_ga.py: picks one concrete class per chosen course (minimum number of days, no class/exam conflicts, prefers free capacity)
- pipeline.py: connects stage 1 and stage 2 and writes the weekly schedule report
- registration.py: registration rules (permission, capacity, prerequisites, unit limit, conflicts)



Phase 3 - Dark-theme UI, login and admin management forms
- Login, student/admin registration, permission-based sidebar
- Generic CRUD form (search, insert, update, delete) used for universities, majors, instructors, students,
  admins, courses, curriculum, semesters and offerings
- Per-major project and internship course settings



Phase 4 - Student features
- Smart suggestion page (two-stage GA, weekly timetable, final registration)
- Course registration page with all checks
- Transcript entry form stored in the database



Run:  pip install -r requirements.txt  &&  python main.py
Student: 401220101 / 123456
