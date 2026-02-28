# plotter.py — Convergence curves and box plots

import os
from typing import List

import matplotlib
matplotlib.use("Agg")           # non-interactive backend (safe for servers / CI)
import matplotlib.pyplot as plt


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


# =====================================================================
# Convergence curve (one per run)
# =====================================================================
def plot_convergence(gen_log: List[dict],
                     run_index: int,
                     output_dir: str = "results"):
    """
    Plot best fitness vs. generation for a single run.
    Saves to  <output_dir>/convergence_run_<run_index>.png
    """
    ensure_dir(output_dir)

    gens = [e["generation"] for e in gen_log]
    best = [e["best_fitness"] for e in gen_log]
    avg  = [e["avg_fitness"] for e in gen_log]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(gens, best, label="Best fitness", linewidth=1.5)
    ax.plot(gens, avg, label="Avg fitness", linewidth=1.0, alpha=0.6)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness (lower is better)")
    ax.set_title(f"Convergence Curve — Run {run_index}")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()

    filepath = os.path.join(output_dir, f"convergence_run_{run_index}.png")
    fig.savefig(filepath, dpi=150)
    plt.close(fig)
    return filepath


# =====================================================================
# Box plot across all independent runs
# =====================================================================
def plot_boxplot(all_best_fitnesses: List[float],
                 output_dir: str = "results"):
    """
    Box plot of best-fitness values across all independent runs.
    Saves to  <output_dir>/fitness_boxplot.png
    """
    ensure_dir(output_dir)

    fig, ax = plt.subplots(figsize=(6, 5))
    ax.boxplot(all_best_fitnesses, vert=True, patch_artist=True,
               boxprops=dict(facecolor="#4C72B0", alpha=0.7),
               medianprops=dict(color="red"))
    ax.set_ylabel("Best Fitness")
    ax.set_title("Fitness Distribution Across Independent Runs")
    ax.grid(True, alpha=0.3, axis="y")
    fig.tight_layout()

    filepath = os.path.join(output_dir, "fitness_boxplot.png")
    fig.savefig(filepath, dpi=150)
    plt.close(fig)
    return filepath
