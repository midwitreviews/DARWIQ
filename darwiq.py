"""D.A.R.W.I.Q. - evolve text passages toward a higher estimated "IQ".

Usage:
    python darwiq.py passages.csv                  # score with writingtoiq.com
    python darwiq.py passages.csv --offline        # use the built-in stand-in scorer
"""
from __future__ import annotations

import argparse
import csv
import random
import sys

from genetics import average_fitness, evaluate, load_population, next_generation
from scorers import CachedScorer, OfflineScorer, SiteScorer


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Genetic algorithm that breeds text for a higher estimated IQ.")
    p.add_argument("csv", help="CSV file with one passage per row (first column)")
    p.add_argument("-g", "--generations", type=int, default=10, help="generations to run (default 10)")
    p.add_argument("--elite", type=int, default=2, help="best passages copied unchanged each generation (default 2)")
    p.add_argument("--offline", action="store_true", help="use the offline stand-in scorer instead of the website")
    p.add_argument("--delay", type=float, default=1.0, help="seconds between website requests (default 1.0)")
    p.add_argument("--seed", type=int, help="random seed for reproducible runs")
    p.add_argument("--history", default="history.csv", help="where to write per-generation stats")
    p.add_argument("--best", default="best.txt", help="where to write the best passage found")
    p.add_argument("--plot", action="store_true", help="show a live plot (needs matplotlib)")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    rng = random.Random(args.seed)

    population = load_population(args.csv)
    if len(population) < 2:
        print("Need at least two passages in the CSV.", file=sys.stderr)
        return 1

    inner = OfflineScorer() if args.offline else SiteScorer(delay=args.delay)
    scorer = CachedScorer(inner)

    def score(text: str) -> int:
        iq = scorer.score(text)
        if iq == 0:
            print(f"  disqualified ({inner.last_reason}): {text[:40]!r}...")
        return iq

    ax = line = plt = None
    if args.plot:
        import matplotlib.pyplot as plt
        _, ax = plt.subplots()
        (line,) = ax.plot([], [])
        ax.set(xlabel="Generation", ylabel="Average IQ", title="Average IQ by generation")
        plt.ion()

    history = []
    best_text, best_iq = "", 0
    for gen in range(args.generations + 1):
        print(f"Generation {gen}: scoring {len(population)} passages")
        scored = evaluate(population, score)
        avg = average_fitness(scored)
        if scored[0][1] > best_iq:
            best_text, best_iq = scored[0]
        history.append((gen, round(avg, 1), scored[0][1]))
        print(f"  average IQ {avg:.1f} | best this generation {scored[0][1]} | best ever {best_iq}")

        if line is not None:
            line.set_data([h[0] for h in history], [h[1] for h in history])
            ax.relim()
            ax.autoscale_view()
            plt.pause(0.1)

        if gen < args.generations:
            population = next_generation(scored, rng, elite=args.elite)

    with open(args.history, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["generation", "average_iq", "best_iq"])
        writer.writerows(history)
    with open(args.best, "w", encoding="utf-8") as fh:
        fh.write(best_text + "\n")

    print(f"\nBest IQ {best_iq} ({len(best_text)} chars) saved to {args.best}; stats in {args.history}")
    if line is not None:
        plt.ioff()
        plt.show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
