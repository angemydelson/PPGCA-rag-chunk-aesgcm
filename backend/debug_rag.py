#!/usr/bin/env python3
"""
Debug RAG Service - Identifica o problema
"""

import sys
import os

# Adiciona o diretório do backend ao path
sys.path.insert(0, '/home/angemydelson-saint-bert/Downloads/Semestre 2025.2/laingchaintestEmbedding/backend')

print("🔍 Diagnóstico RAG Service\n")
print("="*60)

# Teste 1: Verificar variáveis de ambiente
print("1️⃣  Variáveis de Ambiente:")
from dotenv import load_dotenv
load_dotenv('/home/angemydelson-saint-bert/Downloads/Semestre 2025.2/laingchaintestEmbedding/backend/.env')

gemini_key = os.getenv('GEMINI_API_KEY')
embeddings_path = os.getenv('CHROMA_DB_PATH', './chroma_db')
print(f"   GEMINI_API_KEY: {'✅ Configurada' if gemini_key else '❌ Não encontrada'}")
print(f"   EMBEDDINGS_PATH: {embeddings_path}")
print()

# Teste 2: Verificar importações
print("2️⃣  Testando Importações:")
try:
    print("   Importando sentence_transformers...")
    import sentence_transformers
    print(f"   ✅ sentence_transformers: {sentence_transformers.__version__}")
except ImportError as e:
    print(f"   ❌ sentence_transformers: {e}")

try:
    print("   Importando langchain...")
    import langchain
    print(f"   ✅ langchain instalado")
except ImportError as e:
    print(f"   ❌ langchain: {e}")

try:
    print("   Importando chromadb...")
    import chromadb
    print(f"   ✅ chromadb instalado")
except ImportError as e:
    print(f"   ❌ chromadb: {e}")

try:
    print("   Importando google.generativeai...")
    import google.generativeai
    print(f"   ✅ google-generativeai instalado")
except ImportError as e:
    print(f"   ❌ google-generativeai: {e}")

print()

# Teste 3: Verificar se o diretório de embeddings existe
print("3️⃣  Verificando Diretório de Embeddings:")
full_path = os.path.abspath(embeddings_path)
print(f"   Caminho completo: {full_path}")
if os.path.exists(full_path):
    print(f"   ✅ Diretório existe")
    files = os.listdir(full_path)
    print(f"   Arquivos: {len(files)} itens")
else:
    print(f"   ❌ Diretório não existe")
print()

# Teste 4: Tentar importar embedding_service
print("4️⃣  Testando EmbeddingManager:")
try:
    from app.services.embedding_service import EmbeddingManager
    print("   Importação: ✅")
    
    print("   Inicializando...")
    manager = EmbeddingManager(embeddings_db_path=embeddings_path)
    print("   ✅ EmbeddingManager inicializado")
    
except Exception as e:
    print(f"   ❌ Erro: {e}")
    import traceback
    print("\n   Traceback:")
    traceback.print_exc()

print()

# Teste 5: Tentar importar rag_service
print("5️⃣  Testando GeminiRAGService:")
try:
    from app.services.rag_service import GeminiRAGService
    print("   Importação: ✅")
    
    if gemini_key:
        print("   Inicializando...")
        rag = GeminiRAGService(
            gemini_api_key=gemini_key,
            embeddings_db_path=embeddings_path
        )
        print("   ✅ GeminiRAGService inicializado")
    else:
        print("   ⚠️  GEMINI_API_KEY não configurada, pulando inicialização")
    
except Exception as e:
    print(f"   ❌ Erro: {e}")
    import traceback
    print("\n   Traceback:")
    traceback.print_exc()

print()
print("="*60)
print("🏁 Diagnóstico Concluído")
print("="*60)
