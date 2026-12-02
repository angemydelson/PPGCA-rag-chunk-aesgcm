"""
Validadores de dados
"""

import re
from typing import Optional

def validate_email(email: str) -> bool:
    """Valida formato de email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_username(username: str) -> tuple[bool, Optional[str]]:
    """
    Valida username
    
    Returns:
        (is_valid, error_message)
    """
    if not username:
        return False, "Username é obrigatório"
    
    if len(username) < 3:
        return False, "Username deve ter no mínimo 3 caracteres"
    
    if len(username) > 50:
        return False, "Username deve ter no máximo 50 caracteres"
    
    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        return False, "Username deve conter apenas letras, números, _ e -"
    
    return True, None

def validate_password(password: str) -> tuple[bool, Optional[str]]:
    """
    Valida senha
    
    Returns:
        (is_valid, error_message)
    """
    if not password:
        return False, "Senha é obrigatória"
    
    if len(password) < 6:
        return False, "Senha deve ter no mínimo 6 caracteres"
    
    if len(password) > 100:
        return False, "Senha deve ter no máximo 100 caracteres"
    
    return True, None

def validate_session_id(session_id: str) -> bool:
    """Valida formato de session_id (UUID)"""
    uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    return bool(re.match(uuid_pattern, session_id.lower()))
