from course_selector.config import classify_status

import os
import sys

class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            s.write(data)

    def flush(self):
        for s in self.streams:
            s.flush()


def get_similar_avg(profile, courses, course):
    if course.code in profile.attempts:
        grades = [a[1] for a in profile.attempts[course.code]]
        return sum(grades) / len(grades)
    grades = [a[1] for code, a in profile.passed.items() if code in courses and courses[code].ctype == course.ctype]
    if grades:
        return sum(grades) / len(grades)
    return None


def print_transcript_analysis(profile, student_id):
    os.makedirs(str(student_id), exist_ok=True)
    file_path = os.path.join(str(student_id), "تحلیل_دانشجو.txt")

    old_stdout = sys.stdout
    with open(file_path, "w", encoding="utf-8") as f:
        sys.stdout = Tee(old_stdout, f)
        try:
            print("=" * 70)
            print("STUDENT TRANSCRIPT ANALYSIS")
            print("=" * 70)
            print(f"Student ID: {profile.student_id}")
            print(f"Completed Semesters: {len(profile.semesters)}")
            print(f"Cumulative GPA: {profile.gpa_total:.2f}")
            print(f"Total Passed Units: {profile.passed_units_total}")
            status = classify_status(profile.gpa_total)
            print(f"Academic Status: {status}")
            if profile.probation_semesters:
                print(f"Probation Semesters: {[s.number for s in profile.probation_semesters]}")
            print(f"Program Progress: {profile.progress_percent:.1f}%")
            print(f"Remaining Courses to Graduation: {len(profile.remaining_courses)}")
            print("-" * 70)
            print("Progress by Course Type:")
            for t, p in profile.progress_by_type.items():
                print(f"  {t}: {p:.1f}%")
            print("-" * 70)
            print("Courses Not Yet Passed (Failed / Pending Retake):")
            if profile.failed_only:
                for code, (term, grade, units, name) in profile.failed_only.items():
                    print(f"  {code} - {name} - Last Grade: {grade} (Term {term})")
            else:
                print("  None")
            print("=" * 70)
        finally:
            sys.stdout = old_stdout

    return status


def print_eligible_candidates(courses, candidates, required_map, student_id):
    os.makedirs(str(student_id), exist_ok=True)
    file_path = os.path.join(str(student_id), "پیشنهاد_های_کلی.txt")

    old_stdout = sys.stdout
    with open(file_path, "w", encoding="utf-8") as f:
        sys.stdout = Tee(old_stdout, f)
        try:
            print(f"Eligible Candidate Courses for Next Semester: {len(candidates)}")
            for code in candidates:
                c = courses[code]
                tag = ""
                if code in required_map:
                    tag = " [must be taken together with: " + ", ".join(sorted(required_map[code])) + "]"
                print(f"  {code} - {c.name} - {c.units} units - {c.ctype}{tag}")
            print("=" * 70)
        finally:
            sys.stdout = old_stdout


def print_suggested_selection(profile, courses, candidates, best, student_id):
    os.makedirs(str(student_id), exist_ok=True)
    file_path = os.path.join(str(student_id), "انتخاب_واحد_نهایی.txt")

    old_stdout = sys.stdout
    with open(file_path, "w", encoding="utf-8") as f:
        sys.stdout = Tee(old_stdout, f)
        try:
            selected_codes = [candidates[i] for i in range(len(candidates)) if best[i] == 1] if candidates else []
            total_selected_units = sum(courses[c].units for c in selected_codes)

            print("=" * 70)
            print("SUGGESTED COURSE SELECTION FOR NEXT SEMESTER")
            print("=" * 70)
            print(f"Suggested Term Index: {profile.current_term}")
            print(f"Total Suggested Units: {total_selected_units}")
            print("-" * 70)

            for code in selected_codes:
                c = courses[code]
                avg_similar = get_similar_avg(profile, courses, c)
                avg_str = f"{avg_similar:.2f}" if avg_similar is not None else "N/A"
                print(f"  {code} | {c.name} | {c.units} units | {c.ctype} | Previous Similar Course Average: {avg_str}")

            print("=" * 70)
        finally:
            sys.stdout = old_stdout

    return selected_codes

