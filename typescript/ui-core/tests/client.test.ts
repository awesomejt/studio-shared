import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createApiClient } from '../src/api/client';

const mockFetch = vi.fn();

beforeEach(() => {
  vi.stubGlobal('fetch', mockFetch);
});

afterEach(() => {
  vi.restoreAllMocks();
});

function jsonResp(data: unknown, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    statusText: 'OK',
    json: () => Promise.resolve(data),
    text: () => Promise.resolve(JSON.stringify(data)),
  } as Response);
}

describe('createApiClient', () => {
  const client = createApiClient({ getOrganization: () => 'my-org' });

  it('injects X-Organization header', async () => {
    mockFetch.mockReturnValue(jsonResp([]));
    await client.fetch('/test');
    const [, options] = mockFetch.mock.calls[0] as [string, RequestInit];
    const headers = new Headers(options.headers);
    expect(headers.get('X-Organization')).toBe('my-org');
  });

  it('throws ApiError on non-ok response', async () => {
    mockFetch.mockReturnValue(
      Promise.resolve({
        ok: false,
        status: 404,
        statusText: 'Not Found',
        text: () => Promise.resolve('not found'),
      } as Response),
    );
    await expect(client.fetch('/missing')).rejects.toThrow('404');
  });

  it('todos.list appends entity_id', async () => {
    mockFetch.mockReturnValue(jsonResp([]));
    await client.todos.list(42);
    const [url] = mockFetch.mock.calls[0] as [string];
    expect(url).toContain('entity_id=42');
  });

  it('todos.create sends POST body', async () => {
    mockFetch.mockReturnValue(jsonResp({ id: 1, title: 'x', is_completed: false, entity_id: 42 }));
    await client.todos.create(42, 'write tests');
    const [, opts] = mockFetch.mock.calls[0] as [string, RequestInit];
    expect(opts.method).toBe('POST');
    const body = JSON.parse(opts.body as string) as Record<string, unknown>;
    expect(body.title).toBe('write tests');
    expect(body.entity_id).toBe(42);
  });

  it('todos.delete sends DELETE', async () => {
    mockFetch.mockReturnValue(
      Promise.resolve({ ok: true, status: 204, json: () => undefined, text: () => '' } as unknown as Response),
    );
    await client.todos.delete(7);
    const [, opts] = mockFetch.mock.calls[0] as [string, RequestInit];
    expect(opts.method).toBe('DELETE');
  });

  it('settings.update sends PUT', async () => {
    mockFetch.mockReturnValue(jsonResp({ key: 'k', value: 'v' }));
    await client.settings.update('theme', 'dark');
    const [url, opts] = mockFetch.mock.calls[0] as [string, RequestInit];
    expect(url).toContain('/settings/theme');
    expect(opts.method).toBe('PUT');
  });

  it('audit.list passes query params', async () => {
    mockFetch.mockReturnValue(jsonResp([]));
    await client.audit.list({ entity_type: 'video', limit: 10 });
    const [url] = mockFetch.mock.calls[0] as [string];
    expect(url).toContain('entity_type=video');
    expect(url).toContain('limit=10');
  });
});
