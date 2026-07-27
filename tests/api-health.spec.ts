import { test, expect } from '@playwright/test';

const API = 'http://localhost:8001';

test.describe('Backend API Health', () => {
  test('health endpoint returns 200', async ({ request }) => {
    const res = await request.get(`${API}/api/health`);
    expect(res.ok()).toBeTruthy();
  });

  test('health returns status ok', async ({ request }) => {
    const res = await request.get(`${API}/api/health`);
    const data = await res.json();
    expect(data.status).toBe('ok');
  });

  test('health includes llm status', async ({ request }) => {
    const res = await request.get(`${API}/api/health`);
    const data = await res.json();
    expect(data.llm).toBeDefined();
  });

  test('health includes memory status', async ({ request }) => {
    const res = await request.get(`${API}/api/health`);
    const data = await res.json();
    expect(data.memory).toBeDefined();
  });

  test('files endpoint returns default files', async ({ request }) => {
    const res = await request.get(`${API}/api/files`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.files).toBeDefined();
  });

  test('skills endpoint returns skills list', async ({ request }) => {
    const res = await request.get(`${API}/api/skills`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.skills).toBeDefined();
    expect(data.skills.length).toBeGreaterThan(0);
  });

  test('sandbox run executes code with CSRF token', async ({ request }) => {
    const csrfRes = await request.get(`${API}/api/csrf-token`);
    const csrfData = await csrfRes.json();
    const token = csrfData.csrf_token;
    const res = await request.post(`${API}/api/sandbox/run`, {
      headers: { 'X-CSRF-Token': token },
      data: { language: 'python', code: 'print("test output")' },
    });
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.output).toContain('test output');
  });

  test('git status endpoint works', async ({ request }) => {
    const res = await request.get(`${API}/api/git/status`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data).toBeDefined();
  });

  test('plugins endpoint returns plugin list', async ({ request }) => {
    const res = await request.get(`${API}/api/plugins`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.plugins).toBeDefined();
  });

  test('users endpoint returns user list', async ({ request }) => {
    const res = await request.get(`${API}/api/users`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.users).toBeDefined();
  });

  test('projects endpoint returns project list', async ({ request }) => {
    const res = await request.get(`${API}/api/projects`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.projects).toBeDefined();
  });

  test('comments endpoint returns comment list', async ({ request }) => {
    const res = await request.get(`${API}/api/comments`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.comments).toBeDefined();
  });

  test('CSRF token endpoint returns token', async ({ request }) => {
    const res = await request.get(`${API}/api/csrf-token`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.csrf_token).toBeDefined();
    expect(typeof data.csrf_token).toBe('string');
  });

  test('create user via API with CSRF token', async ({ request }) => {
    const csrfRes = await request.get(`${API}/api/csrf-token`);
    const csrfData = await csrfRes.json();
    const res = await request.post(`${API}/api/users`, {
      headers: { 'X-CSRF-Token': csrfData.csrf_token },
      data: { username: 'test_user_pw', email: 'test@playwright.dev', role: 'developer' },
    });
    expect(res.ok()).toBeTruthy();
  });

  test('create project via API with CSRF token', async ({ request }) => {
    const csrfRes = await request.get(`${API}/api/csrf-token`);
    const csrfData = await csrfRes.json();
    const res = await request.post(`${API}/api/projects`, {
      headers: { 'X-CSRF-Token': csrfData.csrf_token },
      data: { name: 'PW Test Project', description: 'Created by automated tests' },
    });
    expect(res.ok()).toBeTruthy();
  });

  test('sessions endpoint returns session list', async ({ request }) => {
    const res = await request.get(`${API}/api/sessions`);
    expect(res.ok()).toBeTruthy();
  });

  test('memory stats endpoint works', async ({ request }) => {
    const res = await request.get(`${API}/api/memory/stats`);
    expect(res.ok()).toBeTruthy();
  });

  test('MCP tools endpoint returns tools', async ({ request }) => {
    const res = await request.get(`${API}/api/plugins/mcp`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.tools).toBeDefined();
  });
});
