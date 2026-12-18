import random
from course_selector.config import NUM_TYPES

class GeneticAlgorithm:
    def __init__(self, courses, candidates, required_map, maaref_set, max_units, current_term,
                 near_graduation, pop_size=80, generations=120, crossover_rate=0.85,
                 mutation_rate=0.12, tournament_k=4):
        self.courses = courses
        self.candidates = candidates
        self.n = len(candidates)
        self.index_of = {c: i for i, c in enumerate(candidates)}
        self.required_map = required_map
        self.maaref_set = maaref_set
        self.max_units = max_units
        self.current_term = current_term
        self.near_graduation = near_graduation
        self.pop_size = pop_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.tournament_k = tournament_k

    def random_chromosome(self):
        chrom = [random.randint(0, 1) for _ in range(self.n)]
        return self.repair(chrom)

    def is_required_by_others(self, i, chrom):
        code = self.candidates[i]
        for j, c2 in enumerate(self.candidates):
            if chrom[j] == 1 and code in self.required_map.get(c2, set()):
                return True
        return False

    def repair(self, chrom):
        chrom = chrom[:]
        if self.n == 0:
            return chrom
        changed = True
        while changed:
            changed = False
            for i, code in enumerate(self.candidates):
                if chrom[i] == 1:
                    for req in self.required_map.get(code, set()):
                        j = self.index_of.get(req)
                        if j is not None and chrom[j] == 0:
                            chrom[j] = 1
                            changed = True
        selected_maaref = [i for i, code in enumerate(self.candidates) if code in self.maaref_set and chrom[i] == 1]
        while len(selected_maaref) > 1:
            idx = random.choice(selected_maaref)
            chrom[idx] = 0
            selected_maaref = [i for i in selected_maaref if chrom[i] == 1]
        total_units = sum(self.courses[self.candidates[i]].units for i in range(self.n) if chrom[i] == 1)
        guard = 0
        while total_units > self.max_units and guard < 300:
            guard += 1
            selected_idx = [i for i in range(self.n) if chrom[i] == 1]
            if not selected_idx:
                break
            removable = [i for i in selected_idx if not self.is_required_by_others(i, chrom)]
            pool = removable if removable else selected_idx
            weights = [self.courses[self.candidates[i]].term_offered for i in pool]
            max_w = max(weights)
            choices = [i for i, w in zip(pool, weights) if w == max_w]
            rem = random.choice(choices)
            chrom[rem] = 0
            total_units = sum(self.courses[self.candidates[i]].units for i in range(self.n) if chrom[i] == 1)
        return chrom

    def fitness(self, chrom):
        selected = [self.candidates[i] for i in range(self.n) if chrom[i] == 1]
        if not selected:
            return 0.0
        units = sum(self.courses[c].units for c in selected)
        if units > self.max_units:
            return 0.0
        unit_score = units / self.max_units
        types_present = set(self.courses[c].ctype for c in selected)
        diversity_score = len(types_present) / NUM_TYPES
        term_score = sum(1 / (1 + abs(self.courses[c].term_offered - self.current_term)) for c in selected) / len(selected)
        if self.near_graduation:
            spec_units = sum(self.courses[c].units for c in selected if self.courses[c].ctype == "تخصصی")
            spec_bonus = spec_units / units
        else:
            spec_bonus = 0.0
        return 0.4 * unit_score + 0.25 * diversity_score + 0.2 * term_score + 0.15 * spec_bonus

    def tournament_select(self, population, fits):
        idxs = random.sample(range(len(population)), min(self.tournament_k, len(population)))
        best = max(idxs, key=lambda i: fits[i])
        return population[best]

    def crossover(self, p1, p2):
        if random.random() > self.crossover_rate or self.n == 0:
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
        for i in range(len(chrom)):
            if random.random() < self.mutation_rate:
                chrom[i] = 1 - chrom[i]
        return chrom

    def run(self):
        if self.n == 0:
            return [], [0.0], [0.0], [[]]
        population = [self.random_chromosome() for _ in range(self.pop_size)]
        best_history = []
        avg_history = []
        best_chrom_history = []
        best_overall = None
        best_overall_fit = -1
        for gen in range(self.generations):
            fits = [self.fitness(c) for c in population]
            gen_best_idx = max(range(len(population)), key=lambda i: fits[i])
            gen_best = population[gen_best_idx]
            gen_best_fit = fits[gen_best_idx]
            if gen_best_fit > best_overall_fit:
                best_overall_fit = gen_best_fit
                best_overall = gen_best
            best_history.append(gen_best_fit)
            avg_history.append(sum(fits) / len(fits))
            best_chrom_history.append(gen_best)
            new_pop = [gen_best]
            while len(new_pop) < self.pop_size:
                p1 = self.tournament_select(population, fits)
                p2 = self.tournament_select(population, fits)
                c1, c2 = self.crossover(p1, p2)
                c1 = self.repair(self.mutate(c1))
                c2 = self.repair(self.mutate(c2))
                new_pop.append(c1)
                if len(new_pop) < self.pop_size:
                    new_pop.append(c2)
            population = new_pop
            if gen % 10 == 0 or gen == self.generations - 1:
                print(f"Generation {gen + 1}/{self.generations} - Best Fitness: {gen_best_fit:.4f} - Average Fitness: {avg_history[-1]:.4f}")
        return best_overall, best_history, avg_history, best_chrom_history
