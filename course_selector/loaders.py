from course_selector.db import query
from course_selector.models import (
    Course, TakenCourse, SemesterRecord, Offering, time_to_minutes
)
from course_selector.student_profile import StudentProfile
from course_selector.config import compute_max_units


def load_curriculum(major_id):
    rows = query(
        "SELECT cu.id AS cid, c.id AS course_id, c.code, c.name, c.units, c.ctype, cu.term_offered "
        "FROM curriculum cu JOIN courses c ON c.id = cu.course_id "
        "WHERE cu.major_id=? ORDER BY cu.term_offered, c.code", (major_id,))
    relations = query(
        "SELECT r.curriculum_id, r.kind, rc.code FROM curriculum_relations r "
        "JOIN courses rc ON rc.id = r.related_course_id "
        "JOIN curriculum cu ON cu.id = r.curriculum_id WHERE cu.major_id=?", (major_id,))
    prereqs, coreqs = {}, {}
    for r in relations:
        target = prereqs if r["kind"] == "prereq" else coreqs
        target.setdefault(r["curriculum_id"], []).append(r["code"])
    courses = {}
    for r in rows:
        courses[r["code"]] = Course(
            r["code"], r["name"], r["units"], r["ctype"],
            prereqs.get(r["cid"], []), coreqs.get(r["cid"], []), r["term_offered"])
    return courses


def load_transcript(student_id):
    semesters = []
    sem_rows = query("SELECT * FROM transcript_semesters WHERE student_id=? ORDER BY number", (student_id,))
    for s in sem_rows:
        course_rows = query(
            "SELECT c.code, c.name, tc.units, tc.grade FROM transcript_courses tc "
            "JOIN courses c ON c.id = tc.course_id WHERE tc.transcript_semester_id=? ORDER BY tc.id",
            (s["id"],))
        taken = [TakenCourse(r["code"], r["name"], r["units"], r["grade"]) for r in course_rows]
        semesters.append(SemesterRecord(
            s["title"], s["number"], taken, s["gpa_total"], s["passed_units"],
            s["taken_units"], s["gpa_semester"]))
    return semesters


def load_profile(student_row):
    courses = load_curriculum(student_row["major_id"])
    semesters = load_transcript(student_row["id"])
    return StudentProfile(student_row["student_no"], semesters, courses), courses


def max_units_for(profile):
    if not profile.semesters:
        return 20
    return compute_max_units(profile.gpa_total)


OFFERING_SQL = (
    "SELECT o.*, c.code, c.name, c.units, c.ctype, cu.term_offered, cu.major_id, s.title AS semester_title, "
    "i.first_name || ' ' || i.last_name AS instructor_name "
    "FROM offerings o "
    "JOIN curriculum cu ON cu.id = o.curriculum_id "
    "JOIN courses c ON c.id = cu.course_id "
    "JOIN semesters s ON s.id = o.semester_id "
    "JOIN instructors i ON i.id = o.instructor_id "
)


def row_to_offering(r):
    exam_start = time_to_minutes(r["exam_start"])
    return Offering(
        r["id"], r["curriculum_id"], r["code"], r["name"], r["units"], r["ctype"],
        r["term_offered"], r["semester_title"], r["instructor_id"], r["instructor_name"],
        r["group_no"], r["day_of_week"], time_to_minutes(r["start_time"]),
        time_to_minutes(r["end_time"]), r["exam_date"], exam_start,
        exam_start + r["exam_duration"], r["capacity"], r["enrolled"], r["room"] or "")


def load_offerings(semester_id, major_id=None):
    sql = OFFERING_SQL + "WHERE o.semester_id=? "
    params = [semester_id]
    if major_id is not None:
        sql += "AND cu.major_id=? "
        params.append(major_id)
    sql += "ORDER BY c.code, o.group_no"
    return [row_to_offering(r) for r in query(sql, params)]


def load_registered_offerings(student_id, semester_id):
    rows = query(OFFERING_SQL + "JOIN registrations rg ON rg.offering_id = o.id "
                 "WHERE rg.student_id=? AND o.semester_id=? ORDER BY c.code", (student_id, semester_id))
    return [row_to_offering(r) for r in rows]
