
import pytest
import base64
import json
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.apis.auth.routes import router as auth_router
from app.core.rsa_encryption import get_rsa_encryption
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from app.core import security

# Create a local app instance for testing to isolate from main app dependencies
# This avoids importing elastic-transport and other missing deps
app = FastAPI()
app.include_router(auth_router, prefix="/api/v1/auth")

@pytest.fixture
def client():
    return TestClient(app)

def test_get_public_key(client):
    """Test retrieving the public key."""
    response = client.get("/api/v1/auth/public-key")
    assert response.status_code == 200
    data = response.json()
    
    assert "public_key" in data
    assert "key_id" in data
    assert "algorithm" in data
    assert "fingerprint" in data
    assert data["algorithm"] == "RSA-OAEP-SHA256"
    assert data["public_key"].startswith("-----BEGIN PUBLIC KEY-----")

def test_login_with_encrypted_credentials(client):
    """Test logging in with RSA-encrypted credentials."""
    # 1. Get Public Key from Encryption Module (to simulate what client gets)
    rsa = get_rsa_encryption()
    public_key_pem = rsa.get_public_key_pem()
    key_id = rsa.key_id
    
    public_key = serialization.load_pem_public_key(public_key_pem.encode())
    
    # 2. Encrypt Credentials
    credentials = {
        "database_type": "postgresql",
        "host": "localhost",
        "port": 5432,
        "username": "test_user",
        "password": "test_password",
        "database": "test_db",
        "ssl": False
    }
    creds_json = json.dumps(credentials)
    
    ciphertext = public_key.encrypt(
        creds_json.encode(),
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    encrypted_b64 = base64.b64encode(ciphertext).decode('utf-8')
    
    # 3. Send Login Request
    payload = {
        "encrypted_credentials": encrypted_b64,
        "key_id": key_id
    }
    
    response = client.post("/api/v1/auth/token", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    
    # Optional: Verify token works (basic check)
    access_token = data["access_token"]
    from jose import jwt
    decoded = jwt.decode(access_token, security.SECRET_KEY, algorithms=[security.ALGORITHM], audience="database-api")
    assert decoded is not None
    assert "creds" in decoded

def test_login_fallback_legacy(client):
    """Test logging in with legacy plaintext credentials."""
    payload = {
        "database_type": "postgresql",
        "host": "localhost",
        "port": 5432,
        "username": "legacy_user",
        "password": "legacy_password",
        "database": "legacy_db"
    }
    
    response = client.post("/api/v1/auth/token", json=payload)
    
    assert response.status_code == 200
    
    data = response.json()
    assert "access_token" in data

def test_tokenize_ai_encrypted(client):
    """Test AI tokenization with encrypted credentials."""
    rsa = get_rsa_encryption()
    public_key_pem = rsa.get_public_key_pem()
    public_key = serialization.load_pem_public_key(public_key_pem.encode())
    
    ai_creds = {
        "provider": "openai",
        "api_key": "sk-test-key-12345",
        "model_name": "gpt-4"
    }
    creds_json = json.dumps(ai_creds)
    
    ciphertext = public_key.encrypt(
        creds_json.encode(),
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    encrypted_b64 = base64.b64encode(ciphertext).decode('utf-8')
    
    payload = {
        "encrypted_credentials": encrypted_b64
    }
    
    response = client.post("/api/v1/auth/tokenize-ai", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert "ai_token" in data

def test_invalid_encryption_request(client):
    """Test sending garbage encrypted data."""
    payload = {
        "encrypted_credentials": "invalid-base32-data",
        "key_id": "some-id"
    }
    
    # Depending on how it fails (Base64 decode error or RSA decrypt error), 
    # it likely returns 400 Bad Request
    response = client.post("/api/v1/auth/token", json=payload)
    assert response.status_code == 400
