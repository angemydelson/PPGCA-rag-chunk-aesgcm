# IAgent UFFS Backend

Backend robusto para o sistema IAgent UFFS, focado em processamento de documentos, chat inteligente e integração com bancos de dados.

## 🚀 Tecnologias

- **Python 3.11**
- **Flask** (API REST)
- **MongoDB** (persistência de dados)
- **ChromaDB** (busca semântica)
- **JWT** (autenticação)
- **Docker** e **Docker Compose**
- **Nginx** (reverse proxy)
- **LangChain** (IA e embeddings)

## 📦 Instalação

```bash
# Clone o repositório
 git clone https://github.com/angemydelson/TCC-2-UFFS.git
 cd TCC-2-UFFS/backend

# Instale as dependências
 pip install -r requirements.txt
```

## 🔧 Configuração

- Configure variáveis de ambiente em `.env` ou diretamente no Render/Docker.
- Exemplo de variáveis:
  - `MONGO_URI=mongodb://localhost:27017/uffs_rag_db`
  - `SECRET_KEY=algumasecret`
  - `CHROMA_DB_PATH=...`

## 🏃 Executar

### Local
```bash
python run.py
```
Acesse: http://localhost:5000

### Docker
```bash
docker compose up --build
```

## 📁 Estrutura do Projeto

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── controllers/
│   ├── models/
│   ├── services/
│   └── utils/
├── chroma_db/
├── requirements.txt
├── run.py
├── Dockerfile
├── README.md
└── ...
```

## 🔌 Endpoints Principais

- `GET /health` — Status do sistema
- `GET /stats` — Estatísticas
- `POST /chat` — Enviar mensagem ao assistente
- `POST /search` — Buscar documentos
- `POST /sessions` — Criar sessão
- `GET /sessions/:id` — Recuperar sessão
- `GET /users/:id/sessions` — Listar sessões

## 🛡️ Autenticação

- JWT para autenticação de usuários e proteção de rotas.
- Exemplo de uso: enviar token no header `Authorization: Bearer <token>`

## 🗄️ Banco de Dados

- MongoDB para usuários, sessões e estatísticas.
- ChromaDB para busca semântica e embeddings.

## 🐳 Docker & Deploy

- Use o `docker-compose.yml` para subir backend, frontend e banco juntos.
- Para deploy em produção, configure variáveis de ambiente e volumes.
- Exemplo de build e deploy:
  ```bash
  docker compose up --build -d
  ```
- Para hospedar no Render, basta conectar o repositório e configurar o build/start command.

## 🔧 Troubleshooting

- Verifique logs do container com:
  ```bash
  docker compose logs backend
  ```
- Erro de conexão com MongoDB: revise URI e permissões.
- Erro de CORS: ajuste configurações do Flask.

## 📝 Próximas Melhorias

- [ ] Upload de documentos
- [ ] Exportação de conversas
- [ ] Dashboard administrativo
- [ ] Integração com outros bancos
- [ ] Testes automatizados

## 🤝 Contribuindo

1. Fork o repositório
2. Crie uma branch (`git checkout -b feature/NovaFuncionalidade`)
3. Commit suas mudanças (`git commit -m 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/NovaFuncionalidade`)
5. Abra um Pull Request

## 📄 Licença

© 2026 IAgent UFFS - Todos os direitos reservados

---

**Desenvolvido com ❤️ para a Universidade Federal da Fronteira Sul**
