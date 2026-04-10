# Security Architecture & Policies

To ensure enterprise-grade security for the **Database Connection Validator**, we employ a multi-layered defense-in-depth strategy. This document outlines our security architecture, credential handling procedures, and best practices.

## 🛡️ Security Architecture Overview

Our security model relies on four main pillars to protect sensitive data at rest, in transit, and during processing:

1.  **HTTPS (Transport Layer Security)**: All communication is encrypted via TLS.
2.  **Client-Side RSA Encryption**: Credentials are encrypted in the browser before transmission.
3.  **Server-Side Fernet Encryption**: Credentials stored in memory/session are encrypted symmetrically.
4.  **JWT Authentication**: Secure, stateless authentication with cryptographic signatures.

```mermaid
sequenceDiagram
    participant C as Client (Browser)
    participant S as Server (API)
    participant D as Database

    Note over C: User enters credentials
    C->>S: GET /auth/public-key
    S-->>C: Return RSA Public Key
    Note over C: Encrypt credentials (RSA-OAEP)
    C->>S: POST /auth/token (Encrypted Blob)
    Note over S: Decrypt (RSA Private Key)
    Note over S: Re-encrypt (Fernet Symmetrical)
    S-->>C: Return JWT (containing Fernet blob)
    
    Note over C: Subsequent Requests
    C->>S: Request + Bearer Token
    Note over S: Verify JWT
    Note over S: Decrypt Fernet blob -> plaintext
    S->>D: Connect & Execute
```

---

## 🔐 Client-Side RSA Hybrid Encryption

We implement hybrid encryption to ensure that plaintext database credentials are **never transmitted** over the network, even if the HTTPS layer were intercepted (e.g., by a corporate proxy or MITM).

-   **Algorithm**: RSA-OAEP with SHA-256
-   **Key Size**: 2048-bit (Configurable via `RSA_KEY_SIZE`)
-   **Key Lifecycle**:
    -   A new RSA key pair is generated **in-memory** when the backend starts.
    -   The **Public Key** is exposed via `/api/v1/auth/public-key`.
    -   The **Private Key** never leaves the server memory.
    -   Keys are not persisted to disk, ensuring that a server restart invalidates all prior encrypted payloads (Perfect Forward Secrecy property for sessions).

---

## 🔑 Credential Handling Policy

1.  **Zero Persistence**: User database credentials (passwords, API keys) are **never** stored in our backend database.
2.  **Stateless Storage**: Credentials are encrypted and embedded within the JWT token itself. The server does not keep state.
3.  **Memory Protection**: Credentials exist in plaintext only for the microseconds required to establish a connection, then are immediately discarded by the garbage collector.
4.  **Log Masking**: All logs automatically redact sensitive fields like `password`, `api_key`, and `token`.

---

## 🔒 Configuration

### RSA Encryption Settings

| Environment Variable | Description | Default | Recommended |
|----------------------|-------------|---------|-------------|
| `RSA_KEY_SIZE`       | Size of RSA Key in bits | `2048` | `2048` or `4096` |
| `RSA_ROTATION_DAYS`  | Key rotation interval | `90` | `30` |

### General Security Settings

| Environment Variable | Description | Requirement |
|----------------------|-------------|-------------|
| `SECRET_KEY` | Master key for JWT and Fernet | **Critical**: Must be 32+ random bytes |
| `ALLOWED_ORIGINS` | CORS Whitelist | Restrict to your frontend domain only |
| `DEBUG` | Debug mode | **Must be FALSE** in production |

---

## 🚨 Incident Response

If you suspect a security breach (e.g., leaked `SECRET_KEY`):

1.  **Rotate SECRET_KEY**: Change the env var and restart the server. This invalidates ALL existing JWTs immediately.
2.  **Restart Server**: This generates a new RSA key pair, invalidating any intercepted encrypted payloads.
3.  **Review Logs**: Check `backend/logs/app.log` for unusual access patterns.

---

## 🐛 Reporting Vulnerabilities

If you discover a security vulnerability, please report it privately to the development team. Do **NOT** open a public GitHub issue.

**Contact**: security@inexture.com (Example)
