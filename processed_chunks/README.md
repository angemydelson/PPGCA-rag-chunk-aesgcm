# Processador de Documentos (Chunks)

Pipeline para preparar documentos para embeddings e RAG:
- Lê PDFs, DOCX, TXT (extensível para outros formatos).
- Extrai e normaliza o texto com heurísticas robustas.
- Segmenta em chunks limitados por tokens usando sentenças e janela deslizante com overlap.
- Salva chunks em `.jsonl` e um manifesto `.yaml` por documento, prontos para ingestão/embeddings.

## Requisitos
- Python 3.9+
- Linux/macOS/Windows
- Dependências listadas em `requirements.txt`

## Estrutura do projeto

```
processed_chunks/
├─ data/
│  ├─ input/                 # coloque seus arquivos de entrada aqui
│  └─ output/
│     ├─ chunks/             # saída: JSONL com os chunks
│     └─ manifests/          # saída: YAML com manifestos por documento
├─ src/
│  └─ processing/
│     ├─ cli.py              # CLI principal
│     ├─ pipeline.py         # orquestração
│     ├─ loaders.py          # leitores para pdf/docx/txt
│     ├─ chunker.py          # lógica de chunking
│     └─ text_utils.py       # normalização, sentenças e tokenização
├─ requirements.txt
├─ pyproject.toml
└─ .vscode/tasks.json        # tarefas para instalar deps e rodar
```

## Instalação (venv)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

Dica (VS Code): Run Task > Install deps.

## Uso (CLI)

Coloque os arquivos em `data/input/` e execute:

```bash
python -m src.processing.cli --input data/input --out data/output
```

Parâmetros:
- `--input` (obrigatório): pasta de entrada com os arquivos.
- `--out` (obrigatório): pasta base de saída (cria `chunks/`, `manifests/` e `index.json`).
- `--max_tokens` (default 400): máximo de tokens por chunk.
- `--overlap` (default 80): overlap em tokens entre janelas.
- `--min_chunk_chars` (default 200): tamanho mínimo do chunk em caracteres (evita micro-chunks).
- `--batch_size` (default 100): tamanho do lote ao escrever JSONL.
- `--pattern` (default `**/*`): glob para filtrar arquivos (ex.: `**/*.pdf`).
- `--dry_run`: apenas lista os arquivos que seriam processados.

Formatos suportados: `.pdf`, `.docx`, `.pptx`, `.txt`, `.md`, `.csv`, `.log`.

Exemplos:
- Processar somente PDFs: `python -m src.processing.cli --input data/input --out data/output --pattern "**/*.pdf"`
- Apenas listar: `python -m src.processing.cli --input data/input --out data/output --dry_run`

Com VS Code: Run Task > Run processor.

## O que é gerado

1) Chunks `data/output/chunks/<doc_id>.jsonl`
- Um JSON por linha. Exemplo de registro:
```json
{
  "doc_id": "meu-doc-1234abcd",
  "chunk_id": "meu-doc-1234abcd-00012",
  "text": "conteúdo do chunk...",
  "metadata": {
    "source_path": "regulamentos/graduacao.pdf",
    "path": "regulamentos/graduacao.pdf",
    "filename": "regulamento.pdf",
    "ext": ".pdf",
    "sha256": "...",
    "type": "pdf",
    "size_bytes": 123456,
    "pages": 10,
    "chunk_index": 12,
    "start_sent": 40,
    "end_sent": 55,
    "token_count": 398
  }
}
```

`source_path` e `path` são relativos à pasta `--input` (portáveis entre máquinas).

2) Manifesto `data/output/manifests/<doc_id>.yaml`
- Metadados do documento e parâmetros de chunking. Exemplo:
```yaml
-doc_id: meu-doc-1234abcd
 source:
   path: /absoluto/arquivo.pdf
   filename: arquivo.pdf
   sha256: 1234abcd...
   type: pdf
   pages: 10
 num_chunks: 53
 chunks_file: ../chunks/meu-doc-1234abcd.jsonl
 chunking:
   max_tokens: 400
   overlap: 80
   min_chunk_chars: 200
 processed_at: "2026-07-20T13:00:00+00:00"
```

3) Índice global `data/output/index.json`
- Consolida todos os documentos processados na execução.
- Inclui estatísticas, erros e parâmetros de chunking.
- Use este arquivo como ponto de entrada na etapa de embeddings.

## Comportamento ao reprocessar

- Cada execução **sobrescreve** o `.jsonl` e o manifesto do documento (sem duplicar chunks).
- O `index.json` é regenerado ao final de cada execução.

## Validação e testes

```bash
python -m unittest discover -s tests -v
```

Cada chunk é validado antes de ser salvo (`doc_id`, `chunk_id`, `text`, `metadata` completo e `token_count` ≤ `max_tokens`).

## Pipeline e decisões técnicas

- Carregamento (loaders):
  - `.pdf`: `pypdf.PdfReader().extract_text()` por página e concatenação.
  - `.docx`: `docx2txt.process()`.
  - `.pptx`: `python-pptx`, com marcadores `=== Slide N ===` por slide.
  - `.txt`/`.md`/`.csv`/`.log`: `charset-normalizer` para decodificar com robustez.
- Normalização (`text_utils.normalize_text`):
  - Normaliza quebras de linha para `\n`, remove NUL, colapsa espaços e múltiplas quebras.
- Segmentação em sentenças (`text_utils.sentence_split`):
  - `blingfire.text_to_sentences` quando disponível; fallback por parágrafos e pontuação.
- Tokenização (`text_utils.Tokenizer`):
  - `tiktoken` (cl100k_base) quando disponível; fallback heurístico (~4 chars/token) se não houver.
- Chunking (`chunker.chunk_sentences`):
  - Janela deslizante limitada por tokens com overlap por tokens.
  - `min_chunk_chars` garante substância mínima; fallback quando uma única sentença excede o limite.

## Suporte a formatos

- Suportados por padrão: `.pdf`, `.docx`, `.pptx`, `.txt`, `.md`, `.csv`, `.log`.
- Para adicionar novos formatos, edite `loaders.py` e inclua no mapa `_SUPPORTED_EXT`.

## Dicas de qualidade (opcional)

- PDFs com ligaturas (ex.: `ﬀ`): pode impactar buscas. Considere normalizar Unicode (NFKC) e substituir ligaturas.
- Headers/footers de páginas web (timestamps/URLs): podem ser removidos por heurísticas ao carregar PDF.
- Offsets por caractere: podem ser salvos caso precise reidratar passagens com precisão.

## Performance

- `batch_size` controla a escrita em disco; aumente para menos IO.
- `blingfire` e `tiktoken` aceleram e melhoram a qualidade. Ambos são opcionais.
- PDF muito grandes: a extração com `pypdf` pode ser lenta/imperfeita; OCR não está incluído (ver seção de problemas).

## Extensão

- Novo loader: implemente `load_<ext>(path) -> (text, meta)` em `loaders.py` e mapeie em `_SUPPORTED_EXT`.
- Pré-processamento adicional: adicione filtros em `normalize_text` ou pós-processamento por tipo de documento.

## Solução de problemas

- "Import '.pipeline' could not be resolved": execute os comandos na raiz do projeto e use `python -m ...` (o `-m` resolve o pacote `src`).
- `blingfire`/`tiktoken` indisponíveis: o pipeline funciona com fallbacks, mas recomenda-se instalá-los (já em `requirements.txt`).
- PDF sem texto (scaneado): `pypdf` não realiza OCR. Use OCR externo (Tesseract) para gerar um PDF pesquisável antes.
- Caminhos com espaços/acentos: suportados; prefira aspas no shell.

## Próximos passos (embeddings)

- Ler os `.jsonl` e gerar embeddings (OpenAI, Cohere, Voyage, Jina, etc.).
- Persistir em um banco vetorial (FAISS, Chroma, Qdrant, Weaviate, pgvector).
- Use `doc_id`/`chunk_id` e metadados para reidratar contexto no RAG.

## Tarefas do VS Code

- Install deps: cria `.venv` e instala as dependências.
- Run processor: executa o pipeline com `--input data/input --out data/output`.

## Licença

Sem licença definida. Adicione uma `LICENSE` conforme sua necessidade.
