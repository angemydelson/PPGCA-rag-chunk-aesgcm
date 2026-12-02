"""
Session Controller - Gerenciamento de sessões de chat
"""

from datetime import datetime
from typing import List, Dict, Optional
from app.services.mongodb_service import MongoDBSessionService
from app.utils.logger import setup_logger

logger = setup_logger('session_controller')


class SessionController:
    """Controller para operações de sessões de chat"""
    
    def __init__(self):
        """Inicializa o controller"""
        self.session_service = MongoDBSessionService()
    
    def create_session(self, user_id: str, title: Optional[str] = None) -> Dict:
        """
        Cria uma nova sessão de chat
        
        Args:
            user_id: ID do usuário
            title: Título opcional da sessão
            
        Returns:
            Dict com session_id e informações da sessão
        """
        try:
            if not self.session_service:
                raise ValueError("Session service not available")
            
            if not title:
                title = f'Nova Conversa - {datetime.now().strftime("%d/%m/%Y %H:%M")}'
            
            session_id = self.session_service.create_session(user_id=user_id, title=title)
            
            logger.info(f"Session created: {session_id} for user: {user_id}")
            
            return {
                'session_id': session_id,
                'title': title,
                'message': 'Session created successfully',
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            raise
    
    def get_user_sessions(self, user_id: Optional[str]) -> Dict:
        """
        Lista todas as sessões de um usuário ou sessões públicas
        
        Args:
            user_id: ID do usuário (None para sessões públicas)
            
        Returns:
            Dict com lista de sessões
        """
        try:
            if not self.session_service:
                raise ValueError("Session service not available")
            
            sessions = []
            
            if user_id:
                # Busca IDs das sessões do usuário
                from app.services.mongodb_service import get_user_sessions
                session_ids = get_user_sessions(user_id)
                
                for sid in session_ids:
                    session = self.session_service.get_session(sid)
                    if session:
                        sessions.append(self._format_session(session))
            else:
                # Busca todas as sessões públicas (user_id = None)
                from app.services.mongodb_service import get_sessions_collection
                collection = get_sessions_collection()
                public_sessions = collection.find({'user_id': None}).sort('updated_at', -1).limit(50)
                
                for doc in public_sessions:
                    messages = []
                    for msg_dict in doc.get('messages', []):
                        messages.append({
                            'role': msg_dict.get('role'),
                            'content': msg_dict.get('content'),
                            'timestamp': msg_dict.get('timestamp'),
                            'sources': msg_dict.get('sources')
                        })
                    
                    sessions.append({
                        'session_id': doc.get('session_id'),
                        'user_id': doc.get('user_id'),
                        'title': doc.get('title'),
                        'messages': messages,
                        'created_at': doc.get('created_at').isoformat() if doc.get('created_at') else None,
                        'updated_at': doc.get('updated_at').isoformat() if doc.get('updated_at') else None,
                        'metadata': doc.get('metadata', {})
                    })
            
            # Ordena por data de atualização (mais recente primeiro)
            sessions.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
            
            logger.info(f"Listed {len(sessions)} sessions for user: {user_id}")
            
            return {
                'sessions': sessions,
                'total': len(sessions)
            }
            
        except Exception as e:
            logger.error(f"Error listing sessions: {e}")
            raise
    
    def _format_session(self, session) -> Dict:
        """Formata uma sessão para retorno"""
        messages = []
        for msg in session.messages:
            messages.append({
                'role': msg.role,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'sources': msg.sources
            })
        
        return {
            'session_id': session.session_id,
            'user_id': session.user_id,
            'title': session.title,
            'messages': messages,
            'created_at': session.created_at.isoformat(),
            'updated_at': session.updated_at.isoformat(),
            'metadata': session.metadata
        }
    
    def get_session(self, session_id: str, user_id: str) -> Optional[Dict]:
        """
        Recupera uma sessão específica
        
        Args:
            session_id: ID da sessão
            user_id: ID do usuário (para verificação de permissão)
            
        Returns:
            Dict com dados da sessão ou None
        """
        try:
            if not self.session_service:
                raise ValueError("Session service not available")
            
            # Verifica se a sessão pertence ao usuário
            from app.services.mongodb_service import get_user_sessions
            session_ids = get_user_sessions(user_id)
            
            if session_id not in session_ids:
                logger.warning(f"User {user_id} tried to access session {session_id} without permission")
                return None
            
            session = self.session_service.get_session(session_id)
            if not session:
                return None
            
            # Converter para dict
            messages = []
            for msg in session.messages:
                messages.append({
                    'role': msg.role,
                    'content': msg.content,
                    'timestamp': msg.timestamp.isoformat(),
                    'sources': msg.sources
                })
            
            logger.info(f"Retrieved session {session_id} for user {user_id}")
            
            return {
                'session_id': session.session_id,
                'user_id': session.user_id,
                'title': session.title,
                'messages': messages,
                'created_at': session.created_at.isoformat(),
                'updated_at': session.updated_at.isoformat(),
                'metadata': session.metadata
            }
            
        except Exception as e:
            logger.error(f"Error retrieving session: {e}")
            raise
    
    def delete_session(self, session_id: str, user_id: str) -> bool:
        """
        Deleta uma sessão
        
        Args:
            session_id: ID da sessão
            user_id: ID do usuário (para verificação de permissão)
            
        Returns:
            True se deletada com sucesso
        """
        try:
            if not self.session_service:
                raise ValueError("Session service not available")
            
            # Verifica se a sessão pertence ao usuário
            from app.services.mongodb_service import get_user_sessions
            session_ids = get_user_sessions(user_id)
            
            if session_id not in session_ids:
                logger.warning(f"User {user_id} tried to delete session {session_id} without permission")
                return False
            
            deleted = self.session_service.delete_session(session_id)
            
            if deleted:
                logger.info(f"Session {session_id} deleted by user {user_id}")
            
            return deleted
            
        except Exception as e:
            logger.error(f"Error deleting session: {e}")
            raise
    
    def clear_session(self, session_id: str, user_id: str) -> bool:
        """
        Limpa o histórico de uma sessão mantendo a sessão ativa
        
        Args:
            session_id: ID da sessão
            user_id: ID do usuário (para verificação de permissão)
            
        Returns:
            True se limpa com sucesso
        """
        try:
            if not self.session_service:
                raise ValueError("Session service not available")
            
            # Verifica se a sessão pertence ao usuário
            from app.services.mongodb_service import get_user_sessions
            session_ids = get_user_sessions(user_id)
            
            if session_id not in session_ids:
                logger.warning(f"User {user_id} tried to clear session {session_id} without permission")
                return False
            
            cleared = self.session_service.clear_session(session_id)
            
            if cleared:
                logger.info(f"Session {session_id} cleared by user {user_id}")
            
            return cleared
            
        except Exception as e:
            logger.error(f"Error clearing session: {e}")
            raise
    
    def get_session_stats(self, session_id: str, user_id: str) -> Optional[Dict]:
        """
        Obtém estatísticas de uma sessão
        
        Args:
            session_id: ID da sessão
            user_id: ID do usuário (para verificação de permissão)
            
        Returns:
            Dict com estatísticas ou None
        """
        try:
            # Verifica se a sessão pertence ao usuário
            from app.services.mongodb_service import get_user_sessions
            session_ids = get_user_sessions(user_id)
            
            if session_id not in session_ids:
                return None
            
            # Busca estatísticas do serviço RAG
            from app.services.rag_service import GeminiRAGService
            rag_service = GeminiRAGService()
            stats = rag_service.get_session_stats(session_id)
            
            logger.info(f"Retrieved stats for session {session_id}")
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting session stats: {e}")
            raise
