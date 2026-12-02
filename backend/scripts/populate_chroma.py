"""
Script para processar chunks e popular o ChromaDB.
Funciona localmente e dentro do container Docker.
"""

import os
import sys
from pathlib import Path

backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from app.services.embedding_service import EmbeddingProcessor
from app.utils.logger import setup_logger

logger = setup_logger('populate_embeddings')


def resolve_paths():
    """Resolve diretórios de chunks e ChromaDB (local ou Docker)."""
    chunks_dir = Path(
        os.getenv('CHUNKS_DIR', backend_dir / 'data' / 'chunks_anonymized')
    )
    chroma_dir = Path(
        os.getenv('CHROMA_DB_PATH', os.getenv('EMBEDDINGS_PATH', backend_dir / 'chroma_db'))
    )
    return chunks_dir, chroma_dir


def main():
    logger.info("=" * 70)
    logger.info("PROCESSAMENTO DE EMBEDDINGS - ChromaDB")
    logger.info("=" * 70)

    chunks_dir, chroma_dir = resolve_paths()

    logger.info(f"Chunks: {chunks_dir}")
    logger.info(f"ChromaDB: {chroma_dir}")

    if not chunks_dir.exists():
        logger.error(f"Diretório de chunks não encontrado: {chunks_dir}")
        logger.info("Coloque arquivos .jsonl em backend/data/chunks_anonymized/")
        logger.info("Ou gere com: processed_chunks (python -m src.processing.cli ...)")
        return 1

    jsonl_files = list(chunks_dir.glob('*.jsonl'))
    logger.info(f"Arquivos JSONL encontrados: {len(jsonl_files)}")

    if not jsonl_files:
        logger.warning("Nenhum arquivo .jsonl encontrado!")
        return 1

    try:
        processor = EmbeddingProcessor(persist_directory=str(chroma_dir))
        stats = processor.process_and_store_embeddings(str(chunks_dir))

        collection_stats = processor.get_collection_stats()
        logger.info("\n" + "=" * 70)
        logger.info("ESTATÍSTICAS FINAIS")
        logger.info("=" * 70)
        for key, value in stats.items():
            logger.info(f"  {key}: {value}")
        logger.info(f"  total_documents (ChromaDB): {collection_stats.get('total_documents', 0)}")

        if collection_stats.get('total_documents', 0) > 0:
            logger.info("\nEmbeddings populados com sucesso!")
            return 0

        logger.warning("\nNenhum documento foi indexado no ChromaDB.")
        return 1

    except Exception as e:
        logger.error(f"Erro fatal: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
