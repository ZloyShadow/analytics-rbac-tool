let selectedSSConn = null;
let ssConnections = [];

async function renderSuperset(main) {
    main.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading...</p></div>';
    try {
        const r = await api.get('/connections?type=superset');
        ssConnections = r.connections || [];
    } catch(e) { ssConnections = []; }

    if (ssConnections.length === 0) {
        main.innerHTML = `
        <h2 class="mb-4">Superset RBAC</h2>
        <div class="card"><div class="card-body"><div class="empty">
            No Superset connections configured. <a href="#/connections">Add one</a> first.
        </div></div></div>`;
        return;
    }

    if (!selectedSSConn || !ssConnections.find(c => c.id === selectedSSConn)) {
        selectedSSConn = ssConnections[0].id;
    }

    let users = [], roles = [];
    try {
        users = (await api.get(`/superset/${selectedSSConn}/users`)).users || [];
    } catch(e) {}
    try {
        roles = (await api.get(`/superset/${selectedSSConn}/roles`)).roles || [];
    } catch(e) {}

    main.innerHTML = `
    <h2 class="mb-4">Superset RBAC</h2>
    <div class="form-group" style="max-width:300px">
        <label>Connection</label>
        <select class="form-control" id="ssConnSelect" onchange="selectedSSConn=parseInt(this.value);renderPage()">
            ${ssConnections.map(c => `<option value="${c.id}" ${c.id === selectedSSConn ? 'selected' : ''}>${c.name} (${c.host})</option>`).join('')}
        </select>
    </div>
    <div class="tabs">
        <button class="tab active" id="tabUsersSS" onclick="showSSTab('users')">Users (${users.length})</button>
        <button class="tab" id="tabRolesSS" onclick="showSSTab('roles')">Roles (${roles.length})</button>
    </div>
    <div id="ssContent">
        ${renderSSUsers(users)}
    </div>`;
}

function showSSTab(tab) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    if (tab === 'users') {
        document.getElementById('tabUsersSS').classList.add('active');
        renderSSUsersTab();
    } else {
        document.getElementById('tabRolesSS').classList.add('active');
        renderSSRolesTab();
    }
}

function renderSSUsers(users) {
    return `
    <div class="card">
        <div class="card-header"><div class="card-title">Users</div><button class="btn btn-sm btn-primary" onclick="showSSUserForm()">+ Add User</button></div>
        <div class="card-body" style="padding:0">
        ${(!users || users.length === 0) ? '<div class="empty">No users found</div>' :
        `<table><tr><th>ID</th><th>Username</th><th>Email</th><th>Active</th><th></th></tr>
        ${users.map(u => `<tr><td>${u.id}</td><td>${u.username}</td><td>${u.email || '-'}</td>
        <td><span class="badge ${u.active || u.is_active ? 'badge-green' : 'badge-red'}">${u.active || u.is_active ? 'active' : 'inactive'}</span></td>
        <td><button class="btn btn-sm btn-danger" onclick="deleteSSUser(${u.id})">Delete</button></td></tr>`).join('')}</table>`}
        </div>
    </div>`;
}

async function renderSSUsersTab() {
    try {
        const r = await api.get(`/superset/${selectedSSConn}/users`);
        document.getElementById('ssContent').innerHTML = renderSSUsers(r.users || []);
    } catch(e) { showToast(e.message, 'error'); }
}

async function renderSSRolesTab() {
    try {
        const r = await api.get(`/superset/${selectedSSConn}/roles`);
        const roles = r.roles || [];
        document.getElementById('ssContent').innerHTML = `
        <div class="card">
            <div class="card-header"><div class="card-title">Roles</div><button class="btn btn-sm btn-primary" onclick="showSSRoleForm()">+ Add Role</button></div>
            <div class="card-body" style="padding:0">
            ${roles.length === 0 ? '<div class="empty">No roles</div>' :
            `<table><tr><th>ID</th><th>Name</th><th></th></tr>
            ${roles.map(r => `<tr><td>${r.id}</td><td>${r.name}</td>
            <td><button class="btn btn-sm btn-danger" onclick="deleteSSRole(${r.id})">Delete</button></td></tr>`).join('')}</table>`}
            </div>
        </div>`;
    } catch(e) { showToast(e.message, 'error'); }
}

function showSSUserForm() {
    const div = document.createElement('div');
    div.innerHTML = `
    <div class="modal-overlay" onclick="this.remove()">
        <div class="modal" onclick="event.stopPropagation()">
            <div class="modal-header"><h3>Add Superset User</h3><button class="btn-close" onclick="this.closest('.modal-overlay').remove()">&times;</button></div>
            <div class="modal-body">
                <div class="form-group"><label>Username</label><input class="form-control" id="ssNewUser"></div>
                <div class="form-group"><label>Password</label><input class="form-control" id="ssNewPass" type="password" value="changeme123"></div>
                <div class="form-group"><label>Email</label><input class="form-control" id="ssNewEmail" type="email"></div>
                <div class="form-row">
                    <div class="form-group"><label>First Name</label><input class="form-control" id="ssNewFirst"></div>
                    <div class="form-group"><label>Last Name</label><input class="form-control" id="ssNewLast"></div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-outline" onclick="this.closest('.modal-overlay').remove()">Cancel</button>
                <button class="btn btn-primary" onclick="doCreateSSUser()">Create</button>
            </div>
        </div>
    </div>`;
    document.body.appendChild(div);
}

async function doCreateSSUser() {
    const data = {
        username: document.getElementById('ssNewUser').value,
        password: document.getElementById('ssNewPass').value,
        email: document.getElementById('ssNewEmail').value,
        first_name: document.getElementById('ssNewFirst').value,
        last_name: document.getElementById('ssNewLast').value,
    };
    try {
        await api.post(`/superset/${selectedSSConn}/users`, data);
        document.querySelector('.modal-overlay').remove();
        showToast('User created');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}

async function deleteSSUser(userId) {
    if (!confirm(`Delete user ${userId}?`)) return;
    try {
        await api.del(`/superset/${selectedSSConn}/users/${userId}`);
        showToast('User deleted');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}

function showSSRoleForm() {
    const div = document.createElement('div');
    div.innerHTML = `
    <div class="modal-overlay" onclick="this.remove()">
        <div class="modal" onclick="event.stopPropagation()">
            <div class="modal-header"><h3>Add Superset Role</h3><button class="btn-close" onclick="this.closest('.modal-overlay').remove()">&times;</button></div>
            <div class="modal-body">
                <div class="form-group"><label>Role Name</label><input class="form-control" id="ssNewRole"></div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-outline" onclick="this.closest('.modal-overlay').remove()">Cancel</button>
                <button class="btn btn-primary" onclick="doCreateSSRole()">Create</button>
            </div>
        </div>
    </div>`;
    document.body.appendChild(div);
}

async function doCreateSSRole() {
    const roleName = document.getElementById('ssNewRole').value;
    try {
        await api.post(`/superset/${selectedSSConn}/roles`, { name: roleName });
        document.querySelector('.modal-overlay').remove();
        showToast('Role created');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}

async function deleteSSRole(roleId) {
    if (!confirm(`Delete role ${roleId}?`)) return;
    try {
        await api.del(`/superset/${selectedSSConn}/roles/${roleId}`);
        showToast('Role deleted');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}
