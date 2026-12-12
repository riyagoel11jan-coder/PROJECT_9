"""Number-grounding check: flag figures in an answer that do not appear in its sources.

A cheap guard against invented numbers. It cannot prove an answer is right (a number can
be present in the source yet misused), so the UI words it as "verify", not "wrong".
"""
import re

_NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def _numbers(text: str) -> set[str]:
    out = set()
    for m in _NUM.findall(text or ""):
        n = m.replace(",", "").rstrip(".")
        if "." in n:
            n = n.rstrip("0").rstrip(".")
        out.add(n)
    return out


def ungrounded(answer: str, sources: str) -> list[str]:
    """Numbers in `answer` that are absent from `sources` (ignores [S1]/[D2] ids, list
    numbering, years 1900-2099 and single digits)."""
    text = re.sub(r"\[[A-Z]\d+\]", " ", answer or "")
    text = re.sub(r"(?m)^\s*\d+[.)]\s+", "", text)  # "1. Executive Summary"
    text = re.sub(r"(?m)^#+\s*\d+[.)]?\s*", "", text)
    have = _numbers(sources)
    bad = []
    for n in sorted(_numbers(text), key=lambda x: (len(x), x)):
        if re.fullmatch(r"(19|20)\d\d", n) or re.fullmatch(r"\d", n):
            continue
        if n not in have:
            bad.append(n)
    return bad


def warning(answer: str, sources: str) -> str | None:
    bad = ungrounded(answer, sources)
    if not bad:
        return None
    return "Verify these figures - they do not appear in the sources: " + ", ".join(bad[:8])
