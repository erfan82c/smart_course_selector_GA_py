from collections import defaultdict

class StudentProfile:
    def __init__(self, student_id, semesters, courses):
        self.student_id = student_id
        self.semesters = sorted(semesters, key=lambda s: s.number)
        self.courses = courses
        self.attempts = defaultdict(list)
        for sem in self.semesters:
            for c in sem.courses:
                self.attempts[c.code].append((sem.number, c.grade, c.units, c.name))
        self.passed = {}
        self.failed_only = {}
        for code, att in self.attempts.items():
            att_sorted = sorted(att, key=lambda a: a[0])
            passed_att = next((a for a in att_sorted if a[1] > 10), None)
            if passed_att:
                self.passed[code] = passed_att
            else:
                self.failed_only[code] = att_sorted[-1]
        self.passed_units_total = sum(a[2] for a in self.passed.values())
        last = self.semesters[-1] if self.semesters else None
        self.gpa_total = last.gpa_total if last else 0.0
        self.probation_semesters = [s for s in self.semesters if s.gpa_semester < 12]
        self.current_term = last.number + 1 if last else 1
        self.total_curriculum_units = sum(c.units for c in courses.values())
        self.progress_percent = (self.passed_units_total / self.total_curriculum_units * 100) if self.total_curriculum_units else 0
        self.remaining_courses = [c for code, c in courses.items() if code not in self.passed]
        self.passed_type_units = defaultdict(float)
        for code, a in self.passed.items():
            if code in courses:
                self.passed_type_units[courses[code].ctype] += a[2]

        type_totals = defaultdict(float)
        for code, c in courses.items():
            type_totals[c.ctype] += c.units
        self.progress_by_type = {}
        for t, total in type_totals.items():
            passed_t = self.passed_type_units.get(t, 0)
            self.progress_by_type[t] = (passed_t / total * 100) if total else 0
