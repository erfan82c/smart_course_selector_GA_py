from course_selector.models import Course, TakenCourse, SemesterRecord

def parse_courses(path):
    courses = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip() 
            if not line:
                continue
            parts = line.split("|")
            code = parts[0].strip()
            name = parts[1].strip()
            units = int(parts[2].strip())
            ctype = parts[3].strip()
            prereq_raw = parts[4].strip()
            coreq_raw = parts[5].strip()
            term_offered = int(parts[6].strip())
            prereqs = [] if prereq_raw in ("-", "") else [x.strip() for x in prereq_raw.split(",")]
            coreqs = [] if coreq_raw in ("-", "") else [x.strip() for x in coreq_raw.split(",")]
            courses[code] = Course(code, name, units, ctype, prereqs, coreqs, term_offered)
    return courses

def parse_transcript(path):
    student_id = None
    semesters = []
    current = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if line.startswith("STUDENT_ID:"):
                student_id = line.split(":", 1)[1].strip()
            elif line.startswith("SEMESTER:"):
                payload = line.split(":", 1)[1].strip()
                name, number = payload.split("|")
                current = {"name": name.strip(), "number": int(number.strip()), "courses": []}
            elif line.startswith("COURSE:"):
                payload = line.split(":", 1)[1].strip()
                code, name, units, grade = payload.split("|")
                current["courses"].append(TakenCourse(code.strip(), name.strip(), int(units.strip()), float(grade.strip())))
            elif line.startswith("STATS:"):
                payload = line.split(":", 1)[1].strip()
                gpa_total, passed_units, taken_units, gpa_sem = payload.split("|")
                current["gpa_total"] = float(gpa_total.strip())
                current["passed_units"] = float(passed_units.strip())
                current["taken_units"] = float(taken_units.strip())
                current["gpa_semester"] = float(gpa_sem.strip())
            elif line.startswith("END_SEMESTER"):
                semesters.append(SemesterRecord(
                    current["name"], current["number"], current["courses"],
                    current["gpa_total"], current["passed_units"],
                    current["taken_units"], current["gpa_semester"]
                ))
                current = None
    return student_id, semesters
