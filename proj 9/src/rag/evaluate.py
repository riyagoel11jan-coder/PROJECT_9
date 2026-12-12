"""Offline retrieval evaluation: does the right article appear in the top-k for each question?"""
import json
from pathlib import Path

from src.rag.retriever import ArticleIndex

DEFAULT = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "eval_set.json"


def hit_rate(articles: list[dict], cases: list[dict], k: int = 3) -> tuple[float, list[dict]]:
    """(hit@k, misses). Each case: {question, relevant:[article indexes]}."""
    idx, misses, hits = ArticleIndex(articles), [], 0
    for c in cases:
        got = {i for i, _ in idx.search(c["question"], k)}
        if got & set(c["relevant"]):
            hits += 1
        else:
            misses.append(c)
    return (hits / len(cases) if cases else 0.0), misses


def load(path: Path = DEFAULT) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
