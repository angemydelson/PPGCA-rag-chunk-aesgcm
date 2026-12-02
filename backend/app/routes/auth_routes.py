"""
Rotas de Autenticação
"""

from flask import Blueprint, request, jsonify
from app.controllers.auth_controller import AuthController
from app.middleware.auth_middleware import require_auth, require_admin
from app.utils.logger import setup_logger
from app.utils.helpers import success_response, error_response

logger = setup_logger(__name__)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Registra um novo usuário
    
    POST /api/auth/register
    Body: {
        "username": "string",
        "email": "string",
        "password": "string"
    }
    """
    try:
        data = request.json
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if not all([username, email, password]):
            return jsonify({"error": "Username, email e password são obrigatórios"}), 400
        
        result = AuthController.register(username, email, password)
        return jsonify(result), 201
        
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Erro no registro: {e}", exc_info=True)
        return jsonify({"error": "Erro ao registrar usuário"}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Autentica um usuário
    
    POST /api/auth/login
    Body: {
        "username": "string",
        "password": "string"
    }
    """
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        if not all([username, password]):
            return jsonify({"error": "Username e password são obrigatórios"}), 400
        
        result = AuthController.login(username, password)
        return jsonify(result), 200
        
    except ValueError as e:
        return jsonify({"error": str(e)}), 401
    except Exception as e:
        logger.error(f"Erro no login: {e}", exc_info=True)
        return jsonify({"error": "Erro ao fazer login"}), 500

@auth_bp.route('/me', methods=['GET'])
@require_auth
def get_current_user():
    """
    Retorna informações do usuário autenticado
    
    GET /api/auth/me
    Headers: Authorization: Bearer <token>
    """
    try:
        user_id = request.user_info.get('user_id')
        user_data = AuthController.get_user_by_id(user_id)
        return jsonify(success_response(user_data)), 200
    except Exception as e:
        logger.error(f"Erro ao buscar usuário: {e}", exc_info=True)
        return jsonify(error_response("Erro ao buscar dados do usuário")), 500

@auth_bp.route('/make-first-admin', methods=['POST'])
def make_first_admin():
    """
    Torna o primeiro usuário admin (apenas se não houver nenhum admin)
    
    POST /api/auth/make-first-admin
    Body: {
        "email": "string"
    }
    """
    try:
        from app.controllers.auth_controller import users_collection
        
        # Verifica se já existe algum admin
        admin_count = users_collection.count_documents({"role": "admin"})
        if admin_count > 0:
            return jsonify(error_response(
                "Já existe administrador no sistema"
            )), 403
        
        data = request.json
        email = data.get('email')
        
        if not email:
            return jsonify(error_response("Email é obrigatório")), 400
        
        # Atualiza o primeiro usuário encontrado com esse email
        result = users_collection.update_one(
            {"email": email},
            {"$set": {"role": "admin"}}
        )
        
        if result.modified_count > 0:
            logger.info(f"Primeiro admin criado: {email}")
            return jsonify(success_response(
                {"email": email},
                "Usuário promovido a administrador com sucesso"
            )), 200
        else:
            return jsonify(error_response("Usuário não encontrado")), 404
        
    except Exception as e:
        logger.error(f"Erro ao criar primeiro admin: {e}", exc_info=True)
        return jsonify(error_response("Erro ao promover usuário")), 500
