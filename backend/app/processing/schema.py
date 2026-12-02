from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

REQUIRED_CHUNK_FIELDS = {"doc_id", "chunk_id", "text", "metadata"}
REQUIRED_METADATA_FIELDS = {
    "filename",
    "ext",
    "sha256",
    "type",
    "size_bytes",
    "chunk_index",
    "token_count",
}


def validate_chunk_row(row: Dict[str, Any]) -> Tuple[bool, str]:
    missing = REQUIRED_CHUNK_FIELDS - set(row.keys())
    if missing:
        return False, f"Campos ausentes: {sorted(missing)}"

    text = row.get("text", "")
    if not isinstance(text, str) or not text.strip():
        return False, "text vazio"

    metadata = row.get("metadata")
    if not isinstance(metadata, dict):
        return False, "metadata deve ser objeto"

    meta_missing = REQUIRED_METADATA_FIELDS - set(metadata.keys())
    if meta_missing:
        return False, f"metadata incompleto: {sorted(meta_missing)}"

    if metadata["chunk_index"] < 0:
        return False, "chunk_index inválido"

    if metadata["token_count"] <= 0:
        return False, "token_count deve ser positivo"

    return True, ""


def validate_jsonl_file(
    file_path: str, *, max_tokens: int | None = None
) -> Tuple[int, List[str]]:
    import json

    errors: List[str] = []
    count = 0

    with open(file_path, encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"linha {line_no}: JSON inválido ({exc})")
                continue

            ok, message = validate_chunk_row(row)
            if not ok:
                errors.append(f"linha {line_no}: {message}")
                continue

            if max_tokens is not None:
                token_count = row["metadata"]["token_count"]
                if token_count > max_tokens:
                    errors.append(
                        f"linha {line_no}: token_count={token_count} > max_tokens={max_tokens}"
                    )

            count += 1

    return count, errors


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
