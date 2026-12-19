import os
import sqlite3
import hashlib
import secrets
import datetime
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "university.db")

DAYS = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه"]
COURSE_TYPES = ["پایه", "اصلی", "تخصصی", "عمومی", "اختیاری"]
DEGREES = ["کاردانی", "کارشناسی", "کارشناسی ارشد", "دکتری"]
RANKS = ["مربی", "استادیار", "دانشیار", "استاد"]

PERMISSIONS = [
    ("universities", "مدیریت دانشگاه‌ها"),
    ("majors", "مدیریت رشته‌ها"),
    ("instructors", "مدیریت اساتید"),
    ("students", "مدیریت دانشجویان"),
    ("courses", "مدیریت دروس"),
    ("curriculum", "مدیریت چارت درسی"),
    ("semesters", "مدیریت نیمسال‌ها"),
    ("offerings", "ارائه دروس در نیمسال"),
    ("transcripts", "مدیریت کارنامه‌ها"),
    ("registrations", "ثبت‌نام و انتخاب واحد"),
    ("evaluations", "مدیریت ارزیابی اساتید"),
    ("admins", "مدیریت مدیران و تنظیمات"),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS universities(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    city TEXT,
    established_year INTEGER,
    website TEXT
);
CREATE TABLE IF NOT EXISTS majors(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university_id INTEGER NOT NULL REFERENCES universities(id) ON DELETE RESTRICT,
    name TEXT NOT NULL,
    degree TEXT NOT NULL DEFAULT 'کارشناسی',
    total_units INTEGER NOT NULL DEFAULT 140,
    project_course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL,
    internship_course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL,
    UNIQUE(university_id, name, degree)
);
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','student')),
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS admins(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    email TEXT,
    phone TEXT
);
CREATE TABLE IF NOT EXISTS admin_permissions(
    admin_id INTEGER NOT NULL REFERENCES admins(id) ON DELETE CASCADE,
    permission TEXT NOT NULL,
    PRIMARY KEY(admin_id, permission)
);
CREATE TABLE IF NOT EXISTS students(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    student_no TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    national_id TEXT,
    phone TEXT,
    major_id INTEGER NOT NULL REFERENCES majors(id) ON DELETE RESTRICT,
    entry_year INTEGER,
    registration_allowed INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS instructors(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    department TEXT,
    academic_rank TEXT,
    email TEXT,
    phone TEXT
);
CREATE TABLE IF NOT EXISTS courses(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    units INTEGER NOT NULL CHECK(units > 0),
    ctype TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS instructor_courses(
    instructor_id INTEGER NOT NULL REFERENCES instructors(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    PRIMARY KEY(instructor_id, course_id)
);
CREATE TABLE IF NOT EXISTS curriculum(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    major_id INTEGER NOT NULL REFERENCES majors(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE RESTRICT,
    term_offered INTEGER NOT NULL DEFAULT 1,
    UNIQUE(major_id, course_id)
);
CREATE TABLE IF NOT EXISTS curriculum_relations(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL REFERENCES curriculum(id) ON DELETE CASCADE,
    related_course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK(kind IN ('prereq','coreq')),
    UNIQUE(curriculum_id, related_course_id, kind)
);
CREATE TABLE IF NOT EXISTS semesters(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    term INTEGER NOT NULL CHECK(term IN (1,2)),
    is_current INTEGER NOT NULL DEFAULT 0,
    registration_open INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS offerings(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE CASCADE,
    curriculum_id INTEGER NOT NULL REFERENCES curriculum(id) ON DELETE CASCADE,
    instructor_id INTEGER NOT NULL REFERENCES instructors(id) ON DELETE RESTRICT,
    group_no INTEGER NOT NULL DEFAULT 1,
    day_of_week INTEGER NOT NULL CHECK(day_of_week BETWEEN 0 AND 5),
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    exam_date TEXT NOT NULL,
    exam_start TEXT NOT NULL,
    exam_duration INTEGER NOT NULL DEFAULT 120,
    capacity INTEGER NOT NULL CHECK(capacity > 0),
    enrolled INTEGER NOT NULL DEFAULT 0,
    room TEXT,
    UNIQUE(semester_id, curriculum_id, group_no)
);
CREATE TABLE IF NOT EXISTS transcript_semesters(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    number INTEGER NOT NULL,
    gpa_total REAL NOT NULL DEFAULT 0,
    passed_units REAL NOT NULL DEFAULT 0,
    taken_units REAL NOT NULL DEFAULT 0,
    gpa_semester REAL NOT NULL DEFAULT 0,
    UNIQUE(student_id, number)
);
CREATE TABLE IF NOT EXISTS transcript_courses(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transcript_semester_id INTEGER NOT NULL REFERENCES transcript_semesters(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE RESTRICT,
    units INTEGER NOT NULL,
    grade REAL NOT NULL CHECK(grade BETWEEN 0 AND 20),
    instructor_id INTEGER REFERENCES instructors(id) ON DELETE SET NULL,
    UNIQUE(transcript_semester_id, course_id)
);
CREATE TABLE IF NOT EXISTS registrations(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    offering_id INTEGER NOT NULL REFERENCES offerings(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    UNIQUE(student_id, offering_id)
);
CREATE TABLE IF NOT EXISTS evaluations(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    instructor_id INTEGER NOT NULL REFERENCES instructors(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    orderliness INTEGER NOT NULL CHECK(orderliness BETWEEN 1 AND 4),
    grading INTEGER NOT NULL CHECK(grading BETWEEN 1 AND 4),
    workload INTEGER NOT NULL CHECK(workload BETWEEN 1 AND 4),
    teaching INTEGER NOT NULL CHECK(teaching BETWEEN 1 AND 4),
    comment TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(student_id, instructor_id, course_id)
);
CREATE TABLE IF NOT EXISTS suggestion_plans(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    total_units INTEGER NOT NULL,
    day_count INTEGER NOT NULL,
    fitness REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS suggestion_plan_items(
    plan_id INTEGER NOT NULL REFERENCES suggestion_plans(id) ON DELETE CASCADE,
    offering_id INTEGER NOT NULL REFERENCES offerings(id) ON DELETE CASCADE,
    PRIMARY KEY(plan_id, offering_id)
);
CREATE TABLE IF NOT EXISTS app_settings(
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE INDEX IF NOT EXISTS idx_offerings_semester ON offerings(semester_id);
CREATE INDEX IF NOT EXISTS idx_transcript_student ON transcript_semesters(student_id);
CREATE INDEX IF NOT EXISTS idx_registrations_student ON registrations(student_id);
"""


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def transaction():
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query(sql, params=()):
    conn = connect()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def query_one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    with transaction() as conn:
        cur = conn.execute(sql, params)
        return cur.lastrowid


def now_text():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return digest.hex(), salt


def create_user(conn, username, password, role):
    pw_hash, salt = hash_password(password)
    cur = conn.execute(
        "INSERT INTO users(username, password_hash, salt, role, is_active, created_at) VALUES(?,?,?,?,1,?)",
        (username, pw_hash, salt, role, now_text()))
    return cur.lastrowid


def set_password(conn, user_id, password):
    pw_hash, salt = hash_password(password)
    conn.execute("UPDATE users SET password_hash=?, salt=? WHERE id=?", (pw_hash, salt, user_id))


def get_setting(key, default=""):
    row = query_one("SELECT value FROM app_settings WHERE key=?", (key,))
    return row["value"] if row and row["value"] is not None else default


def set_setting(key, value):
    execute("INSERT INTO app_settings(key, value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def current_semester():
    row = query_one("SELECT * FROM semesters WHERE is_current=1 ORDER BY id DESC LIMIT 1")
    if row is None:
        row = query_one("SELECT * FROM semesters ORDER BY year DESC, term DESC LIMIT 1")
    return row


class Session:
    def __init__(self, user_row, admin_row=None, student_row=None, permissions=None):
        self.user_id = user_row["id"]
        self.username = user_row["username"]
        self.role = user_row["role"]
        self.admin = admin_row
        self.student = student_row
        self.permissions = set(permissions or [])

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def student_id(self):
        return self.student["id"] if self.student is not None else None

    @property
    def display_name(self):
        if self.admin is not None:
            return self.admin["full_name"]
        if self.student is not None:
            return f"{self.student['first_name']} {self.student['last_name']}"
        return self.username

    def can(self, permission):
        if not self.is_admin:
            return False
        return permission in self.permissions


def authenticate(username, password):
    user = query_one("SELECT * FROM users WHERE username=?", (username.strip(),))
    if user is None:
        return None, "نام کاربری یا رمز عبور اشتباه است."
    digest, _ = hash_password(password, user["salt"])
    if not secrets.compare_digest(digest, user["password_hash"]):
        return None, "نام کاربری یا رمز عبور اشتباه است."
    if not user["is_active"]:
        return None, "حساب کاربری شما غیرفعال شده است."
    return build_session(user), ""


def build_session(user):
    if user["role"] == "admin":
        admin = query_one("SELECT * FROM admins WHERE user_id=?", (user["id"],))
        perms = [r["permission"] for r in query(
            "SELECT permission FROM admin_permissions WHERE admin_id=?", (admin["id"],))] if admin else []
        return Session(user, admin_row=admin, permissions=perms)
    student = query_one("SELECT * FROM students WHERE user_id=?", (user["id"],))
    return Session(user, student_row=student)


def init_database():
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        existing = {r["name"] for r in conn.execute("PRAGMA table_info(majors)").fetchall()}
        for col in ("project_course_id", "internship_course_id"):
            if col not in existing:
                conn.execute(f"ALTER TABLE majors ADD COLUMN {col} INTEGER REFERENCES courses(id) ON DELETE SET NULL")
        conn.commit()
    finally:
        conn.close()
    from course_selector.seed import seed_if_empty
    seed_if_empty()
