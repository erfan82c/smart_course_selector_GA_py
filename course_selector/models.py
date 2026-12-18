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
