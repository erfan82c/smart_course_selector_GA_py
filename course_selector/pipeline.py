import os
import random

import numpy as np

from course_selector.db import BASE_DIR, DAYS, query_one
from course_selector.models import minutes_to_time
from course_selector.loaders import (
    load_profile, max_units_for, load_offerings, load_registered_offerings
)
from course_selector.eligibility import EligibilityChecker
from course_selector.genetic_algorithm import GeneticAlgorithm
from course_selector.schedule_ga import ScheduleGA, count_conflicts
from course_selector.reporting import (
    print_transcript_analysis, print_eligible_candidates,
    print_suggested_selection, get_similar_avg
)
from course_selector.visualization import plot_all


def offering_row(o):
    return (
        o.code, o.name, str(o.units), o.instructor_name, str(o.group_no), DAYS[o.day],
        f"{minutes_to_time(o.start)} - {minutes_to_time(o.end)}",
        f"{o.exam_date} {minutes_to_time(o.exam_start)}",
        f"{o.free} از {o.capacity}", o.room,
    )


def write_schedule_report(output_dir, student_no, semester_title, chosen, dropped, unoffered, stats):
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "برنامه_هفتگی_نهایی.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("=" * 70 + "\n")
        f.write(f"برنامه هفتگی پیشنهادی - دانشجو {student_no} - {semester_title}\n")
        f.write("=" * 70 + "\n")
        f.write(f"تعداد روزهای حضور: {stats['days']}\n")
        f.write(f"مجموع واحدها: {stats['units']}\n")
        f.write(f"تعداد تداخل: {stats['conflicts']}\n")
        f.write("-" * 70 + "\n")
        for o in sorted(chosen, key=lambda x: (x.day, x.start)):
            f.write(f"{DAYS[o.day]} {minutes_to_time(o.start)}-{minutes_to_time(o.end)} | {o.code} | {o.name} | "
                    f"گروه {o.group_no} | {o.instructor_name} | امتحان {o.exam_date} {minutes_to_time(o.exam_start)} | "
                    f"ظرفیت آزاد {o.free}/{o.capacity}\n")
        if dropped:
            f.write("-" * 70 + "\n")
            f.write("دروس حذف‌شده:\n")
            for name, reason in dropped:
                f.write(f"  {name}: {reason}\n")
        if unoffered:
            f.write("-" * 70 + "\n")
            f.write("دروس انتخابی مرحله اول که در این نیمسال ارائه نشده‌اند:\n")
            for name in unoffered:
                f.write(f"  {name}\n")
        f.write("=" * 70 + "\n")
    return path


def run_suggestion(student_row, semester_row, project_code=None, internship_code=None, only_offered=True):
    random.seed(42)
    np.random.seed(42)
    student_no = student_row["student_no"]
    profile, courses = load_profile(student_row)
    profile.project_course_id = project_code or None
    profile.internship_course_id = internship_code or None

    if not courses:
        raise ValueError("چارت درسی این رشته در پایگاه داده تعریف نشده است.")

    print_transcript_analysis(profile, student_no)

    semester_id = semester_row["id"]
    all_offerings = load_offerings(semester_id, student_row["major_id"])
    registered = load_registered_offerings(student_row["id"], semester_id)
    registered_codes = {o.code for o in registered}
    registered_units = sum(o.units for o in registered)

    offered_codes = {o.code for o in all_offerings} if only_offered else None
    checker = EligibilityChecker(courses, profile)
    candidates, required_map, maaref_set = checker.build(offered_codes, registered_codes)
    print_eligible_candidates(courses, candidates, required_map, student_no)

    max_units = max(0, max_units_for(profile) - registered_units)
    near_grad = profile.progress_percent >= 75
    ga = GeneticAlgorithm(courses, candidates, required_map, maaref_set, max_units,
                          profile.current_term, near_grad)
    best, best_hist, avg_hist, best_chrom_hist = ga.run()
    selected_codes = print_suggested_selection(profile, courses, candidates, best, student_no)

    stage1_rows = []
    for code in selected_codes:
        c = courses[code]
        avg = get_similar_avg(profile, courses, c)
        stage1_rows.append((code, c.name, str(c.units), c.ctype, f"{avg:.2f}" if avg is not None else "—"))
    stage1_units = sum(courses[c].units for c in selected_codes)

    output_dir = os.path.join(BASE_DIR, str(student_no))
    try:
        plot_all(profile, courses, best_hist, avg_hist, best_chrom_hist, candidates,
                 os.path.join(output_dir, "داشبورد.png"))
    except Exception as exc:
        print(f"Dashboard could not be generated: {exc}")

    options = {}
    unoffered = []
    for code in selected_codes:
        groups = [o for o in all_offerings if o.code == code and o.free > 0]
        if groups:
            options[code] = groups
        elif any(o.code == code for o in all_offerings):
            unoffered.append(f"{code} - {courses[code].name}: ظرفیت همه گروه‌ها تکمیل است")
        else:
            unoffered.append(f"{code} - {courses[code].name}: در این نیمسال ارائه نشده است")

    sga = ScheduleGA(options, fixed=registered)
    chrom, s_best_hist, s_avg_hist = sga.run()
    chosen, dropped_pairs = sga.resolve(chrom)
    dropped = [(f"{o.code} - {o.name}", reason) for o, reason in dropped_pairs]

    final_pool = chosen + registered
    stats = {
        "days": len({o.day for o in final_pool}),
        "units": sum(o.units for o in final_pool),
        "conflicts": count_conflicts(final_pool),
        "fitness": s_best_hist[-1] if s_best_hist else 0.0,
        "registered_units": registered_units,
        "max_units": max_units_for(profile),
    }
    report_path = write_schedule_report(output_dir, student_no, semester_row["title"],
                                         final_pool, dropped, unoffered, stats)
    print(f"Weekly schedule report written to {report_path}")

    return {
        "stage1_rows": stage1_rows,
        "stage1_units": stage1_units,
        "term_index": profile.current_term,
        "chosen": chosen,
        "registered": registered,
        "dropped": dropped,
        "unoffered": unoffered,
        "stats": stats,
        "output_dir": output_dir,
        "gpa": profile.gpa_total,
    }
