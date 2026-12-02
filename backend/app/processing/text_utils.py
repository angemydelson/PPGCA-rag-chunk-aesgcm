from __future__ import annotations
import re
from typing import List

try:
    import tiktoken  # type: ignore
except Exception:  # pragma: no cover
    tiktoken = None  # lazy fallback

try:
    from blingfire import text_to_sentences  # type: ignore
except Exception:  # pragma: no cover
    text_to_sentences = None


_WHITESPACE_RE = re.compile(r"[ \t\u00A0]+")
_MULTINEWLINE_RE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Basic, robust normalization for downstream chunking.
    - Normalize newlines to \n
    - Collapse duplicate spaces/tabs
    - Remove NULs and odd control chars (except tabs and newlines)
    - Collapse 3+ newlines into max 2
    """
    if not text:
        return ""
    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Remove NULs
    text = text.replace("\x00", "")
    # Replace other control chars except \n and \t
    text = re.sub(r"[\x01-\x08\x0B\x0C\x0E-\x1F]", " ", text)
    # Collapse spaces/tabs
    text = _WHITESPACE_RE.sub(" ", text)
    # Trim spaces per line
    text = "\n".join([ln.strip() for ln in text.split("\n")])
    # Collapse too many blank lines
    text = _MULTINEWLINE_RE.sub("\n\n", text)
    return text.strip()


def sentence_split(text: str) -> List[str]:
    """Split text into sentences; fallback to paragraph/line heuristics."""
    if not text:
        return []
    if text_to_sentences is not None:
        try:
            # BlingFire returns sentences separated by \n
            out = text_to_sentences(text)
            sents = [s.strip() for s in out.split("\n") if s.strip()]
            if sents:
                return sents
        except Exception:
            pass
    # Fallback: split by double newline as paragraphs then by punctuation.
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    sents: List[str] = []
    for p in paras:
        parts = re.split(r"(?<=[\.!?])\s+(?=[A-ZÀ-ÖØ-Þ])", p)
        for pt in parts:
            pt = pt.strip()
            if pt:
                sents.append(pt)
    if not sents:
        # ultimate fallback: lines
        sents = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return sents


class Tokenizer:
    def __init__(self, encoding: str = "cl100k_base") -> None:
        self.name = encoding
        self._enc = None
        if tiktoken is not None:
            try:
                self._enc = tiktoken.get_encoding(encoding)
            except Exception:
                try:
                    self._enc = tiktoken.encoding_for_model("gpt-3.5-turbo")
                except Exception:
                    self._enc = None

    def count(self, text: str) -> int:
        if not text:
            return 0
        if self._enc is None:
            # very rough fallback
            # ~4 chars per token heuristic
            return max(1, len(text) // 4)
        return len(self._enc.encode(text))

    def count_many(self, texts: List[str]) -> List[int]:
        if self._enc is None:
            return [self.count(t) for t in texts]
        toks: List[int] = []
        for t in texts:
            toks.append(len(self._enc.encode(t)))
        return toks
