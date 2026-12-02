"""
Script para popular o ChromaDB com os chunks anonimizados
"""

import os
import sys
import json
from pathlib import Path

# Adicionar diretório raiz ao path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from app.services.embedding_service import EmbeddingProcessor
from app.utils.logger import setup_logger

logger = setup_logger('populate_embeddings')


def load_chunks_from_file(file_path: str) -> list:
    """
    Carrega chunks de um arquivo JSONL
    
    Args:
        file_path: Caminho do arquivo JSONL
        
    Returns:
        Lista de chunks
    """
    chunks = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    chunk = json.loads(line)
                    chunks.append(chunk)
        logger.info(f"✅ Carregados {len(chunks)} chunks de {Path(file_path).name}")
        return chunks
    except Exception as e:
        logger.error(f"❌ Erro ao carregar {file_path}: {e}")
        return []


def populate_embeddings():
    """
    Popula o ChromaDB com todos os chunks anonimizados
    """
    try:
        # Inicializar o EmbeddingProcessor
        logger.info("🔄 Inicializando EmbeddingProcessor...")
        embedding_processor = EmbeddingProcessor()
        
        # Diretório dos chunks anonimizados
        chunks_dir = backend_dir / 'chunks_anonymized'
        
        if not chunks_dir.exists():
            logger.error(f"❌ Diretório não encontrado: {chunks_dir}")
            return
        
        # Listar todos os arquivos JSONL
        jsonl_files = list(chunks_dir.glob('*.jsonl'))
        logger.info(f"📁 Encontrados {len(jsonl_files)} arquivos JSONL")
        
        if not jsonl_files:
            logger.warning("⚠️ Nenhum arquivo JSONL encontrado!")
            return
        
        # Estatísticas
        total_chunks = 0
        total_files_processed = 0
        total_files_failed = 0
        
        # Processar cada arquivo
        for idx, file_path in enumerate(jsonl_files, 1):
            logger.info(f"\n📄 [{idx}/{len(jsonl_files)}] Processando: {file_path.name}")
            
            # Carregar chunks do arquivo
            chunks = load_chunks_from_file(str(file_path))
            
            if not chunks:
                logger.warning(f"⚠️ Arquivo vazio ou com erro: {file_path.name}")
                total_files_failed += 1
                continue
            
            try:
                # Adicionar chunks ao ChromaDB
                for chunk in chunks:
                    # Garantir que o chunk tem os campos necessários
                    if 'text' not in chunk or 'doc_id' not in chunk:
                        logger.warning(f"⚠️ Chunk sem 'text' ou 'doc_id': {chunk.get('chunk_id', 'unknown')}")
                        continue
                    
                    # Adicionar documento
                    embedding_processor.add_document(
                        doc_id=chunk['doc_id'],
                        text=chunk['text'],
                        metadata={
                            'chunk_id': chunk.get('chunk_id', ''),
                            'filename': chunk.get('filename', file_path.stem),
                            'chunk_index': chunk.get('chunk_index', 0),
                            'source': 'chunks_anonymized'
                        }
                    )
                
                total_chunks += len(chunks)
                total_files_processed += 1
                logger.info(f"✅ Processados {len(chunks)} chunks de {file_path.name}")
                
            except Exception as e:
                logger.error(f"❌ Erro ao processar {file_path.name}: {e}")
                total_files_failed += 1
                continue
        
        # Resumo final
        logger.info("\n" + "="*60)
        logger.info("📊 RESUMO DO PROCESSAMENTO")
        logger.info("="*60)
        logger.info(f"✅ Arquivos processados: {total_files_processed}/{len(jsonl_files)}")
        logger.info(f"❌ Arquivos com erro: {total_files_failed}")
        logger.info(f"📝 Total de chunks adicionados: {total_chunks}")
        
        # Verificar estatísticas do ChromaDB
        stats = embedding_processor.get_collection_stats()
        logger.info(f"\n📊 Estatísticas do ChromaDB:")
        logger.info(f"   - Total de documentos: {stats.get('total_documents', 0)}")
        logger.info(f"   - Collection: {stats.get('collection_name', 'N/A')}")
        logger.info("="*60)
        
        if total_chunks > 0:
            logger.info("\n🎉 Embeddings populados com sucesso!")
        else:
            logger.warning("\n⚠️ Nenhum chunk foi adicionado!")
        
    except Exception as e:
        logger.error(f"❌ Erro fatal ao popular embeddings: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    logger.info("="*60)
    logger.info("🚀 INICIANDO POPULAÇÃO DE EMBEDDINGS")
    logger.info("="*60)
    populate_embeddings()
