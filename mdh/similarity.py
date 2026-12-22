"""String similarity used by the match rules. Plain Python, no dependencies."""

from __future__ import annotations

import re


def jaro_winkler(a: str, b: str, prefix_scale: float = 0.1) -> float:
    if a == b:
        return 1.0 if a else 0.0
    if not a or not b:
        return 0.0
    window = max(len(a), len(b)) // 2 - 1
    a_flags, b_flags = [False] * len(a), [False] * len(b)
    matches = 0
    for i, ch in enumerate(a):
        for j in range(max(0, i - window), min(len(b), i + window + 1)):
            if not b_flags[j] and b[j] == ch:
                a_flags[i] = b_flags[j] = True
                matches += 1
                break
    if not matches:
        return 0.0
    a_m = [c for c, f in zip(a, a_flags) if f]
    b_m = [c for c, f in zip(b, b_flags) if f]
    transpositions = sum(x != y for x, y in zip(a_m, b_m)) / 2
    jaro = (matches / len(a) + matches / len(b) + (matches - transpositions) / matches) / 3
    prefix = 0
    for x, y in zip(a[:4], b[:4]):
        if x != y:
            break
        prefix += 1
    return jaro + prefix * prefix_scale * (1 - jaro)


def token_similarity(a: str, b: str, token_threshold: float = 0.9) -> float:
    """Share of words that appear on both sides, allowing small typos within a word.

    'FRIJOL NEGRO' and 'FRIJOL BAYO' share one word in two (0.5), while
    'NARANJA' and 'NARANAJ' still count as the same word.
    """
    ta, tb = a.split(), b.split()
    if not ta or not tb:
        return 0.0
    unused = list(tb)
    matched = 0
    for t in ta:
        best = max(unused, key=lambda u: jaro_winkler(t, u), default=None)
        if best is not None and jaro_winkler(t, best) >= token_threshold:
            matched += 1
            unused.remove(best)
    return matched / max(len(ta), len(tb))


def street_similarity(a: str, b: str) -> float:
    """Streets agree only if the house numbers agree; then the name is compared."""
    num_a, num_b = re.findall(r"\d+", a), re.findall(r"\d+", b)
    if num_a and num_b and num_a[-1] != num_b[-1]:
        return 0.0
    return jaro_winkler(a, b)
