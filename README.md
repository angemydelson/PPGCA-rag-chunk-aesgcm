# IAgent UFFS

Assistente Virtual Inteligente da **Universidade Federal da Fronteira Sul (UFFS)** para consulta de documentos institucionais, regulamentos, processos e procedimentos.

O sistema usa arquitetura **RAG** (*Retrieval-Augmented Generation*): documentos são fragmentados em chunks, vetorizados no ChromaDB e recuperados por similaridade semântica; as respostas são geradas pelo **Google Gemini** com base nesse contexto.

**Desenvolvedor:** Angemydelson Saint-Bert

---

## Sumário

- [Visão geral](#visão-geral)
- [Arquitetura](#arquitetura)
- [Stack](#stack)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Pré-requisitos](#pré-requisitos)
- [Configuração](#configuração)
- [Subir com Docker](#subir-com-docker)
- [Acessos](#acessos)
- [Funcionalidades](#funcionalidades)
- [Pipeline de documentos](#pipeline-de-documentos)
- [API (principais endpoints)](#api-principais-endpoints)
- [Desenvolvimento](#desenvolvimento)
- [Comandos úteis](#comandos-úteis)
- [Troubleshooting](#troubleshooting)
- [Licença](#licença)

---

## Visão geral

O IAgent UFFS permite:

- Conversar com um assistente que responde com base em documentos oficiais da UFFS
- Buscar trechos relevantes na base vetorial
- Administrar usuários, documentos (chunks), embeddings e métricas
- Usar modo autenticado (com sessões) ou anônimo

Fluxo resumido:

```text
Documento (PDF/DOCX/…) → Chunks (JSONL) → Embeddings (ChromaDB) → Busca semântica → Gemini → Resposta
```

---

## Arquitetura

```text
┌─────────────────┐     ┌──────────────────────┐     ┌─────────────────┐
│  Frontend       │────▶│  Backend Flask       │────▶│  MongoDB        │
│  React + Nginx  │ /api│  RAG + Auth + Admin  │     │  users/sessions │
│  :8888          │     │  :5500 → :5000       │     │  :27017         │
└─────────────────┘     └──────────┬───────────┘     └─────────────────┘
                                   │
                                   ▼
                        ┌──────────────────────┐
                        │  ChromaDB            │
                        │  document_embeddings │
                        │  (volume persistente)│
                        └──────────────────────┘
                                   │
                                   ▼
                        ┌──────────────────────┐
                        │  Google Gemini API   │
                        └──────────────────────┘
```

| Serviço   | Função                                      | Porta (local) |
|-----------|---------------------------------------------|---------------|
| frontend  | UI React servida pelo Nginx                 | **8888**      |
| backend   | API Flask, RAG, processamento, admin        | **5500**      |
| mongodb   | Usuários, sessões, estatísticas             | **27017**     |
| mongo-express (opcional) | UI do Mongo (perfil `dev`)     | **8081**      |

---

## Stack

### Backend
- Python 3.11, Flask, Gunicorn
- MongoDB + PyMongo
- ChromaDB + LangChain + HuggingFace (`sentence-transformers/all-MiniLM-L6-v2`)
- Google Generative AI (Gemini)
- Processamento: pypdf, python-docx/docx2txt, python-pptx, tiktoken

### Frontend
- React 18, TypeScript, Vite
- Tailwind CSS, Zustand, React Router, Axios
- Tema claro/escuro e identidade visual UFFS (`#00693E`)

---

## Estrutura do repositório

```text
IAgent_bot_IA/
├── backend/                 # API Flask + RAG + processamento
│   ├── app/
│   │   ├── controllers/
│   │   ├── routes/          # auth, chat, admin, chunks, embeddings
│   │   ├── services/        # RAG, embeddings, documentos, MongoDB
│   │   ├── processing/      # loaders, chunker, pipeline
│   │   └── middleware/
│   ├── data/                # input/ + output/chunks (seed / volume)
│   ├── chroma_db/           # seed de embeddings (1ª execução)
│   └── docker-entrypoint.sh
├── frontend/                # React + Vite
│   ├── src/pages/           # Chat, Documentos, Admin, Embeddings…
│   ├── src/components/
│   ├── Dockerfile           # build com contexto só do frontend
│   └── nginx.conf
├── processed_chunks/        # Pipeline CLI standalone (doc → chunks)
├── config/mongo-init/       # Init do MongoDB
├── docker-compose.yml       # Ambiente local
├── docker-compose.prod.yml  # Produção
├── Dockerfile.backend
└── .env.example
```

---

## Pré-requisitos

- Docker e Docker Compose
- Conta/chave da API Google Gemini

```bash
docker --version
docker compose version
```

---

## Configuração

Na raiz do projeto:

```bash
cp .env.example .env
```

Edite o `.env` e defina no mínimo:

| Variável         | Obrigatória | Descrição                          |
|------------------|-------------|------------------------------------|
| `GEMINI_API_KEY` | Sim         | Chave da API Gemini                |
| `SECRET_KEY`     | Recomendado | Chave Flask                        |
| `JWT_SECRET`     | Recomendado | Assinatura dos tokens JWT          |
| `GEMINI_MODEL`   | Não         | Padrão: `gemini-3.5-flash`         |

O `docker-compose.yml` também injeta URI do Mongo, caminhos do ChromaDB e CORS.

> **Importante:** após processar documentos novos, use o painel de **Embeddings** (rebuild ou indexar pendentes). Se o backend já estiver rodando e você reconstruir a coleção, reinicie o backend se a busca do chat continuar vazia — o cliente Chroma em memória precisa refletir a coleção nova.

---

## Subir com Docker

Na raiz:

```bash
docker compose build --pull=false
docker compose up -d
```

Primeira subida: o entrypoint do backend popula volumes vazios de **chunks** e **Chroma** a partir do seed da imagem (quando aplicável).

Com Mongo Express (perfil dev):

```bash
docker compose --profile dev up -d
```

Parar:

```bash
docker compose down
```

Parar e apagar volumes (apaga Mongo, Chroma e chunks persistidos):

```bash
docker compose down -v
```

---

## Acessos

| Recurso        | URL                                      |
|----------------|------------------------------------------|
| Frontend       | http://localhost:8888                    |
| Backend API    | http://localhost:5500/api                |
| Health         | http://localhost:5500/api/health         |
| MongoDB        | `mongodb://localhost:27017`              |
| Mongo Express  | http://localhost:8081 (perfil `dev`)     |

---

## Funcionalidades

### Usuário
- Login / registro / JWT
- Modo anônimo (chat sem sessão persistida)
- **Chat RAG** com seletor de chunks no contexto (**5–15**)
- **Documentos**: busca semântica na base vetorial
- Histórico de **sessões** (autenticado)
- Tema claro/escuro e logo oficial UFFS

### Administrador
- Gestão de **usuários** (`/admin`)
- **Chunks** (`/admin/chunks`): upload, processar, listar, validar, excluir, reindexar
- **Embeddings** (`/admin/embeddings`): cobertura, sync, indexar pendentes, rebuild, teste de busca
- **Estatísticas** do sistema

### Sidebar
- Navegação principal
- Botão **Sobre** (resumo do sistema + crédito do desenvolvedor)

---

## Pipeline de documentos

1. **Upload** — arquivos em `backend/data/input/` (via admin ou pasta)
2. **Processar** — extrai texto, normaliza e gera chunks JSONL em `backend/data/output/chunks/` + `index.json`
3. **Indexar embeddings** — vetoriza chunks no Chroma (`document_embeddings`)
4. **Consultar** — chat e busca usam similaridade; Gemini responde com o contexto recuperado

Formatos suportados (processamento): PDF, DOCX, PPTX, TXT, MD, CSV, LOG.

Pipeline CLI equivalente (standalone):

```bash
cd processed_chunks
# ver processed_chunks/README.md para flags e schema
```

Parâmetros padrão de chunking (env):

| Variável            | Padrão |
|---------------------|--------|
| `CHUNK_MAX_TOKENS`  | 400    |
| `CHUNK_OVERLAP`     | 80     |
| `CHUNK_MIN_CHARS`   | 200    |

---

## API (principais endpoints)

Todas sob o prefixo `/api` (no Docker local: `http://localhost:5500/api`).

| Área        | Exemplos |
|-------------|----------|
| Auth        | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Chat        | `POST /chat` (`message`, `session_id?`, `context_chunks?`, `save_session?`) |
| Busca       | `POST /search` (`query`, `top_k`) |
| Sessões     | `POST /sessions/create`, `GET /sessions`, `GET /sessions/:id` |
| Admin users | `GET /admin/users`, roles, etc. |
| Chunks      | `GET/POST /admin/chunks/...` (stats, upload, process, documents, reindex) |
| Embeddings  | `GET /admin/embeddings/stats`, `.../sync`, `POST .../rebuild`, `.../index-pending`, `.../search` |
| Health      | `GET /health` |

Rotas de admin exigem usuário com role `admin`.

---

## Desenvolvimento

### Backend (hot-reload opcional)

No `docker-compose.yml`, descomente o mount:

```yaml
# - ./backend:/app/backend
```

Reinicie:

```bash
docker compose up -d backend
```

### Frontend

O build Docker usa contexto `./frontend` (mais rápido). Em desenvolvimento local:

```bash
cd frontend
npm install
npm run dev
```

Ajuste `VITE_API_URL` se necessário (proxy/nginx em produção aponta `/api` para o backend).

### Nota sobre WSL + `/mnt/c`

Projetos no disco Windows (`/mnt/c/...`) deixam o `docker compose build` mais lento. Preferível clonar em filesystem Linux (`~/projetos/...`) para builds mais rápidos.

---

## Comandos úteis

```bash
# Status
docker compose ps

# Logs
docker compose logs -f backend
docker compose logs -f frontend

# Rebuild só frontend / só backend
docker compose build --pull=false frontend && docker compose up -d frontend
docker compose build --pull=false backend && docker compose up -d backend

# Shell no backend
docker compose exec backend bash

# Reiniciar backend (ex.: após rebuild grande de embeddings)
docker compose restart backend
```

---

## Troubleshooting

| Problema | O que fazer |
|----------|-------------|
| Chat diz que “não encontrou” mas embeddings estão 100% | Rebuild no admin e `docker compose restart backend` (cliente Chroma em memória) |
| Backend unhealthy / Gemini | Confira `GEMINI_API_KEY` no `.env` e logs: `docker compose logs -f backend` |
| MongoDB não fica healthy | Aguarde o `start_period`; verifique porta 27017 livre |
| Busca em Documentos vazia | Confirme coleção no painel Embeddings; API usa o mesmo Chroma do RAG |
| Build frontend muito lento | Use o contexto `./frontend`; evite `/mnt/c` se possível |
| Volume “preso” com base antiga | `docker compose down` e, se necessário, remova volumes `chroma_data` / `chunks_data` (apaga dados) |

---

## Licença

Veja o arquivo [LICENSE](./LICENSE) na raiz do repositório.

---

**IAgent UFFS** — Assistente Virtual Inteligente · Universidade Federal da Fronteira Sul  
Desenvolvido por **Angemydelson Saint-Bert**
