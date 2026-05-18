import { ApiClient, ApiError, api } from '../../src/frontend/js/api.js';

describe('ApiClient', () => {
    let client;
    let mockFetch;

    beforeEach(() => {
        client = new ApiClient();
        mockFetch = jest.fn();
        global.fetch = mockFetch;
        localStorage.clear();
    });

    afterEach(() => {
        jest.restoreAllMocks();
    });

    test('sets and gets token', () => {
        client.setToken('test-token-123');
        expect(client.getToken()).toBe('test-token-123');
        expect(localStorage.getItem('auth_token')).toBe('test-token-123');
        
        client.setToken(null);
        expect(client.getToken()).toBeNull();
        expect(localStorage.getItem('auth_token')).toBeNull();
    });

    test('successful request includes auth header', async () => {
        mockFetch.mockResolvedValueOnce({
            ok: true,
            json: async () => ({ success: true, data: { id: 1 } })
        });

        client.setToken('test-token');
        await client.get('/test');

        expect(mockFetch).toHaveBeenCalledWith(
            '/api/v1/test',
            expect.objectContaining({
                headers: expect.objectContaining({
                    'Authorization': 'Bearer test-token',
                    'Content-Type': 'application/json'
                })
            })
        );
    });

    test('login stores token', async () => {
        mockFetch.mockResolvedValueOnce({
            ok: true,
            json: async () => ({ success: true, data: { token: 'new-token' } })
        });

        const response = await client.login('admin', 'password');
        
        expect(response.success).toBe(true);
        expect(client.getToken()).toBe('new-token');
        expect(mockFetch).toHaveBeenCalledWith(
            '/api/v1/auth/login',
            expect.objectContaining({
                method: 'POST',
                body: JSON.stringify({ username: 'admin', password: 'password' })
            })
        );
    });

    test('logout clears token', async () => {
        client.setToken('existing-token');
        mockFetch.mockResolvedValueOnce({
            ok: true,
            json: async () => ({ success: true })
        });

        await client.logout();
        
        expect(client.getToken()).toBeNull();
        expect(localStorage.getItem('auth_token')).toBeNull();
    });

    test('handles API errors', async () => {
        mockFetch.mockResolvedValueOnce({
            ok: false,
            status: 400,
            json: async () => ({ 
                message: 'Validation failed',
                errors: ['Invalid input']
            })
        });

        await expect(client.get('/test')).rejects.toThrow(ApiError);
        await expect(client.get('/test')).rejects.toMatchObject({
            status: 400,
            data: { message: 'Validation failed' }
        });
    });

    test('handles network errors', async () => {
        mockFetch.mockRejectedValueOnce(new Error('Network failure'));

        await expect(client.get('/test')).rejects.toThrow(ApiError);
        await expect(client.get('/test')).rejects.toMatchObject({
            status: 0,
            message: 'Network error'
        });
    });

    test('API methods call correct endpoints', async () => {
        mockFetch.mockResolvedValue({
            ok: true,
            json: async () => ({ success: true, data: [] })
        });

        await client.getConnections();
        expect(mockFetch).toHaveBeenCalledWith(
            '/api/v1/connections',
            expect.any(Object)
        );

        await client.getClickHouseRoles();
        expect(mockFetch).toHaveBeenCalledWith(
            '/api/v1/clickhouse/roles',
            expect.any(Object)
        );

        await client.getSupersetUsers();
        expect(mockFetch).toHaveBeenCalledWith(
            '/api/v1/superset/users',
            expect.any(Object)
        );

        await client.getAuditLog({ page: 1 });
        expect(mockFetch).toHaveBeenCalledWith(
            '/api/v1/audit?page=1',
            expect.any(Object)
        );
    });

    test('singleton instance works', () => {
        expect(api).toBeInstanceOf(ApiClient);
        expect(api.baseURL).toBe('/api/v1');
    });
});