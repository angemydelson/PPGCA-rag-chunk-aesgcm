#!/usr/bin/env python3
"""
Script de teste para verificar login
"""

import requests
import json

BASE_URL = "http://localhost:5000"

def test_health():
    """Testa se o servidor está rodando"""
    try:
        response = requests.get(f"{BASE_URL}/api/health", timeout=5)
        print(f"✅ Health Check: {response.status_code}")
        print(f"   Response: {response.json()}\n")
        return True
    except Exception as e:
        print(f"❌ Servidor não está rodando: {e}\n")
        return False

def test_register():
    """Testa registro de usuário"""
    try:
        data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "Test@123"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=data, timeout=5)
        print(f"📝 Register: {response.status_code}")
        print(f"   Response: {json.dumps(response.json(), indent=2)}\n")
        return response.status_code == 201
    except Exception as e:
        print(f"❌ Erro no registro: {e}\n")
        return False

def test_login():
    """Testa login"""
    try:
        data = {
            "username": "testuser",
            "password": "Test@123"
        }
        response = requests.post(f"{BASE_URL}/api/auth/login", json=data, timeout=5)
        print(f"🔐 Login: {response.status_code}")
        print(f"   Response: {json.dumps(response.json(), indent=2)}\n")
        
        if response.status_code == 200:
            token = response.json().get('data', {}).get('token')
            if token:
                print(f"✅ Token recebido: {token[:50]}...\n")
                return True
        return False
    except Exception as e:
        print(f"❌ Erro no login: {e}\n")
        print(f"   Response text: {response.text if 'response' in locals() else 'N/A'}")
        return False

def test_login_invalid():
    """Testa login com credenciais inválidas"""
    try:
        data = {
            "username": "testuser",
            "password": "senhaerrada"
        }
        response = requests.post(f"{BASE_URL}/api/auth/login", json=data, timeout=5)
        print(f"🔒 Login (senha errada): {response.status_code}")
        print(f"   Response: {json.dumps(response.json(), indent=2)}\n")
        return response.status_code == 401
    except Exception as e:
        print(f"❌ Erro: {e}\n")
        return False

if __name__ == "__main__":
    print("="*60)
    print("🧪 TESTE DE AUTENTICAÇÃO")
    print("="*60 + "\n")
    
    if not test_health():
        print("⚠️  Inicie o servidor primeiro:")
        print("   cd backend && source ../.venv/bin/activate && python run.py\n")
        exit(1)
    
    print("="*60)
    print("1️⃣  Testando Registro")
    print("="*60 + "\n")
    test_register()
    
    print("="*60)
    print("2️⃣  Testando Login")
    print("="*60 + "\n")
    test_login()
    
    print("="*60)
    print("3️⃣  Testando Login com Senha Errada")
    print("="*60 + "\n")
    test_login_invalid()
    
    print("="*60)
    print("✅ TESTES CONCLUÍDOS")
    print("="*60)
