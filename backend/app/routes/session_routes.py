"""
Session Routes - Rotas para gerenciamento de sessões de chat
"""

from flask import Blueprint, request, jsonify
from app.controllers.session_controller import SessionController
from app.middleware.auth_middleware import require_auth
from app.utils.logger import setup_logger

logger = setup_logger('session_routes')

session_bp = Blueprint('sessions', __name__)
session_controller = SessionController()


@session_bp.route('/api/sessions/create', methods=['POST'])
def create_session():
    """
    Cria uma nova sessão de chat (anônima ou autenticada)
    
    POST /api/sessions/create
    Headers: Authorization: Bearer <token> (opcional)
    Body: {
        "title": "opcional"
    }
    
    Returns:
        201: Sessão criada com sucesso
        500: Erro ao criar sessão
    """
    try:
        data = request.get_json() or {}
        title = data.get('title')
        
        # User ID = None para sessões anônimas
        user_id = None
        
        result = session_controller.create_session(user_id, title)
        
        return jsonify(result), 201
        
    except ValueError as e:
        logger.error(f"Validation error creating session: {e}")
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        return jsonify({'error': str(e)}), 500


@session_bp.route('/api/sessions', methods=['GET'])
@require_auth
def get_user_sessions():
    """
    Lista todas as sessões do usuário autenticado
    
    GET /api/sessions
    Headers: Authorization: Bearer <token>
    
    Returns:
        200: Lista de sessões
        500: Erro ao listar sessões
        503: Serviço indisponível
    """
    try:
        user_id = request.user_info['user_id']
        result = session_controller.get_user_sessions(user_id)
        
        return jsonify(result), 200
        
    except ValueError as e:
        logger.error(f"Validation error listing sessions: {e}")
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        return jsonify({'error': str(e)}), 500


@session_bp.route('/api/sessions/<session_id>', methods=['GET'])
@require_auth
def get_session(session_id):
    """
    Recupera uma sessão específica
    
    GET /api/sessions/{session_id}
    Headers: Authorization: Bearer <token>
    
    Returns:
        200: Dados da sessão
        404: Sessão não encontrada ou acesso negado
        500: Erro ao recuperar sessão
        503: Serviço indisponível
    """
    try:
        user_id = request.user_info['user_id']
        session = session_controller.get_session(session_id, user_id)
        
        if not session:
            return jsonify({'error': 'Session not found or access denied'}), 404
        
        return jsonify(session), 200
        
    except ValueError as e:
        logger.error(f"Validation error getting session: {e}")
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        logger.error(f"Error getting session: {e}")
        return jsonify({'error': str(e)}), 500


@session_bp.route('/api/sessions/<session_id>', methods=['DELETE'])
@require_auth
def delete_session(session_id):
    """
    Deleta uma sessão
    
    DELETE /api/sessions/{session_id}
    Headers: Authorization: Bearer <token>
    
    Returns:
        200: Sessão deletada com sucesso
        404: Sessão não encontrada ou acesso negado
        500: Erro ao deletar sessão
        503: Serviço indisponível
    """
    try:
        user_id = request.user_info['user_id']
        deleted = session_controller.delete_session(session_id, user_id)
        
        if not deleted:
            return jsonify({'error': 'Session not found or access denied'}), 404
        
        return jsonify({
            'message': 'Session deleted successfully',
            'session_id': session_id
        }), 200
        
    except ValueError as e:
        logger.error(f"Validation error deleting session: {e}")
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        return jsonify({'error': str(e)}), 500


@session_bp.route('/api/sessions/<session_id>/clear', methods=['POST'])
@require_auth
def clear_session(session_id):
    """
    Limpa o histórico de uma sessão mantendo a sessão ativa
    
    POST /api/sessions/{session_id}/clear
    Headers: Authorization: Bearer <token>
    
    Returns:
        200: Sessão limpa com sucesso
        404: Sessão não encontrada ou acesso negado
        500: Erro ao limpar sessão
        503: Serviço indisponível
    """
    try:
        user_id = request.user_info['user_id']
        cleared = session_controller.clear_session(session_id, user_id)
        
        if not cleared:
            return jsonify({'error': 'Session not found or access denied'}), 404
        
        return jsonify({
            'message': 'Session cleared successfully',
            'session_id': session_id
        }), 200
        
    except ValueError as e:
        logger.error(f"Validation error clearing session: {e}")
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        logger.error(f"Error clearing session: {e}")
        return jsonify({'error': str(e)}), 500


@session_bp.route('/api/sessions/<session_id>/stats', methods=['GET'])
@require_auth
def get_session_stats(session_id):
    """
    Obtém estatísticas de uma sessão
    
    GET /api/sessions/{session_id}/stats
    Headers: Authorization: Bearer <token>
    
    Returns:
        200: Estatísticas da sessão
        404: Sessão não encontrada ou acesso negado
        500: Erro ao obter estatísticas
    """
    try:
        user_id = request.user_info['user_id']
        stats = session_controller.get_session_stats(session_id, user_id)
        
        if not stats:
            return jsonify({'error': 'Session not found or access denied'}), 404
        
        return jsonify(stats), 200
        
    except Exception as e:
        logger.error(f"Error getting session stats: {e}")
        return jsonify({'error': str(e)}), 500
