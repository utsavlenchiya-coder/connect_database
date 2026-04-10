/**
 * RSA Encryption Utility Types
 * 
 * TypeScript type definitions for RSA encryption functionality.
 */

/**
 * Public key response from the server
 */
export interface PublicKeyResponse {
    /** PEM-encoded RSA public key */
    public_key: string;

    /** Unique identifier for this key (for rotation support) */
    key_id: string;

    /** Encryption algorithm used (RSA-OAEP-SHA256) */
    algorithm: string;

    /** Key size in bits (e.g., 2048) */
    key_size: number;

    /** SHA-256 fingerprint of the public key */
    fingerprint: string;
}

/**
 * Request format for encrypted credentials
 */
export interface EncryptedCredentialsRequest {
    /** Base64-encoded RSA-encrypted JSON credentials */
    encrypted_credentials: string;

    /** Optional: ID of the public key used for encryption */
    key_id?: string;
}

/**
 * Generic credentials type that can be encrypted
 */
export interface EncryptableCredentials {
    [key: string]: any;
}
