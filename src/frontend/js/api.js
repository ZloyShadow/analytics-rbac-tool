let apiBase = '/api/v1';
let token = localStorage.getItem('token');

async function apiRequest(method, path, body) {
    const headers = { 'Content-Type': 'application/json' };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const opts = { method, headers };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(apiBase + path, opts);
    if (res.status === 401 && path !== '/auth/login') {
        localStorage.removeItem('token');
        window.location.hash = '#/login';
        return null;
    }
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || data.message || 'Request failed');
    return data;
}

const api = {
    get: (p) => apiRequest('GET', p),
    post: (p, b) => apiRequest('POST', p, b),
    put: (p, b) => apiRequest('PUT', p, b),
    del: (p) => apiRequest('DELETE', p),
    login: (u, p) => apiRequest('POST', '/auth/login', { username: u, password: p }),
    logout: () => apiRequest('POST', '/auth/logout'),
    me: () => apiRequest('GET', '/auth/me'),
};
