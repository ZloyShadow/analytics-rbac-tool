let selectedCHConn = null;
let chConnections = [];

async function renderClickHouse(main) {
    main.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading...</p></div>';
    try {
        const r = await api.get('/connections?type=clickhouse');
        chConnections = r.connections || [];
    } catch(e) { chConnections = []; }

    if (chConnections.length === 0) {
        main.innerHTML = `
        <h2 class="mb-4">ClickHouse RBAC</h2>
        <div class="card"><div class="card-body"><div class="empty">
            No ClickHouse connections configured. <a href="#/connections">Add one</a> first.
        </div></div></div>`;
        return;
    }

    if (!selectedCHConn || !chConnections.find(c => c.id === selectedCHConn)) {
        selectedCHConn = chConnections[0].id;
    }

    let users = [], roles = [], databases = [], grants = [];
    try {
        users = (await api.get(`/clickhouse/${selectedCHConn}/users`)).users || [];
    } catch(e) {}
    try {
        roles = (await api.get(`/clickhouse/${selectedCHConn}/roles`)).roles || [];
    } catch(e) {}
    try {
        databases = (await api.get(`/clickhouse/${selectedCHConn}/databases`)).databases || [];
    } catch(e) {}

    main.innerHTML = `
    <h2 class="mb-4">ClickHouse RBAC</h2>
    <div class="form-group" style="max-width:300px">
        <label>Connection</label>
        <select class="form-control" id="chConnSelect" onchange="selectedCHConn=parseInt(this.value);renderPage()">
            ${chConnections.map(c => `<option value="${c.id}" ${c.id === selectedCHConn ? 'selected' : ''}>${c.name} (${c.host})</option>`).join('')}
        </select>
    </div>
    <div class="tabs">
        <button class="tab active" id="tabUsersCH" onclick="showCHTab('users')">Users (${users.length})</button>
        <button class="tab" id="tabRolesCH" onclick="showCHTab('roles')">Roles (${roles.length})</button>
        <button class="tab" id="tabPermsCH" onclick="showCHTab('perms')">Permissions</button>
    </div>
    <div id="chContent">
        ${renderCHUsers(users)}
    </div>`;
}

function showCHTab(tab) {
    document.querySelectorAll('#chContent').forEach(el => {});
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    if (tab === 'users') {
        document.getElementById('tabUsersCH').classList.add('active');
        renderCHUsersTab();
    } else if (tab === 'roles') {
        document.getElementById('tabRolesCH').classList.add('active');
        renderCHRolesTab();
    } else {
        document.getElementById('tabPermsCH').classList.add('active');
        renderCHPermsTab();
    }
}

function renderCHUsers(users) {
    return `
    <div class="card">
        <div class="card-header"><div class="card-title">Users</div><button class="btn btn-sm btn-primary" onclick="showCHUserForm()">+ Add User</button></div>
        <div class="card-body" style="padding:0">
        ${users.length === 0 ? '<div class="empty">No users found</div>' :
        `<table><tr><th>Name</th><th>Host</th><th>Auth Type</th><th></th></tr>
        ${users.map(u => `<tr><td>${u.name}</td><td><code>${u.host}</code></td><td>${u.auth_type}</td>
        <td><button class="btn btn-sm btn-danger" onclick="deleteCHUser('${u.name}')">Delete</button></td></tr>`).join('')}</table>`}
        </div>
    </div>`;
}

async function renderCHUsersTab() {
    try {
        const r = await api.get(`/clickhouse/${selectedCHConn}/users`);
        document.getElementById('chContent').innerHTML = renderCHUsers(r.users || []);
    } catch(e) { showToast(e.message, 'error'); }
}

async function renderCHRolesTab() {
    try {
        const r = await api.get(`/clickhouse/${selectedCHConn}/roles`);
        const roles = r.roles || [];
        document.getElementById('chContent').innerHTML = `
        <div class="card">
            <div class="card-header"><div class="card-title">Roles</div><button class="btn btn-sm btn-primary" onclick="showCHRoleForm()">+ Add Role</button></div>
            <div class="card-body" style="padding:0">
            ${roles.length === 0 ? '<div class="empty">No roles</div>' :
            `<table><tr><th>Name</th><th>Storage</th><th></th></tr>
            ${roles.map(r => `<tr><td>${r.name}</td><td>${r.storage}</td>
            <td><button class="btn btn-sm btn-danger" onclick="deleteCHRole('${r.name}')">Delete</button></td></tr>`).join('')}</table>`}
            </div>
        </div>`;
    } catch(e) { showToast(e.message, 'error'); }
}

async function renderCHPermsTab() {
    let databases = [];
    try {
        const r = await api.get(`/clickhouse/${selectedCHConn}/databases`);
        databases = r.databases || [];
    } catch(e) {}

    let users = [];
    try {
        const r = await api.get(`/clickhouse/${selectedCHConn}/users`);
        users = r.users || [];
    } catch(e) {}

    document.getElementById('chContent').innerHTML = `
    <div class="card">
        <div class="card-header"><div class="card-title">Grant Privileges</div></div>
        <div class="card-body">
            <div class="form-row">
                <div class="form-group"><label>User</label>
                    <select class="form-control" id="chGrantUser">${users.map(u => `<option value="${u.name}">${u.name}</option>`).join('')}</select>
                </div>
                <div class="form-group"><label>Database</label>
                    <select class="form-control" id="chGrantDB">${databases.map(d => `<option value="${d}">${d}</option>`).join('')}</select>
                </div>
            </div>
            <div class="form-row">
                <div class="form-group"><label>Table</label><input class="form-control" id="chGrantTable" value="*"></div>
                <div class="form-group"><label>Privilege</label>
                    <select class="form-control" id="chGrantPriv">
                        <option value="SELECT">SELECT</option>
                        <option value="INSERT">INSERT</option>
                        <option value="ALTER">ALTER</option>
                        <option value="CREATE">CREATE</option>
                        <option value="DROP">DROP</option>
                        <option value="TRUNCATE">TRUNCATE</option>
                        <option value="ALL">ALL</option>
                    </select>
                </div>
            </div>
            <button class="btn btn-primary" onclick="doCHGrant()">Grant</button>
            <button class="btn btn-danger ml-auto" style="margin-left:.5rem" onclick="doCHRevoke()">Revoke</button>
        </div>
    </div>`;
}

async function doCHGrant() {
    const data = {
        username: document.getElementById('chGrantUser').value,
        privilege: document.getElementById('chGrantPriv').value,
        database: document.getElementById('chGrantDB').value,
        table: document.getElementById('chGrantTable').value || '*',
    };
    try {
        await api.post(`/clickhouse/${selectedCHConn}/grants`, data);
        showToast('Privilege granted');
    } catch(e) { showToast(e.message, 'error'); }
}

async function doCHRevoke() {
    const data = {
        username: document.getElementById('chGrantUser').value,
        privilege: document.getElementById('chGrantPriv').value,
        database: document.getElementById('chGrantDB').value,
        table: document.getElementById('chGrantTable').value || '*',
    };
    try {
        await api.post(`/clickhouse/${selectedCHConn}/revoke`, data);
        showToast('Privilege revoked');
    } catch(e) { showToast(e.message, 'error'); }
}

function showCHUserForm() {
    const chContent = document.getElementById('chContent');
    const div = document.createElement('div');
    div.innerHTML = `
    <div class="modal-overlay" onclick="this.remove()">
        <div class="modal" onclick="event.stopPropagation()">
            <div class="modal-header"><h3>Add ClickHouse User</h3><button class="btn-close" onclick="this.closest('.modal-overlay').remove()">&times;</button></div>
            <div class="modal-body">
                <div class="form-group"><label>Username</label><input class="form-control" id="chNewUser"></div>
                <div class="form-group"><label>Password</label><input class="form-control" id="chNewPass" type="password" value="changeme123"></div>
                <div class="form-group"><label>Host</label><input class="form-control" id="chNewHost" value="%"></div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-outline" onclick="this.closest('.modal-overlay').remove()">Cancel</button>
                <button class="btn btn-primary" onclick="doCreateCHUser()">Create</button>
            </div>
        </div>
    </div>`;
    document.body.appendChild(div);
}

async function doCreateCHUser() {
    const data = {
        username: document.getElementById('chNewUser').value,
        password: document.getElementById('chNewPass').value,
        host: document.getElementById('chNewHost').value,
    };
    try {
        await api.post(`/clickhouse/${selectedCHConn}/users`, data);
        document.querySelector('.modal-overlay').remove();
        showToast('User created');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}

async function deleteCHUser(username) {
    if (!confirm(`Delete user ${username}?`)) return;
    try {
        await api.del(`/clickhouse/${selectedCHConn}/users/${encodeURIComponent(username)}`);
        showToast('User deleted');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}

function showCHRoleForm() {
    const div = document.createElement('div');
    div.innerHTML = `
    <div class="modal-overlay" onclick="this.remove()">
        <div class="modal" onclick="event.stopPropagation()">
            <div class="modal-header"><h3>Add ClickHouse Role</h3><button class="btn-close" onclick="this.closest('.modal-overlay').remove()">&times;</button></div>
            <div class="modal-body">
                <div class="form-group"><label>Role Name</label><input class="form-control" id="chNewRole"></div>
                <div class="form-group"><label>Grants (one per line)</label><textarea class="form-control" id="chNewRoleGrants" rows="3" placeholder="SELECT ON db.*&#10;INSERT ON db.table"></textarea></div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-outline" onclick="this.closest('.modal-overlay').remove()">Cancel</button>
                <button class="btn btn-primary" onclick="doCreateCHRole()">Create</button>
            </div>
        </div>
    </div>`;
    document.body.appendChild(div);
}

async function doCreateCHRole() {
    const roleName = document.getElementById('chNewRole').value;
    const grants = document.getElementById('chNewRoleGrants').value.split('\n').filter(Boolean);
    try {
        await api.post(`/clickhouse/${selectedCHConn}/roles`, { role_name: roleName, grants });
        document.querySelector('.modal-overlay').remove();
        showToast('Role created');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}

async function deleteCHRole(roleName) {
    if (!confirm(`Delete role ${roleName}?`)) return;
    try {
        await api.del(`/clickhouse/${selectedCHConn}/roles/${encodeURIComponent(roleName)}`);
        showToast('Role deleted');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}
