"""Uploaded documents (PDF/TXT/MD): text extraction, chunking, retrieval. Held in memory only."""
import io

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MAX_BYTES = 15 * 1024 * 1024
MAX_PAGES = 200
SUPPORTED = (".pdf", ".txt", ".md")


class DocumentError(Exception):
    """User-facing problem with an uploaded file."""


def extract_pages(data: bytes, filename: str) -> list[tuple[int, str]]:
    """[(page_no, text)] with empty pages dropped. Scanned PDFs (no text layer) yield nothing."""
    name = filename.lower()
    if len(data) > MAX_BYTES:
        raise DocumentError(f"{filename}: larger than {MAX_BYTES // 1024 // 1024} MB.")
    if name.endswith((".txt", ".md")):
        text = data.decode("utf-8", errors="replace").strip()
        return [(1, text)] if text else []
    if not name.endswith(".pdf"):
        raise DocumentError(f"{filename}: unsupported type. Use PDF, TXT or MD.")
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DocumentError(f"{filename}: password-protected PDFs are not supported.")
        if len(reader.pages) > MAX_PAGES:
            raise DocumentError(f"{filename}: {len(reader.pages)} pages exceeds the {MAX_PAGES}-page limit.")
        pages = [(i, (p.extract_text() or "").strip()) for i, p in enumerate(reader.pages, 1)]
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(f"{filename}: could not read PDF ({type(exc).__name__}).") from None
    return [(n, t) for n, t in pages if t]


def chunk_pages(pages: list[tuple[int, str]], doc: str, size: int = 900, overlap: int = 150) -> list[dict]:
    """Overlapping character windows that never cross a page (so page citations stay exact)."""
    out = []
    for page, text in pages:
        text = " ".join(text.split())
        start = 0
        while start < len(text):
            piece = text[start:start + size]
            if piece.strip():
                out.append(dict(doc=doc, page=page, text=piece))
            if start + size >= len(text):
                break
            start += size - overlap
    return out


class ChunkIndex:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self.vec = None
        if chunks:
            self.vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
            self.matrix = self.vec.fit_transform([c["text"] for c in chunks])

    def search(self, question: str, k: int = 6) -> list[tuple[int, float]]:
        if not self.chunks:
            return []
        try:
            scores = cosine_similarity(self.vec.transform([question]), self.matrix)[0]
        except ValueError:
            scores = [0.0] * len(self.chunks)
        order = sorted(range(len(self.chunks)), key=lambda i: (-scores[i], i))
        return [(i, float(scores[i])) for i in order[:k]]
