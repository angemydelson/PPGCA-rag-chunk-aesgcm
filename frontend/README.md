
# IAgent UFFS Frontend

Frontend moderno para o sistema IAgent UFFS - Assistente Inteligente para documentos institucionais da UFFS.

## 🚀 Tecnologias

- **React 18** + **TypeScript**
- **Vite** - Build tool ultrarrápido
- **TailwindCSS** - Estilização moderna
- **Zustand** - Gerenciamento de estado
- **React Router** - Navegação
- **Axios** - Cliente HTTP
- **React Markdown** - Renderização de markdown
- **Lucide React** - Ícones modernos

## 📦 Instalação

```bash
# Instalar dependências
npm install

# Ou com yarn
yarn install
```

## 🔧 Configuração

Crie um arquivo `.env` na raiz do frontend:

```env
VITE_API_URL=http://localhost:5000
```

## 🏃 Executar

### Desenvolvimento

```bash
npm run dev
```

Acesse: http://localhost:3000

### Build para Produção

```bash
npm run build
```

### Preview da Build

```bash
npm run preview
```

## 🎨 Características

### ✨ Interface Moderna

- Design similar ao ChatGPT
- Tema escuro/claro automático
- Animações suaves
- Responsivo (mobile-first)

### 💬 Chat Inteligente

- Conversação contextual
- Markdown com syntax highlighting
- Fontes citadas nas respostas
- Histórico de conversas
- Indicador de digitação

### 📊 Funcionalidades

- **Chat**: Converse com o assistente IA
- **Sessões**: Histórico de conversas
- **Documentos**: Busca semântica
- **Estatísticas**: Métricas do sistema


### 🎯 Características IAgent UFFS

- Cores modernas e neutras
- Branding IAgent UFFS
- Foco em documentos institucionais da UFFS
- Interface em português

## 📁 Estrutura do Projeto

```
frontend/
├── src/
│   ├── components/          # Componentes React
│   │   ├── Layout.tsx
│   │   ├── Sidebar.tsx
│   │   ├── Header.tsx
│   │   ├── Message.tsx
│   │   ├── ChatInput.tsx
│   │   └── TypingIndicator.tsx
│   │
│   ├── pages/               # Páginas da aplicação
│   │   ├── ChatPage.tsx
│   │   ├── SessionsPage.tsx
│   │   ├── DocumentsPage.tsx
│   │   └── StatsPage.tsx
│   │
│   ├── services/            # Integração com API
│   │   └── api.ts
│   │
│   ├── stores/              # Estado global (Zustand)
│   │   └── chatStore.ts
│   │
│   ├── types/               # TypeScript types
│   │   └── index.ts
│   │
│   ├── App.tsx              # Componente principal
│   ├── main.tsx             # Entry point
│   └── index.css            # Estilos globais
│
├── public/                  # Arquivos estáticos
├── index.html
├── package.json
├── vite.config.ts
├── tailwind.config.js
└── tsconfig.json
```

## 🔌 Integração com Backend

O frontend se comunica com o backend através da API REST:

- **Base URL**: http://localhost:5000
- **Proxy**: Configurado no Vite para `/api`

### Endpoints Utilizados:

```typescript
GET  /health              # Status do sistema
GET  /stats               # Estatísticas
POST /chat                # Enviar mensagem
POST /search              # Buscar documentos
POST /sessions            # Criar sessão
GET  /sessions/:id        # Recuperar sessão
GET  /users/:id/sessions  # Listar sessões
```


## 🎨 Customização de Cores

As cores do IAgent UFFS podem ser ajustadas em `tailwind.config.js` conforme a identidade institucional (#0F172A, #1E293B, #16A34A, #22C55E).

## 📱 Componentes Principais

### ChatPage

Tela principal de conversação com o assistente.

### Message

Componente de mensagem com suporte a markdown e fontes.

### ChatInput

Input de mensagem com suporte a Shift+Enter para múltiplas linhas.

### Sidebar

Navegação lateral com menu e botão de nova conversa.

## 🚀 Deploy

### Opção 1: Servir com Backend

```bash
npm run build
# Copiar dist/ para backend/static/
```

### Opção 2: Servidor Independente

```bash
npm run build
npx serve -s dist -l 3000
```

### Opção 3: Docker

```dockerfile
FROM node:18-alpine as build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

## 🔧 Troubleshooting

### Erro de CORS

Certifique-se que o backend tem CORS habilitado para `http://localhost:3000`

### API não conecta

Verifique se o backend está rodando em `http://localhost:5000`

### Build falha

Limpe o cache:

```bash
rm -rf node_modules dist
npm install
npm run build
```

## 📝 Próximas Melhorias

- [ ] Autenticação de usuários
- [ ] Upload de documentos
- [ ] Exportar conversas
- [ ] Temas personalizáveis
- [ ] PWA (Progressive Web App)
- [ ] Notificações push
- [ ] Modo offline

## 🤝 Contribuindo

1. Clone o repositório
2. Crie uma branch (`git checkout -b feature/NovaFuncionalidade`)
3. Commit suas mudanças (`git commit -m 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/NovaFuncionalidade`)
5. Abra um Pull Request

## 📄 Licença


© 2026 IAgent UFFS - Todos os direitos reservados

---

**Desenvolvido com ❤️ para a Universidade Federal da Fronteira Sul**
