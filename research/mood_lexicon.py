"""#8 Bullish/bearish lexicon for video titles. Written 17 Dec 2026 BEFORE any title was collected or scored; fixed since.

A title's score is sign(bull hits - bear hits): +1, 0 or -1. Phrases are matched first and removed, so "market crash over"
is not also counted as "crash". Negators directly before a word ("no crash", "not bullish") flip it. English, Hinglish in
Latin letters, and Devanagari.
"""
from __future__ import annotations

import re

BULL_PHRASES = [
    "crash over", "correction over", "fall over", "girawat khatam", "all time high", "all-time high", "new high", "lifetime high",
    "buy the dip", "buy on dips", "buying opportunity", "golden opportunity", "best time to buy", "time to buy", "bottom is in",
    "bottom done", "bottom formed", "big rally", "santa rally", "relief rally", "short covering", "bull run", "gap up", "big up move",
    "strong support", "turning bullish", "reversal up", "upar jayega", "upar jaega", "tezi aayegi", "badi tezi", "kharidne ka mauka",
    "तेजी", "उछाल", "खरीदने का मौका", "ऊपर जाएगा",
]
BEAR_PHRASES = [
    "bull trap", "market crash", "big crash", "big fall", "gap down", "sell on rise", "sell the rally", "sell on rally", "exit now",
    "book profit", "profit booking", "time to sell", "top is in", "top done", "bear market", "bubble burst", "global recession", "dead cat",
    "turning bearish", "lower circuit", "blood bath", "niche jayega", "neeche jayega", "badi girawat", "mandi aayegi", "bach ke",
    "savdhan", "मंदी", "गिरावट", "सावधान", "नीचे जाएगा", "क्रैश",
]
BULL_WORDS = ["bullish", "bull", "bulls", "rally", "breakout", "upside", "uptrend", "upmove", "surge", "boom", "rebound", "bounce", "recovery",
              "ath", "multibagger", "soar", "jump", "tezi", "teji", "uchal", "rocket", "buy", "buying", "bottom", "long"]
BEAR_WORDS = ["bearish", "bear", "bears", "crash", "fall", "falling", "breakdown", "downside", "downtrend", "correction", "collapse", "plunge",
              "tank", "slump", "recession", "bloodbath", "panic", "fear", "warning", "danger", "alert", "risk", "sell", "selling", "selloff",
              "sell-off", "short", "top", "peak", "girawat", "giravat", "mandi", "weak", "weakness", "bubble", "trap", "war"]
NEG = r"(?:no|not|never|without|end of|stop|nahi|nahin)"


def score(title: str) -> int:
    t = " " + re.sub(r"[^\w\s\-\u0900-\u097F]", " ", title.lower()) + " "
    bull = bear = 0
    for phrases, side in ((BULL_PHRASES, 1), (BEAR_PHRASES, -1)):
        for p in phrases:
            n = len(re.findall(r"(?<!\w)" + re.escape(p) + r"(?!\w)", t))
            if n:
                t = t.replace(p, " ")
                bull += n if side > 0 else 0
                bear += n if side < 0 else 0
    for words, side in ((BULL_WORDS, 1), (BEAR_WORDS, -1)):
        rx = r"(?<!\w)(" + NEG + r"\s+)?(" + "|".join(sorted(map(re.escape, words), key=len, reverse=True)) + r")(?!\w)"
        for m in re.finditer(rx, t):
            s = -side if m.group(1) else side
            bull += s > 0
            bear += s < 0
    return (bull > bear) - (bull < bear)
