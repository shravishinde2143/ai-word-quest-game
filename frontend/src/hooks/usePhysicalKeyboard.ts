import { useEffect, useRef } from 'react';
import { Platform } from 'react-native';

import { isLetter } from '@/utils/letterStates';

interface Handlers {
  onLetter: (letter: string) => void;
  onBackspace: () => void;
  onEnter: () => void;
}

/** Web only: type on a real keyboard (A-Z, Enter, Backspace). No-op on iOS/Android. */
export function usePhysicalKeyboard(handlers: Handlers, enabled = true) {
  // Keep the latest handlers without re-subscribing on every render.
  const ref = useRef(handlers);
  ref.current = handlers;

  useEffect(() => {
    if (Platform.OS !== 'web' || !enabled || typeof window === 'undefined') return;

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return; // leave browser shortcuts alone
      const target = e.target as HTMLElement | null;
      if (target && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))) {
        return;
      }
      if (e.key === 'Enter') {
        if (e.repeat) return;
        e.preventDefault();
        ref.current.onEnter();
      } else if (e.key === 'Backspace') {
        e.preventDefault();
        ref.current.onBackspace();
      } else if (isLetter(e.key)) {
        e.preventDefault();
        ref.current.onLetter(e.key.toUpperCase());
      }
    };

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [enabled]);
}
