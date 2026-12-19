import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

from course_selector import db
from course_selector.pipeline import run_suggestion, offering_row
from course_selector.db import DAYS


def main():
    db.init_database()
    semester = db.current_semester()
    major_special = {r["id"]: (r["p"], r["i"]) for r in db.query(
        "SELECT m.id, pc.code AS p, ic.code AS i FROM majors m LEFT JOIN courses pc ON pc.id = m.project_course_id "
        "LEFT JOIN courses ic ON ic.id = m.internship_course_id")}
    for student in db.query("SELECT * FROM students ORDER BY student_no"):
        project, internship = major_special.get(student["major_id"], (None, None))
        result = run_suggestion(student, semester, project, internship)
        print("\n" + "#" * 70)
        print(f"Final weekly schedule for {student['student_no']} - {semester['title']}")
        for o in sorted(result["chosen"], key=lambda x: (x.day, x.start)):
            print("  " + " | ".join(offering_row(o)))
        stats = result["stats"]
        print(f"  Days: {stats['days']}  Units: {stats['units']}  Conflicts: {stats['conflicts']}")
        for name, reason in result["dropped"]:
            print(f"  Dropped: {name} ({reason})")


if __name__ == "__main__":
    main()
