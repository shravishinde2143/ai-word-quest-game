import { useCallback, useEffect, useRef, useState } from 'react';

import { ApiError } from '@/services/apiClient';
import { systemService } from '@/services/systemService';
import type { HealthResponse } from '@/types/api';

type State =
  | { status: 'loading' }
  | { status: 'online'; health: HealthResponse }
  | { status: 'offline'; message: string };

/** Checks /api/health and exposes a retry. Offline is a normal state, not a crash. */
export function useBackendStatus() {
  const [state, setState] = useState<State>({ status: 'loading' });
  const controllerRef = useRef<AbortController | null>(null);

  const check = useCallback(async () => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setState({ status: 'loading' });
    try {
      const health = await systemService.health(controller.signal);
      if (!controller.signal.aborted) setState({ status: 'online', health });
    } catch (err) {
      if (controller.signal.aborted) return;
      setState({
        status: 'offline',
        message: err instanceof ApiError ? err.message : 'Unexpected error contacting the server.',
      });
    }
  }, []);

  useEffect(() => {
    void check();
    return () => controllerRef.current?.abort();
  }, [check]);

  return { state, retry: check };
}
