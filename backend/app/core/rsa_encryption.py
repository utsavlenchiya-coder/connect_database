"""
RSA Encryption Module

This module handles RSA hybrid encryption for client-side credential protection.
Provides key generation, public key distribution, and server-side decryption.

Security:
    - RSA-2048 bit key pair generated at startup
    - OAEP padding with SHA-256
    - Public key distributed to clients
    - Private key kept in memory only

Usage:
    from app.core.rsa_encryption import get_rsa_encryption
    
    rsa = get_rsa_encryption()
    public_key_pem = rsa.get_public_key_pem()
    decrypted = rsa.decrypt(encrypted_data)
"""

import base64
import hashlib
import uuid
from datetime import datetime, timezone
from typing import Optional

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.backends import default_backend

from app.core.logger import get_logger
from app.core.settings import settings

logger = get_logger(__name__)


class RSAEncryption:
    """
    RSA Encryption handler for hybrid encryption.
    
    Generates and manages RSA key pair for encrypting credentials
    on the client side before transmission.
    
    Attributes:
        private_key: RSA private key (kept server-side only)
        public_key: RSA public key (distributed to clients)
        key_id: Unique identifier for this key pair
        created_at: Timestamp when key was generated
        key_size: Size of RSA key in bits
    """
    
    def __init__(self, key_size: int = 2048):
        """
        Initialize RSA encryption with new key pair.
        
        Args:
            key_size: RSA key size in bits (default: 2048)
        
        Raises:
            ValueError: If key_size is less than 2048
        """
        if key_size < 2048:
            raise ValueError("RSA key size must be at least 2048 bits")
        
        self.key_size = key_size
        self.key_id = str(uuid.uuid4())
        self.created_at = datetime.now(timezone.utc)
        
        logger.info(f"Generating {key_size}-bit RSA key pair...")
        
        # Generate RSA key pair
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
            backend=default_backend()
        )
        self.public_key = self.private_key.public_key()
        
        logger.info(
            f"RSA key pair generated successfully (key_id: {self.key_id[:8]}...)"
        )
    
    def get_public_key_pem(self) -> str:
        """
        Export public key as PEM-encoded string.
        
        Returns:
            str: PEM-encoded public key for client use
        
        Example:
            >>> rsa = RSAEncryption()
            >>> pem = rsa.get_public_key_pem()
            >>> print(pem)
            -----BEGIN PUBLIC KEY-----
            MIIBIjANBgkqhki...
            -----END PUBLIC KEY-----
        """
        pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        return pem.decode('utf-8')
    
    def get_public_key_fingerprint(self) -> str:
        """
        Get SHA-256 fingerprint of public key for verification.
        
        Returns:
            str: Hex-encoded SHA-256 hash of public key
        """
        public_key_bytes = self.public_key.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        fingerprint = hashlib.sha256(public_key_bytes).hexdigest()
        return fingerprint
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext with public key (for testing purposes).
        
        In production, encryption happens on the client side.
        This method is primarily for testing.
        
        Args:
            plaintext: String data to encrypt
        
        Returns:
            str: Base64-encoded encrypted data
        
        Raises:
            ValueError: If plaintext is too large for RSA key
        """
        plaintext_bytes = plaintext.encode('utf-8')
        
        # Check size limit (RSA can only encrypt data smaller than key size)
        max_size = (self.key_size // 8) - 2 * 32 - 2  # OAEP overhead
        if len(plaintext_bytes) > max_size:
            raise ValueError(
                f"Data too large for RSA encryption. "
                f"Max size: {max_size} bytes, got: {len(plaintext_bytes)} bytes"
            )
        
        encrypted_bytes = self.public_key.encrypt(
            plaintext_bytes,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        return base64.b64encode(encrypted_bytes).decode('utf-8')
    
    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt data encrypted with the public key.
        
        Args:
            encrypted_data: Base64-encoded encrypted data from client
        
        Returns:
            str: Decrypted plaintext
        
        Raises:
            ValueError: If data is not valid base64
            Exception: If decryption fails (invalid data, wrong key, etc.)
        
        Example:
            >>> rsa = RSAEncryption()
            >>> encrypted = client_encrypt(credentials, rsa.get_public_key_pem())
            >>> decrypted = rsa.decrypt(encrypted)
            >>> print(decrypted)
            {"username": "admin", "password": "secret"}
        """
        try:
            # Decode base64
            encrypted_bytes = base64.b64decode(encrypted_data)
        except Exception as e:
            logger.error(f"Failed to decode base64 encrypted data: {str(e)}")
            raise ValueError("Invalid base64 encoded data") from e
        
        try:
            # Decrypt with private key
            decrypted_bytes = self.private_key.decrypt(
                encrypted_bytes,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None
                )
            )
            
            return decrypted_bytes.decode('utf-8')
        
        except Exception as e:
            logger.error(f"RSA decryption failed: {str(e)}")
            raise ValueError("Failed to decrypt data. Invalid encryption or wrong key.") from e
    
    def get_key_info(self) -> dict:
        """
        Get information about the current key pair.
        
        Returns:
            dict: Key metadata (id, size, created_at, fingerprint)
        """
        return {
            "key_id": self.key_id,
            "key_size": self.key_size,
            "algorithm": "RSA-OAEP-SHA256",
            "created_at": self.created_at.isoformat(),
            "fingerprint": self.get_public_key_fingerprint(),
            "max_plaintext_size": (self.key_size // 8) - 2 * 32 - 2
        }


# Global RSA encryption instance
_rsa_encryption: Optional[RSAEncryption] = None


def get_rsa_encryption() -> RSAEncryption:
    """
    Get the global RSA encryption instance.
    
    Creates a new instance on first call (lazy initialization).
    
    Returns:
        RSAEncryption: Global RSA encryption instance
    
    Example:
        >>> from app.core.rsa_encryption import get_rsa_encryption
        >>> rsa = get_rsa_encryption()
        >>> public_key = rsa.get_public_key_pem()
    """
    global _rsa_encryption
    
    if _rsa_encryption is None:
        key_size = getattr(settings, 'RSA_KEY_SIZE', 2048)
        _rsa_encryption = RSAEncryption(key_size=key_size)
        logger.info("Global RSA encryption instance initialized")
    
    return _rsa_encryption


def reset_rsa_encryption(key_size: int = 2048) -> RSAEncryption:
    """
    Reset the global RSA encryption instance with a new key pair.
    
    This is useful for key rotation or testing purposes.
    
    Args:
        key_size: RSA key size in bits (default: 2048)
    
    Returns:
        RSAEncryption: New RSA encryption instance
    
    Warning:
        This will invalidate all previously distributed public keys.
        Clients will need to fetch the new public key.
    """
    global _rsa_encryption
    
    logger.warning("Resetting RSA encryption with new key pair")
    _rsa_encryption = RSAEncryption(key_size=key_size)
    logger.info(f"New RSA key pair generated (key_id: {_rsa_encryption.key_id[:8]}...)")
    
    return _rsa_encryption


__all__ = [
    "RSAEncryption",
    "get_rsa_encryption",
    "reset_rsa_encryption",
]
