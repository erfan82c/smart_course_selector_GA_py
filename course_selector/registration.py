from course_selector.db import transaction, now_text, query_one
from course_selector.loaders import (
    load_profile, max_units_for, row_to_offering, OFFERING_SQL, load_registered_offerings
)
from course_selector.schedule_ga import conflict_reason


def _offering(conn, offering_id):
    row = conn.execute(OFFERING_SQL + "WHERE o.id=?", (offering_id,)).fetchone()
    return row


def register(student_id, offering_id, enforce_permissions=True):
    warnings = []
    with transaction() as conn:
        student = conn.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
        row = _offering(conn, offering_id)
        if student is None or row is None:
            raise ValueError("اطلاعات دانشجو یا درس یافت نشد.")
        semester = conn.execute("SELECT * FROM semesters WHERE id=?", (row["semester_id"],)).fetchone()
        if enforce_permissions:
            if not student["registration_allowed"]:
                raise ValueError("دسترسی ثبت‌نام برای شما توسط مدیر سیستم فعال نشده است.")
            if not semester["registration_open"]:
                raise ValueError("ثبت‌نام در این نیمسال بسته است.")
        if row["major_id"] != student["major_id"]:
            raise ValueError("این درس در چارت درسی رشته شما قرار ندارد.")
        offering = row_to_offering(row)
        existing = load_registered_offerings(student_id, row["semester_id"])
        if any(o.id == offering.id for o in existing):
            raise ValueError("این درس قبلاً برای شما ثبت شده است.")
        if any(o.code == offering.code for o in existing):
            raise ValueError("یک گروه دیگر از این درس را قبلاً ثبت کرده‌اید.")
        if offering.free <= 0:
            raise ValueError("ظرفیت این کلاس تکمیل است.")

        profile, courses = load_profile(student)
        if offering.code in profile.passed:
            raise ValueError("این درس را قبلاً با موفقیت گذرانده‌اید.")
        registered_codes = {o.code for o in existing}
        course = courses.get(offering.code)
        if course is not None:
            for pr in course.prereqs:
                if pr in profile.passed:
                    continue
                if pr in profile.failed_only and pr in registered_codes:
                    continue
                name = courses[pr].name if pr in courses else pr
                raise ValueError(f"پیش‌نیاز درس برآورده نشده است: {name}")
            for cr in course.coreqs:
                if cr not in profile.passed and cr not in registered_codes:
                    name = courses[cr].name if cr in courses else cr
                    warnings.append(f"همنیاز این درس ({name}) باید هم‌زمان ثبت شود.")
        used = sum(o.units for o in existing)
        limit = max_units_for(profile)
        if used + offering.units > limit:
            raise ValueError(f"سقف مجاز واحد ({limit}) رعایت نمی‌شود. واحدهای ثبت‌شده: {used}")
        for o in existing:
            reason = conflict_reason(offering, o)
            if reason:
                raise ValueError(f"{reason} با درس {o.name}")
        conn.execute("INSERT INTO registrations(student_id, offering_id, created_at) VALUES(?,?,?)",
                     (student_id, offering_id, now_text()))
        conn.execute("UPDATE offerings SET enrolled = enrolled + 1 WHERE id=?", (offering_id,))
    return warnings


def drop(student_id, offering_id, enforce_permissions=True):
    with transaction() as conn:
        row = _offering(conn, offering_id)
        if row is None:
            raise ValueError("کلاس یافت نشد.")
        if enforce_permissions:
            semester = conn.execute("SELECT * FROM semesters WHERE id=?", (row["semester_id"],)).fetchone()
            if not semester["registration_open"]:
                raise ValueError("امکان حذف درس پس از بسته شدن ثبت‌نام وجود ندارد.")
        cur = conn.execute("DELETE FROM registrations WHERE student_id=? AND offering_id=?",
                           (student_id, offering_id))
        if cur.rowcount == 0:
            raise ValueError("این درس در لیست ثبت‌نام شما نیست.")
        conn.execute("UPDATE offerings SET enrolled = MAX(enrolled - 1, 0) WHERE id=?", (offering_id,))


def save_plan(student_id, semester_id, offerings, units, days, fitness):
    with transaction() as conn:
        cur = conn.execute(
            "INSERT INTO suggestion_plans(student_id, semester_id, created_at, total_units, day_count, fitness) "
            "VALUES(?,?,?,?,?,?)", (student_id, semester_id, now_text(), units, days, fitness))
        for o in offerings:
            conn.execute("INSERT OR IGNORE INTO suggestion_plan_items(plan_id, offering_id) VALUES(?,?)",
                         (cur.lastrowid, o.id))
        return cur.lastrowid


def student_by_id(student_id):
    return query_one("SELECT * FROM students WHERE id=?", (student_id,))
