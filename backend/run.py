#!/usr/bin/env python3
"""
Script de inicialização do servidor IAgent UFFS
"""

import os
import sys

# Adicionar backend ao path
backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

from app.main import create_app
from app.config import config
from app.utils.logger import setup_logger

logger = setup_logger('iagent_uffs')

def main():
    """Função principal"""
    try:
        # Validar configurações
        logger.info("Validando configurações...")
        config.validate()
        logger.info("✅ Configurações válidas")
        
        # Criar aplicação
        logger.info("Criando aplicação...")
        app = create_app()
        
        # Informações de inicialização
        logger.info("="*60)
        logger.info(f"🚀 IAgent UFFS Backend v2.0.0")
        logger.info(f"📍 Servidor: http://{config.HOST}:{config.PORT}")
        logger.info(f"🔧 Ambiente: {config.__class__.__name__}")
        logger.info(f"🤖 Modelo Gemini: {config.GEMINI_MODEL}")
        logger.info(f"💾 MongoDB: {'Conectado' if config.MONGODB_URI else 'Não configurado'}")
        logger.info(f"📊 Embeddings: {config.EMBEDDINGS_PATH}")
        logger.info("="*60)
        
        # Iniciar servidor
        app.run(
            host=config.HOST,
            port=config.PORT,
            debug=config.DEBUG
        )
        
    except ValueError as e:
        logger.error(f"❌ Erro de configuração: {e}")
        logger.error("Verifique o arquivo .env e configure as variáveis necessárias")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Erro ao iniciar servidor: {e}", exc_info=True)
        sys.exit(1)

if __name__ == '__main__':
    main()
