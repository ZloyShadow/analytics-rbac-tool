/**
 * Header component
 * Renders the application header with navigation and user menu.
 */
export class Header {
    constructor() {
        this.user = null;
        this.navItems = [
            { path: '/dashboard', label: 'Dashboard', active: true },
            { path: '/connections', label: 'Connections' },
            { 
                label: 'ClickHouse', 
                children: [
                    { path: '/clickhouse/users', label: 'Users' },
                    { path: '/clickhouse/roles', label: 'Roles' },
                    { path: '/clickhouse/permissions', label: 'Permissions' }
                ]
            },
            { 
                label: 'Superset', 
                children: [
                    { path: '/superset/users', label: 'Users' },
                    { path: '/superset/roles', label: 'Roles' },
                    { path: '/superset/permissions', label: 'Permissions' }
                ]
            },
            { path: '/templates', label: 'Templates' },
            { path: '/audit', label: 'Audit Log' }
        ];
    }

    /**
     * Set current user
     * @param {Object} user - User object with username and isAdmin flag
     */
    setUser(user) {
        this.user = user;
        this.render();
    }

    /**
     * Render header HTML
     * @returns {string} HTML string
     */
    render() {
        const navHtml = this.renderNav();
        const userMenuHtml = this.renderUserMenu();
        return `
            <header class="header">
                <div class="header-logo">
                    <img src="/static/assets/logo.svg" alt="Analytics RBAC Tool">
                    <span>Analytics RBAC Tool</span>
                </div>
                
                <nav class="header-nav">
                    ${navHtml}
                </nav>
                
                <div class="header-user">
                    ${userMenuHtml}
                </div>
            </header>
        `;
    }

    /**
     * Render navigation items
     * @private
     */
    renderNav() {
        return this.navItems.map(item => {
            if (item.children) {
                return `
                    <div class="nav-dropdown">
                        <button class="nav-link">${item.label}</button>
                        <div class="dropdown-menu">
                            ${item.children.map(child => 
                                `<a href="${child.path}" class="dropdown-item">${child.label}</a>`
                            ).join('')}
                        </div>
                    </div>
                `;
            } else {
                const activeClass = item.active ? ' active' : '';
                return `<a href="${item.path}" class="nav-link${activeClass}">${item.label}</a>`;
            }
        }).join('');
    }

    /**
     * Render user menu
     * @private
     */
    renderUserMenu() {
        if (!this.user) {
            return `<a href="/login" class="btn btn-outline">Login</a>`;
        }
        return `
            <div class="user-menu">
                <span class="username">${this.user.username}</span>
                <button class="user-avatar">${this.user.username.charAt(0).toUpperCase()}</button>
                <div class="dropdown-menu">
                    <a href="/profile" class="dropdown-item">Profile</a>
                    <a href="/settings" class="dropdown-item">Settings</a>
                    <div class="dropdown-divider"></div>
                    <button class="dropdown-item logout-btn">Logout</button>
                </div>
            </div>
        `;
    }

    /**
     * Attach event listeners to the rendered header element
     * @param {HTMLElement} element - The header DOM element
     */
    attachEvents(element) {
        // Dropdown toggle
        const dropdowns = element.querySelectorAll('.nav-dropdown');
        dropdowns.forEach(dropdown => {
            const button = dropdown.querySelector('.nav-link');
            const menu = dropdown.querySelector('.dropdown-menu');
            button.addEventListener('click', (e) => {
                e.stopPropagation();
                menu.classList.toggle('show');
            });
        });

        // User menu toggle
        const userMenu = element.querySelector('.user-menu');
        if (userMenu) {
            const avatar = userMenu.querySelector('.user-avatar');
            const menu = userMenu.querySelector('.dropdown-menu');
            avatar.addEventListener('click', (e) => {
                e.stopPropagation();
                menu.classList.toggle('show');
            });
        }

        // Close dropdowns when clicking outside
        document.addEventListener('click', () => {
            element.querySelectorAll('.dropdown-menu.show').forEach(menu => {
                menu.classList.remove('show');
            });
        });

        // Logout button
        const logoutBtn = element.querySelector('.logout-btn');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', () => {
                this.onLogout && this.onLogout();
            });
        }
    }

    /**
     * Mount the header into a container
     * @param {HTMLElement|string} container - Container element or selector
     */
    mount(container) {
        const containerEl = typeof container === 'string' 
            ? document.querySelector(container) 
            : container;
        if (!containerEl) {
            console.error('Header container not found');
            return;
        }
        containerEl.innerHTML = this.render();
        this.attachEvents(containerEl);
    }
}