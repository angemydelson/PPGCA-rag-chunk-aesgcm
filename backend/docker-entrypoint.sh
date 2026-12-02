#!/bin/sh
set -e

CHROMA_DIR="/app/backend/chroma_db"
SEED_DIR="/app/chroma_seed"

if [ ! -f "$CHROMA_DIR/chroma.sqlite3" ] && [ -f "$SEED_DIR/chroma.sqlite3" ]; then
  echo ">> Inicializando ChromaDB com embeddings incluídos na imagem..."
  mkdir -p "$CHROMA_DIR"
  cp -a "$SEED_DIR/." "$CHROMA_DIR/"
  echo ">> ChromaDB inicializado em $CHROMA_DIR"
fi

CHUNKS_DIR="/app/backend/data"
CHUNKS_SEED="/app/chunks_seed"

if [ -d "$CHUNKS_SEED/output" ] && [ ! -f "$CHUNKS_DIR/output/index.json" ]; then
  echo ">> Inicializando dados de chunks incluídos na imagem..."
  mkdir -p "$CHUNKS_DIR"
  cp -a "$CHUNKS_SEED/." "$CHUNKS_DIR/"
  echo ">> Dados de chunks inicializados em $CHUNKS_DIR"
fi

exec python -m backend.run
