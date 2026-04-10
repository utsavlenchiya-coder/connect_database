/**
 * RSA Encryption Utilities
 * 
 * Client-side encryption utilities for encrypting credentials with the server's
 * RSA public key before transmission.
 * 
 * Usage:
 *   ```typescript
 *   import { getPublicKey, encryptCredentials } from '@/utils/encryption';
 *   
 *   // Get server's public key
 *   const keyData = await getPublicKey();
 *   
 *   // Encrypt credentials
 *   const encrypted = encryptCredentials(credentials, keyData.public_key);
 *   
 *   // Send to server
 *   await fetch('/api/v1/auth/token', {
 *     method: 'POST',
 *     body: JSON.stringify({
 *       encrypted_credentials: encrypted,
 *       key_id: keyData.key_id
 *     })
 *   });
 *   ```
 */

import forge from 'node-forge';
import type { PublicKeyResponse, EncryptableCredentials } from '@/types/encryption';

// API base URL (adjust based on your environment)
// Next.js uses process.env.NEXT_PUBLIC_* for client-side env vars
const API_BASE_URL = typeof process !== 'undefined' && process.env.NEXT_PUBLIC_API_URL
    ? process.env.NEXT_PUBLIC_API_URL
    : 'http://localhost:8000';


/**
 * Cache for public key to avoid repeated server requests
 */
let cachedPublicKey: PublicKeyResponse | null = null;
let cacheTimestamp: number | null = null;
const CACHE_DURATION_MS = 5 * 60 * 1000; // 5 minutes

/**
 * Fetch RSA public key from the server
 * 
 * @param forceRefresh - Force refresh even if cached key exists
 * @returns Public key data from server
 * @throws Error if fetch fails or server returns error
 * 
 * @example
 * ```typescript
 * const keyData = await getPublicKey();
 * console.log('Key ID:', keyData.key_id);
 * console.log('Algorithm:', keyData.algorithm);
 * ```
 */
export async function getPublicKey(forceRefresh: boolean = false): Promise<PublicKeyResponse> {
    const now = Date.now();

    // Return cached key if valid
    if (
        !forceRefresh &&
        cachedPublicKey &&
        cacheTimestamp &&
        (now - cacheTimestamp) < CACHE_DURATION_MS
    ) {
        return cachedPublicKey;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/v1/auth/public-key`);

        if (!response.ok) {
            throw new Error(`Failed to fetch public key: ${response.statusText}`);
        }

        const data: PublicKeyResponse = await response.json();

        // Validate response
        if (!data.public_key || !data.key_id) {
            throw new Error('Invalid public key response from server');
        }

        // Update cache
        cachedPublicKey = data;
        cacheTimestamp = now;

        return data;
    } catch (error) {
        console.error('Error fetching public key:', error);
        throw new Error(`Failed to get public key: ${error instanceof Error ? error.message : 'Unknown error'}`);
    }
}

/**
 * Encrypt data with RSA-OAEP using the provided public key
 * 
 * @param data - String data to encrypt
 * @param publicKeyPem - PEM-encoded RSA public key
 * @returns Base64-encoded encrypted data
 * @throws Error if encryption fails
 * 
 * @internal
 */
function encryptWithRSA(data: string, publicKeyPem: string): string {
    try {
        // Convert PEM to forge public key
        const publicKey = forge.pki.publicKeyFromPem(publicKeyPem);

        // Encrypt with RSA-OAEP (SHA-256)
        const encrypted = publicKey.encrypt(data, 'RSA-OAEP', {
            md: forge.md.sha256.create(),
            mgf1: {
                md: forge.md.sha256.create()
            }
        });

        // Convert to base64
        return forge.util.encode64(encrypted);
    } catch (error) {
        console.error('RSA encryption error:', error);
        throw new Error(`Failed to encrypt data: ${error instanceof Error ? error.message : 'Unknown error'}`);
    }
}

/**
 * Encrypt credentials object for transmission to server
 * 
 * Serializes the credentials to JSON, then encrypts with RSA-OAEP using
 * the server's public key.
 * 
 * @param credentials - Credentials object to encrypt
 * @param publicKeyPem - PEM-encoded RSA public key from server
 * @returns Base64-encoded encrypted credentials
 * @throws Error if serialization or encryption fails
 * 
 * @example
 * ```typescript
 * const credentials = {
 *   database_type: 'postgresql',
 *   host: 'localhost',
 *   port: 5432,
 *   username: 'admin',
 *   password: 'secret123',
 *   database: 'mydb'
 * };
 * 
 * const publicKey = await getPublicKey();
 * const encrypted = encryptCredentials(credentials, publicKey.public_key);
 * ```
 */
export function encryptCredentials(
    credentials: EncryptableCredentials,
    publicKeyPem: string
): string {
    try {
        // Serialize to JSON
        const credentialsJson = JSON.stringify(credentials);

        // Encrypt with RSA
        return encryptWithRSA(credentialsJson, publicKeyPem);
    } catch (error) {
        console.error('Failed to encrypt credentials:', error);
        throw new Error(`Credential encryption failed: ${error instanceof Error ? error.message : 'Unknown error'}`);
    }
}

/**
 * Encrypt credentials and prepare request payload
 * 
 * Convenience function that combines fetching the public key,
 * encrypting credentials, and preparing the request payload.
 * 
 * @param credentials - Credentials to encrypt
 * @returns Encrypted credentials request payload ready to send to server
 * @throws Error if key fetch or encryption fails
 * 
 * @example
 * ```typescript
 * const credentials = { username: 'admin', password: 'secret' };
 * const payload = await encryptCredentialsForRequest(credentials);
 * 
 * // Send to server
 * await fetch('/api/v1/auth/token', {
 *   method: 'POST',
 *   headers: { 'Content-Type': 'application/json' },
 *   body: JSON.stringify(payload)
 * });
 * ```
 */
export async function encryptCredentialsForRequest(
    credentials: EncryptableCredentials
): Promise<{ encrypted_credentials: string; key_id: string }> {
    // Get public key
    const keyData = await getPublicKey();

    // Encrypt credentials
    const encrypted = encryptCredentials(credentials, keyData.public_key);

    // Return payload
    return {
        encrypted_credentials: encrypted,
        key_id: keyData.key_id
    };
}

/**
 * Clear the cached public key
 * 
 * Useful for forcing a refresh of the public key, for example
 * after a key rotation event.
 */
export function clearPublicKeyCache(): void {
    cachedPublicKey = null;
    cacheTimestamp = null;
}

/**
 * Check if RSA encryption is available
 * 
 * @returns true if node-forge library is loaded and ready
 */
export function isEncryptionAvailable(): boolean {
    try {
        return !!forge && !!forge.pki && !!forge.md;
    } catch {
        return false;
    }
}
