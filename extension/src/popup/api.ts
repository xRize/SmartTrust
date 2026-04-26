const BACKEND_URL = 'http://localhost:8321';

export async function getToken() {
  const data = await chrome.storage.local.get('token');
  return data.token;
}

export async function setToken(token: string | null) {
  await chrome.storage.local.set({ token });
}

async function request(path: string, options: RequestInit = {}) {
  const token = await getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${BACKEND_URL}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    await setToken(null);
  }

  return response;
}

export const api = {
  login: (payload: any) => request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  signup: (payload: any) => request('/auth/signup', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request('/auth/me'),
  getHistory: () => request('/history/'),
  addToWhitelist: (domain: string) => request('/whitelist', { method: 'POST', body: JSON.stringify({ domain, note: 'Added via extension' }) }),
  getVerdict: (url: string, mode?: string, model?: string, num_ctx?: number) => request('/scan/', { method: 'POST', body: JSON.stringify({ url, mode, model, num_ctx }) }),
  getModels: () => request('/scan/models'),
  getHealth: () => request('/health'),
};
