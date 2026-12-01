"""Fitness functions for DARWIQ.

A scorer takes a passage and returns an integer "IQ" (0 means disqualified).
"""
from __future__ import annotations

import re
import time
from typing import Protocol

import requests

SITE_URL = "https://www.writingtoiq.com/background_process"
SITE_MAX_CHARS = 3500  # the site's textarea maxlength
_IQ_RE = re.compile(r"Estimated IQ:\s*(\d+)")


class Scorer(Protocol):
    def score(self, text: str) -> int: ...


def parse_site_result(result: str) -> tuple[int, str]:
    """Turn the site's response text into (iq, reason). iq is 0 on rejection."""
    match = _IQ_RE.search(result)
    if match:
        return int(match.group(1)), "ok"
    if result.startswith("Text too short"):
        return 0, "too short"
    if result.startswith("Not enough data"):
        return 0, "repetitive"
    if result.startswith("Too long"):
        return 0, "too long"
    return 0, f"unrecognised response: {result[:40]!r}"


class SiteScorer:
    """Scores text with writingtoiq.com using the same JSON endpoint its page calls.

    This replaces the old Selenium/Firefox approach: no browser, no page refresh,
    and no race between clicking the button and reading the result.
    """

    def __init__(self, delay: float = 1.0, retries: int = 3, timeout: float = 20.0):
        self.delay = delay
        self.retries = retries
        self.timeout = timeout
        self._session = requests.Session()
        self._last_call = 0.0
        self.last_reason = ""

    def score(self, text: str) -> int:
        if len(text) > SITE_MAX_CHARS:
            self.last_reason = "too long"
            return 0
        for attempt in range(1, self.retries + 1):
            wait = self.delay - (time.monotonic() - self._last_call)
            if wait > 0:
                time.sleep(wait)
            self._last_call = time.monotonic()
            try:
                resp = self._session.get(SITE_URL, params={"textsample": text}, timeout=self.timeout)
                resp.raise_for_status()
                iq, self.last_reason = parse_site_result(resp.json()["result"])
                return iq
            except (requests.RequestException, ValueError, KeyError) as exc:
                self.last_reason = f"request failed: {exc}"
                time.sleep(2 ** attempt)
        return 0


# The real site's formula is unknown. Trials against it (see calibration/) pinned down its RULES:
# it scores the set of distinct words, ignores repetition, and rejects text with too few distinct
# words. They did NOT recover its word values: a frequency/length model fitted to ~210 real scores
# predicts no better than the average (about +-28 points). So treat these numbers as rough.
# Keep COMMON_WORDS in sync with docs/index.html (a test checks this).
COMMON_WORDS = frozenset(
    "a able about above after again all already also always am an and another any anyone are aren't around as at away back be because been before being between big bit both but by came can cannot come could couldn't day dear did didn't do does doesn't don't done down each end even ever every everyone everything felt few find first for found from gave get give go goes going gone good got great had hadn't half hand has hasn't have haven't he he'd he'll he's head heard help her here him his home how i i'd i'll i'm i've if in into is isn't it it's its just keep kind know last left less let let's life like little long look lot love made make man many may me men might more most much must my name need never new next night no not nothing now of off often old on once one only or other our out over own part people place put quite rather really right room run said same saw say see seem seemed seen set she she'd she'll she's should shouldn't side since so some someone something sometimes soon still such sure take tell than that that's the their them then there there's these they they'd they'll they're they've thing things think this those though thought three through thus time to together told too took try turn two under until up upon us use used very wait walk want was wasn't way we we'd we'll we're we've well went were weren't what when where which while who whole why will with woman won't work world would wouldn't year yes yet you you'd you'll you're you've your".split()
)
COLLEGIATE_MIN_LEN = 6
MIN_UNIQUE_WORDS = 30


def is_collegiate(word: str) -> bool:
    """An uncommon, longer word (a stand-in for 'appears in a collegiate dictionary')."""
    return len(word) >= COLLEGIATE_MIN_LEN and word not in COMMON_WORDS and word.rstrip("s") not in COMMON_WORDS


class OfflineScorer:
    """Deterministic stand-in so the genetic algorithm can be run and tested offline.

    A rough guess: it follows the site's rules (distinct words only, minimum distinct words) and
    leans on the share of uncommon longer words, which is only a weak match to the site's values.
    """

    def __init__(self, min_words: int = 50):
        self.min_words = min_words
        self.last_reason = ""

    def score(self, text: str) -> int:
        tokens = re.findall(r"[a-z']+", text.lower())
        if len(tokens) < self.min_words:
            self.last_reason = "too short"
            return 0
        # Trials against the real site showed it scores the SET of distinct words:
        # repeating words or whole passages changes nothing, and fewer than ~30 distinct words is rejected.
        words = set(tokens)
        if len(words) < MIN_UNIQUE_WORDS:
            self.last_reason = "repetitive"
            return 0
        ratio = sum(map(is_collegiate, words)) / len(words)
        self.last_reason = "ok"
        return max(40, min(200, round(105 + 55 * ratio)))


class CachedScorer:
    """Remembers scores so identical passages are never scored twice."""

    def __init__(self, inner: Scorer):
        self.inner = inner
        self.cache: dict[str, int] = {}

    def score(self, text: str) -> int:
        if text not in self.cache:
            self.cache[text] = self.inner.score(text)
        return self.cache[text]
