from __future__ import annotations

import hashlib
import os
from typing import Callable, Dict, Tuple

from charset_normalizer import from_path  # type: ignore
import docx2txt  # type: ignore
from pypdf import PdfReader  # type: ignore
from pptx import Presentation  # type: ignore

from .text_utils import normalize_text


LoaderFn = Callable[[str], Tuple[str, Dict]]


def file_sha256(path: str, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def detect_text_file(path: str) -> str | None:
    try:
        result = from_path(path).best()
        if result is None:
            return None
        return normalize_text(str(result))
    except Exception:
        return None


def load_txt(path: str) -> Tuple[str, Dict]:
    text = detect_text_file(path)
    if text is None:
        raise ValueError(f"Não foi possível ler como texto: {path}")
    return text, {"type": "txt", "size_bytes": os.path.getsize(path)}


def load_docx(path: str) -> Tuple[str, Dict]:
    try:
        text = normalize_text(docx2txt.process(path) or "")
    except Exception as exc:
        raise ValueError(f"Falha ao ler DOCX: {path}: {exc}") from exc
    return text, {"type": "docx", "size_bytes": os.path.getsize(path)}


def load_pdf(path: str) -> Tuple[str, Dict]:
    try:
        reader = PdfReader(path)
        page_texts: list[str] = []
        for page in reader.pages:
            try:
                page_texts.append(page.extract_text() or "")
            except Exception:
                page_texts.append("")
        text = normalize_text("\n\n".join(page_texts))
    except Exception as exc:
        raise ValueError(f"Falha ao ler PDF: {path}: {exc}") from exc

    return text, {
        "type": "pdf",
        "size_bytes": os.path.getsize(path),
        "pages": len(page_texts),
    }


def load_pptx(path: str) -> Tuple[str, Dict]:
    try:
        presentation = Presentation(path)
        slide_blocks: list[str] = []

        for index, slide in enumerate(presentation.slides, start=1):
            parts: list[str] = []
            for shape in slide.shapes:
                text = getattr(shape, "text", "") or ""
                text = text.strip()
                if text:
                    parts.append(text)

            slide_text = "\n".join(parts).strip()
            if slide_text:
                slide_blocks.append(f"=== Slide {index} ===\n{slide_text}")

        text = normalize_text("\n\n".join(slide_blocks))
    except Exception as exc:
        raise ValueError(f"Falha ao ler PPTX: {path}: {exc}") from exc

    return text, {
        "type": "pptx",
        "size_bytes": os.path.getsize(path),
        "slides": len(presentation.slides),
    }


_SUPPORTED_EXT: Dict[str, LoaderFn] = {
    ".txt": load_txt,
    ".md": load_txt,
    ".csv": load_txt,
    ".log": load_txt,
    ".docx": load_docx,
    ".pdf": load_pdf,
    ".pptx": load_pptx,
}

SUPPORTED_EXTENSIONS = frozenset(_SUPPORTED_EXT.keys())


def load_document(path: str, *, input_dir: str | None = None) -> Tuple[str, Dict]:
    ext = os.path.splitext(path)[1].lower()
    loader = _SUPPORTED_EXT.get(ext)
    if loader is None:
        raise ValueError(f"Extensão não suportada: {ext}")

    text, meta = loader(path)
    abs_path = os.path.abspath(path)

    if input_dir:
        rel_path = os.path.relpath(abs_path, start=os.path.abspath(input_dir))
    else:
        rel_path = os.path.basename(path)

    meta.update(
        {
            "source_path": rel_path.replace("\\", "/"),
            "path": rel_path.replace("\\", "/"),
            "sha256": file_sha256(path),
            "filename": os.path.basename(path),
            "ext": ext,
        }
    )
    return text, meta
