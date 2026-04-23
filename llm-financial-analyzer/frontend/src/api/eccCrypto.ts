/**
 * ECC (ECDH P-256) + AES-256-GCM envelope encryption for auth credentials.
 * Uses the Web Crypto API — no external dependencies.
 */

import type { EncryptedEnvelope } from "../types";

function toBase64Url(buf: ArrayBuffer): string {
  const bytes = new Uint8Array(buf);
  let s = "";
  bytes.forEach((b) => (s += String.fromCharCode(b)));
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function exportPublicKeyPem(key: CryptoKey): Promise<string> {
  const spki = await crypto.subtle.exportKey("spki", key);
  const b64 = btoa(String.fromCharCode(...new Uint8Array(spki)));
  const lines = b64.match(/.{1,64}/g)!.join("\n");
  return `-----BEGIN PUBLIC KEY-----\n${lines}\n-----END PUBLIC KEY-----`;
}

function pemToArrayBuffer(pem: string): ArrayBuffer {
  const b64 = pem.replace(/-----[^-]+-----/g, "").replace(/\s/g, "");
  const bin = atob(b64);
  const buf = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  return buf.buffer;
}

export type { EncryptedEnvelope };

/**
 * Encrypt a JSON payload using ECDH key agreement with the server's public key,
 * then AES-256-GCM with an HKDF-derived key.
 */
export async function encryptCredentials(
  serverPubKeyPem: string,
  payload: Record<string, string>,
): Promise<EncryptedEnvelope> {
  // Generate ephemeral client key pair
  const clientKp = await crypto.subtle.generateKey(
    { name: "ECDH", namedCurve: "P-256" },
    true,
    ["deriveBits"],
  );

  // Import server public key
  const serverPub = await crypto.subtle.importKey(
    "spki",
    pemToArrayBuffer(serverPubKeyPem),
    { name: "ECDH", namedCurve: "P-256" },
    false,
    [],
  );

  // Derive shared secret
  const sharedBits = await crypto.subtle.deriveBits(
    { name: "ECDH", public: serverPub },
    clientKp.privateKey,
    256,
  );

  // HKDF → AES-256-GCM key
  const hkdfKey = await crypto.subtle.importKey("raw", sharedBits, "HKDF", false, ["deriveKey"]);
  const aesKey = await crypto.subtle.deriveKey(
    { name: "HKDF", hash: "SHA-256", salt: new Uint8Array(0), info: new TextEncoder().encode("fsag-auth-v1") },
    hkdfKey,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt"],
  );

  // Encrypt
  const nonce = crypto.getRandomValues(new Uint8Array(12));
  const plaintext = new TextEncoder().encode(JSON.stringify(payload));
  const ct = await crypto.subtle.encrypt({ name: "AES-GCM", iv: nonce }, aesKey, plaintext);

  return {
    client_public_key: await exportPublicKeyPem(clientKp.publicKey),
    ciphertext: toBase64Url(ct),
    nonce: toBase64Url(nonce.buffer),
  };
}
