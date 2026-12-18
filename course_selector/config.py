MAAREF_KEYWORDS = [
    "اندیشه اسلامی", "تفسیر موضوعی قرآن", "انقلاب اسلامی",
    "تاریخ تحلیلی صدر اسلام", "اخلاق اسلامی", "آیین زندگی",
    "انسان در اسلام", "حقوق اجتماعی"
]

FINAL_PROJECT_CODE = 21058
FINAL_KARAMOZI_CODE = 21057

COURSES_FILE_NAME = "courses.txt"
KARNAME_FILE_NAME = "karname3.txt"


NUM_TYPES = 5

def is_maaref(name):
    if "دانش خانواده" in name:
        return False
    return any(k in name for k in MAAREF_KEYWORDS)

def classify_status(gpa):
    if gpa >= 17:
        return "Excellent"
    elif gpa >= 12:
        return "Normal"
    else:
        return "Probation"

def compute_max_units(gpa):
    if gpa >= 17:
        return 24
    elif gpa >= 12:
        return 20
    else:
        return 14
