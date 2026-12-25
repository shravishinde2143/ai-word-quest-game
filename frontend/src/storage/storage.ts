import AsyncStorage from '@react-native-async-storage/async-storage';

import { DEFAULT_DIFFICULTY, DEFAULT_WORD_LENGTH } from '@/constants/game';
import type { GameSettings } from '@/types/game';

/** All AsyncStorage keys in one place, versioned so the schema can evolve. */
export const STORAGE_KEYS = {
  settings: 'awq:v1:settings',
  statistics: 'awq:v1:statistics',
  anonymousSessionId: 'awq:v1:anonymous-session-id',
  dailyResults: 'awq:v1:daily-results',
} as const;

export async function getJSON<T>(key: string, fallback: T): Promise<T> {
  try {
    const raw = await AsyncStorage.getItem(key);
    return raw == null ? fallback : (JSON.parse(raw) as T);
  } catch {
    return fallback; // corrupt or unavailable storage must never crash the game
  }
}

export async function setJSON<T>(key: string, value: T): Promise<void> {
  try {
    await AsyncStorage.setItem(key, JSON.stringify(value));
  } catch (err) {
    console.warn(`Failed to persist ${key}`, err);
  }
}

export const DEFAULT_SETTINGS: GameSettings = {
  difficulty: DEFAULT_DIFFICULTY,
  wordLength: DEFAULT_WORD_LENGTH,
};

export const loadSettings = () => getJSON<GameSettings>(STORAGE_KEYS.settings, DEFAULT_SETTINGS);
export const saveSettings = (s: GameSettings) => setJSON(STORAGE_KEYS.settings, s);

/** Stable random ID that identifies an anonymous player to the backend. */
export async function getAnonymousSessionId(): Promise<string> {
  const existing = await getJSON<string | null>(STORAGE_KEYS.anonymousSessionId, null);
  if (existing) return existing;
  const id = generateId();
  await setJSON(STORAGE_KEYS.anonymousSessionId, id);
  return id;
}

function generateId(): string {
  const c = globalThis.crypto as Crypto | undefined;
  if (c?.randomUUID) return c.randomUUID();
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (ch) => {
    const r = (Math.random() * 16) | 0;
    return (ch === 'x' ? r : (r & 0x3) | 0x8).toString(16);
  });
}
