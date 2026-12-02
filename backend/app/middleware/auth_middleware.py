"""
Middleware de Autenticação JWT
"""

from functools import wraps
from flask import request, jsonify
import jwt
from datetime import datetime, timedelta
from app.config import config
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

def generate_token(user_id: str, username: str, role: str = "user") -> str:
    """
    Gera um token JWT para o usuário
    
    Args:
        user_id: ID do usuário
        username: Nome de usuário
        role: Role do usuário (user/admin)
        
    Returns:
        Token JWT
    """
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=config.JWT_EXPIRATION_HOURS),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")

def decode_token(token: str) -> dict:
    """
    Decodifica e valida um token JWT
    
    Args:
        token: Token JWT
        
    Returns:
        Payload do token
        
    Raises:
        ValueError: Se token inválido ou expirado
    """
    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise ValueError("Token expirado")
    except jwt.InvalidTokenError:
        raise ValueError("Token inválido")

def optional_auth(f):
    """
    Decorator que permite autenticação opcional
    Se houver token válido, adiciona user_info ao request
    Se não houver, continua sem autenticação (modo anônimo)
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        request.user_info = None
        request.is_authenticated = False
        
        # Tenta obter token do header
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            try:
                payload = decode_token(token)
                request.user_info = payload
                request.is_authenticated = True
                logger.info(f"Usuário autenticado: {payload.get('username')}")
            except ValueError as e:
                logger.warning(f"Token inválido: {e}")
                # Continua sem autenticação
        
        return f(*args, **kwargs)
    
    return decorated_function

def require_auth(f):
    """
    Decorator que requer autenticação obrigatória
    Retorna 401 se não houver token válido
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Token não fornecido'}), 401
        
        token = auth_header.split(' ')[1]
        
        try:
            payload = decode_token(token)
            request.user_info = payload
            request.is_authenticated = True
            logger.info(f"Acesso autenticado: {payload.get('username')}")
            return f(*args, **kwargs)
        except ValueError as e:
            logger.warning(f"Falha na autenticação: {e}")
            return jsonify({'error': str(e)}), 401
    
    return decorated_function

def require_admin(f):
    """
    Decorator que requer autenticação com role admin
    Retorna 401 se não autenticado, 403 se não for admin
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Token não fornecido'}), 401
        
        token = auth_header.split(' ')[1]
        
        try:
            payload = decode_token(token)
            request.user_info = payload
            request.is_authenticated = True
            
            # Verifica se é admin
            if payload.get('role') != 'admin':
                logger.warning(f"Acesso negado: {payload.get('username')} não é admin")
                return jsonify({'error': 'Acesso negado. Apenas administradores.'}), 403
            
            logger.info(f"Acesso admin: {payload.get('username')}")
            return f(*args, **kwargs)
        except ValueError as e:
            logger.warning(f"Falha na autenticação admin: {e}")
            return jsonify({'error': str(e)}), 401
    
    return decorated_function
