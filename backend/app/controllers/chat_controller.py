"""
Controller de Chat
"""

from typing import Optional
from datetime import datetime
from app.services.rag_service import GeminiRAGService, ChatResponse
from app.services.mongodb_service import MongoDBSessionService
from app.controllers.auth_controller import AuthController
from app.config import config
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class ChatController:
    """Controller para operações de chat"""
    
    def __init__(self):
        """Inicializa serviços"""
        self.rag_service: Optional[GeminiRAGService] = None
        self.session_service: Optional[MongoDBSessionService] = None
        self._initialize_services()
    
    def _initialize_services(self):
        """Inicializa os serviços necessários"""
        try:
            # Inicializar MongoDB session service
            if config.MONGODB_URI:
                self.session_service = MongoDBSessionService(
                    mongo_uri=config.MONGODB_URI
                )
                logger.info("MongoDB session service inicializado")
            else:
                logger.warning("MONGODB_URI não configurada")
        
        except Exception as e:
            logger.error(f"Erro ao inicializar MongoDB: {e}")
            self.session_service = None
        
        try:
            # Inicializar RAG service
            if config.GEMINI_API_KEY:
                self.rag_service = GeminiRAGService(
                    gemini_api_key=config.GEMINI_API_KEY,
                    model_name=config.GEMINI_MODEL,
                    embeddings_db_path=config.EMBEDDINGS_PATH,
                    max_context_chunks=config.MAX_CONTEXT_CHUNKS,
                    session_service=self.session_service
                )
                logger.info("RAG service inicializado")
            else:
                logger.warning("GEMINI_API_KEY não configurada")
        
        except Exception as e:
            logger.error(f"Erro ao inicializar RAG service: {e}")
            self.rag_service = None
    
    def send_message(
        self,
        message: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        save_session: bool = True,
        context_chunks: Optional[int] = None,
    ) -> dict:
        """
        Envia uma mensagem e obtém resposta
        
        Args:
            message: Mensagem do usuário
            session_id: ID da sessão (opcional)
            user_id: ID do usuário (opcional, para salvar sessão)
            save_session: Se deve salvar na sessão
            context_chunks: Quantidade de chunks no retrieval (opcional)
            
        Returns:
            Resposta formatada
            
        Raises:
            ValueError: Se RAG service não disponível
        """
        if not self.rag_service:
            raise ValueError("RAG service não disponível. Verifique GEMINI_API_KEY.")
        
        # Criar ou recuperar sessão se necessário
        if save_session and self.session_service and user_id:
            if not session_id:
                # Criar nova sessão
                session_id = self.session_service.create_session(
                    user_id=user_id,
                    title=message[:50]  # Usa início da mensagem como título
                )
                # Vincular ao usuário
                AuthController.link_session_to_user(user_id, session_id)
                logger.info(f"Nova sessão criada: {session_id}")
            else:
                # Verificar se sessão existe
                existing = self.session_service.get_session(session_id)
                if not existing:
                    session_id = self.session_service.create_session(
                        user_id=user_id,
                        title=message[:50]
                    )
                    AuthController.link_session_to_user(user_id, session_id)
                    logger.info(f"Sessão recriada: {session_id}")
        
        # Processar mensagem com RAG
        response: ChatResponse = self.rag_service.chat(
            message,
            session_id=session_id,
            context_chunks=context_chunks,
        )
        
        return {
            "message": message,
            "answer": response.answer,
            "sources": response.sources,
            "session_id": response.session_id,
            "processing_time_seconds": response.processing_time,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def get_health_status(self) -> dict:
        """
        Verifica status dos serviços
        
        Returns:
            Status dos componentes
        """
        status = {
            "timestamp": datetime.utcnow().isoformat(),
            "rag_service": "offline",
            "session_service": "offline"
        }
        
        if self.rag_service:
            try:
                health = self.rag_service.health_check()
                status["rag_service"] = health.get("status", "unknown")
                status["rag_details"] = health
            except Exception as e:
                logger.error(f"Erro no health check RAG: {e}")
                status["rag_service"] = "error"
        
        if self.session_service:
            try:
                health = self.session_service.health_check()
                status["session_service"] = health.get("status", "unknown")
                status["session_details"] = health
            except Exception as e:
                logger.error(f"Erro no health check Session: {e}")
                status["session_service"] = "error"
        
        # Status geral
        if status["rag_service"] == "healthy" and status["session_service"] == "healthy":
            status["overall"] = "healthy"
        elif status["rag_service"] == "healthy":
            status["overall"] = "partial"
        else:
            status["overall"] = "offline"
        
        return status

# Instância global do controller
chat_controller = ChatController()
