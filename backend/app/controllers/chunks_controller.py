"""
Controller de gerenciamento de chunks e embeddings (admin).
"""

from typing import Any, Dict, List, Optional

from app.config import config
from app.services.document_service import DocumentService
from app.services.embedding_service import get_shared_embedding_processor
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class ChunksController:
    def __init__(self) -> None:
        self.documents = DocumentService()
        self._embedding_processor = None

    def _embedder(self):
        if self._embedding_processor is None:
            self._embedding_processor = get_shared_embedding_processor(
                persist_directory=config.EMBEDDINGS_PATH
            )
        return self._embedding_processor

    def get_dashboard_stats(self) -> Dict[str, Any]:
        doc_stats = self.documents.get_stats()
        embed_stats = self._embedder().get_collection_stats()
        total_chunks = doc_stats.get("total_chunks", 0)
        total_embeddings = embed_stats.get("total_documents", 0)
        sync_gap = max(0, total_chunks - total_embeddings)
        coverage = (
            round((total_embeddings / total_chunks) * 100, 1)
            if total_chunks > 0
            else 0.0
        )
        return {
            "documents": doc_stats,
            "embeddings": embed_stats,
            "sync_gap": sync_gap,
            "coverage_percent": coverage,
            "pipeline": {
                "chunks_ready": total_chunks > 0,
                "embeddings_ready": total_embeddings > 0 and sync_gap == 0,
                "rag_ready": total_embeddings > 0,
            },
        }

    def get_embeddings_dashboard(self) -> Dict[str, Any]:
        """Dashboard completo do painel de embeddings."""
        base = self.get_dashboard_stats()
        indexed = self._embedder().get_indexed_doc_counts()
        docs = self.documents.list_documents(page=1, limit=10000).get("documents", [])

        synced = pending = partial = 0
        for doc in docs:
            doc_id = doc.get("doc_id")
            expected = int(doc.get("num_chunks") or 0)
            actual = int(indexed.get(doc_id, 0))
            if actual == 0:
                pending += 1
            elif actual >= expected and expected > 0:
                synced += 1
            else:
                partial += 1

        orphan_ids = [
            doc_id
            for doc_id in indexed.keys()
            if doc_id not in {d.get("doc_id") for d in docs}
        ]

        return {
            **base,
            "status_breakdown": {
                "synced": synced,
                "pending": pending,
                "partial": partial,
                "orphans": len(orphan_ids),
            },
            "orphan_doc_ids": orphan_ids[:20],
            "indexed_documents": len(indexed),
            "model": {
                "name": base.get("embeddings", {}).get("embedding_model"),
                "collection": base.get("embeddings", {}).get("collection_name"),
                "persist_directory": base.get("embeddings", {}).get("persist_directory"),
            },
        }

    def get_sync_status(
        self,
        *,
        search: str = "",
        status: str = "",
        page: int = 1,
        limit: int = 20,
    ) -> Dict[str, Any]:
        """Lista documentos com status de sincronização chunks ↔ embeddings."""
        indexed = self._embedder().get_indexed_doc_counts()
        docs = self.documents.list_documents(search=search, page=1, limit=10000).get(
            "documents", []
        )

        rows: List[Dict[str, Any]] = []
        for doc in docs:
            doc_id = doc.get("doc_id")
            expected = int(doc.get("num_chunks") or 0)
            actual = int(indexed.get(doc_id, 0))
            if actual == 0:
                sync_status = "pending"
            elif expected > 0 and actual >= expected:
                sync_status = "synced"
            else:
                sync_status = "partial"

            rows.append({
                **doc,
                "embeddings_count": actual,
                "sync_status": sync_status,
                "gap": max(0, expected - actual),
            })

        if status:
            rows = [r for r in rows if r["sync_status"] == status]

        rows.sort(key=lambda r: (r["sync_status"] != "pending", r.get("filename", "").lower()))
        total = len(rows)
        start = (page - 1) * limit
        end = start + limit

        return {
            "documents": rows[start:end],
            "total": total,
            "page": page,
            "limit": limit,
            "pages": max(1, (total + limit - 1) // limit),
        }

    def index_pending(self) -> Dict[str, Any]:
        """Indexa apenas documentos pendentes ou parciais."""
        sync = self.get_sync_status(page=1, limit=10000)
        targets = [
            d
            for d in sync.get("documents", [])
            if d.get("sync_status") in ("pending", "partial")
        ]
        indexed_docs = 0
        indexed_chunks = 0
        errors: List[Dict[str, str]] = []

        for doc in targets:
            doc_id = doc.get("doc_id")
            try:
                result = self.reindex_document(doc_id)
                indexed_docs += 1
                indexed_chunks += int(result.get("indexed") or 0)
            except Exception as exc:
                errors.append({"doc_id": doc_id, "error": str(exc)})
                logger.error(f"Falha ao indexar {doc_id}: {exc}")

        return {
            "documents_targeted": len(targets),
            "documents_indexed": indexed_docs,
            "chunks_indexed": indexed_chunks,
            "errors": errors,
        }

    def test_search(self, query: str, k: int = 5) -> Dict[str, Any]:
        results = self._embedder().search_preview(query, k=k)
        return {
            "query": query,
            "k": k,
            "total_results": len(results),
            "results": results,
        }

    def list_documents(self, **kwargs) -> Dict[str, Any]:
        return self.documents.list_documents(**kwargs)

    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        return self.documents.get_document(doc_id)

    def list_chunks(self, doc_id: str, **kwargs) -> Dict[str, Any]:
        return self.documents.list_chunks(doc_id, **kwargs)

    def get_chunk(self, doc_id: str, chunk_id: str) -> Optional[Dict[str, Any]]:
        return self.documents.get_chunk(doc_id, chunk_id)

    def upload(self, filename: str, content: bytes, subfolder: str = "") -> Dict[str, Any]:
        rel_path = self.documents.save_upload(filename, content, subfolder)
        return {"path": rel_path, "filename": filename}

    def process_all(self) -> Dict[str, Any]:
        return self.documents.process_all()

    def process_file(self, relative_path: str) -> Dict[str, Any]:
        return self.documents.process_file(relative_path)

    def delete_document(
        self,
        doc_id: str,
        *,
        delete_source: bool = True,
    ) -> Dict[str, Any]:
        removed_embeddings = self._embedder().delete_by_doc_id(doc_id)
        result = self.documents.delete_document(doc_id, delete_source=delete_source)
        if not result.get("deleted"):
            return {"deleted": False}
        return {
            **result,
            "embeddings_removed": removed_embeddings,
        }

    def delete_chunk(self, doc_id: str, chunk_id: str) -> Dict[str, Any]:
        removed_embeddings = self._embedder().delete_by_chunk_id(chunk_id)
        deleted = self.documents.delete_chunk(doc_id, chunk_id)
        if not deleted:
            return {"deleted": False}
        return {"deleted": True, "embeddings_removed": removed_embeddings}

    def reindex_document(self, doc_id: str) -> Dict[str, Any]:
        jsonl_path = self.documents._chunks_path(doc_id)
        if not jsonl_path.exists():
            raise FileNotFoundError(f"JSONL não encontrado para {doc_id}")
        return self._embedder().index_jsonl_file(str(jsonl_path), replace_doc=True)

    def rebuild_embeddings(self) -> Dict[str, Any]:
        return self._embedder().rebuild_collection(str(self.documents.chunks_dir))

    def validate_document(self, doc_id: str) -> Dict[str, Any]:
        return self.documents.validate_document(doc_id)
