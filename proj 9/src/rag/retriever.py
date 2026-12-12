"""Lightweight TF-IDF retriever over retrieved articles (R1 stand-in for full RAG)."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class ArticleIndex:
    def __init__(self, articles: list[dict]):
        self.articles = articles
        self.vec = None
        if articles:
            self.docs = [f"{a['title']} {a.get('description', '')} {a['source']}" for a in articles]
            self.vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
            self.matrix = self.vec.fit_transform(self.docs)

    def search(self, question: str, k: int = 6) -> list[tuple[int, float]]:
        """Top-k (article_index, score). Ties/zero scores keep original (newest-first) order."""
        if not self.articles:
            return []
        try:
            q = self.vec.transform([question])
            scores = cosine_similarity(q, self.matrix)[0]
        except ValueError:
            scores = [0.0] * len(self.articles)
        order = sorted(range(len(self.articles)), key=lambda i: (-scores[i], i))
        return [(i, float(scores[i])) for i in order[:k]]
