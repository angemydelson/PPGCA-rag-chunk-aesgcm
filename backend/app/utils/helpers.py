"""
Funções auxiliares gerais
"""

from datetime import datetime
from typing import Any, Dict

def success_response(data: Any = None, message: str = None) -> Dict:
    """
    Cria resposta de sucesso padronizada
    
    Args:
        data: Dados da resposta
        message: Mensagem opcional
        
    Returns:
        Dicionário com resposta padronizada
    """
    response = {
        'success': True,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    if message:
        response['message'] = message
    
    if data is not None:
        response['data'] = data
    
    return response

def error_response(message: str, error_code: str = None, details: Any = None) -> Dict:
    """
    Cria resposta de erro padronizada
    
    Args:
        message: Mensagem de erro
        error_code: Código do erro (opcional)
        details: Detalhes adicionais (opcional)
        
    Returns:
        Dicionário com resposta de erro padronizada
    """
    response = {
        'success': False,
        'error': message,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    if error_code:
        response['error_code'] = error_code
    
    if details:
        response['details'] = details
    
    return response

def sanitize_filename(filename: str) -> str:
    """
    Remove caracteres inválidos de nome de arquivo
    
    Args:
        filename: Nome do arquivo
        
    Returns:
        Nome do arquivo sanitizado
    """
    import re
    # Remove caracteres especiais, mantém letras, números, pontos, hífens e underscores
    return re.sub(r'[^a-zA-Z0-9._-]', '', filename)

def truncate_string(text: str, max_length: int = 100, suffix: str = '...') -> str:
    """
    Trunca string se exceder tamanho máximo
    
    Args:
        text: Texto a truncar
        max_length: Tamanho máximo
        suffix: Sufixo a adicionar se truncar
        
    Returns:
        Texto truncado
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix
