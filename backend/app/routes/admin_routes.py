"""
Admin Routes - Rotas administrativas para gerenciamento de usuários
"""

from flask import Blueprint, request, jsonify
from datetime import datetime
from app.controllers.admin_controller import AdminController
from app.middleware.auth_middleware import require_admin, optional_auth
from app.utils.logger import setup_logger

logger = setup_logger('admin_routes')

admin_bp = Blueprint('admin', __name__)
admin_controller = AdminController()


@admin_bp.route('/api/admin/users', methods=['GET'])
@require_admin
def get_all_users():
    """
    Lista todos os usuários do sistema
    
    GET /api/admin/users
    Headers: Authorization: Bearer <token>
    
    Returns:
        200: Lista de usuários
        500: Erro ao listar usuários
    """
    try:
        users = admin_controller.get_all_users()
        
        return jsonify({
            'users': users,
            'total': len(users),
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error listing users: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/api/admin/users', methods=['POST'])
@require_admin
def create_user():
    """
    Cria um novo usuário
    
    POST /api/admin/users
    Headers: Authorization: Bearer <token>
    Body: {
        "username": "usuario",
        "email": "email@exemplo.com",
        "password": "senha123",
        "role": "user" ou "admin"
    }
    
    Returns:
        201: Usuário criado com sucesso
        400: Dados inválidos
        500: Erro ao criar usuário
    """
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', 'user')
        
        user = admin_controller.create_user(username, email, password, role)
        
        return jsonify({
            'message': 'Usuário criado com sucesso',
            'user': user,
            'timestamp': datetime.now().isoformat()
        }), 201
        
    except ValueError as e:
        logger.error(f"Validation error creating user: {e}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/api/admin/users/<user_id>', methods=['GET'])
@require_admin
def get_user_details(user_id):
    """
    Obtém detalhes de um usuário específico
    
    GET /api/admin/users/{user_id}
    Headers: Authorization: Bearer <token>
    
    Returns:
        200: Dados do usuário
        404: Usuário não encontrado
        500: Erro ao buscar usuário
    """
    try:
        user = admin_controller.get_user_details(user_id)
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        return jsonify(user), 200
        
    except Exception as e:
        logger.error(f"Error getting user details: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/api/admin/users/<user_id>', methods=['DELETE'])
@require_admin
def delete_user(user_id):
    """
    Deleta um usuário
    
    DELETE /api/admin/users/{user_id}
    Headers: Authorization: Bearer <token>
    
    Returns:
        200: Usuário deletado com sucesso
        400: Tentativa de deletar própria conta
        404: Usuário não encontrado
        500: Erro ao deletar usuário
    """
    try:
        admin_user_id = request.user_info['user_id']
        deleted = admin_controller.delete_user(user_id, admin_user_id)
        
        if not deleted:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        return jsonify({
            'message': 'Usuário deletado com sucesso',
            'user_id': user_id,
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except ValueError as e:
        logger.error(f"Validation error deleting user: {e}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/api/admin/users/<user_id>/role', methods=['PATCH'])
@require_admin
def update_user_role(user_id):
    """
    Atualiza o role de um usuário
    
    PATCH /api/admin/users/{user_id}/role
    Headers: Authorization: Bearer <token>
    Body: {
        "role": "admin" ou "user"
    }
    
    Returns:
        200: Role atualizado com sucesso
        400: Dados inválidos
        404: Usuário não encontrado ou role já é o mesmo
        500: Erro ao atualizar role
    """
    try:
        data = request.get_json()
        new_role = data.get('role')
        admin_user_id = request.user_info['user_id']
        
        updated = admin_controller.update_user_role(user_id, new_role, admin_user_id)
        
        if not updated:
            return jsonify({'error': 'Usuário não encontrado ou role já é o mesmo'}), 404
        
        return jsonify({
            'message': 'Role atualizado com sucesso',
            'user_id': user_id,
            'new_role': new_role,
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except ValueError as e:
        logger.error(f"Validation error updating role: {e}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error updating user role: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/api/admin/stats', methods=['GET'])
@optional_auth  # Mudado para permitir acesso sem admin
def get_system_stats():
    """
    Obtém estatísticas gerais do sistema
    
    GET /api/admin/stats
    Headers: Authorization: Bearer <token> (opcional)
    
    Returns:
        200: Estatísticas do sistema
        500: Erro ao obter estatísticas
    """
    try:
        stats = admin_controller.get_system_stats()
        
        return jsonify(stats), 200
        
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        return jsonify({'error': str(e)}), 500
