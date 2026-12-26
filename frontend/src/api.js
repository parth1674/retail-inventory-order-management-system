const BASE = import.meta.env.VITE_API_BASE || '/api';
export const getToken = () => sessionStorage.getItem('stockroom_token');
export async function api(path, options = {}) {
  const response = await fetch(BASE + path, {
    ...options, headers: {'Content-Type':'application/json', ...(getToken() ? {Authorization:'Token '+getToken()} : {}), ...options.headers},
    body: options.body && typeof options.body !== 'string' ? JSON.stringify(options.body) : options.body
  });
  if (response.status === 401 && getToken()) {
    sessionStorage.removeItem('stockroom_token');
    window.dispatchEvent(new Event('session-expired'));
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const message = data?.detail ?? Object.entries(data || {}).map(([k,v]) => k+': '+(typeof v === 'object' ? JSON.stringify(v) : v)).join('; ');
    throw new Error(message || 'Request failed ('+response.status+')');
  }
  return data;
}
