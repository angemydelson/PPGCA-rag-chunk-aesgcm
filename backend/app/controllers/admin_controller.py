"""
Admin Controller - Gerenciamento administrativo de usuários
"""

from datetime import datetime
from typing import List, Dict, Optional, Any
from app.services.mongodb_service import get_users_collection
from app.controllers.auth_controller import AuthController
from app.utils.logger import setup_logger

logger = setup_logger('admin_controller')


class AdminController:
    """Controller para operações administrativas"""
    
    def __init__(self):
        """Inicializa o controller"""
        self.auth_controller = AuthController()
    
    def get_all_users(self) -> List[Dict]:
        """
        Lista todos os usuários do sistema
        
        Returns:
            Lista de usuários (sem password_hash)
        """
        try:
            users_collection = get_users_collection()
            users = list(users_collection.find({}, {'password_hash': 0}))
            
            # Converte ObjectId para string
            for user in users:
                user['_id'] = str(user['_id'])
            
            logger.info(f"Listed {len(users)} users")
            
            return users
            
        except Exception as e:
            logger.error(f"Error listing users: {e}")
            raise
    
    def create_user(self, username: str, email: str, password: str, role: str = 'user') -> Dict:
        """
        Cria um novo usuário (admin criando)
        
        Args:
            username: Nome de usuário
            email: Email do usuário
            password: Senha
            role: Role do usuário ('user' ou 'admin')
            
        Returns:
            Dict com dados do usuário criado (sem token)
        """
        try:
            if not all([username, email, password]):
                raise ValueError('Username, email e password são obrigatórios')
            
            if role not in ['user', 'admin']:
                raise ValueError('Role inválido. Use "user" ou "admin"')
            
            # Usa o AuthController para criar o usuário
            user = self.auth_controller.register(username, email, password, role)
            
            # Remove o token (admin criando usuário não precisa do token)
            user.pop('token', None)
            
            logger.info(f"Admin created user: {username} with role: {role}")
            
            return user
            
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            raise
    
    def delete_user(self, user_id: str, admin_user_id: str) -> bool:
        """
        Deleta um usuário
        
        Args:
            user_id: ID do usuário a ser deletado
            admin_user_id: ID do admin executando a ação
            
        Returns:
            True se deletado com sucesso
        """
        try:
            # Não permite que o admin delete a si mesmo
            if user_id == admin_user_id:
                raise ValueError('Você não pode deletar sua própria conta')
            
            users_collection = get_users_collection()
            
            # Verifica se o usuário existe
            user = users_collection.find_one({'_id': user_id})
            if not user:
                logger.warning(f"User not found: {user_id}")
                return False
            
            # Deleta o usuário
            result = users_collection.delete_one({'_id': user_id})
            
            if result.deleted_count > 0:
                logger.info(f"User {user_id} deleted by admin {admin_user_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting user: {e}")
            raise
    
    def update_user_role(self, user_id: str, new_role: str, admin_user_id: str) -> bool:
        """
        Atualiza o role de um usuário
        
        Args:
            user_id: ID do usuário
            new_role: Novo role ('user' ou 'admin')
            admin_user_id: ID do admin executando a ação
            
        Returns:
            True se atualizado com sucesso
        """
        try:
            if not new_role:
                raise ValueError('Role é obrigatório')
            
            if new_role not in ['user', 'admin']:
                raise ValueError('Role inválido. Use "user" ou "admin"')
            
            # Não permite que o admin remova seu próprio acesso admin
            if user_id == admin_user_id and new_role != 'admin':
                raise ValueError('Você não pode remover seu próprio acesso de administrador')
            
            users_collection = get_users_collection()
            
            # Verifica se o usuário existe
            user = users_collection.find_one({'_id': user_id})
            if not user:
                logger.warning(f"User not found: {user_id}")
                return False
            
            # Verifica se o role já é o mesmo
            if user.get('role') == new_role:
                logger.info(f"User {user_id} already has role {new_role}")
                return False
            
            # Atualiza o role
            result = users_collection.update_one(
                {'_id': user_id},
                {'$set': {
                    'role': new_role,
                    'updated_at': datetime.utcnow()
                }}
            )
            
            if result.modified_count > 0:
                logger.info(f"User {user_id} role updated to {new_role} by admin {admin_user_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error updating user role: {e}")
            raise
    
    def get_user_details(self, user_id: str) -> Optional[Dict]:
        """
        Obtém detalhes completos de um usuário
        
        Args:
            user_id: ID do usuário
            
        Returns:
            Dict com dados do usuário ou None
        """
        try:
            users_collection = get_users_collection()
            user = users_collection.find_one({'_id': user_id}, {'password_hash': 0})
            
            if not user:
                return None
            
            user['_id'] = str(user['_id'])
            
            logger.info(f"Retrieved details for user: {user_id}")
            
            return user
            
        except Exception as e:
            logger.error(f"Error getting user details: {e}")
            raise
    
    def get_system_stats(self) -> Dict[str, Any]:
        """
        Obtém estatísticas gerais do sistema
        
        Returns:
            Estatísticas do sistema incluindo:
            - Usuários registrados
            - Estatísticas do RAG service
            - Sessões ativas
        """
        try:
            logger.info("Retrieving system stats")
            
            # Lazy imports para evitar circular
            from app.services.mongodb_service import get_database
            from app.services.embedding_service import EmbeddingProcessor
            from app.config import config
            
            db = get_database()
            
            # Estatísticas de usuários
            total_users = db.users.count_documents({})
            admin_users = db.users.count_documents({'role': 'admin'})
            regular_users = total_users - admin_users
            
            logger.info(f"Users: {total_users} total ({admin_users} admins, {regular_users} regular)")
            
            # Estatísticas do RAG service - pegar diretamente do EmbeddingProcessor
            embedding_processor = EmbeddingProcessor(persist_directory=config.EMBEDDINGS_PATH)
            embedding_stats = embedding_processor.get_collection_stats()
            logger.info(f"Embedding stats retrieved: {embedding_stats.get('total_documents', 0)} documents")
            
            # Estatísticas de sessões
            total_sessions = db.chat_sessions.count_documents({})
            
            # Sessões ativas hoje
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            active_today = db.chat_sessions.count_documents({
                'updated_at': {'$gte': today_start}
            })
            
            logger.info(f"Sessions: {total_sessions} total, {active_today} active today")
            
            # Construir resposta no formato que o frontend espera
            stats = {
                'embeddings': {
                    'total_documents': embedding_stats.get('total_documents', 0),
                    'total_chunks': embedding_stats.get('total_documents', 0),  # Por enquanto, usar mesmo valor
                    'embedding_model': embedding_stats.get('embedding_model', config.GEMINI_MODEL),
                    'embedding_dimensions': 384  # Dimensão padrão do all-MiniLM-L6-v2
                },
                'rag': {
                    'status': 'healthy' if embedding_stats.get('total_documents', 0) > 0 else 'offline',
                    'model': config.GEMINI_MODEL
                },
                'sessions': {
                    'total_sessions': total_sessions,
                    'active_sessions_today': active_today
                },
                'users': {
                    'total': total_users,
                    'admins': admin_users,
                    'regular': regular_users
                },
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info("Retrieved system stats")
            return stats
            
        except Exception as e:
            logger.error(f"Error retrieving system stats: {e}")
            return {
                'embeddings': {
                    'total_documents': 0,
                    'total_chunks': 0,
                    'embedding_model': 'N/A',
                    'embedding_dimensions': 0
                },
                'rag': {
                    'status': 'error',
                    'model': 'N/A'
                },
                'sessions': {
                    'total_sessions': 0,
                    'active_sessions_today': 0
                },
                'users': {
                    'total': 0,
                    'admins': 0,
                    'regular': 0
                },
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }
