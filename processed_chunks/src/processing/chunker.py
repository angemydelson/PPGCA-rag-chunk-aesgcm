from __future__ import annotations

from typing import Dict, List, Tuple

from .text_utils import Tokenizer, sentence_split


def split_oversized_text(text: str, max_tokens: int, tok: Tokenizer) -> List[str]:
    """Divide texto longo em partes que respeitam max_tokens."""
    text = text.strip()
    if not text:
        return []
    if tok.count(text) <= max_tokens:
        return [text]

    sents = sentence_split(text)
    if len(sents) > 1:
        pieces: List[str] = []
        buffer: List[str] = []
        buffer_tokens = 0

        for sentence in sents:
            sentence_tokens = tok.count(sentence)
            if sentence_tokens > max_tokens:
                if buffer:
                    pieces.append(" ".join(buffer).strip())
                    buffer, buffer_tokens = [], 0
                pieces.extend(_split_by_char_window(sentence, max_tokens, tok))
                continue

            if buffer_tokens + sentence_tokens > max_tokens and buffer:
                pieces.append(" ".join(buffer).strip())
                buffer, buffer_tokens = [sentence], sentence_tokens
            else:
                buffer.append(sentence)
                buffer_tokens += sentence_tokens

        if buffer:
            pieces.append(" ".join(buffer).strip())
        return [piece for piece in pieces if piece]

    return _split_by_char_window(text, max_tokens, tok)


def _split_by_char_window(text: str, max_tokens: int, tok: Tokenizer) -> List[str]:
    pieces: List[str] = []
    start = 0
    length = len(text)

    while start < length:
        low = start + 1
        high = length
        best = start + 1

        while low <= high:
            mid = (low + high) // 2
            segment = text[start:mid]
            if tok.count(segment) <= max_tokens:
                best = mid
                low = mid + 1
            else:
                high = mid - 1

        piece = text[start:best].strip()
        if piece:
            pieces.append(piece)

        if best <= start:
            best = min(start + 1, length)

        start = best

    return pieces


def chunk_sentences(
    text: str,
    *,
    max_tokens: int = 400,
    overlap: int = 80,
    min_chunk_chars: int = 200,
    tokenizer: Tokenizer | None = None,
) -> List[Dict]:
    """Segmenta texto em janelas limitadas por tokens com overlap."""
    tok = tokenizer or Tokenizer()
    sents = sentence_split(text)
    if not sents:
        return []

    sent_token_counts = tok.count_many(sents)
    raw_chunks: List[Dict] = []
    start = 0
    total_sentences = len(sents)

    while start < total_sentences:
        token_total = 0
        end = start

        while end < total_sentences and token_total + sent_token_counts[end] <= max_tokens:
            token_total += sent_token_counts[end]
            end += 1

        if end == start:
            long_sentence = sents[start]
            split_parts = split_oversized_text(long_sentence, max_tokens, tok)
            for part in split_parts:
                raw_chunks.append(
                    {
                        "text": part,
                        "start_sent": start,
                        "end_sent": start,
                        "token_count": tok.count(part),
                    }
                )
            start += 1
        else:
            chunk_text = " ".join(sents[start:end]).strip()
            if len(chunk_text) < min_chunk_chars and end < total_sentences:
                chunk_text = (chunk_text + " " + sents[end]).strip()
                end += 1

            for part in split_oversized_text(chunk_text, max_tokens, tok):
                raw_chunks.append(
                    {
                        "text": part,
                        "start_sent": start,
                        "end_sent": end - 1,
                        "token_count": tok.count(part),
                    }
                )

            if end >= total_sentences:
                break

            if overlap > 0:
                remaining = overlap
                next_start = end - 1
                while next_start > start and remaining > 0:
                    remaining -= sent_token_counts[next_start]
                    next_start -= 1
                start = max(next_start, start + 1)
            else:
                start = end

    return _merge_small_chunks(raw_chunks, min_chunk_chars, max_tokens, tok)


def _merge_small_chunks(
    chunks: List[Dict],
    min_chunk_chars: int,
    max_tokens: int,
    tok: Tokenizer,
) -> List[Dict]:
    if not chunks:
        return []

    merged: List[Dict] = []
    pending: Dict | None = None

    for chunk in chunks:
        if pending is None:
            pending = dict(chunk)
            continue

        combined = f"{pending['text']} {chunk['text']}".strip()
        if (
            len(pending["text"]) < min_chunk_chars
            and tok.count(combined) <= max_tokens
        ):
            pending = {
                "text": combined,
                "start_sent": pending["start_sent"],
                "end_sent": chunk["end_sent"],
                "token_count": tok.count(combined),
            }
        else:
            merged.append(pending)
            pending = dict(chunk)

    if pending:
        merged.append(pending)

    final: List[Dict] = []
    for chunk in merged:
        for part in split_oversized_text(chunk["text"], max_tokens, tok):
            final.append(
                {
                    "text": part,
                    "start_sent": chunk["start_sent"],
                    "end_sent": chunk["end_sent"],
                    "token_count": tok.count(part),
                }
            )

    return final
