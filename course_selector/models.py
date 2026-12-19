from dataclasses import dataclass

@dataclass
class Course:
    code: str
    name: str
    units: int
    ctype: str
    prereqs: list
    coreqs: list
    term_offered: int

@dataclass
class TakenCourse:
    code: str
    name: str
    units: int
    grade: float

@dataclass
class SemesterRecord:
    name: str
    number: int
    courses: list
    gpa_total: float
    passed_units: float
    taken_units: float
    gpa_semester: float


def time_to_minutes(text):
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)


def minutes_to_time(value):
    return f"{value // 60:02d}:{value % 60:02d}"


@dataclass
class Offering:
    id: int
    curriculum_id: int
    code: str
    name: str
    units: int
    ctype: str
    term_offered: int
    semester: str
    instructor_id: int
    instructor_name: str
    group_no: int
    day: int
    start: int
    end: int
    exam_date: str
    exam_start: int
    exam_end: int
    capacity: int
    enrolled: int
    room: str

    @property
    def free(self):
        return self.capacity - self.enrolled

    @property
    def free_ratio(self):
        return self.free / self.capacity if self.capacity else 0.0
