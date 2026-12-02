"""
Aplicação Flask Principal
"""

from flask import Flask, jsonify
from flask_cors import CORS
from app.config import config
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

def create_app():
    """
    Factory para criar aplicação Flask
    
    Returns:
        Aplicação Flask configurada
    """
    app = Flask(__name__)
    app.config.from_object(config)
    
    # Configurar CORS
    CORS(app, resources={
        r"/api/*": {
            "origins": config.CORS_ORIGINS,
            "methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # Registrar rotas
    register_routes(app)
    
    # Registrar error handlers
    register_error_handlers(app)
    
    # Rota raiz
    @app.route('/', methods=['GET'])
    def home():
        return jsonify({
            'message': '🚀 IAgent UFFS - Assistente Virtual Inteligente',
            'version': '2.0.0',
            'status': 'online',
            'endpoints': {
                'auth': '/api/auth/*',
                'chat': '/api/chat',
                'sessions': '/api/sessions/*',
                'health': '/api/health',
                'docs': 'Ver documentação no README.md'
            }
        })
    
    logger.info(f"Aplicação Flask criada - Ambiente: {config.__class__.__name__}")
    
    return app

def register_routes(app):
    """Registra todos os blueprints da aplicação"""
    from app.routes.auth_routes import auth_bp
    from app.routes.chat_routes import chat_bp
    from app.routes.session_routes import session_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.chunks_routes import chunks_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(session_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(chunks_bp)
    
    logger.info("Routes registered successfully")

def register_error_handlers(app):
    """Registra handlers de erro globais"""
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'error': 'Endpoint não encontrado',
            'status_code': 404
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Erro interno: {error}", exc_info=True)
        return jsonify({
            'error': 'Erro interno do servidor',
            'status_code': 500
        }), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        logger.error(f"Exceção não tratada: {error}", exc_info=True)
        return jsonify({
            'error': 'Erro inesperado',
            'message': str(error) if config.DEBUG else 'Erro interno',
            'status_code': 500
        }), 500
    
    logger.info("Error handlers registrados")
