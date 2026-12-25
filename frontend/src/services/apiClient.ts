import Constants from 'expo-constants';
import { Platform } from 'react-native';

import type { ApiErrorBody } from '@/types/api';

const API_PORT = 8000;
const DEFAULT_TIMEOUT_MS = 10_000;

/**
 * Resolve the backend URL:
 * 1. EXPO_PUBLIC_API_URL if set (production / manual override)
 * 2. Web → localhost
 * 3. Native dev (Expo Go) → the same LAN host the Expo dev server runs on
 */
export function resolveApiBaseUrl(): string {
  const fromEnv = process.env.EXPO_PUBLIC_API_URL?.trim();
  if (fromEnv) return fromEnv.replace(/\/+$/, '');

  if (Platform.OS === 'web') return `http://localhost:${API_PORT}/api`;

  const hostUri = Constants.expoConfig?.hostUri; // e.g. "192.168.1.20:8081"
  const host = hostUri?.split(':')[0];
  if (host) return `http://${host}:${API_PORT}/api`;

  // Android emulator reaches the host machine through 10.0.2.2.
  return Platform.OS === 'android'
    ? `http://10.0.2.2:${API_PORT}/api`
    : `http://localhost:${API_PORT}/api`;
}

export const API_BASE_URL = resolveApiBaseUrl();

export type ApiErrorKind = 'network' | 'timeout' | 'http' | 'parse';

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly kind: ApiErrorKind,
    public readonly status?: number,
    public readonly code?: string,
    public readonly details?: unknown,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST';
  body?: unknown;
  timeoutMs?: number;
  signal?: AbortSignal;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, timeoutMs = DEFAULT_TIMEOUT_MS, signal } = options;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const onOuterAbort = () => controller.abort();
  signal?.addEventListener('abort', onOuterAbort);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: { Accept: 'application/json', ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch (err) {
    if (controller.signal.aborted && !signal?.aborted) {
      throw new ApiError('The server took too long to respond.', 'timeout');
    }
    throw new ApiError(`Can't reach the game server at ${API_BASE_URL}.`, 'network');
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener('abort', onOuterAbort);
  }

  let data: unknown;
  try {
    data = await response.json();
  } catch {
    throw new ApiError('The server sent an unreadable response.', 'parse', response.status);
  }

  if (!response.ok) {
    const err = (data as Partial<ApiErrorBody>)?.error;
    throw new ApiError(
      err?.message ?? `Request failed (${response.status}).`,
      'http',
      response.status,
      err?.code,
      err?.details,
    );
  }
  return data as T;
}
