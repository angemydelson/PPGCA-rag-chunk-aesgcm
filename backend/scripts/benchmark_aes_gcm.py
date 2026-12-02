"""
Benchmark de overhead AES-GCM em repouso no pipeline RAG (IAgent).

Compara:
  - baseline: ENCRYPT_AT_REST=false
  - aesgcm:   ENCRYPT_AT_REST=true

Mede:
  - tempo de ingestão (embed + encrypt + store)
  - latência de busca + decifragem (top-k)
  - microbenchmark puro de encrypt/decrypt

Uso (a partir de backend/):
  python scripts/benchmark_aes_gcm.py
  python scripts/benchmark_aes_gcm.py --chunks-dir data/output/chunks --k 5 --runs 5

Saída: JSON em backend/chroma_db/benchmark_aes_gcm_results.json
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import sys
import time
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.services.crypto_service import AESGCMCipher, generate_aes_key_b64
from app.services.embedding_service import EmbeddingProcessor
from app.utils.logger import setup_logger

logger = setup_logger("benchmark_aes_gcm")


def _mean_std(values):
    if not values:
        return None, None
    if len(values) == 1:
        return values[0], 0.0
    return statistics.mean(values), statistics.stdev(values)


def microbenchmark_crypto(n: int = 200, text_len: int = 800) -> dict:
    cipher = AESGCMCipher()
    sample = ("Lorem ipsum institucional UTFPR. " * 40)[:text_len]
    enc_times = []
    dec_times = []
    blob = None
    for i in range(n):
        aad = f"chunk-{i}"
        t0 = time.perf_counter()
        blob = cipher.encrypt(sample, aad=aad)
        enc_times.append(time.perf_counter() - t0)
        t1 = time.perf_counter()
        _ = cipher.decrypt(blob, aad=aad)
        dec_times.append(time.perf_counter() - t1)
    enc_m, enc_s = _mean_std(enc_times)
    dec_m, dec_s = _mean_std(dec_times)
    return {
        "n": n,
        "text_len": text_len,
        "encrypt_mean_s": enc_m,
        "encrypt_std_s": enc_s,
        "encrypt_mean_ms": enc_m * 1000 if enc_m is not None else None,
        "decrypt_mean_s": dec_m,
        "decrypt_std_s": dec_s,
        "decrypt_mean_ms": dec_m * 1000 if dec_m is not None else None,
        "ciphertext_b64_len": len(blob) if blob else None,
    }


def run_mode(
    *,
    label: str,
    chunks_dir: Path,
    chroma_dir: Path,
    encrypt: bool,
    query: str,
    k: int,
    runs: int,
) -> dict:
    if chroma_dir.exists():
        shutil.rmtree(chroma_dir)
    chroma_dir.mkdir(parents=True, exist_ok=True)

    os.environ["ENCRYPT_AT_REST"] = "true" if encrypt else "false"

    processor = EmbeddingProcessor(
        persist_directory=str(chroma_dir),
        collection_name=f"bench_{label}",
    )

    t0 = time.perf_counter()
    stats = processor.process_and_store_embeddings(
        str(chunks_dir),
        batch_size=50,
        encrypt=encrypt,
    )
    ingest_s = time.perf_counter() - t0

    search_times = []
    decrypt_times = []
    hits = 0
    for _ in range(runs):
        t_s0 = time.perf_counter()
        # busca bruta (ainda cifrada se encrypt)
        if hasattr(processor.vectorstore, "similarity_search"):
            raw = processor.vectorstore.similarity_search(query, k=k)
        else:
            raw = []
        t_search = time.perf_counter() - t_s0

        t_d0 = time.perf_counter()
        docs, _ = processor.materialize_documents(raw)
        t_dec = time.perf_counter() - t_d0

        search_times.append(t_search)
        decrypt_times.append(t_dec)
        hits = len(docs)

    sm, ss = _mean_std(search_times)
    dm, ds = _mean_std(decrypt_times)

    return {
        "label": label,
        "encrypt_at_rest": encrypt,
        "ingest_wall_s": ingest_s,
        "ingest_stats": stats,
        "query": query,
        "k": k,
        "runs": runs,
        "hits_last": hits,
        "search_mean_s": sm,
        "search_std_s": ss,
        "decrypt_mean_s": dm,
        "decrypt_std_s": ds,
        "search_plus_decrypt_mean_s": (sm or 0) + (dm or 0),
    }


def main():
    parser = argparse.ArgumentParser(description="Benchmark AES-GCM at-rest no IAgent RAG")
    parser.add_argument(
        "--chunks-dir",
        default=str(backend_dir / "data" / "output" / "chunks"),
        help="Diretório com *.jsonl de chunks",
    )
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument(
        "--query",
        default="regulamento procedimento matrícula documentos institucionais",
    )
    parser.add_argument(
        "--out",
        default=str(backend_dir / "chroma_db" / "benchmark_aes_gcm_results.json"),
    )
    args = parser.parse_args()

    chunks_dir = Path(args.chunks_dir)
    if not chunks_dir.exists() or not list(chunks_dir.glob("*.jsonl")):
        # fallback comum do projeto
        alt = backend_dir / "data" / "chunks_anonymized"
        if alt.exists() and list(alt.glob("*.jsonl")):
            chunks_dir = alt
        else:
            logger.error("Nenhum JSONL encontrado em %s", args.chunks_dir)
            logger.info("Gere chunks antes ou passe --chunks-dir")
            return 1

    # Garante chave explícita para o experimento (reprodutível nesta máquina)
    if not os.getenv("RAG_AES_KEY"):
        os.environ["RAG_AES_KEY"] = generate_aes_key_b64()
        logger.info("RAG_AES_KEY gerada para o benchmark (não commitá-la).")

    base_chroma = backend_dir / "chroma_db" / "_bench_aes"
    base_chroma.mkdir(parents=True, exist_ok=True)

    logger.info("=== Microbenchmark AES-GCM ===")
    micro = microbenchmark_crypto()
    logger.info(
        "encrypt~%.3f ms | decrypt~%.3f ms",
        micro["encrypt_mean_ms"],
        micro["decrypt_mean_ms"],
    )

    logger.info("=== Baseline (sem cifrar) ===")
    baseline = run_mode(
        label="baseline",
        chunks_dir=chunks_dir,
        chroma_dir=base_chroma / "baseline",
        encrypt=False,
        query=args.query,
        k=args.k,
        runs=args.runs,
    )

    logger.info("=== AES-GCM (ENCRYPT_AT_REST=true) ===")
    aesgcm = run_mode(
        label="aesgcm",
        chunks_dir=chunks_dir,
        chroma_dir=base_chroma / "aesgcm",
        encrypt=True,
        query=args.query,
        k=args.k,
        runs=args.runs,
    )

    def pct(new, old):
        if old in (None, 0):
            return None
        return round(100.0 * (new - old) / old, 2)

    comparison = {
        "ingest_delta_pct": pct(aesgcm["ingest_wall_s"], baseline["ingest_wall_s"]),
        "search_plus_decrypt_delta_pct": pct(
            aesgcm["search_plus_decrypt_mean_s"],
            baseline["search_plus_decrypt_mean_s"],
        ),
        "encrypt_time_s_from_stats": (aesgcm.get("ingest_stats") or {}).get("encrypt_time_seconds"),
    }

    report = {
        "chunks_dir": str(chunks_dir),
        "microbenchmark": micro,
        "baseline": baseline,
        "aesgcm": aesgcm,
        "comparison": comparison,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Resultados salvos em %s", out_path)
    print(json.dumps(comparison, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
