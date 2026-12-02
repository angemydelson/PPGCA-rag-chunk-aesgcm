"""
Configurações centralizadas da aplicação
"""

import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

class Config:
    """Configurações base da aplicação"""
    
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    
    # APIs Externas
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-3.5-flash')
    
    # MongoDB
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
    MONGODB_DATABASE = os.getenv('MONGODB_DATABASE', 'uffs_rag_system')
    
    # JWT
    JWT_SECRET = os.getenv('JWT_SECRET', 'jwt-secret-key-change-in-production')
    JWT_EXPIRATION_HOURS = int(os.getenv('JWT_EXPIRATION_HOURS', 168))  # 7 dias
    
    # Embeddings
    EMBEDDINGS_PATH = os.getenv('EMBEDDINGS_PATH', './chroma_db')
    MAX_CONTEXT_CHUNKS = int(os.getenv('MAX_CONTEXT_CHUNKS', 5))

    # Criptografia em repouso (AES-256-GCM) dos chunks no Chroma
    # True = cifra page_content após gerar embedding; False = baseline (texto em claro)
    ENCRYPT_AT_REST = os.getenv('ENCRYPT_AT_REST', 'False').lower() in ('1', 'true', 'yes', 'on')
    # Chave AES-256: base64 (32 bytes) ou hex (64 chars). Se vazia, deriva de JWT_SECRET (só DEV).
    RAG_AES_KEY = os.getenv('RAG_AES_KEY', '')

    # Documentos / Chunks (processamento institucional)
    _BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    CHUNKS_INPUT_DIR = os.getenv('CHUNKS_INPUT_DIR', os.path.join(_BACKEND_ROOT, 'data', 'input'))
    CHUNKS_OUTPUT_DIR = os.getenv('CHUNKS_OUTPUT_DIR', os.path.join(_BACKEND_ROOT, 'data', 'output'))
    CHUNKS_DIR = os.getenv('CHUNKS_DIR', os.path.join(_BACKEND_ROOT, 'data', 'output', 'chunks'))
    CHUNKS_MANIFESTS_DIR = os.getenv(
        'CHUNKS_MANIFESTS_DIR',
        os.path.join(_BACKEND_ROOT, 'data', 'output', 'manifests'),
    )
    CHUNKS_INDEX_FILE = os.getenv(
        'CHUNKS_INDEX_FILE',
        os.path.join(_BACKEND_ROOT, 'data', 'output', 'index.json'),
    )
    CHUNK_MAX_TOKENS = int(os.getenv('CHUNK_MAX_TOKENS', 400))
    CHUNK_OVERLAP = int(os.getenv('CHUNK_OVERLAP', 80))
    CHUNK_MIN_CHARS = int(os.getenv('CHUNK_MIN_CHARS', 200))
    
    # CORS
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'logs/backend.log')
    
    @classmethod
    def validate(cls):
        """Valida configurações obrigatórias"""
        errors = []
        
        if not cls.GEMINI_API_KEY:
            errors.append("GEMINI_API_KEY não configurada")
        
        if not cls.MONGODB_URI:
            errors.append("MONGODB_URI não configurada")
        
        if errors:
            raise ValueError(
                f"Configurações inválidas:\n" + "\n".join(f"  - {e}" for e in errors)
            )
        
        return True

class DevelopmentConfig(Config):
    """Configurações para desenvolvimento"""
    DEBUG = True

class ProductionConfig(Config):
    """Configurações para produção"""
    DEBUG = False

class TestConfig(Config):
    """Configurações para testes"""
    TESTING = True
    MONGODB_DATABASE = 'uffs_rag_system_test'

# Selecionar configuração baseada no ambiente
config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'test': TestConfig
}

# Configuração ativa
ENV = os.getenv('FLASK_ENV', 'development')
config = config_by_name.get(ENV, DevelopmentConfig)
