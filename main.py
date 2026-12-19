import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

import random
import numpy as np

from course_selector import db
from course_selector.loaders import load_profile, max_units_for
from course_selector.eligibility import EligibilityChecker
from course_selector.genetic_algorithm import GeneticAlgorithm
from course_selector.reporting import (
    print_transcript_analysis, print_eligible_candidates, print_suggested_selection
)


def suggest_for_student(student):
    random.seed(42)
    np.random.seed(42)
    profile, courses = load_profile(student)
    profile.project_course_id = None
    profile.internship_course_id = None
    major = db.query_one(
        "SELECT pc.code AS p, ic.code AS i FROM majors m LEFT JOIN courses pc ON pc.id = m.project_course_id "
        "LEFT JOIN courses ic ON ic.id = m.internship_course_id WHERE m.id=?", (student["major_id"],))
    if major:
        profile.project_course_id = major["p"]
        profile.internship_course_id = major["i"]
    print_transcript_analysis(profile, student["student_no"])
    candidates, required_map, maaref_set = EligibilityChecker(courses, profile).build()
    print_eligible_candidates(courses, candidates, required_map, student["student_no"])
    ga = GeneticAlgorithm(courses, candidates, required_map, maaref_set, max_units_for(profile),
                          profile.current_term, profile.progress_percent >= 75)
    best, _, _, _ = ga.run()
    print_suggested_selection(profile, courses, candidates, best, student["student_no"])


if __name__ == "__main__":
    db.init_database()
    for student in db.query("SELECT * FROM students ORDER BY student_no"):
        suggest_for_student(student)
