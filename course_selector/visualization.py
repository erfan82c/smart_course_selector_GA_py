from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

def plot_all(profile, courses, best_hist, avg_hist, best_chrom_hist, candidates, output_path):
    sns.set_style("whitegrid")
    fig, axes = plt.subplots(2, 4, figsize=(24, 11))
    fig.suptitle("Student Course Selection Analytics Dashboard", fontsize=16, fontweight="bold")

    ax = axes[0, 0]
    sem_labels = [f"S{s.number}" for s in profile.semesters]
    sem_units = [s.taken_units for s in profile.semesters]
    ax.bar(sem_labels, sem_units, color="steelblue")
    ax.set_title("Units Taken per Semester")
    ax.set_xlabel("Semester")
    ax.set_ylabel("Units")

    ax = axes[0, 1]
    sem_gpa = [s.gpa_semester for s in profile.semesters]
    ax.plot(sem_labels, sem_gpa, marker="o", color="darkorange")
    ax.axhline(12, color="red", linestyle="--", linewidth=1)
    ax.set_title("GPA Trend Across Semesters")
    ax.set_xlabel("Semester")
    ax.set_ylabel("GPA")

    ax = axes[0, 2]
    type_counts = defaultdict(int)
    for code in profile.passed:
        if code in courses:
            type_counts[courses[code].ctype] += 1
    ax.pie(type_counts.values(), labels=list(type_counts.keys()), autopct="%1.1f%%")
    ax.set_title("Passed Courses by Type")

    ax = axes[0, 3]
    all_grades = [a[1] for a in profile.passed.values()]
    ax.hist(all_grades, bins=10, color="seagreen", edgecolor="black")
    ax.set_title("Grade Distribution (Passed Courses)")
    ax.set_xlabel("Grade")
    ax.set_ylabel("Frequency")

    ax = axes[1, 0]
    types = list(profile.progress_by_type.keys())
    values = [profile.progress_by_type[t] for t in types]
    ax.barh(types, values, color="mediumpurple")
    ax.set_xlim(0, 100)
    ax.set_title("Progress by Course Category (%)")
    ax.set_xlabel("Percent Complete")

    ax = axes[1, 1]
    gens = list(range(1, len(best_hist) + 1))
    ax.plot(gens, best_hist, label="Best Fitness", color="crimson")
    ax.plot(gens, avg_hist, label="Average Fitness", color="steelblue", alpha=0.7)
    ax.set_title("GA Fitness over Generations")
    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness")
    ax.legend()

    ax = axes[1, 2]
    if candidates:
        step = max(1, len(best_chrom_hist) // 20)
        sample_idx = list(range(0, len(best_chrom_hist), step))
        matrix = np.array([best_chrom_hist[i] for i in sample_idx])
        sns.heatmap(matrix, ax=ax, cbar=False, cmap="YlGnBu",
                    xticklabels=candidates, yticklabels=[str(i + 1) for i in sample_idx])
        ax.set_title("Best Chromosome Evolution")
        ax.set_xlabel("Course Candidate")
        ax.set_ylabel("Generation")
        plt.setp(ax.get_xticklabels(), rotation=90, fontsize=7)
    else:
        ax.axis("off")
        ax.set_title("Best Chromosome Evolution")

    axes[1, 3].axis("off")
    summary_text = (
        f"Student ID: {profile.student_id}\n"
        f"Cumulative GPA: {profile.gpa_total:.2f}\n"
        f"Passed Units: {profile.passed_units_total}\n"
        f"Progress: {profile.progress_percent:.1f}%\n"
        f"Remaining Courses: {len(profile.remaining_courses)}"
    )
    axes[1, 3].text(0.05, 0.5, summary_text, fontsize=12, va="center")
    axes[1, 3].set_title("Summary")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_path, dpi=150)
    plt.close(fig)
