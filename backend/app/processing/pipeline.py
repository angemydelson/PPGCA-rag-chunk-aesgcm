from __future__ import annotations

import glob
import json
import os
from typing import Any, Dict, List, Tuple

import yaml  # type: ignore
from slugify import slugify  # type: ignore
from tqdm import tqdm  # type: ignore

from .chunker import chunk_sentences
from .loaders import SUPPORTED_EXTENSIONS, load_document
from .schema import utc_now_iso, validate_chunk_row


def ensure_dirs(base_out: str) -> Dict[str, str]:
    chunks_dir = os.path.join(base_out, "chunks")
    manifests_dir = os.path.join(base_out, "manifests")
    os.makedirs(chunks_dir, exist_ok=True)
    os.makedirs(manifests_dir, exist_ok=True)
    return {"chunks": chunks_dir, "manifests": manifests_dir, "base": base_out}


def iter_files(input_dir: str, pattern: str) -> List[str]:
    full_glob = os.path.join(input_dir, pattern)
    files = glob.glob(full_glob, recursive=True)
    return [path for path in files if os.path.isfile(path)]


def write_jsonl(path: str, rows: List[Dict[str, Any]], *, append: bool = False) -> None:
    mode = "a" if append else "w"
    with open(path, mode, encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def save_manifest(path: str, manifest: Dict[str, Any]) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        yaml.safe_dump(manifest, handle, allow_unicode=True, sort_keys=False)


def save_index(path: str, index: Dict[str, Any]) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(index, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def build_chunk_rows(
    *,
    doc_id: str,
    chunks: List[Dict[str, Any]],
    meta: Dict[str, Any],
    max_tokens: int,
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []

    for index, chunk in enumerate(chunks):
        token_count = chunk["token_count"]
        if token_count > max_tokens:
            # Margem de 1 token por diferença de contagem entre etapas
            if token_count <= max_tokens + 1:
                token_count = max_tokens
                chunk = {**chunk, "token_count": token_count}
            else:
                raise ValueError(
                    f"Chunk {index} excede max_tokens ({token_count} > {max_tokens})"
                )

        row = {
            "doc_id": doc_id,
            "chunk_id": f"{doc_id}-{index:05d}",
            "text": chunk["text"],
            "metadata": {
                **meta,
                "chunk_index": index,
                "start_sent": chunk.get("start_sent"),
                "end_sent": chunk.get("end_sent"),
                "token_count": token_count,
            },
        }
        ok, message = validate_chunk_row(row)
        if not ok:
            raise ValueError(f"Chunk inválido ({doc_id}#{index}): {message}")
        rows.append(row)

    return rows


def process_one_file(
    fpath: str,
    *,
    input_dir: str,
    out_dirs: Dict[str, str],
    max_tokens: int,
    overlap: int,
    min_chunk_chars: int,
    batch_size: int,
) -> Tuple[int, str, Dict[str, Any]]:
    text, meta = load_document(fpath, input_dir=input_dir)

    if not text.strip():
        raise ValueError("Documento sem texto extraível")

    base = os.path.splitext(os.path.basename(fpath))[0]
    doc_id = slugify(f"{base}-{meta['sha256'][:8]}")

    chunks = chunk_sentences(
        text,
        max_tokens=max_tokens,
        overlap=overlap,
        min_chunk_chars=min_chunk_chars,
    )

    if not chunks:
        raise ValueError("Nenhum chunk gerado")

    rows = build_chunk_rows(
        doc_id=doc_id,
        chunks=chunks,
        meta=meta,
        max_tokens=max_tokens,
    )

    chunks_jsonl_path = os.path.join(out_dirs["chunks"], f"{doc_id}.jsonl")
    written = 0
    buffer: List[Dict[str, Any]] = []

    for row in rows:
        buffer.append(row)
        if len(buffer) >= batch_size:
            write_jsonl(chunks_jsonl_path, buffer, append=written > 0)
            written += len(buffer)
            buffer = []

    if buffer:
        write_jsonl(chunks_jsonl_path, buffer, append=written > 0)
        written += len(buffer)

    manifest = {
        "doc_id": doc_id,
        "source": meta,
        "num_chunks": len(rows),
        "chunks_file": os.path.relpath(chunks_jsonl_path, start=out_dirs["manifests"]),
        "chunking": {
            "max_tokens": max_tokens,
            "overlap": overlap,
            "min_chunk_chars": min_chunk_chars,
        },
        "processed_at": utc_now_iso(),
    }
    manifest_path = os.path.join(out_dirs["manifests"], f"{doc_id}.yaml")
    save_manifest(manifest_path, manifest)

    summary = {
        "doc_id": doc_id,
        "filename": meta["filename"],
        "source_path": meta["source_path"],
        "sha256": meta["sha256"],
        "type": meta["type"],
        "num_chunks": len(rows),
        "chunks_file": os.path.relpath(chunks_jsonl_path, start=out_dirs["base"]),
        "manifest_file": os.path.relpath(manifest_path, start=out_dirs["base"]),
    }
    return written, doc_id, summary


def process_documents(
    *,
    input_dir: str,
    output_base: str,
    max_tokens: int = 400,
    overlap: int = 80,
    min_chunk_chars: int = 200,
    batch_size: int = 100,
    pattern: str = "**/*",
    dry_run: bool = False,
) -> Dict[str, Any] | None:
    input_dir = os.path.abspath(input_dir)
    output_base = os.path.abspath(output_base)
    out_dirs = ensure_dirs(output_base)

    files = iter_files(input_dir, pattern)
    files = [
        path
        for path in files
        if os.path.splitext(path)[1].lower() in SUPPORTED_EXTENSIONS
    ]
    files.sort()

    if dry_run:
        print("Arquivos a processar:")
        for path in files:
            print("-", path)
        print(f"Total: {len(files)}")
        return None

    documents: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []
    total_chunks = 0

    for path in tqdm(files, desc="Processando documentos"):
        try:
            written, _, summary = process_one_file(
                path,
                input_dir=input_dir,
                out_dirs=out_dirs,
                max_tokens=max_tokens,
                overlap=overlap,
                min_chunk_chars=min_chunk_chars,
                batch_size=batch_size,
            )
            total_chunks += written
            documents.append(summary)
        except Exception as exc:
            errors.append({"file": path, "error": str(exc)})
            print(f"[ERRO] {path}: {exc}")

    index = {
        "generated_at": utc_now_iso(),
        "input_dir": input_dir,
        "output_base": output_base,
        "chunking": {
            "max_tokens": max_tokens,
            "overlap": overlap,
            "min_chunk_chars": min_chunk_chars,
        },
        "supported_extensions": sorted(SUPPORTED_EXTENSIONS),
        "documents": documents,
        "stats": {
            "total_documents": len(documents),
            "total_chunks": total_chunks,
            "failed_documents": len(errors),
        },
        "errors": errors,
    }

    index_path = os.path.join(output_base, "index.json")
    save_index(index_path, index)

    print(f"Concluído. Documentos: {len(documents)} | Chunks: {total_chunks}")
    if errors:
        print(f"Falhas: {len(errors)} (detalhes em {index_path})")
    else:
        print(f"Índice salvo em {index_path}")

    return index
