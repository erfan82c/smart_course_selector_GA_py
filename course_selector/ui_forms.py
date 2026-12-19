import re
import tkinter as tk
from tkinter import ttk, messagebox

from course_selector import db
from course_selector.models import time_to_minutes
from course_selector.ui_crud import CrudFrame, Field
from course_selector.ui_theme import P, panel, page_header, field_label

DAY_CASE = "CASE o.day_of_week " + " ".join(
    f"WHEN {i} THEN '{d}'" for i, d in enumerate(db.DAYS)) + " END"

MAJOR_LABEL_SQL = ("SELECT m.id, u.name || ' - ' || m.name || ' (' || m.degree || ')' "
                   "FROM majors m JOIN universities u ON u.id = m.university_id ORDER BY u.name, m.name")
COURSE_LABEL_SQL = "SELECT id, code || ' - ' || name FROM courses ORDER BY code"
OPTIONAL_COURSE_SQL = (
    "SELECT id, label FROM (SELECT NULL AS id, '— ندارد —' AS label, 0 AS o UNION ALL "
    "SELECT id, code || ' - ' || name, 1 FROM courses) ORDER BY o, label")


def parse_codes(text):
    if not text:
        return []
    return [p for p in re.split(r"[,\s،;]+", text.strip()) if p]


def codes_to_ids(conn, codes):
    ids = []
    for code in codes:
        row = conn.execute("SELECT id FROM courses WHERE code=?", (code,)).fetchone()
        if row is None:
            raise ValueError(f"درسی با کد {code} در فهرست دروس وجود ندارد.")
        ids.append(row["id"])
    return ids


def check_codes_exist(codes):
    for code in codes:
        if db.query_one("SELECT 1 FROM courses WHERE code=?", (code,)) is None:
            raise ValueError(f"درسی با کد {code} در فهرست دروس وجود ندارد.")


def build_universities(parent, session):
    fields = [
        Field("name", "نام دانشگاه"),
        Field("city", "شهر", required=False),
        Field("established_year", "سال تأسیس", "int", required=False),
        Field("website", "وب‌سایت", required=False),
    ]
    columns = [("id", "شناسه", 70), ("name", "نام دانشگاه", 240), ("city", "شهر", 120),
               ("established_year", "سال تأسیس", 110), ("website", "وب‌سایت", 160)]
    return CrudFrame(parent, session, "universities", "مدیریت دانشگاه‌ها 🏛",
                     "ثبت، جستجو و ویرایش دانشگاه‌ها", fields,
                     "SELECT id, name, city, established_year, website FROM universities",
                     columns, form_columns=2)


def build_majors(parent, session):
    fields = [
        Field("university_id", "دانشگاه", "fk", sql="SELECT id, name FROM universities ORDER BY name"),
        Field("name", "نام رشته"),
        Field("degree", "مقطع", "choice", options=db.DEGREES, default="کارشناسی"),
        Field("total_units", "مجموع واحدهای دوره", "int", default=140),
        Field("project_course_id", "درس پروژه این رشته", "fk", sql=OPTIONAL_COURSE_SQL, required=False,
              hint="از چارت همین رشته"),
        Field("internship_course_id", "درس کارآموزی این رشته", "fk", sql=OPTIONAL_COURSE_SQL, required=False,
              hint="از چارت همین رشته"),
    ]
    columns = [("id", "شناسه", 60), ("university", "دانشگاه", 170), ("name", "رشته", 160),
               ("degree", "مقطع", 100), ("total_units", "مجموع واحدها", 100),
               ("project", "کد درس پروژه", 100), ("internship", "کد درس کارآموزی", 110)]
    sql = ("SELECT m.id AS id, u.name AS university, m.name AS name, m.degree AS degree, "
           "m.total_units AS total_units, COALESCE(pc.code, '') AS project, COALESCE(ic.code, '') AS internship "
           "FROM majors m JOIN universities u ON u.id = m.university_id "
           "LEFT JOIN courses pc ON pc.id = m.project_course_id LEFT JOIN courses ic ON ic.id = m.internship_course_id")

    def validate(values, row_id):
        if values["total_units"] <= 0:
            raise ValueError("مجموع واحدها باید بیشتر از صفر باشد.")
        for key, title in (("project_course_id", "پروژه"), ("internship_course_id", "کارآموزی")):
            course_id = values.get(key)
            if course_id is None:
                continue
            if row_id is None:
                raise ValueError(f"ابتدا رشته را ثبت و چارت درسی آن را تعریف کنید، سپس درس {title} را تعیین کنید.")
            found = db.query_one("SELECT 1 FROM curriculum WHERE major_id=? AND course_id=?", (row_id, course_id))
            if found is None:
                raise ValueError(f"درس {title} باید جزو دروس چارت درسی همین رشته باشد.")

    return CrudFrame(parent, session, "majors", "مدیریت رشته‌ها 🎓",
                     "تعریف رشته‌های تحصیلی هر دانشگاه", fields, sql, columns,
                     form_columns=2, validate=validate)


def build_instructors(parent, session):
    fields = [
        Field("first_name", "نام"),
        Field("last_name", "نام خانوادگی"),
        Field("department", "گروه آموزشی", required=False),
        Field("academic_rank", "مرتبه علمی", "choice", options=db.RANKS, required=False),
        Field("email", "ایمیل", required=False),
        Field("phone", "تلفن", required=False),
        Field("teachable_codes", "کد دروس قابل تدریس", virtual=True, required=False,
              hint="با ویرگول جدا شود", span=3),
    ]
    columns = [("id", "شناسه", 60), ("full_name", "نام و نام خانوادگی", 190), ("department", "گروه", 150),
               ("academic_rank", "مرتبه", 100), ("email", "ایمیل", 190), ("phone", "تلفن", 120),
               ("course_count", "تعداد دروس", 90)]
    sql = ("SELECT i.id AS id, i.first_name || ' ' || i.last_name AS full_name, i.department AS department, "
           "i.academic_rank AS academic_rank, i.email AS email, i.phone AS phone, "
           "(SELECT COUNT(*) FROM instructor_courses ic WHERE ic.instructor_id = i.id) AS course_count "
           "FROM instructors i")

    def validate(values, row_id):
        check_codes_exist(parse_codes(values.get("teachable_codes")))

    def post_save(conn, row_id, values, is_new):
        conn.execute("DELETE FROM instructor_courses WHERE instructor_id=?", (row_id,))
        for cid in codes_to_ids(conn, parse_codes(values.get("teachable_codes"))):
            conn.execute("INSERT OR IGNORE INTO instructor_courses(instructor_id, course_id) VALUES(?,?)",
                         (row_id, cid))

    def load_extra(conn, row_id):
        rows = conn.execute("SELECT c.code FROM instructor_courses ic JOIN courses c ON c.id = ic.course_id "
                            "WHERE ic.instructor_id=? ORDER BY c.code", (row_id,)).fetchall()
        return {"teachable_codes": ", ".join(r["code"] for r in rows)}

    return CrudFrame(parent, session, "instructors", "مدیریت اساتید 👨‍🏫",
                     "ثبت مشخصات اساتید و دروس قابل تدریس آن‌ها", fields, sql, columns,
                     validate=validate, post_save=post_save, load_extra=load_extra)


def build_students(parent, session):
    fields = [
        Field("student_no", "شماره دانشجویی"),
        Field("first_name", "نام"),
        Field("last_name", "نام خانوادگی"),
        Field("national_id", "کد ملی", required=False),
        Field("phone", "تلفن همراه", required=False),
        Field("entry_year", "سال ورود", "int", required=False),
        Field("major_id", "رشته", "fk", sql=MAJOR_LABEL_SQL, span=2),
        Field("password", "رمز عبور", "password", virtual=True, hint="هنگام ویرایش در صورت تغییر"),
        Field("registration_allowed", "دسترسی ثبت‌نام و انتخاب واحد فعال است", "bool", default=1),
    ]
    columns = [("id", "شناسه", 60), ("student_no", "شماره دانشجویی", 130), ("full_name", "نام و نام خانوادگی", 180),
               ("major", "رشته", 220), ("entry_year", "سال ورود", 90), ("phone", "تلفن", 120),
               ("allowed", "دسترسی ثبت‌نام", 110)]
    sql = ("SELECT s.id AS id, s.student_no AS student_no, s.first_name || ' ' || s.last_name AS full_name, "
           "u.name || ' - ' || m.name AS major, s.entry_year AS entry_year, s.phone AS phone, "
           "CASE s.registration_allowed WHEN 1 THEN 'فعال' ELSE 'غیرفعال' END AS allowed "
           "FROM students s JOIN majors m ON m.id = s.major_id JOIN universities u ON u.id = m.university_id")

    def validate(values, row_id):
        if values.get("national_id") and not re.fullmatch(r"\d{10}", values["national_id"]):
            raise ValueError("کد ملی باید ۱۰ رقم باشد.")
        if values.get("password") and len(values["password"]) < 4:
            raise ValueError("رمز عبور باید حداقل ۴ کاراکتر باشد.")

    def pre_save(conn, values, row_id):
        if row_id is None:
            values["user_id"] = db.create_user(conn, values["student_no"], values["password"], "student")
        else:
            row = conn.execute("SELECT user_id FROM students WHERE id=?", (row_id,)).fetchone()
            conn.execute("UPDATE users SET username=? WHERE id=?", (values["student_no"], row["user_id"]))
            if values.get("password"):
                db.set_password(conn, row["user_id"], values["password"])

    def post_delete(conn, row):
        conn.execute("DELETE FROM users WHERE id=?", (row["user_id"],))

    return CrudFrame(parent, session, "students", "مدیریت دانشجویان 🧑‍🎓",
                     "ثبت‌نام دانشجو، تعیین رشته و دسترسی انتخاب واحد", fields, sql, columns,
                     validate=validate, pre_save=pre_save, post_delete=post_delete)


def build_admins(parent, session):
    fields = [
        Field("full_name", "نام و نام خانوادگی"),
        Field("username", "نام کاربری", virtual=True),
        Field("password", "رمز عبور", "password", virtual=True, hint="هنگام ویرایش در صورت تغییر"),
        Field("email", "ایمیل", required=False),
        Field("phone", "تلفن", required=False),
        Field("permissions", "سطح دسترسی‌ها", "multi", options=db.PERMISSIONS, virtual=True, required=False),
    ]
    columns = [("id", "شناسه", 60), ("full_name", "نام و نام خانوادگی", 190), ("username", "نام کاربری", 130),
               ("email", "ایمیل", 190), ("phone", "تلفن", 120), ("perm_count", "تعداد دسترسی‌ها", 120)]
    sql = ("SELECT a.id AS id, a.full_name AS full_name, u.username AS username, a.email AS email, a.phone AS phone, "
           "(SELECT COUNT(*) FROM admin_permissions p WHERE p.admin_id = a.id) AS perm_count "
           "FROM admins a JOIN users u ON u.id = a.user_id")

    def validate(values, row_id):
        if values.get("password") and len(values["password"]) < 4:
            raise ValueError("رمز عبور باید حداقل ۴ کاراکتر باشد.")

    def pre_save(conn, values, row_id):
        if row_id is None:
            values["user_id"] = db.create_user(conn, values["username"], values["password"], "admin")
        else:
            row = conn.execute("SELECT user_id FROM admins WHERE id=?", (row_id,)).fetchone()
            conn.execute("UPDATE users SET username=? WHERE id=?", (values["username"], row["user_id"]))
            if values.get("password"):
                db.set_password(conn, row["user_id"], values["password"])

    def post_save(conn, row_id, values, is_new):
        conn.execute("DELETE FROM admin_permissions WHERE admin_id=?", (row_id,))
        for p in values.get("permissions", []):
            conn.execute("INSERT INTO admin_permissions(admin_id, permission) VALUES(?,?)", (row_id, p))

    def post_delete(conn, row):
        if row["user_id"] == session.user_id:
            raise ValueError("امکان حذف حساب کاربری خودتان وجود ندارد.")
        conn.execute("DELETE FROM users WHERE id=?", (row["user_id"],))

    def load_extra(conn, row_id):
        admin = conn.execute("SELECT a.user_id, u.username FROM admins a JOIN users u ON u.id = a.user_id "
                             "WHERE a.id=?", (row_id,)).fetchone()
        perms = [r["permission"] for r in conn.execute(
            "SELECT permission FROM admin_permissions WHERE admin_id=?", (row_id,)).fetchall()]
        return {"username": admin["username"], "permissions": perms}

    return CrudFrame(parent, session, "admins", "مدیریت مدیران سیستم 🛡",
                     "ثبت مدیر جدید و تعیین سطح دسترسی هر مدیر", fields, sql, columns,
                     validate=validate, pre_save=pre_save, post_save=post_save,
                     post_delete=post_delete, load_extra=load_extra)


def build_courses(parent, session):
    fields = [
        Field("code", "کد درس"),
        Field("name", "نام درس", span=2),
        Field("units", "تعداد واحد", "int"),
        Field("ctype", "نوع درس", "choice", options=db.COURSE_TYPES),
    ]
    columns = [("id", "شناسه", 60), ("code", "کد درس", 100), ("name", "نام درس", 300),
               ("units", "واحد", 80), ("ctype", "نوع درس", 120)]

    def validate(values, row_id):
        if not 1 <= values["units"] <= 6:
            raise ValueError("تعداد واحد باید بین ۱ تا ۶ باشد.")

    return CrudFrame(parent, session, "courses", "مدیریت دروس 📚",
                     "فهرست کلی دروس دانشگاه", fields,
                     "SELECT id, code, name, units, ctype FROM courses", columns,
                     order_by="code", validate=validate)


def build_curriculum(parent, session):
    fields = [
        Field("major_id", "رشته", "fk", sql=MAJOR_LABEL_SQL, span=2),
        Field("course_id", "درس", "fk", sql=COURSE_LABEL_SQL),
        Field("term_offered", "ترم پیشنهادی", "int", default=1),
        Field("prereq_codes", "کد پیش‌نیازها", virtual=True, required=False, hint="با ویرگول جدا شود", span=1),
        Field("coreq_codes", "کد همنیازها", virtual=True, required=False, hint="با ویرگول جدا شود", span=1),
    ]
    columns = [("id", "شناسه", 60), ("major", "رشته", 150), ("code", "کد درس", 90), ("name", "نام درس", 220),
               ("units", "واحد", 60), ("ctype", "نوع", 80), ("term", "ترم", 60),
               ("prereqs", "پیش‌نیاز", 130), ("coreqs", "همنیاز", 110)]
    sql = ("SELECT cu.id AS id, m.name AS major, c.code AS code, c.name AS name, c.units AS units, "
           "c.ctype AS ctype, cu.term_offered AS term, "
           "COALESCE((SELECT group_concat(rc.code, ', ') FROM curriculum_relations r "
           "JOIN courses rc ON rc.id = r.related_course_id WHERE r.curriculum_id = cu.id AND r.kind='prereq'), '') AS prereqs, "
           "COALESCE((SELECT group_concat(rc.code, ', ') FROM curriculum_relations r "
           "JOIN courses rc ON rc.id = r.related_course_id WHERE r.curriculum_id = cu.id AND r.kind='coreq'), '') AS coreqs "
           "FROM curriculum cu JOIN majors m ON m.id = cu.major_id JOIN courses c ON c.id = cu.course_id")

    def validate(values, row_id):
        if not 1 <= values["term_offered"] <= 12:
            raise ValueError("ترم پیشنهادی باید بین ۱ تا ۱۲ باشد.")
        pre = parse_codes(values.get("prereq_codes"))
        co = parse_codes(values.get("coreq_codes"))
        check_codes_exist(pre + co)
        own = db.query_one("SELECT code FROM courses WHERE id=?", (values["course_id"],))
        if own and (own["code"] in pre or own["code"] in co):
            raise ValueError("یک درس نمی‌تواند پیش‌نیاز یا همنیاز خودش باشد.")

    def post_save(conn, row_id, values, is_new):
        conn.execute("DELETE FROM curriculum_relations WHERE curriculum_id=?", (row_id,))
        for kind, key in (("prereq", "prereq_codes"), ("coreq", "coreq_codes")):
            for cid in codes_to_ids(conn, parse_codes(values.get(key))):
                conn.execute("INSERT OR IGNORE INTO curriculum_relations(curriculum_id, related_course_id, kind) "
                             "VALUES(?,?,?)", (row_id, cid, kind))

    def load_extra(conn, row_id):
        out = {}
        for kind, key in (("prereq", "prereq_codes"), ("coreq", "coreq_codes")):
            rows = conn.execute("SELECT c.code FROM curriculum_relations r JOIN courses c ON c.id = r.related_course_id "
                                "WHERE r.curriculum_id=? AND r.kind=? ORDER BY c.code", (row_id, kind)).fetchall()
            out[key] = ", ".join(r["code"] for r in rows)
        return out

    return CrudFrame(parent, session, "curriculum", "مدیریت چارت درسی 🗂",
                     "تعریف دروس هر رشته به همراه ترم، پیش‌نیاز و همنیاز", fields, sql, columns,
                     order_by="major, term, code", validate=validate, post_save=post_save,
                     load_extra=load_extra)


def build_semesters(parent, session):
    fields = [
        Field("title", "عنوان نیمسال", hint="مثال: نیمسال اول 1405", span=2),
        Field("year", "سال تحصیلی", "int", default=1405),
        Field("term", "نوع نیمسال", "choice", options=[(1, "نیمسال اول"), (2, "نیمسال دوم")], default=1),
        Field("is_current", "نیمسال جاری است", "bool", default=0),
        Field("registration_open", "ثبت‌نام و انتخاب واحد باز است", "bool", default=0),
    ]
    columns = [("id", "شناسه", 60), ("title", "عنوان", 200), ("year", "سال", 90), ("term_name", "نوع", 120),
               ("current", "جاری", 90), ("reg", "ثبت‌نام", 110), ("offering_count", "تعداد کلاس‌ها", 110)]
    sql = ("SELECT s.id AS id, s.title AS title, s.year AS year, "
           "CASE s.term WHEN 1 THEN 'نیمسال اول' ELSE 'نیمسال دوم' END AS term_name, "
           "CASE s.is_current WHEN 1 THEN 'بله' ELSE 'خیر' END AS current, "
           "CASE s.registration_open WHEN 1 THEN 'باز' ELSE 'بسته' END AS reg, "
           "(SELECT COUNT(*) FROM offerings o WHERE o.semester_id = s.id) AS offering_count FROM semesters s")

    def post_save(conn, row_id, values, is_new):
        if values.get("is_current"):
            conn.execute("UPDATE semesters SET is_current=0 WHERE id<>?", (row_id,))

    return CrudFrame(parent, session, "semesters", "مدیریت نیمسال‌ها 🗓",
                     "تعریف نیمسال‌ها، نیمسال جاری و باز یا بسته بودن ثبت‌نام", fields, sql, columns,
                     order_by="year DESC, id DESC", post_save=post_save)


def build_offerings(parent, session):
    current = db.current_semester()
    fields = [
        Field("semester_id", "نیمسال", "fk", sql="SELECT id, title FROM semesters ORDER BY year DESC, term DESC",
              default=current["id"] if current else None),
        Field("curriculum_id", "درس چارت درسی", "fk", span=2,
              sql="SELECT cu.id, c.code || ' - ' || c.name || ' (' || m.name || ')' FROM curriculum cu "
                  "JOIN courses c ON c.id = cu.course_id JOIN majors m ON m.id = cu.major_id ORDER BY m.name, c.code"),
        Field("instructor_id", "استاد", "fk",
              sql="SELECT id, first_name || ' ' || last_name FROM instructors ORDER BY last_name"),
        Field("group_no", "شماره گروه", "int", default=1),
        Field("day_of_week", "روز هفته", "choice", options=[(i, d) for i, d in enumerate(db.DAYS)]),
        Field("start_time", "ساعت شروع کلاس", "time", hint="08:00"),
        Field("end_time", "ساعت پایان کلاس", "time", hint="10:00"),
        Field("room", "کلاس", required=False),
        Field("exam_date", "تاریخ امتحان", "date", hint="1405/10/15"),
        Field("exam_start", "ساعت شروع امتحان", "time", hint="09:00"),
        Field("exam_duration", "مدت امتحان (دقیقه)", "int", default=120),
        Field("capacity", "ظرفیت کلاس", "int", default=40),
        Field("enrolled", "تعداد ثبت‌نام‌شده", "int", required=False, default=0),
    ]
    columns = [("id", "شناسه", 50), ("semester", "نیمسال", 110), ("code", "کد درس", 80), ("name", "نام درس", 170),
               ("group_no", "گروه", 55), ("instructor", "استاد", 130), ("day", "روز", 80), ("time", "ساعت کلاس", 105),
               ("exam", "امتحان", 140), ("capacity", "ظرفیت", 65), ("enrolled", "ثبت‌نام‌شده", 85)]
    sql = ("SELECT o.id AS id, s.title AS semester, c.code AS code, c.name AS name, o.group_no AS group_no, "
           "i.first_name || ' ' || i.last_name AS instructor, " + DAY_CASE + " AS day, "
           "o.start_time || ' - ' || o.end_time AS time, o.exam_date || ' ' || o.exam_start AS exam, "
           "o.capacity AS capacity, o.enrolled AS enrolled "
           "FROM offerings o JOIN semesters s ON s.id = o.semester_id JOIN curriculum cu ON cu.id = o.curriculum_id "
           "JOIN courses c ON c.id = cu.course_id JOIN instructors i ON i.id = o.instructor_id")

    def validate(values, row_id):
        start = time_to_minutes(values["start_time"])
        end = time_to_minutes(values["end_time"])
        if start >= end:
            raise ValueError("ساعت پایان کلاس باید بعد از ساعت شروع باشد.")
        if values["capacity"] <= 0:
            raise ValueError("ظرفیت کلاس باید بیشتر از صفر باشد.")
        if values["exam_duration"] <= 0:
            raise ValueError("مدت امتحان باید بیشتر از صفر باشد.")
        if values.get("enrolled") is None:
            values["enrolled"] = 0
        if not 0 <= values["enrolled"] <= values["capacity"]:
            raise ValueError("تعداد ثبت‌نام‌شده باید بین صفر و ظرفیت کلاس باشد.")
        if values["group_no"] <= 0:
            raise ValueError("شماره گروه باید بیشتر از صفر باشد.")
        rows = db.query(
            "SELECT o.id, o.start_time, o.end_time, c.name FROM offerings o "
            "JOIN curriculum cu ON cu.id = o.curriculum_id JOIN courses c ON c.id = cu.course_id "
            "WHERE o.semester_id=? AND o.instructor_id=? AND o.day_of_week=?",
            (values["semester_id"], values["instructor_id"], values["day_of_week"]))
        for r in rows:
            if r["id"] == row_id:
                continue
            if start < time_to_minutes(r["end_time"]) and time_to_minutes(r["start_time"]) < end:
                raise ValueError(f"این استاد در همین زمان کلاس «{r['name']}» را دارد.")

    return CrudFrame(parent, session, "offerings", "ارائه دروس در نیمسال 🏫",
                     "تعریف کلاس‌های قابل انتخاب برای هر درس چارت درسی: استاد، روز، ساعت، امتحان و ظرفیت",
                     fields, sql, columns, order_by="semester DESC, code, group_no", validate=validate)


class SettingsFrame(ttk.Frame):
    KEYS = [
        ("admin_register_code", "کد ثبت‌نام مدیر جدید"),
    ]

    def __init__(self, parent, session):
        super().__init__(parent)
        self.vars = {}
        page_header(self, "تنظیمات سامانه ⚙️", "تنظیمات عمومی سامانه (کد درس پروژه و کارآموزی در بخش رشته‌ها تعریف می‌شود)")
        card, body = panel(self, "تنظیمات عمومی")
        card.pack(fill="x")
        for key, label in self.KEYS:
            col = tk.Frame(body, bg=P.BG_PANEL)
            col.pack(fill="x", pady=6)
            field_label(col, label + ":").pack(anchor="e", pady=(0, 3))
            var = tk.StringVar()
            ttk.Entry(col, textvariable=var, justify="right").pack(fill="x")
            self.vars[key] = var
        self.status = tk.StringVar()
        row = tk.Frame(body, bg=P.BG_PANEL)
        row.pack(fill="x", pady=(10, 0))
        ttk.Button(row, text="💾  ذخیره تنظیمات", style="Accent.TButton", command=self.save).pack(side="right")
        ttk.Label(row, textvariable=self.status, style="Body.TLabel").pack(side="left")
        self.on_show()

    def on_show(self):
        for key, _ in self.KEYS:
            self.vars[key].set(db.get_setting(key))

    def save(self):
        for key, label in self.KEYS:
            value = self.vars[key].get().strip()
            if not value:
                messagebox.showwarning("خطا", f"مقدار «{label}» نمی‌تواند خالی باشد.", parent=self.winfo_toplevel())
                return
        for key, _ in self.KEYS:
            db.set_setting(key, self.vars[key].get().strip())
        self.status.set("تنظیمات ذخیره شد ✅")
