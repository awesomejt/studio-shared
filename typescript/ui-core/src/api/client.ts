/**
 * API client factory. Injects X-Organization header on every request and
 * normalises errors so callers don't have to inspect response.ok everywhere.
 */

import type { AuditEvent, Setting, TodoItem } from '../types/models';

export interface ApiClientConfig {
  /** Base URL prefix for all requests. Defaults to '' (same-origin). */
  baseUrl?: string;
  /** Returns the current organization key. Called per request. */
  getOrganization: () => string;
}

export interface ApiError extends Error {
  status: number;
}

function createApiError(status: number, message: string): ApiError {
  const err = new Error(message) as ApiError;
  err.status = status;
  return err;
}

export function createApiClient(config: ApiClientConfig) {
  const { baseUrl = '', getOrganization } = config;

  async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
    const org = getOrganization();
    const headers = new Headers(options.headers ?? {});
    headers.set('X-Organization', org);
    if (options.body && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json');
    }

    const resp = await fetch(`${baseUrl}${path}`, { ...options, headers });
    if (!resp.ok) {
      const text = await resp.text().catch(() => resp.statusText);
      throw createApiError(resp.status, `API ${resp.status}: ${text}`);
    }
    if (resp.status === 204) return undefined as T;
    return resp.json() as Promise<T>;
  }

  return {
    /** Raw fetch with org header injection. */
    fetch: apiFetch,

    todos: {
      list: (entityId: number) =>
        apiFetch<TodoItem[]>(`/todos/?entity_id=${entityId}`),

      create: (entityId: number, title: string) =>
        apiFetch<TodoItem>('/todos/', {
          method: 'POST',
          body: JSON.stringify({ entity_id: entityId, title }),
        }),

      update: (id: number, patch: Partial<Pick<TodoItem, 'title' | 'is_completed'>>) =>
        apiFetch<TodoItem>(`/todos/${id}`, {
          method: 'PUT',
          body: JSON.stringify(patch),
        }),

      delete: (id: number) =>
        apiFetch<void>(`/todos/${id}`, { method: 'DELETE' }),
    },

    settings: {
      list: () => apiFetch<Setting[]>('/settings/'),
      get: (key: string) => apiFetch<Setting>(`/settings/${key}`),
      update: (key: string, value: unknown, description?: string) =>
        apiFetch<Setting>(`/settings/${key}`, {
          method: 'PUT',
          body: JSON.stringify({ value, description }),
        }),
    },

    audit: {
      list: (params?: { entity_type?: string; entity_id?: string; limit?: number }) => {
        const qs = new URLSearchParams();
        if (params?.entity_type) qs.set('entity_type', params.entity_type);
        if (params?.entity_id) qs.set('entity_id', params.entity_id);
        if (params?.limit != null) qs.set('limit', String(params.limit));
        const query = qs.toString();
        return apiFetch<AuditEvent[]>(`/audit/${query ? `?${query}` : ''}`);
      },
      get: (id: number) => apiFetch<AuditEvent>(`/audit/${id}`),
    },
  };
}

export type StudioApiClient = ReturnType<typeof createApiClient>;

/** Resolve org from localStorage keys the monorepo used, or a VITE env var. */
export function resolveOrganizationFromEnv(): string {
  const storage = typeof window !== 'undefined' ? window.localStorage : undefined;
  if (storage && typeof storage.getItem === 'function') {
    const stored =
      storage.getItem('organization-id') ??
      storage.getItem('organization-name') ??
      storage.getItem('organization') ??
      '';
    if (stored.trim()) return stored.trim().toLowerCase();
  }
  // Vite-style env vars
  const fromEnv =
    (typeof import.meta !== 'undefined' &&
      (import.meta.env?.VITE_ORGANIZATION_ID ??
        import.meta.env?.VITE_ORGANIZATION_NAME ??
        import.meta.env?.VITE_ORGANIZATION)) ||
    '';
  return (fromEnv as string).trim().toLowerCase() || 'default';
}
