import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach, vi } from 'vitest';

// Node 26 exposes a separate, disabled global storage implementation. Supply
// deterministic browser storage for component tests without writing a file.
const preferences = new Map<string, string>();
const storage: Storage = {
  get length() {
    return preferences.size;
  },
  clear: () => preferences.clear(),
  getItem: (key) => preferences.get(key) ?? null,
  key: (index) => Array.from(preferences.keys())[index] ?? null,
  removeItem: (key) => {
    preferences.delete(key);
  },
  setItem: (key, value) => {
    preferences.set(key, value);
  },
};
Object.defineProperty(window, 'localStorage', { configurable: true, value: storage });
vi.stubGlobal('localStorage', storage);

Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  })),
});

afterEach(() => {
  cleanup();
  localStorage.clear();
});
