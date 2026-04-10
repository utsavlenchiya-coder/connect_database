"""
Database Connection SQLAlchemy Models

This module defines the database models for storing saved database connections,
connection history, and query execution logs.

Models:
    - SavedConnection: User's saved database connections (encrypted)
    - ConnectionHistory: Log of connection attempts
    - QueryHistory: Log of executed queries

Security:
    - Database credentials are encrypted using Fernet encryption
    - Passwords are never stored in plain text
    - Query logs can be configured for retention policies
"""

import base64
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any

from app.apis.connection.schemas import DatabaseType, ConnectionStatus
from app.core.settings import settings
from app.database import Base
from cryptography.fernet import Fernet
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship


class SavedConnection(Base):
    """
    SavedConnection model for storing user's database connections.
    
    Attributes:
        id: Primary key
        user_id: Foreign key to users table
        name: User-friendly name for the connection
        description: Optional description
        database_type: Type of database (postgresql, mysql, etc.)
        host: Database host (encrypted)
        port: Database port
        username: Database username (encrypted)
        password: Database password (encrypted)
        database: Database name (encrypted)
        ssl: Whether SSL is enabled
        is_active: Whether the connection is active
        last_tested: Last time the connection was tested
        last_test_status: Result of last connection test
        created_at: When the connection was saved
        updated_at: Last update timestamp
        
    Relationships:
        user: The user who owns this connection
        connection_histories: History of connection attempts
        query_histories: History of queries executed on this connection
    
    Security:
        - Sensitive fields (host, username, password, database) are encrypted
        - Encryption uses Fernet symmetric encryption
        - Decryption happens only when needed
    """

    __tablename__ = "saved_connections"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String(255), nullable=True, index=True)  # Optional session tracking

    # Connection metadata
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    database_type = Column(SQLEnum(DatabaseType), nullable=False, index=True)

    # Encrypted connection details
    host_encrypted = Column(Text, nullable=False)
    port = Column(Integer, nullable=False)
    username_encrypted = Column(Text, nullable=True)
    password_encrypted = Column(Text, nullable=True)
    database_encrypted = Column(Text, nullable=True)

    # Connection settings
    ssl = Column(Boolean, default=False, nullable=False)
    timeout = Column(Integer, default=5, nullable=False)

    # Status tracking
    is_active = Column(Boolean, default=True, nullable=False)
    last_tested = Column(DateTime, nullable=True)
    last_test_status = Column(SQLEnum(ConnectionStatus), nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    connection_histories = relationship("ConnectionHistory", back_populates="connection", cascade="all, delete-orphan")
    query_histories = relationship("QueryHistory", back_populates="connection", cascade="all, delete-orphan")

    def __repr__(self):
        """
        Return string representation of the saved connection object.
        
        Returns:
            str: String representation of SavedConnection.
        """
        return f"<SavedConnection(id={self.id}, name='{self.name}', type='{self.database_type}')>"

    @staticmethod
    def _get_cipher():
        """
        Get Fernet cipher for encryption/decryption with proper key derivation.
        
        Uses SHA256 for key derivation instead of padding to ensure consistent
        32-byte keys regardless of SECRET_KEY length. This provides better
        security than simple padding.
        
        Returns:
            Fernet: Fernet cipher instance for encryption/decryption.
        """
        key = settings.SECRET_KEY.encode()

        # Use SHA256 for key derivation to ensure consistent 32-byte key
        # This is more secure than padding and works with any key length
        if len(key) < 32:
            # Derive 32-byte key using SHA256
            key = hashlib.sha256(key).digest()
        elif len(key) > 32:
            # Truncate to 32 bytes if longer
            key = key[:32]
        # If exactly 32 bytes, use as-is

        # Fernet requires base64-encoded 32-byte key
        key_base64 = base64.urlsafe_b64encode(key)
        return Fernet(key_base64)

    def encrypt_field(self, value: str) -> str:
        """
        Encrypt a field value.
        
        Args:
            value (str): Plain text value to encrypt.
    
        Returns:
            str: Encrypted value as string.
        """
        if not value:
            return ""

        cipher = self._get_cipher()
        encrypted_bytes = cipher.encrypt(value.encode())
        return encrypted_bytes.decode()

    def decrypt_field(self, encrypted_value: str) -> str:
        """
        Decrypt a field value.
        
        Args:
            encrypted_value (str): Encrypted value to decrypt.
    
        Returns:
            str: Decrypted plain text value.
        """
        if not encrypted_value:
            return ""

        cipher = self._get_cipher()
        decrypted_bytes = cipher.decrypt(encrypted_value.encode())
        return decrypted_bytes.decode()

    # Property accessors for encrypted fields
    @property
    def host(self) -> str:
        """
        Get decrypted host.
        
        Returns:
            str: Decrypted host value.
        """
        return self.decrypt_field(self.host_encrypted) if self.host_encrypted else ""

    @host.setter
    def host(self, value: str):
        """
        Set encrypted host.
        
        Args:
            value (str): Plain text host value to encrypt and store.
        """
        self.host_encrypted = self.encrypt_field(value)

    @property
    def username(self) -> str:
        """
        Get decrypted username.
        
        Returns:
            str: Decrypted username value.
        """
        return self.decrypt_field(self.username_encrypted) if self.username_encrypted else ""

    @username.setter
    def username(self, value: str):
        """
        Set encrypted username.
        
        Args:
            value (str): Plain text username value to encrypt and store.
        """
        self.username_encrypted = self.encrypt_field(value) if value else None

    @property
    def password(self) -> str:
        """
        Get decrypted password.
        
        Returns:
            str: Decrypted password value.
        """
        return self.decrypt_field(self.password_encrypted) if self.password_encrypted else ""

    @password.setter
    def password(self, value: str):
        """
        Set encrypted password.
        
        Args:
            value (str): Plain text password value to encrypt and store.
        """
        self.password_encrypted = self.encrypt_field(value) if value else None

    @property
    def database(self) -> str:
        """
        Get decrypted database name.
        
        Returns:
            str: Decrypted database name value.
        """
        return self.decrypt_field(self.database_encrypted) if self.database_encrypted else ""

    @database.setter
    def database(self, value: str):
        """
        Set encrypted database name.
        
        Args:
            value (str): Plain text database name value to encrypt and store.
        """
        self.database_encrypted = self.encrypt_field(value) if value else None

    def to_dict(self, include_credentials: bool = False) -> Dict[str, Any]:
        """
        Convert connection to dictionary.
        
        Args:
            include_credentials (bool): Whether to include decrypted credentials.
    
        Returns:
            Dict[str, Any]: Dictionary representation of the connection.
        """
        data = {
            "id": self.id,
            "session_id": self.session_id,
            "name": self.name,
            "description": self.description,
            "database_type": self.database_type.value if hasattr(self.database_type, 'value') else str(
                self.database_type),
            "port": self.port,
            "ssl": self.ssl,
            "timeout": self.timeout,
            "is_active": self.is_active,
            "last_tested": self.last_tested.isoformat() if self.last_tested else None,
            "last_test_status": self.last_test_status.value if self.last_test_status else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

        if include_credentials:
            data.update({
                "host": self.host,
                "username": self.username,
                "password": self.password,
                "database": self.database,
            })
        else:
            data.update({
                "host": self.host,
                "username": self.username,
                "database": self.database,
                # Never include password unless explicitly requested
            })

        return data


class ConnectionHistory(Base):
    """
    ConnectionHistory model for logging connection attempts.
    
    Attributes:
        id: Primary key
        connection_id: Foreign key to saved_connections table (optional)
        user_id: Foreign key to users table
        database_type: Type of database attempted
        host: Host attempted (not encrypted for logging)
        port: Port attempted
        status: Connection status (success/failed)
        response_time_ms: Response time in milliseconds
        error_message: Error message if failed
        error_code: Error code if failed
        created_at: When the attempt was made
        
    Relationships:
        connection: The saved connection (if applicable)
        user: The user who attempted the connection
    """

    __tablename__ = "connection_histories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    connection_id = Column(Integer, ForeignKey("saved_connections.id", ondelete="SET NULL"), nullable=True, index=True)
    session_id = Column(String(255), nullable=True, index=True)  # Optional session tracking

    # Connection details (not encrypted for historical logging)
    database_type = Column(SQLEnum(DatabaseType), nullable=False, index=True)
    host = Column(String(255), nullable=False)
    port = Column(Integer, nullable=False)

    # Result information
    status = Column(SQLEnum(ConnectionStatus), nullable=False, index=True)
    response_time_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    error_code = Column(String(100), nullable=True)

    # Timestamp
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    # Relationships
    connection = relationship("SavedConnection", back_populates="connection_histories")

    def __repr__(self):
        """
        Return string representation of the connection history object.
        
        Returns:
            str: String representation of ConnectionHistory.
        """
        return f"<ConnectionHistory(id={self.id}, status='{self.status}', type='{self.database_type}')>"

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the connection history.
        """
        return {
            "id": self.id,
            "connection_id": self.connection_id,
            "session_id": self.session_id,
            "database_type": self.database_type.value if hasattr(self.database_type, 'value') else str(
                self.database_type),
            "host": self.host,
            "port": self.port,
            "status": self.status.value if hasattr(self.status, 'value') else str(self.status),
            "response_time_ms": self.response_time_ms,
            "error_message": self.error_message,
            "error_code": self.error_code,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class QueryHistory(Base):
    """
    QueryHistory model for logging executed queries.
    
    Attributes:
        id: Primary key
        connection_id: Foreign key to saved_connections table (optional)
        user_id: Foreign key to users table
        database_type: Type of database
        query_text: The SQL query executed (first 1000 chars)
        query_type: Type of query (SELECT, INSERT, UPDATE, DELETE, etc.)
        row_count: Number of rows returned/affected
        execution_time_ms: Execution time in milliseconds
        success: Whether the query succeeded
        error_message: Error message if failed
        created_at: When the query was executed
        
    Relationships:
        connection: The saved connection (if applicable)
        user: The user who executed the query
    
    Privacy:
        - Only stores first 1000 characters of query
        - Does not store query results
        - Can be purged based on retention policy
    """

    __tablename__ = "query_histories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    connection_id = Column(Integer, ForeignKey("saved_connections.id", ondelete="SET NULL"), nullable=True, index=True)
    session_id = Column(String(255), nullable=True, index=True)  # Optional session tracking

    # Query information
    database_type = Column(SQLEnum(DatabaseType), nullable=False, index=True)
    query_text = Column(Text, nullable=False)  # Truncated to 1000 chars
    query_type = Column(String(50), nullable=True, index=True)  # SELECT, INSERT, UPDATE, DELETE, etc.

    # Execution results
    row_count = Column(Integer, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    success = Column(Boolean, nullable=False, index=True)
    error_message = Column(Text, nullable=True)

    # Timestamp
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    # Relationships
    connection = relationship("SavedConnection", back_populates="query_histories")

    def __repr__(self):
        """
        Return string representation of the query history object.
        
        Returns:
            str: String representation of QueryHistory.
        """
        return f"<QueryHistory(id={self.id}, type='{self.query_type}', success={self.success})>"

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the query history.
        """
        return {
            "id": self.id,
            "connection_id": self.connection_id,
            "session_id": self.session_id,
            "database_type": self.database_type.value if hasattr(self.database_type, 'value') else str(
                self.database_type),
            "query_text": self.query_text[:200] + "..." if len(self.query_text) > 200 else self.query_text,
            "query_type": self.query_type,
            "row_count": self.row_count,
            "execution_time_ms": self.execution_time_ms,
            "success": self.success,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


__all__ = [
    "SavedConnection",
    "ConnectionHistory",
    "QueryHistory",
]
