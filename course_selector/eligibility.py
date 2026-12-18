from collections import defaultdict
from course_selector.config import is_maaref

class EligibilityChecker:
    def __init__(self, courses, profile):
        self.courses = courses
        self.profile = profile

    def build(self):
        candidates = []
        required_map = defaultdict(set)
        maaref_set = set()
        # کد دروس پروژه و کارآموزی از textboxهای فرم اصلی (ذخیره‌شده در profile) خوانده می‌شوند
        project_code = getattr(self.profile, "project_course_id", None)
        internship_code = getattr(self.profile, "internship_course_id", None)
        project_code = str(project_code).strip() if project_code else None
        internship_code = str(internship_code).strip() if internship_code else None
        for code, course in self.courses.items():
            if code in self.profile.passed:
                continue
            if internship_code and str(course.code).strip() == internship_code and self.profile.passed_units_total < 80:
                continue
            if project_code and str(course.code).strip() == project_code and self.profile.passed_type_units.get("تخصصی", 0) < 100:
                continue
            prereq_ok = True
            for pr in course.prereqs:
                if pr in self.profile.passed:
                    continue
                elif pr in self.profile.failed_only:
                    required_map[code].add(pr)
                else:
                    prereq_ok = False
            if not prereq_ok:
                continue
            for cr in course.coreqs:
                if cr in self.profile.passed:
                    continue
                required_map[code].add(cr)
            candidates.append(code)
            if is_maaref(course.name):
                maaref_set.add(code)
        return candidates, required_map, maaref_set