import type { GameConfigResponse, HealthResponse } from '@/types/api';

import { apiRequest } from './apiClient';

export const systemService = {
  health: (signal?: AbortSignal) => apiRequest<HealthResponse>('/health', { signal }),
  config: (signal?: AbortSignal) => apiRequest<GameConfigResponse>('/config', { signal }),
};
