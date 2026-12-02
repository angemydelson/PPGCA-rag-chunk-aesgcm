// Script de inicialização do MongoDB
// Este script será executado quando o container for criado pela primeira vez

// Criar usuário específico para a aplicação
db = db.getSiblingDB("uffs_rag_system");

db.createUser({
  user: "rag_user",
  pwd: "rag_password_123",
  roles: [
    {
      role: "readWrite",
      db: "uffs_rag_system",
    },
  ],
});

// Criar coleções iniciais
db.createCollection("chat_sessions");

// Criar índices para otimização
db.chat_sessions.createIndex({ session_id: 1 }, { unique: true });
db.chat_sessions.createIndex({ user_id: 1 });
db.chat_sessions.createIndex({ created_at: -1 });
db.chat_sessions.createIndex({ updated_at: -1 });

print("✅ MongoDB inicializado com usuário e coleções");
print("📚 Database: uffs_rag_system");
print("👤 User: rag_user");
print("🔐 Password: rag_password_123");
print("📋 Collection: chat_sessions com índices criados");
