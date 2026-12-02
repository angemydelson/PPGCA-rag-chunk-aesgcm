"""
Serviço de gerenciamento de documentos e chunks institucionais.
"""

from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from app.config import config
from app.processing.loaders import SUPPORTED_EXTENSIONS, load_document
from app.processing.pipeline import (
    build_chunk_rows,
    ensure_dirs,
    process_documents,
    process_one_file,
    save_index,
    save_manifest,
    write_jsonl,
)
from app.processing.schema import validate_jsonl_file
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class DocumentService:
    """Gerencia input, output, indexação de chunks e metadados."""

    def __init__(self) -> None:
        self.input_dir = Path(config.CHUNKS_INPUT_DIR)
        self.output_dir = Path(config.CHUNKS_OUTPUT_DIR)
        self.chunks_dir = Path(config.CHUNKS_DIR)
        self.manifests_dir = Path(config.CHUNKS_MANIFESTS_DIR)
        self.index_file = Path(config.CHUNKS_INDEX_FILE)
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        self.input_dir.mkdir(parents=True, exist_ok=True)
        ensure_dirs(str(self.output_dir))

    def _load_index(self) -> Dict[str, Any]:
        if not self.index_file.exists():
            return {
                "generated_at": None,
                "documents": [],
                "stats": {"total_documents": 0, "total_chunks": 0, "failed_documents": 0},
                "errors": [],
            }
        with open(self.index_file, encoding="utf-8") as handle:
            return json.load(handle)

    def _save_index(self, index: Dict[str, Any]) -> None:
        save_index(str(self.index_file), index)

    def _chunks_path(self, doc_id: str) -> Path:
        return self.chunks_dir / f"{doc_id}.jsonl"

    def _manifest_path(self, doc_id: str) -> Path:
        return self.manifests_dir / f"{doc_id}.yaml"

    def _read_jsonl(self, doc_id: str) -> List[Dict[str, Any]]:
        path = self._chunks_path(doc_id)
        if not path.exists():
            return []
        rows: List[Dict[str, Any]] = []
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
        return rows

    def _write_jsonl(self, doc_id: str, rows: List[Dict[str, Any]]) -> None:
        path = self._chunks_path(doc_id)
        write_jsonl(str(path), rows, append=False)

    def get_stats(self) -> Dict[str, Any]:
        index = self._load_index()
        documents = index.get("documents", [])
        total_chunks = sum(doc.get("num_chunks", 0) for doc in documents)

        token_counts: List[int] = []
        total_chars = 0
        type_breakdown: Dict[str, int] = {}

        for doc in documents:
            doc_type = doc.get("type", "unknown")
            type_breakdown[doc_type] = type_breakdown.get(doc_type, 0) + 1
            for row in self._read_jsonl(doc["doc_id"]):
                md = row.get("metadata", {})
                if "token_count" in md:
                    token_counts.append(md["token_count"])
                total_chars += len(row.get("text", ""))

        avg_tokens = round(sum(token_counts) / len(token_counts), 1) if token_counts else 0

        input_files = sum(
            1
            for _ in self.input_dir.rglob("*")
            if _.is_file() and _.suffix.lower() in SUPPORTED_EXTENSIONS
        )

        return {
            "documents_indexed": len(documents),
            "total_chunks": total_chunks,
            "jsonl_files": len(list(self.chunks_dir.glob("*.jsonl"))),
            "input_files_pending": input_files,
            "avg_tokens_per_chunk": avg_tokens,
            "total_characters": total_chars,
            "type_breakdown": type_breakdown,
            "last_processed_at": index.get("generated_at"),
            "chunking": index.get("chunking") or {
                "max_tokens": config.CHUNK_MAX_TOKENS,
                "overlap": config.CHUNK_OVERLAP,
                "min_chunk_chars": config.CHUNK_MIN_CHARS,
            },
            "paths": {
                "input_dir": str(self.input_dir),
                "chunks_dir": str(self.chunks_dir),
                "index_file": str(self.index_file),
            },
        }

    def list_documents(
        self,
        *,
        search: str = "",
        doc_type: str = "",
        page: int = 1,
        limit: int = 20,
    ) -> Dict[str, Any]:
        index = self._load_index()
        documents = list(index.get("documents", []))

        if search:
            q = search.lower().strip()
            documents = [
                d
                for d in documents
                if q in (d.get("filename") or "").lower()
                or q in (d.get("doc_id") or "").lower()
                or q in (d.get("source_path") or "").lower()
                or q in (d.get("type") or "").lower()
            ]

        if doc_type:
            type_key = doc_type.lower().strip().lstrip(".")
            documents = [
                d
                for d in documents
                if (d.get("type") or "").lower().lstrip(".") == type_key
            ]

        documents.sort(key=lambda d: d.get("filename", "").lower())
        total = len(documents)
        start = (page - 1) * limit
        end = start + limit

        return {
            "documents": documents[start:end],
            "total": total,
            "page": page,
            "limit": limit,
            "pages": max(1, (total + limit - 1) // limit),
        }

    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        index = self._load_index()
        for doc in index.get("documents", []):
            if doc.get("doc_id") == doc_id:
                manifest = None
                manifest_path = self._manifest_path(doc_id)
                if manifest_path.exists():
                    with open(manifest_path, encoding="utf-8") as handle:
                        manifest = yaml.safe_load(handle)
                chunks = self._read_jsonl(doc_id)
                return {
                    **doc,
                    "manifest": manifest,
                    "chunks_preview": [
                        {
                            "chunk_id": c["chunk_id"],
                            "chunk_index": c["metadata"].get("chunk_index"),
                            "token_count": c["metadata"].get("token_count"),
                            "text_preview": c["text"][:200],
                        }
                        for c in chunks[:5]
                    ],
                    "num_chunks": len(chunks),
                }
        return None

    def list_chunks(
        self,
        doc_id: str,
        *,
        search: str = "",
        page: int = 1,
        limit: int = 20,
    ) -> Dict[str, Any]:
        chunks = self._read_jsonl(doc_id)
        if search:
            q = search.lower()
            chunks = [c for c in chunks if q in c.get("text", "").lower()]

        total = len(chunks)
        start = (page - 1) * limit
        end = start + limit
        page_chunks = chunks[start:end]

        return {
            "doc_id": doc_id,
            "chunks": [
                {
                    "chunk_id": c["chunk_id"],
                    "chunk_index": c["metadata"].get("chunk_index"),
                    "token_count": c["metadata"].get("token_count"),
                    "text": c["text"],
                    "metadata": c.get("metadata", {}),
                }
                for c in page_chunks
            ],
            "total": total,
            "page": page,
            "limit": limit,
            "pages": max(1, (total + limit - 1) // limit),
        }

    def get_chunk(self, doc_id: str, chunk_id: str) -> Optional[Dict[str, Any]]:
        for row in self._read_jsonl(doc_id):
            if row.get("chunk_id") == chunk_id:
                return row
        return None

    def save_upload(self, filename: str, content: bytes, subfolder: str = "") -> str:
        safe_name = os.path.basename(filename)
        ext = os.path.splitext(safe_name)[1].lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"Formato não suportado: {ext}")

        target_dir = self.input_dir / subfolder if subfolder else self.input_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / safe_name

        if target_path.exists():
            stem, suffix = os.path.splitext(safe_name)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target_path = target_dir / f"{stem}_{timestamp}{suffix}"

        with open(target_path, "wb") as handle:
            handle.write(content)

        rel = os.path.relpath(target_path, self.input_dir).replace("\\", "/")
        logger.info(f"Upload salvo: {rel}")
        return rel

    def process_all(self) -> Dict[str, Any]:
        result = process_documents(
            input_dir=str(self.input_dir),
            output_base=str(self.output_dir),
            max_tokens=config.CHUNK_MAX_TOKENS,
            overlap=config.CHUNK_OVERLAP,
            min_chunk_chars=config.CHUNK_MIN_CHARS,
        )
        return result or {}

    def process_file(self, relative_path: str) -> Dict[str, Any]:
        file_path = self.input_dir / relative_path
        if not file_path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {relative_path}")

        out_dirs = ensure_dirs(str(self.output_dir))
        written, doc_id, summary = process_one_file(
            str(file_path),
            input_dir=str(self.input_dir),
            out_dirs=out_dirs,
            max_tokens=config.CHUNK_MAX_TOKENS,
            overlap=config.CHUNK_OVERLAP,
            min_chunk_chars=config.CHUNK_MIN_CHARS,
            batch_size=100,
        )

        index = self._load_index()
        docs = [d for d in index.get("documents", []) if d.get("doc_id") != doc_id]
        docs.append(summary)
        index["documents"] = docs
        index["generated_at"] = datetime.utcnow().replace(microsecond=0).isoformat() + "+00:00"
        index["stats"] = {
            "total_documents": len(docs),
            "total_chunks": sum(d.get("num_chunks", 0) for d in docs),
            "failed_documents": len(index.get("errors", [])),
        }
        self._save_index(index)

        return {"doc_id": doc_id, "chunks_written": written, "summary": summary}

    def delete_document(
        self,
        doc_id: str,
        *,
        delete_source: bool = True,
    ) -> Dict[str, Any]:
        """
        Remove o arquivo processado (JSONL + manifest + índice).
        Se delete_source=True, também remove o arquivo original em input/.
        """
        index = self._load_index()
        docs = index.get("documents", [])
        target = next((d for d in docs if d.get("doc_id") == doc_id), None)
        if not target:
            return {"deleted": False}

        num_chunks = int(target.get("num_chunks") or 0)
        source_path = target.get("source_path") or ""
        filename = target.get("filename") or doc_id

        chunks_path = self._chunks_path(doc_id)
        if chunks_path.exists():
            # Conta chunks reais se o índice estiver desatualizado
            with open(chunks_path, encoding="utf-8") as handle:
                num_chunks = sum(1 for line in handle if line.strip())
            chunks_path.unlink()

        manifest_path = self._manifest_path(doc_id)
        if manifest_path.exists():
            manifest_path.unlink()

        source_deleted = False
        if delete_source and source_path:
            candidate = self.input_dir / source_path
            if candidate.exists() and candidate.is_file():
                candidate.unlink()
                source_deleted = True

        new_docs = [d for d in docs if d.get("doc_id") != doc_id]
        index["documents"] = new_docs
        index["stats"] = {
            "total_documents": len(new_docs),
            "total_chunks": sum(d.get("num_chunks", 0) for d in new_docs),
            "failed_documents": len(index.get("errors", [])),
        }
        index["generated_at"] = datetime.utcnow().replace(microsecond=0).isoformat() + "+00:00"
        self._save_index(index)

        return {
            "deleted": True,
            "doc_id": doc_id,
            "filename": filename,
            "chunks_removed": num_chunks,
            "source_deleted": source_deleted,
            "source_path": source_path if source_deleted else None,
        }

    def delete_chunk(self, doc_id: str, chunk_id: str) -> bool:
        rows = self._read_jsonl(doc_id)
        new_rows = [r for r in rows if r.get("chunk_id") != chunk_id]
        if len(new_rows) == len(rows):
            return False

        for i, row in enumerate(new_rows):
            row["chunk_id"] = f"{doc_id}-{i:05d}"
            row["metadata"]["chunk_index"] = i

        self._write_jsonl(doc_id, new_rows)

        manifest_path = self._manifest_path(doc_id)
        if manifest_path.exists():
            with open(manifest_path, encoding="utf-8") as handle:
                manifest = yaml.safe_load(handle) or {}
            manifest["num_chunks"] = len(new_rows)
            save_manifest(str(manifest_path), manifest)

        index = self._load_index()
        for doc in index.get("documents", []):
            if doc.get("doc_id") == doc_id:
                doc["num_chunks"] = len(new_rows)
        index["stats"]["total_chunks"] = sum(
            d.get("num_chunks", 0) for d in index.get("documents", [])
        )
        self._save_index(index)
        return True

    def validate_document(self, doc_id: str) -> Dict[str, Any]:
        path = self._chunks_path(doc_id)
        if not path.exists():
            raise FileNotFoundError(doc_id)
        count, errors = validate_jsonl_file(str(path), max_tokens=config.CHUNK_MAX_TOKENS + 1)
        return {"doc_id": doc_id, "valid_chunks": count, "errors": errors}
