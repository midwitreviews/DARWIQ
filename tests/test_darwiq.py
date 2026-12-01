import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from genetics import crossover, evaluate, load_population, next_generation  # noqa: E402
from scorers import OfflineScorer, parse_site_result  # noqa: E402

HERE = os.path.dirname(__file__)
SAMPLE = os.path.join(HERE, "..", "sample_passages.csv")


class SiteParsing(unittest.TestCase):
    def test_results(self):
        self.assertEqual(parse_site_result("Estimated IQ: 118 (above average)"), (118, "ok"))
        self.assertEqual(parse_site_result("Estimated IQ: 95 (average)")[0], 95)
        self.assertEqual(parse_site_result("Text too short for IQ estimation")[0], 0)
        self.assertEqual(parse_site_result("Not enough data or not enough variance to estimate IQ")[1], "repetitive")
        self.assertEqual(parse_site_result("Too long! Max 3500")[1], "too long")
        self.assertEqual(parse_site_result("Estimated IQ: ...")[0], 0)


class Genetics(unittest.TestCase):
    def test_load_sample(self):
        pop = load_population(SAMPLE)
        self.assertEqual(len(pop), 8)
        self.assertTrue(all(len(p.split()) >= 50 for p in pop))

    def test_crossover_respects_limits_and_never_crashes(self):
        rng = random.Random(1)
        pop = load_population(SAMPLE)
        for a in pop:
            for b in pop:
                self.assertLessEqual(len(crossover(a, b, rng, max_chars=400)), 400)
        self.assertEqual(crossover("nospaces", "alsonone", rng), "alsonone")

    def test_evolution_keeps_size_and_never_loses_best(self):
        rng = random.Random(2)
        score = OfflineScorer().score
        pop = load_population(SAMPLE)
        scored = evaluate(pop, score)
        best = scored[0][1]
        for _ in range(5):
            pop = next_generation(scored, rng, elite=2)
            self.assertEqual(len(pop), 8)
            scored = evaluate(pop, score)
            self.assertGreaterEqual(scored[0][1], best)
            best = scored[0][1]

    def test_browser_word_list_matches_python(self):
        import re
        from scorers import COMMON_WORDS
        html = open(os.path.join(os.path.dirname(SAMPLE), "docs", "index.html"), encoding="utf-8").read()
        js_words = set(re.search(r'COMMON_WORDS = new Set\("([^"]*)"', html).group(1).split(" "))
        self.assertEqual(js_words, set(COMMON_WORDS))


if __name__ == "__main__":
    unittest.main()
