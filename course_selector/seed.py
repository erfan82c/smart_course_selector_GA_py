import random

from course_selector.db import connect, create_user, now_text, PERMISSIONS
from course_selector.seed_data import COURSES, TRANSCRIPTS
from types import SimpleNamespace
from course_selector.config import FINAL_PROJECT_CODE, FINAL_KARAMOZI_CODE


INSTRUCTORS = [
    ("محمد", "حسینی", "ریاضی", "استاد", "m.hosseini@example.ac.ir", "09121110001",
     [21001, 21002, 21003, 21004, 21005, 21006, 21028, 21060, 21051]),
    ("مریم", "احمدی", "فیزیک", "دانشیار", "m.ahmadi@example.ac.ir", "09121110002",
     [21007, 21008, 21009, 21010, 21011, 21052, 21053, 21054, 21032, 21033]),
    ("رضا", "کاظمی", "مهندسی نرم‌افزار", "استادیار", "r.kazemi@example.ac.ir", "09121110003",
     [21012, 21013, 21014, 21015, 21016, 21019, 21020, 21021, 21050, 21055, 21056, 21057, 21058]),
    ("نرگس", "صادقی", "الگوریتم و داده", "دانشیار", "n.sadeghi@example.ac.ir", "09121110004",
     [21016, 21017, 21018, 21025, 21026, 21027, 21062, 21063, 21058, 21056]),
    ("امیر", "موسوی", "شبکه و سیستم‌ها", "استادیار", "a.mousavi@example.ac.ir", "09121110005",
     [21022, 21023, 21024, 21048, 21049, 21061, 21064, 21057, 21021]),
    ("زهرا", "نجفی", "الکترونیک و مدار", "استادیار", "z.najafi@example.ac.ir", "09121110006",
     [21030, 21031, 21034, 21035, 21036, 21037, 21045, 21046, 21047, 21032, 21011]),
    ("حسین", "فرهادی", "کنترل و مخابرات", "استاد", "h.farhadi@example.ac.ir", "09121110007",
     [21029, 21038, 21039, 21040, 21041, 21042, 21043, 21044, 21065, 21019, 21050, 21009]),
]

STUDENTS = {
    "401220101": ("علی", "رضایی", "0012345671", "09120000001", 1404),
    "401220102": ("سارا", "محمدی", "0012345672", "09120000002", 1403),
    "401220103": ("امیرحسین", "کریمی", "0012345673", "09120000003", 1402),
}

ADMINS = [
    ("admin", "admin123", "مدیر ارشد سامانه", "admin@example.ac.ir", "09130000001",
     [key for key, _ in PERMISSIONS]),
    ("edu", "edu123", "کارشناس آموزش", "edu@example.ac.ir", "09130000002",
     ["courses", "curriculum", "semesters", "offerings", "instructors", "registrations", "evaluations"]),
]

SEMESTERS = [
    ("نیمسال اول 1404", 1404, 1, 0, 0),
    ("نیمسال دوم 1404", 1404, 2, 0, 0),
    ("نیمسال اول 1405", 1405, 1, 1, 1),
    ("نیمسال دوم 1405", 1405, 2, 0, 0),
]

CLASS_STARTS = [480, 600, 780, 900, 1020]
EXAM_DATES = [f"1405/10/{d:02d}" for d in range(10, 26)]
EXAM_TIMES = ["09:00", "13:00", "16:00"]
ROOMS = ["کلاس 101", "کلاس 102", "کلاس 201", "کلاس 202", "کلاس 305", "آمفی‌تئاتر", "کلاس 110", "کلاس 214"]
COMMENTS = [
    "تدریس بسیار روان و قابل فهم بود.",
    "تکالیف زیاد بود اما آموزنده بودند.",
    "در پاسخ‌گویی به سوالات بسیار دقیق و صبور بودند.",
    "امتحانات سخت اما منصفانه بود.",
    "کلاس‌ها کمی خسته‌کننده اما محتوا مفید بود.",
    "",
    "",
]


def fmt(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def seed_if_empty():
    conn = connect()
    try:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
            return
        seed_all(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def seed_all(conn):
    rng = random.Random(2026)
    courses = {c[0]: SimpleNamespace(name=c[1], units=c[2], ctype=c[3], prereqs=c[4], coreqs=c[5], term_offered=c[6])
               for c in COURSES}

    conn.executemany("INSERT INTO app_settings(key, value) VALUES(?,?)", [
        ("admin_register_code", "ADMIN-2026"),
    ])

    conn.execute("INSERT INTO universities(name, city, established_year, website) VALUES(?,?,?,?)",
                 ("دانشگاه تهران", "تهران", 1313, "ut.ac.ir"))
    conn.execute("INSERT INTO universities(name, city, established_year, website) VALUES(?,?,?,?)",
                 ("دانشگاه صنعتی اصفهان", "اصفهان", 1342, "iut.ac.ir"))
    conn.executemany("INSERT INTO majors(university_id, name, degree, total_units) VALUES(?,?,?,?)", [
        (1, "مهندسی کامپیوتر", "کارشناسی", 140),
        (1, "مهندسی برق", "کارشناسی", 140),
        (2, "مهندسی کامپیوتر", "کارشناسی", 140),
    ])

    code_to_id = {}
    for code, c in courses.items():
        cur = conn.execute("INSERT INTO courses(code, name, units, ctype) VALUES(?,?,?,?)",
                           (code, c.name, c.units, c.ctype))
        code_to_id[code] = cur.lastrowid

    conn.execute("UPDATE majors SET project_course_id=?, internship_course_id=? WHERE id=1",
                 (code_to_id[str(FINAL_PROJECT_CODE)], code_to_id[str(FINAL_KARAMOZI_CODE)]))

    curriculum_id = {}
    for code, c in courses.items():
        cur = conn.execute("INSERT INTO curriculum(major_id, course_id, term_offered) VALUES(1,?,?)",
                           (code_to_id[code], c.term_offered))
        curriculum_id[code] = cur.lastrowid
    for code, c in courses.items():
        for kind, items in (("prereq", c.prereqs), ("coreq", c.coreqs)):
            for rel in items:
                if rel in code_to_id:
                    conn.execute(
                        "INSERT OR IGNORE INTO curriculum_relations(curriculum_id, related_course_id, kind) VALUES(?,?,?)",
                        (curriculum_id[code], code_to_id[rel], kind))

    instructor_ids = []
    teaches = {}
    for first, last, dept, rank, email, phone, codes in INSTRUCTORS:
        cur = conn.execute(
            "INSERT INTO instructors(first_name, last_name, department, academic_rank, email, phone) VALUES(?,?,?,?,?,?)",
            (first, last, dept, rank, email, phone))
        iid = cur.lastrowid
        instructor_ids.append(iid)
        for code in codes:
            key = str(code)
            if key in code_to_id:
                conn.execute("INSERT OR IGNORE INTO instructor_courses(instructor_id, course_id) VALUES(?,?)",
                             (iid, code_to_id[key]))
                teaches.setdefault(key, []).append(iid)
    for i, code in enumerate(courses):
        if code not in teaches:
            iid = instructor_ids[i % len(instructor_ids)]
            conn.execute("INSERT OR IGNORE INTO instructor_courses(instructor_id, course_id) VALUES(?,?)",
                         (iid, code_to_id[code]))
            teaches[code] = [iid]

    for username, password, full_name, email, phone, perms in ADMINS:
        uid = create_user(conn, username, password, "admin")
        cur = conn.execute("INSERT INTO admins(user_id, full_name, email, phone) VALUES(?,?,?,?)",
                           (uid, full_name, email, phone))
        for p in perms:
            conn.execute("INSERT INTO admin_permissions(admin_id, permission) VALUES(?,?)", (cur.lastrowid, p))

    student_db_ids = {}
    transcripts = {sid: [SimpleNamespace(name=t[0], number=t[1], courses=[SimpleNamespace(code=c[0], units=c[1], grade=c[2]) for c in t[2]],
                                         gpa_total=t[3], passed_units=t[4], taken_units=t[5], gpa_semester=t[6]) for t in sems]
                   for sid, sems in TRANSCRIPTS.items()}
    for student_no, (first, last, national_id, phone, entry) in STUDENTS.items():
        uid = create_user(conn, student_no, "123456", "student")
        cur = conn.execute(
            "INSERT INTO students(user_id, student_no, first_name, last_name, national_id, phone, major_id, "
            "entry_year, registration_allowed) VALUES(?,?,?,?,?,?,1,?,1)",
            (uid, student_no, first, last, national_id, phone, entry))
        student_db_ids[student_no] = cur.lastrowid

    transcript_instructor_pairs = {}
    for student_no, semesters in transcripts.items():
        if student_no not in student_db_ids:
            continue
        student_id = student_db_ids[student_no]
        for sem in semesters:
            cur = conn.execute(
                "INSERT INTO transcript_semesters(student_id, title, number, gpa_total, passed_units, "
                "taken_units, gpa_semester) VALUES(?,?,?,?,?,?,?)",
                (student_id, sem.name, sem.number, sem.gpa_total, sem.passed_units,
                 sem.taken_units, sem.gpa_semester))
            ts_id = cur.lastrowid
            for tc in sem.courses:
                inst = rng.choice(teaches.get(tc.code, [None]))
                conn.execute(
                    "INSERT OR IGNORE INTO transcript_courses(transcript_semester_id, course_id, units, grade, "
                    "instructor_id) VALUES(?,?,?,?,?)",
                    (ts_id, code_to_id[tc.code], tc.units, tc.grade, inst))
                if inst is not None:
                    transcript_instructor_pairs.setdefault(student_id, []).append((inst, code_to_id[tc.code]))

    semester_ids = {}
    for title, year, term, is_current, reg_open in SEMESTERS:
        cur = conn.execute(
            "INSERT INTO semesters(title, year, term, is_current, registration_open) VALUES(?,?,?,?,?)",
            (title, year, term, is_current, reg_open))
        semester_ids[title] = cur.lastrowid
    current_id = semester_ids["نیمسال اول 1405"]

    busy = {}
    group_plan = []
    for code, c in courses.items():
        group_plan.append((code, 1))
        if c.term_offered <= 3:
            group_plan.append((code, 2))
    exam_of_course = {}
    for code in courses:
        exam_of_course[code] = (rng.choice(EXAM_DATES), rng.choice(EXAM_TIMES))

    for code, group in group_plan:
        c = courses[code]
        pool = teaches[code][:]
        inst = pool[(group - 1) % len(pool)] if len(pool) > 1 else pool[0]
        duration = {1: 60, 2: 90}.get(c.units, 120)
        placed = False
        for _ in range(300):
            day = rng.randint(0, 5)
            start = rng.choice(CLASS_STARTS)
            end = start + duration
            clash = any(d == day and start < e and s < end for d, s, e in busy.get(inst, []))
            if not clash:
                busy.setdefault(inst, []).append((day, start, end))
                placed = True
                break
        if not placed:
            continue
        capacity = rng.choice(range(25, 66, 5))
        enrolled = capacity if rng.random() < 0.07 else int(capacity * rng.uniform(0.15, 0.95))
        exam_date, exam_time = exam_of_course[code]
        conn.execute(
            "INSERT INTO offerings(semester_id, curriculum_id, instructor_id, group_no, day_of_week, start_time, "
            "end_time, exam_date, exam_start, exam_duration, capacity, enrolled, room) "
            "VALUES(?,?,?,?,?,?,?,?,?,120,?,?,?)",
            (current_id, curriculum_id[code], inst, group, day, fmt(start), fmt(end),
             exam_date, exam_time, capacity, enrolled, rng.choice(ROOMS)))

    for student_id, pairs in transcript_instructor_pairs.items():
        unique_pairs = list(dict.fromkeys(pairs))
        chosen = rng.sample(unique_pairs, min(len(unique_pairs), {1: 4, 2: 6}.get(student_id, 3)))
        for inst, course_id in chosen:
            conn.execute(
                "INSERT OR IGNORE INTO evaluations(student_id, instructor_id, course_id, orderliness, grading, "
                "workload, teaching, comment, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (student_id, inst, course_id, rng.randint(2, 4), rng.randint(1, 4), rng.randint(1, 4),
                 rng.randint(2, 4), rng.choice(COMMENTS), now_text()))
