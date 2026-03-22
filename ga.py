# ga.py — GA engine: selection, crossover, mutation, evolution

import random
import copy
import statistics
import os
import time
import multiprocessing
from typing import List, Tuple, Optional

import config
from graph import Graph
from simulator import decode, RouteResult


# =====================================================================
# Initialisation
# =====================================================================
def initialize_population(customers: List[str], pop_size: int,
                          rng: random.Random) -> List[List[str]]:
    """Create *pop_size* random permutations of *customers*."""
    population = []
    for _ in range(pop_size):
        chrom = list(customers)
        rng.shuffle(chrom)
        population.append(chrom)
    return population


# =====================================================================
# Selection — Tournament
# =====================================================================
def tournament_selection(population: List[List[str]],
                         fitnesses: List[float],
                         k: int,
                         rng: random.Random) -> List[str]:
    """Select one individual via tournament of size *k*."""
    indices = rng.sample(range(len(population)), k)
    best_idx = min(indices, key=lambda i: fitnesses[i])   # minimisation
    return list(population[best_idx])


# =====================================================================
# Crossover — Order Crossover (OX)
# =====================================================================
def order_crossover(p1: List[str], p2: List[str],
                    rng: random.Random) -> Tuple[List[str], List[str]]:
    """
    OX crossover for permutation chromosomes.

    1. Pick two random cut points.
    2. Copy the segment between cuts from parent to child.
    3. Fill remaining positions with genes from other parent in order.
    """
    size = len(p1)
    if size <= 1:
        return list(p1), list(p2)

    cx1, cx2 = sorted(rng.sample(range(size), 2))

    def _make_child(pa, pb):
        child = [None] * size
        # Copy segment from pa
        child[cx1:cx2 + 1] = pa[cx1:cx2 + 1]
        seg_set = set(child[cx1:cx2 + 1])
        # Fill from pb in order, wrapping around
        fill = [g for g in pb if g not in seg_set]
        pos = (cx2 + 1) % size
        for gene in fill:
            while child[pos] is not None:
                pos = (pos + 1) % size
            child[pos] = gene
            pos = (pos + 1) % size
        return child

    return _make_child(p1, p2), _make_child(p2, p1)


# =====================================================================
# Mutation — Swap
# =====================================================================
def swap_mutation(chrom: List[str], rng: random.Random) -> List[str]:
    """Swap two random positions in the chromosome."""
    c = list(chrom)
    size = len(c)
    if size < 2:
        return c
    i, j = rng.sample(range(size), 2)
    c[i], c[j] = c[j], c[i]
    return c


# =====================================================================
# Evaluate population
# =====================================================================
def _eval_one(chrom, graph):
    """Evaluate a single chromosome — top-level function for pickling."""
    rr = decode(chrom, graph)
    return (rr.fitness, rr)


def _get_num_workers():
    """Return the worker count to use for multiprocessing pools."""
    if config.NUM_WORKERS is not None:
        return config.NUM_WORKERS
    cpu = os.cpu_count() or 1
    return max(1, cpu)


def evaluate_population(population: List[List[str]],
                        graph: Graph) -> List[Tuple[float, RouteResult]]:
    """Return list of (fitness, RouteResult) for every chromosome."""
    if config.USE_PARALLEL and len(population) > 1:
        workers = min(_get_num_workers(), len(population))
        try:
            with multiprocessing.Pool(processes=workers) as pool:
                results = pool.starmap(
                    _eval_one,
                    [(chrom, graph) for chrom in population]
                )
            return results
        except Exception:
            # Fall back to sequential on any multiprocessing error
            pass

    # Sequential path (original behavior)
    results = []
    for chrom in population:
        rr = decode(chrom, graph)
        results.append((rr.fitness, rr))
    return results


# =====================================================================
# Single GA run
# =====================================================================
def evolve(graph: Graph,
           seed: int = config.RANDOM_SEED,
           pop_size: int = config.POPULATION_SIZE,
           max_gen: int = config.MAX_GENERATIONS,
           cx_rate: float = config.CROSSOVER_RATE,
           mut_rate: float = config.MUTATION_RATE,
           tourn_k: int = config.TOURNAMENT_SIZE,
           elite_n: int = config.ELITISM_COUNT,
           patience: int = config.CONVERGENCE_PATIENCE,
           converge: bool = config.CONVERGENCE_CHECK,
           verbose: bool = True):
    """
    Run one complete GA.

    Returns
    -------
    best_result : RouteResult   — best solution found
    log : list[dict]            — per-generation stats
    """
    rng = random.Random(seed)
    customers = graph.get_customers()
    n_cust = len(customers)

    # Edge case: 0 or 1 customer → no GA needed
    if n_cust <= 1:
        chrom = list(customers)
        rr = decode(chrom, graph)
        log_entry = {
            "generation": 0,
            "best_fitness": rr.fitness,
            "worst_fitness": rr.fitness,
            "avg_fitness": rr.fitness,
            "best_chromosome": list(chrom),
        }
        return rr, [log_entry]

    # Initialise
    population = initialize_population(customers, pop_size, rng)
    eval_res = evaluate_population(population, graph)
    fitnesses = [f for f, _ in eval_res]

    gen_log = []
    best_ever_fit = min(fitnesses)
    best_ever_idx = fitnesses.index(best_ever_fit)
    best_ever_result = eval_res[best_ever_idx][1]
    best_ever_chrom = list(population[best_ever_idx])
    no_improve = 0

    for gen in range(max_gen):
        # --- log ---
        best_f = min(fitnesses)
        worst_f = max(fitnesses)
        avg_f = statistics.mean(fitnesses)
        best_idx = fitnesses.index(best_f)
        gen_log.append({
            "generation": gen,
            "best_fitness": best_f,
            "worst_fitness": worst_f,
            "avg_fitness": avg_f,
            "best_chromosome": list(population[best_idx]),
        })

        if verbose:
            print(f"  Gen {gen:>4d}  |  best {best_f:>12.4f}  "
                  f"avg {avg_f:>12.4f}  worst {worst_f:>12.4f}")

        # --- update global best ---
        if best_f < best_ever_fit:
            best_ever_fit = best_f
            best_ever_result = eval_res[best_idx][1]
            best_ever_chrom = list(population[best_idx])
            no_improve = 0
        else:
            no_improve += 1

        # --- convergence check ---
        if converge and no_improve >= patience:
            if verbose:
                print(f"  Early stop at generation {gen} "
                      f"(no improvement for {patience} generations)")
            break

        # --- elitism ---
        sorted_indices = sorted(range(pop_size), key=lambda i: fitnesses[i])
        elites = [list(population[i]) for i in sorted_indices[:elite_n]]

        # --- breed next generation ---
        new_pop = list(elites)

        while len(new_pop) < pop_size:
            p1 = tournament_selection(population, fitnesses, tourn_k, rng)
            p2 = tournament_selection(population, fitnesses, tourn_k, rng)

            if rng.random() < cx_rate:
                c1, c2 = order_crossover(p1, p2, rng)
            else:
                c1, c2 = list(p1), list(p2)

            if rng.random() < mut_rate:
                c1 = swap_mutation(c1, rng)
            if rng.random() < mut_rate:
                c2 = swap_mutation(c2, rng)

            new_pop.append(c1)
            if len(new_pop) < pop_size:
                new_pop.append(c2)

        population = new_pop
        eval_res = evaluate_population(population, graph)
        fitnesses = [f for f, _ in eval_res]

    # Final generation log (if loop wasn't broken)
    best_f = min(fitnesses)
    worst_f = max(fitnesses)
    avg_f = statistics.mean(fitnesses)
    best_idx = fitnesses.index(best_f)
    gen_log.append({
        "generation": len(gen_log),
        "best_fitness": best_f,
        "worst_fitness": worst_f,
        "avg_fitness": avg_f,
        "best_chromosome": list(population[best_idx]),
    })
    if best_f < best_ever_fit:
        best_ever_fit = best_f
        best_ever_result = eval_res[best_idx][1]

    return best_ever_result, gen_log


# =====================================================================
# Multiple independent runs
# =====================================================================
def _run_one(args):
    """Execute a single GA run — top-level function for pickling."""
    graph, run_idx, base_seed, verbose, kwargs = args
    seed = base_seed + run_idx
    start = time.perf_counter()
    best, log = evolve(graph, seed=seed, verbose=verbose, **kwargs)
    elapsed = time.perf_counter() - start
    return (run_idx, best, log, elapsed)


def run_independent(graph: Graph,
                    n_runs: int = config.INDEPENDENT_RUNS,
                    base_seed: int = config.RANDOM_SEED,
                    verbose: bool = True,
                    **kwargs):
    """
    Perform *n_runs* independent GA runs.

    Returns
    -------
    all_results : list[(RouteResult, list[dict])]
        Each entry is (best_result, gen_log, elapsed_seconds) from one run.
    """
    if config.PARALLEL_RUNS and n_runs > 1:
        workers = min(_get_num_workers(), n_runs)
        # Suppress per-generation output in parallel (interleaved stdout)
        run_verbose = False
        if verbose:
            print(f"\n  Running {n_runs} independent GA runs in parallel "
                  f"({workers} workers) ...")

        try:
            task_args = [
                (graph, run, base_seed, run_verbose, kwargs)
                for run in range(n_runs)
            ]
            with multiprocessing.Pool(processes=workers) as pool:
                raw = pool.map(_run_one, task_args)

            # Sort by run index to preserve deterministic ordering
            raw.sort(key=lambda t: t[0])
            all_results = []
            for run_idx, best, log, run_elapsed in raw:
                if verbose:
                    print(f"  Run {run_idx + 1}/{n_runs}  "
                          f"best fitness: {best.fitness:.4f}  "
                          f"feasible: {best.is_feasible}  "
                          f"runtime: {run_elapsed:.2f}s")
                all_results.append((best, log, run_elapsed))
            return all_results
        except Exception:
            if verbose:
                print("  Parallel runs failed, falling back to sequential ...")

    # Sequential path (original behavior)
    all_results = []
    for run in range(n_runs):
        seed = base_seed + run
        if verbose:
            print(f"\n{'='*60}")
            print(f"  Run {run + 1}/{n_runs}  (seed={seed})")
            print(f"{'='*60}")

        start = time.perf_counter()
        best, log = evolve(graph, seed=seed, verbose=verbose, **kwargs)
        run_elapsed = time.perf_counter() - start
        all_results.append((best, log, run_elapsed))

        if verbose:
            print(f"  Run {run + 1} best fitness: {best.fitness:.4f}  "
                  f"feasible: {best.is_feasible}  "
                  f"runtime: {run_elapsed:.2f}s")

    return all_results
