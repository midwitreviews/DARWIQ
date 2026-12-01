"""Population loading and genetic operators for DARWIQ."""
from __future__ import annotations

import csv
import random
from typing import Callable

MIN_WORDS = 50
MAX_CHARS = 3500


def load_population(path: str) -> list[str]:
    """Read one passage per row from the first column. A 'passage' header row is skipped."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = [row[0].strip() for row in csv.reader(fh) if row and row[0].strip()]
    if rows and rows[0].lower() == "passage":
        rows = rows[1:]
    return rows


def crossover(a: str, b: str, rng: random.Random, max_chars: int = MAX_CHARS) -> str:
    """Splice a random run of words from `a` into a random gap in `b`.

    Cuts always fall on word boundaries. The child is trimmed to `max_chars`
    (at a word boundary) so passages cannot grow without limit.
    """
    wa, wb = a.split(), b.split()
    if len(wa) < 2 or len(wb) < 2:
        return b
    i, j = sorted(rng.sample(range(len(wa) + 1), 2))
    k, l = sorted(rng.sample(range(len(wb) + 1), 2))
    child = wb[:k] + wa[i:j] + wb[l:]
    text = " ".join(child)
    if len(text) > max_chars:
        text = text[:max_chars].rsplit(" ", 1)[0]
    return text


def tournament(scored: list[tuple[str, int]], rng: random.Random, size: int = 3) -> str:
    """Pick the fittest of `size` random individuals."""
    return max(rng.sample(scored, min(size, len(scored))), key=lambda p: p[1])[0]


def next_generation(
    scored: list[tuple[str, int]],
    rng: random.Random,
    elite: int = 2,
    min_words: int = MIN_WORDS,
    max_chars: int = MAX_CHARS,
) -> list[str]:
    """Build a same-sized generation: keep the `elite` best, breed the rest.

    `scored` must be sorted best-first. Children shorter than `min_words` are
    retried (the scoring site rejects them) and fall back to a parent if needed.
    """
    size = len(scored)
    new = [text for text, _ in scored[:elite]]
    while len(new) < size:
        mom, dad = tournament(scored, rng), tournament(scored, rng)
        for _ in range(10):
            child = crossover(mom, dad, rng, max_chars)
            if len(child.split()) >= min_words:
                break
        else:
            child = dad
        new.append(child)
    return new


def evaluate(population: list[str], score: Callable[[str], int]) -> list[tuple[str, int]]:
    """Score everyone and return (passage, fitness) pairs, best first."""
    return sorted(((p, score(p)) for p in population), key=lambda p: p[1], reverse=True)


def average_fitness(scored: list[tuple[str, int]]) -> float:
    """Mean fitness, ignoring disqualified (0) passages."""
    valid = [f for _, f in scored if f > 0]
    return sum(valid) / len(valid) if valid else 0.0
