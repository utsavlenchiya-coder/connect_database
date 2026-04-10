import pytest
import base64
from app.core.rsa_encryption import RSAEncryption, get_rsa_encryption
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes

@pytest.fixture
def rsa_instance():
    return RSAEncryption(key_size=2048)  # Minimum allowed size is 2048

def test_rsa_key_generation(rsa_instance):
    """Test that RSA keys are generated correctly."""
    assert rsa_instance.private_key is not None
    assert rsa_instance.public_key is not None
    assert rsa_instance.key_id is not None
    assert len(rsa_instance.key_id) > 0

def test_get_public_key_pem(rsa_instance):
    """Test exporting public key to PEM format."""
    pem = rsa_instance.get_public_key_pem()
    assert pem.startswith("-----BEGIN PUBLIC KEY-----")
    assert pem.endswith("-----END PUBLIC KEY-----\n")
    
    # Verify we can load it back
    loaded_key = serialization.load_pem_public_key(pem.encode())
    assert loaded_key is not None

def test_encryption_decryption(rsa_instance):
    """Test the full encryption and decryption cycle."""
    original_text = '{"username": "admin", "password": "secret_password"}'
    
    # 1. Encrypt (simulate client side)
    # Note: We use the helper method from the class for convenience, 
    # but in reality client uses JS. Here we verify the logic works.
    public_key_pem = rsa_instance.get_public_key_pem()
    public_key = serialization.load_pem_public_key(public_key_pem.encode())
    
    ciphertext = public_key.encrypt(
        original_text.encode(),
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    encrypted_b64 = base64.b64encode(ciphertext).decode('utf-8')
    
    # 2. Decrypt (server side)
    decrypted_text = rsa_instance.decrypt(encrypted_b64)
    
    assert decrypted_text == original_text

def test_decrypt_invalid_base64(rsa_instance):
    """Test decryption with invalid base64 input."""
    with pytest.raises(ValueError, match="Invalid base64"):
        rsa_instance.decrypt("not-valid-base-64")

def test_decrypt_garbage_data(rsa_instance):
    """Test decryption with valid base64 but invalid RSA ciphertext."""
    garbage = base64.b64encode(b"garbage data").decode('utf-8')
    with pytest.raises(ValueError, match="Failed to decrypt data"):
        rsa_instance.decrypt(garbage)

def test_singleton_pattern():
    """Test that get_rsa_encryption returns a singleton."""
    instance1 = get_rsa_encryption()
    instance2 = get_rsa_encryption()
    assert instance1 is instance2
