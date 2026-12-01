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


class OfflineScorer:
    """Deterministic stand-in so the genetic algorithm can be run and tested offline.

    NOT a real IQ estimate: it just rewards longer words and a varied vocabulary.
    """

    def __init__(self, min_words: int = 50):
        self.min_words = min_words
        self.last_reason = ""

    def score(self, text: str) -> int:
        words = re.findall(r"[A-Za-z']+", text.lower())
        if len(words) < self.min_words:
            self.last_reason = "too short"
            return 0
        variety = len(set(words)) / len(words)
        if variety < 0.2:
            self.last_reason = "repetitive"
            return 0
        avg_len = sum(map(len, words)) / len(words)
        self.last_reason = "ok"
        return round(60 + 12 * avg_len + 40 * variety)


class CachedScorer:
    """Remembers scores so identical passages are never scored twice."""

    def __init__(self, inner: Scorer):
        self.inner = inner
        self.cache: dict[str, int] = {}

    def score(self, text: str) -> int:
        if text not in self.cache:
            self.cache[text] = self.inner.score(text)
        return self.cache[text]
