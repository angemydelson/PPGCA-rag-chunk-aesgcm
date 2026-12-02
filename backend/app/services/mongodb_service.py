#!/usr/bin/env python3
"""
Serviço de gerenciamento de sessões e contexto de conversa com MongoDB Atlas
"""

import os
import logging
import certifi
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import uuid
from pymongo import MongoClient
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ChatMessage:
    """Estrutura de uma mensagem no chat"""
    role: str  # 'user' ou 'assistant'
    content: str
    timestamp: datetime
    sources: Optional[List[Dict[str, str]]] = None

@dataclass
class ChatSession:
    """Estrutura de uma sessão de chat"""
    session_id: str
    user_id: Optional[str]
    title: str
    messages: List[ChatMessage]
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any]

class MongoDBSessionService:
    """
    Serviço para gerenciar sessões de chat com contexto no MongoDB Atlas
    """
    
    def __init__(
        self,
        mongo_uri: Optional[str] = None,
        database_name: str = "uffs_rag_system",
        collection_name: str = "chat_sessions"
    ):
        """
        Inicializa o serviço de sessões MongoDB
        
        Args:
            mongo_uri: URI de conexão do MongoDB (ou usar variável de ambiente)
            database_name: Nome do banco de dados
            collection_name: Nome da coleção de sessões
        """
        self.database_name = database_name
        self.collection_name = collection_name
        
        # Configurar conexão MongoDB
        uri = mongo_uri or os.getenv('MONGODB_URI')
        if not uri:
            raise ValueError(
                "URI do MongoDB não fornecida. "
                "Use MONGODB_URI como variável de ambiente ou forneça diretamente."
            )
        
        try:
            # Para MongoDB local/container, não precisa do certifi (SSL)
            if "localhost" in uri or "127.0.0.1" in uri or "mongodb:" in uri or "tls=false" in uri.lower():
                self.client = MongoClient(uri)
            else:
                # Para MongoDB Atlas (se usado), manter SSL
                self.client = MongoClient(uri, tlsCAFile=certifi.where())
                
            self.db = self.client[database_name]
            self.collection = self.db[collection_name]
            
            # Criar índices para otimização
            self.collection.create_index("session_id", unique=True)
            self.collection.create_index("user_id")
            self.collection.create_index("created_at")
            
            # Testar conexão
            self.client.admin.command('ping')
            logger.info(f"Conexão MongoDB estabelecida: {database_name}.{collection_name}")
            
        except Exception as e:
            logger.error(f"Erro ao conectar no MongoDB: {e}")
            raise
    
    def create_session(
        self, 
        user_id: Optional[str] = None, 
        title: Optional[str] = None
    ) -> str:
        """
        Cria uma nova sessão de chat
        
        Args:
            user_id: ID do usuário (opcional)
            title: Título da sessão (opcional)
            
        Returns:
            ID da sessão criada
        """
        session_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        session = ChatSession(
            session_id=session_id,
            user_id=user_id,
            title=title or f"Conversa {now.strftime('%d/%m/%Y %H:%M')}",
            messages=[],
            created_at=now,
            updated_at=now,
            metadata={}
        )
        
        # Converter para dict e inserir
        session_dict = asdict(session)
        session_dict['messages'] = []  # Lista vazia inicialmente
        
        try:
            self.collection.insert_one(session_dict)
            logger.info(f"Sessão criada: {session_id}")
            return session_id
            
        except Exception as e:
            logger.error(f"Erro ao criar sessão: {e}")
            raise
    
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """
        Recupera uma sessão pelo ID
        
        Args:
            session_id: ID da sessão
            
        Returns:
            Sessão encontrada ou None
        """
        try:
            doc = self.collection.find_one({"session_id": session_id})
            if not doc:
                return None
            
            # Converter mensagens
            messages = []
            for msg_dict in doc.get('messages', []):
                message = ChatMessage(
                    role=msg_dict['role'],
                    content=msg_dict['content'],
                    timestamp=msg_dict['timestamp'],
                    sources=msg_dict.get('sources')
                )
                messages.append(message)
            
            session = ChatSession(
                session_id=doc['session_id'],
                user_id=doc.get('user_id'),
                title=doc['title'],
                messages=messages,
                created_at=doc['created_at'],
                updated_at=doc['updated_at'],
                metadata=doc.get('metadata', {})
            )
            
            return session
            
        except Exception as e:
            logger.error(f"Erro ao recuperar sessão {session_id}: {e}")
            return None
    
    def add_message(
        self, 
        session_id: str, 
        role: str, 
        content: str,
        sources: Optional[List[Dict[str, str]]] = None
    ) -> bool:
        """
        Adiciona uma mensagem à sessão
        
        Args:
            session_id: ID da sessão
            role: 'user' ou 'assistant'
            content: Conteúdo da mensagem
            sources: Fontes da resposta (opcional)
            
        Returns:
            True se adicionado com sucesso
        """
        message = {
            'role': role,
            'content': content,
            'timestamp': datetime.utcnow(),
            'sources': sources
        }
        
        try:
            result = self.collection.update_one(
                {"session_id": session_id},
                {
                    "$push": {"messages": message},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
            
            if result.modified_count > 0:
                logger.info(f"Mensagem adicionada à sessão {session_id}")
                return True
            else:
                logger.warning(f"Sessão não encontrada: {session_id}")
                return False
                
        except Exception as e:
            logger.error(f"Erro ao adicionar mensagem: {e}")
            return False
    
    def get_conversation_context(
        self, 
        session_id: str, 
        max_messages: int = 10
    ) -> List[Dict[str, str]]:
        """
        Recupera o contexto da conversa (últimas mensagens)
        
        Args:
            session_id: ID da sessão
            max_messages: Máximo de mensagens a retornar
            
        Returns:
            Lista de mensagens formatadas para o contexto com timestamp
        """
        session = self.get_session(session_id)
        if not session:
            return []
        
        # Pegar as últimas mensagens
        recent_messages = session.messages[-max_messages:] if session.messages else []
        
        context = []
        for msg in recent_messages:
            context.append({
                'role': msg.role,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat() if isinstance(msg.timestamp, datetime) else str(msg.timestamp)
            })
        
        return context
    
    def list_user_sessions(
        self, 
        user_id: str, 
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Lista as sessões de um usuário
        
        Args:
            user_id: ID do usuário
            limit: Limite de sessões a retornar
            
        Returns:
            Lista de sessões resumidas
        """
        try:
            cursor = self.collection.find(
                {"user_id": user_id},
                {
                    "session_id": 1,
                    "title": 1,
                    "created_at": 1,
                    "updated_at": 1,
                    "messages": {"$slice": 1}  # Primeira mensagem apenas
                }
            ).sort("updated_at", -1).limit(limit)
            
            sessions = []
            for doc in cursor:
                first_message = doc.get('messages', [{}])[0] if doc.get('messages') else {}
                sessions.append({
                    'session_id': doc['session_id'],
                    'title': doc['title'],
                    'created_at': doc['created_at'],
                    'updated_at': doc['updated_at'],
                    'preview': first_message.get('content', '')[:100] + '...'
                })
            
            return sessions
            
        except Exception as e:
            logger.error(f"Erro ao listar sessões do usuário {user_id}: {e}")
            return []
    
    def delete_session(self, session_id: str) -> bool:
        """
        Deleta uma sessão
        
        Args:
            session_id: ID da sessão
            
        Returns:
            True se deletado com sucesso
        """
        try:
            result = self.collection.delete_one({"session_id": session_id})
            if result.deleted_count > 0:
                logger.info(f"Sessão deletada: {session_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Erro ao deletar sessão {session_id}: {e}")
            return False
    
    def cleanup_old_sessions(self, days: int = 30) -> int:
        """
        Remove sessões antigas
        
        Args:
            days: Sessões mais antigas que X dias serão removidas
            
        Returns:
            Número de sessões removidas
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        try:
            result = self.collection.delete_many({
                "updated_at": {"$lt": cutoff_date}
            })
            
            count = result.deleted_count
            logger.info(f"Removidas {count} sessões antigas (>{days} dias)")
            return count
            
        except Exception as e:
            logger.error(f"Erro ao limpar sessões antigas: {e}")
            return 0
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Estatísticas das sessões
        
        Returns:
            Estatísticas do banco
        """
        try:
            total_sessions = self.collection.count_documents({})
            active_sessions = self.collection.count_documents({
                "updated_at": {"$gte": datetime.utcnow() - timedelta(days=1)}
            })
            
            # Pipeline de agregação para estatísticas avançadas
            pipeline = [
                {
                    "$project": {
                        "message_count": {"$size": "$messages"},
                        "created_at": 1
                    }
                },
                {
                    "$group": {
                        "_id": None,
                        "avg_messages": {"$avg": "$message_count"},
                        "total_messages": {"$sum": "$message_count"}
                    }
                }
            ]
            
            agg_result = list(self.collection.aggregate(pipeline))
            avg_messages = agg_result[0]['avg_messages'] if agg_result else 0
            total_messages = agg_result[0]['total_messages'] if agg_result else 0
            
            return {
                'total_sessions': total_sessions,
                'active_sessions_24h': active_sessions,
                'total_messages': total_messages,
                'avg_messages_per_session': round(avg_messages, 2),
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas: {e}")
            return {'error': str(e)}
    
    def health_check(self) -> Dict[str, Any]:
        """
        Verifica se o serviço está funcionando
        
        Returns:
            Status do serviço
        """
        try:
            # Teste de ping
            self.client.admin.command('ping')
            
            # Contar documentos
            count = self.collection.count_documents({})
            
            return {
                'status': 'healthy',
                'database': self.database_name,
                'collection': self.collection_name,
                'total_sessions': count,
                'connected': True
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'connected': False
            }
    
    def clear_session(self, session_id: str) -> bool:
        """
        Limpa as mensagens de uma sessão mantendo a sessão ativa
        
        Args:
            session_id: ID da sessão a ser limpa
            
        Returns:
            True se limpo com sucesso
        """
        try:
            result = self.collection.update_one(
                {"session_id": session_id},
                {
                    "$set": {
                        "messages": [],
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            if result.modified_count > 0:
                logger.info(f"Histórico da sessão limpo: {session_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Erro ao limpar sessão {session_id}: {e}")
            return False

# Exemplo de uso
def main():
    """Função de exemplo"""
    import os
    
    # Configurar URI do MongoDB (substitua pela sua URI)
    os.environ['MONGODB_URI'] = 'mongodb+srv://usuario:senha@cluster.mongodb.net/?retryWrites=true&w=majority'
    
    try:
        # Inicializar serviço
        session_service = MongoDBSessionService()
        
        # Teste de saúde
        health = session_service.health_check()
        print("Status do MongoDB:", health)
        
        # Criar sessão
        session_id = session_service.create_session(
            user_id="user123",
            title="Teste de Chat com Contexto"
        )
        print(f"Sessão criada: {session_id}")
        
        # Adicionar mensagens
        session_service.add_message(session_id, "user", "Olá, como funciona a Mesa Virtual?")
        session_service.add_message(
            session_id, 
            "assistant", 
            "A Mesa Virtual é um sistema para...",
            sources=[{"filename": "mesa-virtual.pdf", "chunk_id": "1"}]
        )
        
        # Recuperar contexto
        context = session_service.get_conversation_context(session_id)
        print("Contexto da conversa:", context)
        
        # Estatísticas
        stats = session_service.get_stats()
        print("Estatísticas:", stats)
        
        # Limpar histórico da sessão
        session_service.clear_session(session_id)
        print(f"Histórico da sessão {session_id} limpo.")
        
    except Exception as e:
        print(f"Erro: {e}")

if __name__ == "__main__":
    main()


# ===============================================
# Funções Helper para Acesso a Coleções
# ===============================================

# Cliente MongoDB global
_mongo_client = None
_mongo_db = None

def get_mongo_client():
    """Retorna o cliente MongoDB global"""
    global _mongo_client, _mongo_db
    
    if _mongo_client is None:
        uri = os.getenv('MONGODB_URI')
        if not uri:
            raise ValueError("MONGODB_URI não configurada")
        
        # Para MongoDB local/container, não precisa do certifi (SSL)
        if "localhost" in uri or "127.0.0.1" in uri or "mongodb:" in uri or "tls=false" in uri.lower():
            _mongo_client = MongoClient(uri)
        else:
            # Para MongoDB Atlas (se usado), manter SSL
            _mongo_client = MongoClient(uri, tlsCAFile=certifi.where())
        
        _mongo_db = _mongo_client['uffs_rag_system']
        logger.info("Cliente MongoDB global inicializado")
    
    return _mongo_client, _mongo_db


def get_database():
    """Retorna o database MongoDB"""
    _, db = get_mongo_client()
    return db


def get_users_collection():
    """Retorna a coleção de usuários"""
    _, db = get_mongo_client()
    return db.users


def get_sessions_collection():
    """Retorna a coleção de sessões"""
    _, db = get_mongo_client()
    return db.chat_sessions


def get_user_sessions(user_id: str) -> List[str]:
    """
    Retorna lista de IDs de sessões de um usuário
    
    Args:
        user_id: ID do usuário
        
    Returns:
        Lista de session_ids
    """
    from bson import ObjectId
    users_collection = get_users_collection()
    
    # Tenta buscar por _id como ObjectId primeiro, depois como string
    try:
        user = users_collection.find_one({'_id': ObjectId(user_id)})
    except:
        user = users_collection.find_one({'_id': user_id})
    
    if not user:
        logger.warning(f"Usuário não encontrado: {user_id}")
        return []
    
    sessions = user.get('sessions', [])
    logger.info(f"Encontradas {len(sessions)} sessões para usuário {user_id}")
    return sessions


def link_session_to_user(user_id: str, session_id: str) -> bool:
    """
    Vincula uma sessão a um usuário
    
    Args:
        user_id: ID do usuário
        session_id: ID da sessão
        
    Returns:
        True se vinculado com sucesso
    """
    from bson import ObjectId
    try:
        users_collection = get_users_collection()
        
        # Tenta buscar por _id como ObjectId primeiro, depois como string
        try:
            result = users_collection.update_one(
                {'_id': ObjectId(user_id)},
                {
                    '$addToSet': {'sessions': session_id},
                    '$set': {'updated_at': datetime.utcnow()}
                }
            )
        except:
            result = users_collection.update_one(
                {'_id': user_id},
                {
                    '$addToSet': {'sessions': session_id},
                    '$set': {'updated_at': datetime.utcnow()}
                }
            )
        
        success = result.modified_count > 0 or result.matched_count > 0
        if success:
            logger.info(f"Sessão {session_id} vinculada ao usuário {user_id}")
        else:
            logger.warning(f"Falha ao vincular sessão {session_id} ao usuário {user_id}")
        return success
    except Exception as e:
        logger.error(f"Erro ao vincular sessão ao usuário: {e}", exc_info=True)
        return False
