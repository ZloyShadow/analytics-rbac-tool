import { Header } from '../../src/frontend/js/components/header.js';

describe('Header Component', () => {
    let container;

    beforeEach(() => {
        container = document.createElement('div');
        document.body.appendChild(container);
    });

    afterEach(() => {
        document.body.removeChild(container);
    });

    test('renders logo and navigation', () => {
        const header = new Header();
        header.mount(container);
        
        expect(container.querySelector('.header-logo')).toBeTruthy();
        expect(container.querySelector('.header-nav')).toBeTruthy();
        expect(container.querySelectorAll('.nav-link').length).toBeGreaterThan(0);
    });

    test('shows login button when no user', () => {
        const header = new Header();
        header.mount(container);
        
        expect(container.querySelector('.btn-outline')).toBeTruthy();
        expect(container.querySelector('.btn-outline').textContent).toContain('Login');
    });

    test('shows user menu when user is set', () => {
        const header = new Header();
        header.setUser({ username: 'admin' });
        header.mount(container);
        
        expect(container.querySelector('.username')).toBeTruthy();
        expect(container.querySelector('.username').textContent).toBe('admin');
        expect(container.querySelector('.user-avatar')).toBeTruthy();
    });

    test('dropdown toggle works', () => {
        const header = new Header();
        header.mount(container);
        
        const dropdownButton = container.querySelector('.nav-dropdown .nav-link');
        expect(dropdownButton).toBeTruthy();
        
        const dropdownMenu = container.querySelector('.nav-dropdown .dropdown-menu');
        expect(dropdownMenu).toBeTruthy();
        expect(dropdownMenu.classList.contains('show')).toBe(false);
        
        // Simulate click
        dropdownButton.click();
        expect(dropdownMenu.classList.contains('show')).toBe(true);
        
        // Click outside closes dropdown
        document.body.click();
        expect(dropdownMenu.classList.contains('show')).toBe(false);
    });

    test('logout button triggers callback', () => {
        const header = new Header();
        header.setUser({ username: 'admin' });
        const mockLogout = jest.fn();
        header.onLogout = mockLogout;
        header.mount(container);
        
        const logoutBtn = container.querySelector('.logout-btn');
        expect(logoutBtn).toBeTruthy();
        
        logoutBtn.click();
        expect(mockLogout).toHaveBeenCalledTimes(1);
    });
});