"""Answer-quality check: python scripts/eval_answers.py [--demo] [k]

For each question in tests/fixtures/eval_set.json: retrieve top-k articles, generate an answer
with the app's own chain, then check (a) it cites sources, (b) no invented [S#] ids,
(c) its numbers appear in the sources. Needs GROQ_API_KEY unless --demo (rule-based, offline).
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
args = [a for a in sys.argv[1:] if a != "--demo"]
if "--demo" in sys.argv:
    os.environ["DEMO_MODE"] = "1"

from langchain_config import stream_answer  # noqa: E402
from src.rag import citations, grounding  # noqa: E402
from src.rag.evaluate import load  # noqa: E402
from src.rag.retriever import ArticleIndex  # noqa: E402

k = int(args[0]) if args else 3
data = load()
arts = data["articles"]
idx = ArticleIndex(arts)
rows = []
for c in data["cases"]:
    hits = idx.search(c["question"], k)
    src = [(n + 1, arts[i]) for n, (i, _) in enumerate(hits)]
    ctx = "\n\n".join(f"[S{n}] {a['title']} | {a.get('source','')}\n{a['description']}" for n, a in src)
    ans = "".join(stream_answer(c["question"], "", ctx))
    cited, bad, _ = citations.check(ans, {n for n, _ in src}, "S")
    ung = grounding.ungrounded(ans, ctx)
    rows.append((c["question"], bool(cited), not bad, not ung))
    print(f"{'OK ' if rows[-1][1] and rows[-1][2] and rows[-1][3] else 'BAD'} {c['question'][:70]}"
          + ("" if cited else " [no citation]") + (f" [invalid {bad}]" if bad else "") + (f" [numbers {ung}]" if ung else ""))
n = len(rows) or 1
print(f"\ncited {sum(r[1] for r in rows)}/{n} | valid ids {sum(r[2] for r in rows)}/{n} | grounded numbers {sum(r[3] for r in rows)}/{n}")
