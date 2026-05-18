/**
 * API client for Analytics RBAC Tool
 */
export class ApiClient {
    constructor(baseURL = '/api/v1') {
        this.baseURL = baseURL;
        this.token = localStorage.getItem('auth_token');
    }

    /**
     * Set authentication token
     * @param {string} token
     */
    setToken(token) {
        this.token = token;
        if (token) {
            localStorage.setItem('auth_token', token);
        } else {
            localStorage.removeItem('auth_token');
        }
    }

    /**
     * Get authentication token
     * @returns {string|null}
     */
    getToken() {
        return this.token || localStorage.getItem('auth_token');
    }

    /**
     * Make HTTP request
     * @private
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        const token = this.getToken();
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = {
            ...options,
            headers,
        };

        try {
            const response = await fetch(url, config);
            const data = await response.json();

            if (!response.ok) {
                throw new ApiError(
                    data.message || 'Request failed',
                    response.status,
                    data
                );
            }

            return data;
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(
                error.message || 'Network error',
                0,
                { detail: error.message }
            );
        }
    }

    /**
     * GET request
     */
    async get(endpoint, params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = query ? `${endpoint}?${query}` : endpoint;
        return this.request(url, { method: 'GET' });
    }

    /**
     * POST request
     */
    async post(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data),
        });
    }

    /**
     * PUT request
     */
    async put(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data),
        });
    }

    /**
     * PATCH request
     */
    async patch(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'PATCH',
            body: JSON.stringify(data),
        });
    }

    /**
     * DELETE request
     */
    async delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    }

    // Authentication endpoints
    async login(username, password) {
        const response = await this.post('/auth/login', { username, password });
        if (response.success && response.data.token) {
            this.setToken(response.data.token);
        }
        return response;
    }

    async logout() {
        const token = this.getToken();
        if (token) {
            try {
                await this.post('/auth/logout', { token });
            } catch (error) {
                // Ignore logout errors
            }
        }
        this.setToken(null);
        return { success: true };
    }

    async getCurrentUser() {
        return this.get('/auth/me');
    }

    // Connection management
    async getConnections() {
        return this.get('/connections');
    }

    async createConnection(connection) {
        return this.post('/connections', connection);
    }

    async updateConnection(id, connection) {
        return this.put(`/connections/${id}`, connection);
    }

    async deleteConnection(id) {
        return this.delete(`/connections/${id}`);
    }

    // ClickHouse RBAC
    async getClickHouseUsers() {
        return this.get('/clickhouse/users');
    }

    async createClickHouseUser(user) {
        return this.post('/clickhouse/users', user);
    }

    async getClickHouseRoles() {
        return this.get('/clickhouse/roles');
    }

    async createClickHouseRole(role) {
        return this.post('/clickhouse/roles', role);
    }

    // Superset RBAC
    async getSupersetUsers() {
        return this.get('/superset/users');
    }

    async createSupersetUser(user) {
        return this.post('/superset/users', user);
    }

    async getSupersetRoles() {
        return this.get('/superset/roles');
    }

    async createSupersetRole(role) {
        return this.post('/superset/roles', role);
    }

    // Templates
    async getTemplates() {
        return this.get('/templates');
    }

    async createTemplate(template) {
        return this.post('/templates', template);
    }

    // Audit log
    async getAuditLog(params = {}) {
        return this.get('/audit', params);
    }
}

/**
 * API error class
 */
export class ApiError extends Error {
    constructor(message, status, data = {}) {
        super(message);
        this.name = 'ApiError';
        this.status = status;
        this.data = data;
    }
}

// Singleton instance
export const api = new ApiClient();