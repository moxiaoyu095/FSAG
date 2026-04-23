import { api } from "./analysisApi";
import { encryptCredentials } from "./eccCrypto";
import type { AuthToken, AuthRegisterResponse, AuthMessage } from "../types";

let _serverPubKey: string | null = null;

async function getServerPublicKey(forceRefresh = false): Promise<string> {
  if (_serverPubKey && !forceRefresh) return _serverPubKey;
  const { data } = await api.get<{ public_key: string }>("/api/auth/pubkey");
  _serverPubKey = data.public_key;
  return _serverPubKey;
}

export async function loginEncrypted(username: string, password: string): Promise<AuthToken> {
  const pubKey = await getServerPublicKey();
  const envelope = await encryptCredentials(pubKey, { username, password });
  try {
    const { data } = await api.post<AuthToken>("/api/auth/login/encrypted", envelope);
    return data;
  } catch (err: unknown) {
    const e = err as { response?: { status?: number; data?: { detail?: string } } };
    if (e?.response?.status === 400 && e?.response?.data?.detail === "Decryption failed") {
      // Server key rotated — refresh pubkey and retry once
      try {
        const freshKey = await getServerPublicKey(true);
        const retryEnvelope = await encryptCredentials(freshKey, { username, password });
        const { data } = await api.post<AuthToken>("/api/auth/login/encrypted", retryEnvelope);
        return data;
      } catch {
        // ECC retry also failed — fall back to plain login
        const { data } = await api.post<AuthToken>("/api/auth/login", { username, password });
        return data;
      }
    }
    throw err;
  }
}

export async function register(
  username: string,
  password: string,
  email: string = "",
): Promise<AuthRegisterResponse> {
  const { data } = await api.post<AuthRegisterResponse>("/api/auth/register", {
    username,
    password,
    email,
  });
  return data;
}

export async function verifyEmail(username: string, code: string): Promise<AuthMessage> {
  const { data } = await api.post<AuthMessage>("/api/auth/verify-email", { username, code });
  return data;
}

export async function requestPasswordReset(email: string): Promise<AuthMessage> {
  const { data } = await api.post<AuthMessage>("/api/auth/request-reset", { email });
  return data;
}

export async function resetPassword(
  email: string,
  code: string,
  new_password: string,
): Promise<AuthMessage> {
  const { data } = await api.post<AuthMessage>("/api/auth/reset-password", {
    email,
    code,
    new_password,
  });
  return data;
}
