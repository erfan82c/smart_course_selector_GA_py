import random

MAX_DAYS = 6


def classes_conflict(a, b):
    return a.day == b.day and a.start < b.end and b.start < a.end


def exams_conflict(a, b):
    return bool(a.exam_date) and a.exam_date == b.exam_date and a.exam_start < b.exam_end and b.exam_start < a.exam_end


def pair_conflict(a, b):
    return classes_conflict(a, b) or exams_conflict(a, b)


def conflict_reason(a, b):
    if classes_conflict(a, b):
        return "تداخل زمان کلاس"
    if exams_conflict(a, b):
        return "تداخل زمان امتحان"
    return ""


def count_conflicts(offerings):
    total = 0
    for i in range(len(offerings)):
        for j in range(i + 1, len(offerings)):
            if pair_conflict(offerings[i], offerings[j]):
                total += 1
    return total


class ScheduleGA:
    def __init__(self, options_by_course, fixed=None, pop_size=70, generations=120,
                 crossover_rate=0.85, mutation_rate=0.15, tournament_k=3,
                 day_weight=0.55, capacity_weight=0.45):
        self.codes = list(options_by_course.keys())
        self.options = [options_by_course[c] for c in self.codes]
        self.n = len(self.codes)
        self.fixed = list(fixed or [])
        self.pop_size = pop_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.tournament_k = tournament_k
        self.day_weight = day_weight
        self.capacity_weight = capacity_weight

    def decode(self, chrom):
        return [self.options[i][g] for i, g in enumerate(chrom)]

    def evaluate(self, chrom):
        chosen = self.decode(chrom) + self.fixed
        if not chosen:
            return {"days": 0, "conflicts": 0, "capacity": 0.0, "fitness": 0.0}
        days = len({o.day for o in chosen})
        conflicts = count_conflicts(chosen)
        capacity = sum(o.free_ratio for o in chosen) / len(chosen)
        day_score = 1.0 - (days - 1) / (MAX_DAYS - 1)
        fitness = self.day_weight * day_score + self.capacity_weight * capacity - 3.0 * conflicts
        return {"days": days, "conflicts": conflicts, "capacity": capacity, "fitness": fitness}

    def fitness(self, chrom):
        return self.evaluate(chrom)["fitness"]

    def random_chromosome(self):
        return [random.randrange(len(opts)) for opts in self.options]

    def tournament(self, population, fits):
        idxs = random.sample(range(len(population)), min(self.tournament_k, len(population)))
        return population[max(idxs, key=lambda i: fits[i])]

    def crossover(self, p1, p2):
        if random.random() > self.crossover_rate or self.n < 2:
            return p1[:], p2[:]
        c1, c2 = [], []
        for a, b in zip(p1, p2):
            if random.random() < 0.5:
                c1.append(a)
                c2.append(b)
            else:
                c1.append(b)
                c2.append(a)
        return c1, c2

    def mutate(self, chrom):
        chrom = chrom[:]
        for i in range(self.n):
            if len(self.options[i]) > 1 and random.random() < self.mutation_rate:
                chrom[i] = random.randrange(len(self.options[i]))
        return chrom

    def local_improve(self, chrom):
        chrom = chrom[:]
        best = self.fitness(chrom)
        improved = True
        while improved:
            improved = False
            for i in range(self.n):
                for g in range(len(self.options[i])):
                    if g == chrom[i]:
                        continue
                    old = chrom[i]
                    chrom[i] = g
                    f = self.fitness(chrom)
                    if f > best + 1e-9:
                        best = f
                        improved = True
                    else:
                        chrom[i] = old
        return chrom

    def run(self):
        if self.n == 0:
            return [], [0.0], [0.0]
        population = [self.random_chromosome() for _ in range(self.pop_size)]
        best_hist, avg_hist = [], []
        best_overall, best_fit = None, float("-inf")
        for gen in range(self.generations):
            fits = [self.fitness(c) for c in population]
            idx = max(range(len(population)), key=lambda i: fits[i])
            if fits[idx] > best_fit:
                best_fit = fits[idx]
                best_overall = population[idx][:]
            best_hist.append(fits[idx])
            avg_hist.append(sum(fits) / len(fits))
            new_pop = [population[idx][:]]
            while len(new_pop) < self.pop_size:
                p1 = self.tournament(population, fits)
                p2 = self.tournament(population, fits)
                c1, c2 = self.crossover(p1, p2)
                new_pop.append(self.mutate(c1))
                if len(new_pop) < self.pop_size:
                    new_pop.append(self.mutate(c2))
            population = new_pop
            if gen % 10 == 0 or gen == self.generations - 1:
                print(f"Schedule GA Generation {gen + 1}/{self.generations} - "
                      f"Best Fitness: {best_hist[-1]:.4f} - Average Fitness: {avg_hist[-1]:.4f}")
        best_overall = self.local_improve(best_overall)
        return best_overall, best_hist, avg_hist

    def resolve(self, chrom):
        chosen = self.decode(chrom) if chrom else []
        dropped = []
        while True:
            pool = chosen + self.fixed
            counts = {}
            for i in range(len(pool)):
                for j in range(i + 1, len(pool)):
                    if pair_conflict(pool[i], pool[j]):
                        counts[pool[i].id] = counts.get(pool[i].id, 0) + 1
                        counts[pool[j].id] = counts.get(pool[j].id, 0) + 1
            fixed_ids = {o.id for o in self.fixed}
            removable = [o for o in chosen if counts.get(o.id, 0) > 0 and o.id not in fixed_ids]
            if not removable:
                break
            victim = max(removable, key=lambda o: (counts[o.id], -o.units, o.term_offered))
            other = next(o for o in pool if o.id != victim.id and pair_conflict(o, victim))
            dropped.append((victim, conflict_reason(victim, other) + f" با درس {other.name}"))
            chosen = [o for o in chosen if o.id != victim.id]
        return chosen, dropped
