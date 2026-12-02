import os
import time
import jsonlines
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import logging
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from tqdm import tqdm

# LangChain imports (compatível com versões novas e antigas)
try:
    from langchain_core.documents import Document
except ImportError:  # pragma: no cover
    from langchain.schema import Document  # type: ignore

try:
    from langchain_chroma import Chroma
except ImportError:  # pragma: no cover
    from langchain_community.vectorstores import Chroma  # type: ignore

try:
    from langchain_huggingface import HuggingFaceEmbeddings
except ImportError:  # pragma: no cover
    from langchain_community.embeddings import HuggingFaceEmbeddings  # type: ignore

# ChromaDB
import chromadb

# Criptografia em repouso
from app.services.crypto_service import get_cipher

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _encrypt_at_rest_enabled() -> bool:
    """Lê flag em runtime (env tem prioridade sobre config importada)."""
    env = os.getenv("ENCRYPT_AT_REST")
    if env is not None and env.strip() != "":
        return env.lower() in ("1", "true", "yes", "on")
    try:
        from app.config import config
        return bool(getattr(config, "ENCRYPT_AT_REST", False))
    except Exception:
        return False

# Instância compartilhada: chat + admin devem usar o mesmo cliente Chroma.
# Sem isso, um rebuild no admin invalida o cliente em memória do RAG e o chat
# passa a retornar 0 chunks mesmo com a coleção cheia no disco.
_shared_processors: Dict[str, "EmbeddingProcessor"] = {}


def get_shared_embedding_processor(
    persist_directory: str = "./chroma_db",
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    collection_name: str = "document_embeddings",
) -> "EmbeddingProcessor":
    """Retorna o EmbeddingProcessor singleton para o caminho informado."""
    key = f"{persist_directory}::{collection_name}::{model_name}"
    processor = _shared_processors.get(key)
    if processor is None:
        processor = EmbeddingProcessor(
            model_name=model_name,
            persist_directory=persist_directory,
            collection_name=collection_name,
        )
        _shared_processors[key] = processor
    return processor


@dataclass
class ChunkData:
    """Estrutura de dados para representar um chunk processado"""
    doc_id: str
    chunk_id: str
    text: str
    metadata: Dict[str, Any]

class EmbeddingProcessor:
    """
    Classe principal para processar chunks e criar embeddings usando LangChain
    """
    
    def __init__(
        self, 
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        persist_directory: str = "./chroma_db",
        collection_name: str = "document_embeddings"
    ):
        """
        Inicializa o processador de embeddings
        
        Args:
            model_name: Nome do modelo de embedding (Sentence-BERT)
            persist_directory: Diretório para persistir o banco vetorial
            collection_name: Nome da coleção no ChromaDB
        """
        self.model_name = model_name
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        
        # Inicializar modelo de embeddings
        logger.info(f"Inicializando modelo de embedding: {model_name}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={'device': 'cpu'},  # Use 'cuda' se tiver GPU
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # Criar diretório de persistência se não existir
        Path(persist_directory).mkdir(parents=True, exist_ok=True)
        
        # Inicializar ChromaDB
        self.vectorstore = None
        self._init_vectorstore()
        
    def _init_vectorstore(self):
        """Inicializa (ou reinstancia) o banco de dados vetorial ChromaDB"""
        try:
            logger.info("Inicializando ChromaDB...")
            self.vectorstore = Chroma(
                collection_name=self.collection_name,
                embedding_function=self.embeddings,
                persist_directory=self.persist_directory
            )
            logger.info("ChromaDB inicializado com sucesso!")
        except Exception as e:
            logger.error(f"Erro ao inicializar ChromaDB: {e}")
            raise

    def reload_vectorstore(self) -> None:
        """Reabre a coleção do disco (necessário após rebuild/indexação)."""
        logger.info("Recarregando ChromaDB do disco...")
        self._init_vectorstore()

    def materialize_document(self, doc: Document) -> Document:
        """
        Se o chunk foi persistido cifrado (metadata encrypted=true),
        decifra page_content para uso no RAG/prompt.
        """
        md = doc.metadata or {}
        if not md.get("encrypted"):
            return doc
        try:
            cipher = get_cipher()
            aad = str(md.get("chunk_id") or "")
            plain = cipher.decrypt(doc.page_content, aad=aad)
            return Document(page_content=plain, metadata=md)
        except Exception as e:
            logger.error(
                "Falha ao decifrar chunk_id=%s: %s",
                md.get("chunk_id"),
                e,
            )
            raise

    def materialize_documents(self, docs: List[Document]) -> Tuple[List[Document], float]:
        """Decifra lista de documentos. Retorna (docs, tempo_total_decrypt_s)."""
        t0 = time.perf_counter()
        out = [self.materialize_document(d) for d in docs]
        return out, time.perf_counter() - t0

    def _add_documents_secure(
        self,
        documents: List[Document],
        *,
        encrypt: Optional[bool] = None,
    ) -> Dict[str, float]:
        """
        Persiste documentos no Chroma gerando embedding SEMPRE sobre o texto em claro.

        Se encrypt=True (ou ENCRYPT_AT_REST):
          - cifra page_content com AES-GCM (AAD=chunk_id)
          - grava ciphertext + embedding no store
        """
        if not documents:
            return {"embed_s": 0.0, "encrypt_s": 0.0, "store_s": 0.0}

        do_encrypt = _encrypt_at_rest_enabled() if encrypt is None else bool(encrypt)
        plain_texts = [d.page_content for d in documents]
        ids = []
        metadatas = []
        for d in documents:
            md = dict(d.metadata or {})
            chunk_id = str(md.get("chunk_id") or uuid4())
            md["chunk_id"] = chunk_id
            md["encrypted"] = bool(do_encrypt)
            # Chroma exige tipos primitivos no metadata
            clean_md = {}
            for k, v in md.items():
                if v is None:
                    continue
                if isinstance(v, (str, int, float, bool)):
                    clean_md[k] = v
                else:
                    clean_md[k] = str(v)
            metadatas.append(clean_md)
            ids.append(chunk_id)

        t_embed0 = time.perf_counter()
        embeddings = self.embeddings.embed_documents(plain_texts)
        embed_s = time.perf_counter() - t_embed0

        encrypt_s = 0.0
        stored_texts = plain_texts
        if do_encrypt:
            cipher = get_cipher()
            stored_texts = []
            t_enc0 = time.perf_counter()
            for text, md in zip(plain_texts, metadatas):
                stored_texts.append(cipher.encrypt(text, aad=str(md.get("chunk_id") or "")))
            encrypt_s = time.perf_counter() - t_enc0
            logger.info(
                "AES-GCM: %s chunks cifrados em %.4fs (média %.2f ms/chunk)",
                len(stored_texts),
                encrypt_s,
                (encrypt_s / max(len(stored_texts), 1)) * 1000,
            )

        t_store0 = time.perf_counter()
        # Usa API de baixo nível para NÃO re-embedar o ciphertext
        self.vectorstore._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=stored_texts,
            metadatas=metadatas,
        )
        try:
            self.vectorstore.persist()
        except Exception:
            # Algumas versões do langchain-chroma já persistem automaticamente
            pass
        store_s = time.perf_counter() - t_store0

        return {"embed_s": embed_s, "encrypt_s": encrypt_s, "store_s": store_s}

    def load_chunks_from_jsonl(self, file_path: str) -> List[ChunkData]:
        """
        Carrega chunks de um arquivo JSONL
        
        Args:
            file_path: Caminho para o arquivo JSONL
            
        Returns:
            Lista de objetos ChunkData
        """
        chunks = []
        try:
            with jsonlines.open(file_path, 'r') as reader:
                for line in reader:
                    chunk = ChunkData(
                        doc_id=line['doc_id'],
                        chunk_id=line['chunk_id'],
                        text=line['text'],
                        metadata=line['metadata']
                    )
                    chunks.append(chunk)
            
            logger.info(f"Carregados {len(chunks)} chunks do arquivo {file_path}")
            return chunks
            
        except Exception as e:
            logger.error(f"Erro ao carregar chunks do arquivo {file_path}: {e}")
            return []
    
    def load_all_chunks(self, chunks_dir: str) -> List[ChunkData]:
        """
        Carrega todos os chunks de todos os arquivos JSONL no diretório
        
        Args:
            chunks_dir: Diretório contendo os arquivos JSONL
            
        Returns:
            Lista consolidada de todos os chunks
        """
        all_chunks = []
        chunks_path = Path(chunks_dir)
        
        if not chunks_path.exists():
            logger.error(f"Diretório de chunks não encontrado: {chunks_dir}")
            return []
        
        jsonl_files = list(chunks_path.glob("*.jsonl"))
        logger.info(f"Encontrados {len(jsonl_files)} arquivos JSONL")
        
        for file_path in tqdm(jsonl_files, desc="Carregando arquivos JSONL"):
            chunks = self.load_chunks_from_jsonl(str(file_path))
            all_chunks.extend(chunks)
        
        logger.info(f"Total de chunks carregados: {len(all_chunks)}")
        return all_chunks
    
    def create_langchain_documents(self, chunks: List[ChunkData]) -> List[Document]:
        """
        Converte chunks em documentos do LangChain
        
        Args:
            chunks: Lista de chunks processados
            
        Returns:
            Lista de documentos do LangChain
        """
        documents = []
        
        for chunk in tqdm(chunks, desc="Criando documentos LangChain"):
            # Enriquecer metadata com informações adicionais
            enriched_metadata = {
                **chunk.metadata,
                'doc_id': chunk.doc_id,
                'chunk_id': chunk.chunk_id,
                'processed_at': datetime.now().isoformat(),
                'text_length': len(chunk.text),
                'embedding_model': self.model_name
            }
            
            doc = Document(
                page_content=chunk.text,
                metadata=enriched_metadata
            )
            documents.append(doc)
        
        logger.info(f"Criados {len(documents)} documentos LangChain")
        return documents
    
    def process_and_store_embeddings(
        self,
        chunks_dir: str,
        batch_size: int = 100,
        *,
        encrypt: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Processa todos os chunks e armazena os embeddings no ChromaDB
        
        Args:
            chunks_dir: Diretório contendo os arquivos JSONL
            batch_size: Tamanho do lote para processamento
            encrypt: força cifração (None = lê ENCRYPT_AT_REST)
            
        Returns:
            Estatísticas do processamento
        """
        start_time = datetime.now()
        
        # Carregar todos os chunks
        all_chunks = self.load_all_chunks(chunks_dir)
        if not all_chunks:
            logger.error("Nenhum chunk foi carregado")
            return {}
        
        # Converter para documentos LangChain
        documents = self.create_langchain_documents(all_chunks)
        
        # Processar em lotes para otimizar memória
        total_processed = 0
        failed_count = 0
        total_embed_s = 0.0
        total_encrypt_s = 0.0
        total_store_s = 0.0
        encrypt_enabled = _encrypt_at_rest_enabled() if encrypt is None else bool(encrypt)
        
        logger.info(
            "Iniciando processamento de embeddings em lotes de %s (ENCRYPT_AT_REST=%s)",
            batch_size,
            encrypt_enabled,
        )
        
        for i in tqdm(range(0, len(documents), batch_size), desc="Processando lotes"):
            batch = documents[i:i + batch_size]
            
            try:
                timing = self._add_documents_secure(batch, encrypt=encrypt_enabled)
                total_processed += len(batch)
                total_embed_s += timing["embed_s"]
                total_encrypt_s += timing["encrypt_s"]
                total_store_s += timing["store_s"]
            except Exception as e:
                logger.error(f"Erro no processamento do lote {i//batch_size + 1}: {e}")
                failed_count += len(batch)
                continue
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # Estatísticas finais
        stats = {
            'total_chunks': len(all_chunks),
            'total_documents': len(documents),
            'successfully_processed': total_processed,
            'failed_count': failed_count,
            'processing_time_seconds': processing_time,
            'embed_time_seconds': round(total_embed_s, 4),
            'encrypt_time_seconds': round(total_encrypt_s, 4),
            'store_time_seconds': round(total_store_s, 4),
            'encrypt_at_rest': encrypt_enabled,
            'embeddings_model': self.model_name,
            'vector_store_path': self.persist_directory,
            'collection_name': self.collection_name,
            'processed_at': end_time.isoformat()
        }
        
        logger.info(f"Processamento concluído!")
        logger.info(f"Documentos processados: {total_processed}/{len(documents)}")
        logger.info(f"Tempo total: {processing_time:.2f} segundos")
        logger.info(
            "Detalhe: embed=%.3fs encrypt=%.3fs store=%.3fs",
            total_embed_s,
            total_encrypt_s,
            total_store_s,
        )
        
        return stats
    
    def search_similar_documents(
        self, 
        query: str, 
        k: int = 5, 
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """
        Busca documentos similares baseado em uma query
        
        Args:
            query: Texto da consulta
            k: Número de documentos similares a retornar
            filter_dict: Filtros de metadata (opcional)
            
        Returns:
            Lista de documentos similares
        """
        if not self.vectorstore:
            logger.error("Vector store não inicializado")
            return []
        
        try:
            if filter_dict:
                results = self.vectorstore.similarity_search(
                    query=query,
                    k=k,
                    filter=filter_dict
                )
            else:
                results = self.vectorstore.similarity_search(query=query, k=k)

            # Cliente em memória pode ficar stale após rebuild por outro processo
            if not results:
                try:
                    count = self.vectorstore._collection.count()
                except Exception:
                    count = -1
                if count > 0:
                    logger.warning(
                        "Busca vazia com coleção não-vazia (%s). Recarregando Chroma...",
                        count,
                    )
                    self.reload_vectorstore()
                    if filter_dict:
                        results = self.vectorstore.similarity_search(
                            query=query, k=k, filter=filter_dict
                        )
                    else:
                        results = self.vectorstore.similarity_search(query=query, k=k)
            
            results, decrypt_s = self.materialize_documents(results)
            if decrypt_s > 0:
                logger.info(
                    "Decifragem AES-GCM de %s chunks em %.4fs",
                    len(results),
                    decrypt_s,
                )
            logger.info(f"Encontrados {len(results)} documentos similares para: '{query[:50]}...'")
            return results
            
        except Exception as e:
            logger.error(f"Erro na busca por similaridade: {e}")
            try:
                self.reload_vectorstore()
                if filter_dict:
                    results = self.vectorstore.similarity_search(
                        query=query, k=k, filter=filter_dict
                    )
                else:
                    results = self.vectorstore.similarity_search(query=query, k=k)
                results, _ = self.materialize_documents(results)
                logger.info(
                    f"Busca recuperada após reload: {len(results)} docs para '{query[:50]}...'"
                )
                return results
            except Exception as retry_exc:
                logger.error(f"Falha na busca mesmo após reload: {retry_exc}")
                return []
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Obtém estatísticas da coleção de embeddings
        
        Returns:
            Dicionário com estatísticas
        """
        if not self.vectorstore:
            return {}
        
        try:
            collection = self.vectorstore._collection
            count = collection.count()

            # Fallback: LangChain pode reportar 0 mesmo com dados no ChromaDB
            if count == 0:
                client = chromadb.PersistentClient(path=self.persist_directory)
                count = client.get_collection(self.collection_name).count()
            
            return {
                'collection_name': self.collection_name,
                'total_documents': count,
                'embedding_model': self.model_name,
                'persist_directory': self.persist_directory
            }
            
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas: {e}")
            try:
                self.reload_vectorstore()
                count = self.vectorstore._collection.count()
                return {
                    'collection_name': self.collection_name,
                    'total_documents': count,
                    'embedding_model': self.model_name,
                    'persist_directory': self.persist_directory
                }
            except Exception as retry_exc:
                logger.error(f"Erro ao obter estatísticas após reload: {retry_exc}")
                return {}

    def get_indexed_doc_counts(self) -> Dict[str, int]:
        """Retorna contagem de embeddings por doc_id na coleção."""
        try:
            collection = self.vectorstore._collection
            total = collection.count()
            if total == 0:
                return {}

            counts: Dict[str, int] = {}
            batch_size = 500
            offset = 0
            while offset < total:
                batch = collection.get(
                    include=["metadatas"],
                    limit=batch_size,
                    offset=offset,
                )
                metadatas = batch.get("metadatas") or []
                if not metadatas:
                    break
                for md in metadatas:
                    if not md:
                        continue
                    doc_id = md.get("doc_id")
                    if doc_id:
                        counts[doc_id] = counts.get(doc_id, 0) + 1
                offset += len(metadatas)
                if len(metadatas) < batch_size:
                    break
            return counts
        except Exception as e:
            logger.error(f"Erro ao listar doc_ids indexados: {e}")
            return {}

    def search_preview(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Busca semântica de teste para o painel admin."""
        docs = self.search_similar_documents(query, k=k)
        results: List[Dict[str, Any]] = []
        for doc in docs:
            md = doc.metadata or {}
            results.append({
                "chunk_id": md.get("chunk_id"),
                "doc_id": md.get("doc_id"),
                "filename": md.get("filename") or md.get("source") or "—",
                "text": (doc.page_content or "")[:400],
                "token_count": md.get("token_count"),
            })
        return results

    def delete_by_doc_id(self, doc_id: str) -> int:
        """Remove embeddings de um documento pelo doc_id."""
        try:
            collection = self.vectorstore._collection
            before = collection.count()
            collection.delete(where={"doc_id": doc_id})
            self.vectorstore.persist()
            after = collection.count()
            removed = max(0, before - after)
            logger.info(f"Removidos {removed} embeddings do doc_id={doc_id}")
            return removed
        except Exception as e:
            logger.error(f"Erro ao deletar embeddings por doc_id: {e}")
            return 0

    def delete_by_chunk_id(self, chunk_id: str) -> int:
        """Remove embedding de um chunk específico."""
        try:
            collection = self.vectorstore._collection
            before = collection.count()
            collection.delete(where={"chunk_id": chunk_id})
            self.vectorstore.persist()
            after = collection.count()
            removed = max(0, before - after)
            logger.info(f"Removidos {removed} embeddings do chunk_id={chunk_id}")
            return removed
        except Exception as e:
            logger.error(f"Erro ao deletar embeddings por chunk_id: {e}")
            return 0

    def index_jsonl_file(self, jsonl_path: str, *, replace_doc: bool = True) -> Dict[str, Any]:
        """Indexa um arquivo JSONL no ChromaDB."""
        chunks = self.load_chunks_from_jsonl(jsonl_path)
        if not chunks:
            return {"indexed": 0, "doc_id": None}

        doc_id = chunks[0].doc_id
        if replace_doc:
            self.delete_by_doc_id(doc_id)

        documents = self.create_langchain_documents(chunks)
        timing = self._add_documents_secure(documents)

        return {
            "indexed": len(documents),
            "doc_id": doc_id,
            "jsonl_path": jsonl_path,
            "encrypt_at_rest": _encrypt_at_rest_enabled(),
            "timing": timing,
        }

    def rebuild_collection(self, chunks_dir: str) -> Dict[str, Any]:
        """Reconstrói a coleção ChromaDB a partir de todos os JSONL."""
        client = chromadb.PersistentClient(path=self.persist_directory)
        try:
            client.delete_collection(self.collection_name)
        except Exception:
            pass

        # Reabre a coleção neste cliente (compartilhado com o chat)
        self._init_vectorstore()
        stats = self.process_and_store_embeddings(chunks_dir)
        self.reload_vectorstore()
        return stats

def main():
    """Função principal para demonstrar o uso"""
    
    # Configurações
    # Usar a pasta anonymized por padrão
    chunks_directory = "./chunks_anonymized"
    model_name = "sentence-transformers/all-MiniLM-L6-v2"
    persist_dir = "./chroma_db"
    
    # Inicializar processador
    processor = EmbeddingProcessor(
        model_name=model_name,
        persist_directory=persist_dir
    )
    
    # Processar e armazenar embeddings
    logger.info("=== INICIANDO PROCESSAMENTO DE EMBEDDINGS ===")
    stats = processor.process_and_store_embeddings(chunks_directory)
    
    # Exibir estatísticas
    if stats:
        print("\n=== ESTATÍSTICAS DO PROCESSAMENTO ===")
        for key, value in stats.items():
            print(f"{key}: {value}")
    
    # Testar busca por similaridade
    print("\n=== TESTE DE BUSCA POR SIMILARIDADE ===")
    test_query = "processo administrativo natureza documento"
    similar_docs = processor.search_similar_documents(test_query, k=3)
    
    for i, doc in enumerate(similar_docs, 1):
        print(f"\n--- Documento {i} ---")
        print(f"Chunk ID: {doc.metadata.get('chunk_id', 'N/A')}")
        print(f"Arquivo: {doc.metadata.get('filename', 'N/A')}")
        print(f"Texto: {doc.page_content[:200]}...")
    
    # Estatísticas da coleção
    collection_stats = processor.get_collection_stats()
    print(f"\n=== ESTATÍSTICAS DA COLEÇÃO ===")
    for key, value in collection_stats.items():
        print(f"{key}: {value}")

if __name__ == "__main__":
    main()
