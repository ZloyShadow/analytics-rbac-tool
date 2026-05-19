let currentUser = null;
let currentPage = 'loading';

function showToast(msg, type = 'success') {
    const t = document.createElement('div');
    t.className = `toast toast-${type}`;
    t.textContent = msg;
    document.body.appendChild(t);
    setTimeout(() => t.remove(), 3000);
}

function renderHeader() {
    const h = document.getElementById('header');
    if (!currentUser) { h.innerHTML = ''; return; }
    h.innerHTML = `
        <div class="header-brand">Analytics RBAC Tool</div>
        <nav class="header-nav">
            <a class="nav-link" href="#/dashboard">Dashboard</a>
            <a class="nav-link" href="#/connections">Connections</a>
            <a class="nav-link" href="#/clickhouse">ClickHouse</a>
            <a class="nav-link" href="#/superset">Superset</a>
        </nav>
        <div class="header-user">
            <span class="username">${currentUser.username}</span>
            <button class="btn-logout" onclick="handleLogout()">Logout</button>
        </div>
    `;
    h.querySelectorAll('.nav-link').forEach(a => {
        if (a.getAttribute('href') === '#/' + currentPage) a.classList.add('active');
    });
}

async function handleLogout() {
    try { await api.logout(); } catch(e) {}
    localStorage.removeItem('token');
    token = null;
    currentUser = null;
    navigate('login');
}

function navigate(page) {
    currentPage = page;
    window.location.hash = '#/' + page;
    renderPage();
}

async function renderPage() {
    const main = document.getElementById('main');
    renderHeader();

    if (!currentUser && currentPage !== 'login') {
        navigate('login');
        return;
    }

    switch (currentPage) {
        case 'login': renderLogin(main); break;
        case 'dashboard': renderDashboard(main); break;
        case 'connections': renderConnections(main); break;
        case 'clickhouse': renderClickHouse(main); break;
        case 'superset': renderSuperset(main); break;
        default: main.innerHTML = '<div class="loading"><h2>404</h2><p>Page not found</p></div>';
    }
}

async function init() {
    token = localStorage.getItem('token');
    if (token) {
        try {
            currentUser = await api.me();
        } catch(e) {
            token = null;
            localStorage.removeItem('token');
        }
    }
    const page = window.location.hash.replace('#/', '') || (currentUser ? 'dashboard' : 'login');
    currentPage = page;
    renderPage();
}

window.addEventListener('hashchange', () => {
    const page = window.location.hash.replace('#/', '') || (currentUser ? 'dashboard' : 'login');
    currentPage = page;
    renderPage();
});

document.addEventListener('DOMContentLoaded', init);
