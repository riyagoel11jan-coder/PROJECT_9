"""Offline retrieval check: python scripts/eval_retrieval.py [k]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.rag.evaluate import hit_rate, load  # noqa: E402

k = int(sys.argv[1]) if len(sys.argv) > 1 else 3
data = load()
rate, misses = hit_rate(data["articles"], data["cases"], k)
print(f"hit@{k}: {rate:.0%} over {len(data['cases'])} questions")
for m in misses:
    print("  MISS:", m["question"])
