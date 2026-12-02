import argparse
from .pipeline import process_documents


def build_parser():
    parser = argparse.ArgumentParser(description="Processa documentos em chunks e salva em JSONL/YAML")
    parser.add_argument("--input", required=True, help="Pasta com documentos de entrada")
    parser.add_argument("--out", required=True, help="Pasta base de saída (terá subpastas chunks/ e manifests/)")
    parser.add_argument("--max_tokens", type=int, default=400, help="Máximo de tokens por chunk")
    parser.add_argument("--overlap", type=int, default=80, help="Overlap de tokens entre chunks")
    parser.add_argument("--min_chunk_chars", type=int, default=200, help="Mínimo de caracteres por chunk (para evitar micro-chunks)")
    parser.add_argument("--batch_size", type=int, default=100, help="Tamanho do lote para escrita em JSONL")
    parser.add_argument("--pattern", default="**/*", help="Glob para filtrar arquivos (ex.: **/*.pdf)")
    parser.add_argument("--dry_run", action="store_true", help="Apenas lista os arquivos que seriam processados")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    process_documents(
        input_dir=args.input,
        output_base=args.out,
        max_tokens=args.max_tokens,
        overlap=args.overlap,
        min_chunk_chars=args.min_chunk_chars,
        batch_size=args.batch_size,
        pattern=args.pattern,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
