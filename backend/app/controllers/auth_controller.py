"""
Controller de Autenticação
"""

from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from datetime import datetime
from app.config import config
from app.middleware.auth_middleware import generate_token
from app.utils.logger import setup_logger
from app.utils.validators import validate_email, validate_username, validate_password

logger = setup_logger(__name__)

# Usar conexão MongoDB global do serviço
from app.services.mongodb_service import get_database
db = get_database()
users_collection = db.users

class AuthController:
    """Controller para operações de autenticação"""
    
    @staticmethod
    def register(username: str, email: str, password: str, role: str = "user") -> dict:
        """
        Registra um novo usuário
        
        Args:
            username: Nome de usuário
            email: Email do usuário
            password: Senha
            role: Role do usuário (user/admin)
            
        Returns:
            Dados do usuário com token
            
        Raises:
            ValueError: Se dados inválidos ou usuário já existe
        """
        # Validações
        is_valid_username, error = validate_username(username)
        if not is_valid_username:
            raise ValueError(error)
        
        if not validate_email(email):
            raise ValueError("Email inválido")
        
        is_valid_password, error = validate_password(password)
        if not is_valid_password:
            raise ValueError(error)
        
        # Verifica se usuário já existe
        existing = users_collection.find_one({
            "$or": [
                {"username": username},
                {"email": email}
            ]
        })
        
        if existing:
            if existing.get('username') == username:
                raise ValueError("Username já cadastrado")
            else:
                raise ValueError("Email já cadastrado")
        
        # Valida role
        if role not in ["user", "admin"]:
            role = "user"
        
        # Cria hash da senha
        password_hash = generate_password_hash(password)
        
        # Cria documento do usuário
        user_doc = {
            "username": username,
            "email": email,
            "password_hash": password_hash,
            "role": role,
            "created_at": datetime.utcnow(),
            "is_active": True,
            "sessions": []
        }
        
        result = users_collection.insert_one(user_doc)
        user_id = str(result.inserted_id)
        
        # Gera token
        token = generate_token(user_id, username, role)
        
        logger.info(f"Novo usuário registrado: {username}")
        
        return {
            "user_id": user_id,
            "username": username,
            "email": email,
            "role": role,
            "token": token
        }
    
    @staticmethod
    def login(username: str, password: str) -> dict:
        """
        Autentica um usuário
        
        Args:
            username: Nome de usuário
            password: Senha
            
        Returns:
            Dados do usuário com token
            
        Raises:
            ValueError: Se credenciais inválidas
        """
        user = users_collection.find_one({"username": username})
        
        if not user:
            raise ValueError("Usuário não encontrado")
        
        if not user.get("is_active", True):
            raise ValueError("Usuário inativo")
        
        if not check_password_hash(user["password_hash"], password):
            raise ValueError("Senha incorreta")
        
        user_id = str(user["_id"])
        token = generate_token(user_id, username, user.get("role", "user"))
        
        logger.info(f"Login bem-sucedido: {username}")
        
        return {
            "user_id": user_id,
            "username": user["username"],
            "email": user["email"],
            "role": user.get("role", "user"),
            "token": token
        }
    
    @staticmethod
    def get_user_by_id(user_id: str) -> dict:
        """
        Busca usuário por ID
        
        Args:
            user_id: ID do usuário
            
        Returns:
            Dados do usuário (sem senha)
            
        Raises:
            ValueError: Se usuário não encontrado
        """
        try:
            user = users_collection.find_one({"_id": ObjectId(user_id)})
        except:
            user = users_collection.find_one({"_id": user_id})
        
        if not user:
            raise ValueError("Usuário não encontrado")
        
        return {
            "user_id": str(user["_id"]),
            "username": user["username"],
            "email": user["email"],
            "role": user.get("role", "user"),
            "is_active": user.get("is_active", True),
            "created_at": user.get("created_at").isoformat() if user.get("created_at") else None
        }
    
    @staticmethod
    def link_session_to_user(user_id: str, session_id: str) -> bool:
        """
        Vincula uma sessão a um usuário
        
        Args:
            user_id: ID do usuário
            session_id: ID da sessão
            
        Returns:
            True se vinculado com sucesso
        """
        try:
            users_collection.update_one(
                {"_id": ObjectId(user_id)},
                {"$addToSet": {"sessions": session_id}}
            )
            logger.info(f"Sessão {session_id} vinculada ao usuário {user_id}")
            return True
        except Exception as e:
            logger.error(f"Erro ao vincular sessão: {e}")
            return False
    
    @staticmethod
    def get_user_sessions(user_id: str) -> list:
        """
        Busca sessões de um usuário
        
        Args:
            user_id: ID do usuário
            
        Returns:
            Lista de session_ids
        """
        try:
            user = users_collection.find_one({"_id": ObjectId(user_id)})
            return user.get("sessions", []) if user else []
        except Exception as e:
            logger.error(f"Erro ao buscar sessões do usuário: {e}")
            return []
    
    @staticmethod
    def list_all_users() -> list:
        """
        Lista todos os usuários (apenas admin)
        
        Returns:
            Lista de usuários (sem senhas)
        """
        users = users_collection.find({})
        return [
            {
                "user_id": str(user["_id"]),
                "username": user["username"],
                "email": user["email"],
                "role": user.get("role", "user"),
                "is_active": user.get("is_active", True),
                "created_at": user.get("created_at").isoformat() if user.get("created_at") else None
            }
            for user in users
        ]
    
    @staticmethod
    def delete_user(user_id: str) -> bool:
        """
        Deleta um usuário
        
        Args:
            user_id: ID do usuário
            
        Returns:
            True se deletado com sucesso
        """
        try:
            result = users_collection.delete_one({"_id": ObjectId(user_id)})
            if result.deleted_count > 0:
                logger.info(f"Usuário {user_id} deletado")
                return True
            return False
        except Exception as e:
            logger.error(f"Erro ao deletar usuário: {e}")
            return False
    
    @staticmethod
    def update_user_role(user_id: str, new_role: str) -> bool:
        """
        Atualiza role de um usuário
        
        Args:
            user_id: ID do usuário
            new_role: Nova role (user/admin)
            
        Returns:
            True se atualizado com sucesso
        """
        if new_role not in ["user", "admin"]:
            raise ValueError("Role inválida")
        
        try:
            result = users_collection.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {"role": new_role}}
            )
            if result.modified_count > 0:
                logger.info(f"Role do usuário {user_id} atualizada para {new_role}")
                return True
            return False
        except Exception as e:
            logger.error(f"Erro ao atualizar role: {e}")
            return False
