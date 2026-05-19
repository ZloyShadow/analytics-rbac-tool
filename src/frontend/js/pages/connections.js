let editingConnId = null;

async function renderConnections(main) {
    main.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading...</p></div>';
    let conns = [];
    try {
        const r = await api.get('/connections');
        conns = r.connections || [];
    } catch(e) {}

    main.innerHTML = `
        <div class="flex-between mb-4">
            <h2>Connections</h2>
            <button class="btn btn-primary" onclick="showConnForm()">+ Add Connection</button>
        </div>
        ${conns.length === 0 ? '<div class="card"><div class="card-body"><div class="empty">No connections yet. Click "Add Connection" to configure one.</div></div></div>' :
        `<div class="card"><div class="card-body" style="padding:0">
        <table>
            <tr><th>Name</th><th>Type</th><th>Host</th><th>Port</th><th>Mode</th><th>Status</th><th></th></tr>
            ${conns.map(c => `<tr>
                <td>${c.name}</td>
                <td><span class="badge badge-blue">${c.type}</span></td>
                <td>${c.host}</td><td>${c.port}</td>
                <td><span class="badge ${c.connection_mode === 'docker' ? 'badge-green' : 'badge-blue'}">${c.connection_mode}</span></td>
                <td><span class="badge ${c.is_active ? 'badge-green' : 'badge-red'}">${c.is_active ? 'active' : 'inactive'}</span></td>
                <td>
                    <button class="btn btn-sm btn-outline" onclick="testConn(${c.id})">Test</button>
                    <button class="btn btn-sm btn-outline" onclick="editConn(${c.id})">Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteConn(${c.id})">Del</button>
                </td>
            </tr>`).join('')}
        </table></div></div>`}
        <div id="connForm"></div>`;
}

function showConnForm(data) {
    const d = data || {};
    document.getElementById('connForm').innerHTML = `
    <div class="modal-overlay" onclick="closeConnForm()">
        <div class="modal" onclick="event.stopPropagation()">
            <div class="modal-header"><h3>${d.id ? 'Edit' : 'Add'} Connection</h3><button class="btn-close" onclick="closeConnForm()">&times;</button></div>
            <div class="modal-body">
                <div class="form-group"><label>Name</label><input class="form-control" id="f_name" value="${d.name || ''}"></div>
                <div class="form-row">
                    <div class="form-group"><label>Type</label><select class="form-control" id="f_type"><option value="clickhouse" ${d.type === 'clickhouse' ? 'selected' : ''}>ClickHouse</option><option value="superset" ${d.type === 'superset' ? 'selected' : ''}>Superset</option></select></div>
                    <div class="form-group"><label>Mode</label><select class="form-control" id="f_mode"><option value="external" ${(d.connection_mode||'external') === 'external' ? 'selected' : ''}>External</option><option value="docker" ${d.connection_mode === 'docker' ? 'selected' : ''}>Docker</option></select></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label>Host</label><input class="form-control" id="f_host" value="${d.host || ''}"></div>
                    <div class="form-group"><label>Port</label><input class="form-control" id="f_port" type="number" value="${d.port || (d.type === 'clickhouse' ? 8123 : 8088)}"></div>
                </div>
                <div class="form-row">
                    <div class="form-group"><label>Username</label><input class="form-control" id="f_user" value="${d.username || ''}"></div>
                    <div class="form-group"><label>Password</label><input class="form-control" id="f_pass" type="password" value="${d.password_encrypted || ''}"></div>
                </div>
                <div class="form-group"><label>Database (optional)</label><input class="form-control" id="f_db" value="${d.database || ''}"></div>
                <div class="form-group" id="dockerGroup" style="display:${d.connection_mode === 'docker' ? 'block' : 'none'}">
                    <label>Docker Socket</label><input class="form-control" id="f_socket" value="${d.docker_socket || '/var/run/docker.sock'}">
                </div>
                <div class="form-group"><label><input type="checkbox" id="f_ssl" ${d.use_ssl ? 'checked' : ''}> Use SSL</label></div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-outline" onclick="closeConnForm()">Cancel</button>
                <button class="btn btn-primary" onclick="saveConn(${d.id || ''})">Save</button>
            </div>
        </div>
    </div>`;
    document.getElementById('f_mode').addEventListener('change', () => {
        document.getElementById('dockerGroup').style.display =
            document.getElementById('f_mode').value === 'docker' ? 'block' : 'none';
    });
}

function closeConnForm() { document.getElementById('connForm').innerHTML = ''; }

async function saveConn(id) {
    const data = {
        name: document.getElementById('f_name').value,
        type: document.getElementById('f_type').value,
        host: document.getElementById('f_host').value,
        port: parseInt(document.getElementById('f_port').value),
        username: document.getElementById('f_user').value,
        password: document.getElementById('f_pass').value,
        database: document.getElementById('f_db').value || null,
        connection_mode: document.getElementById('f_mode').value,
        use_ssl: document.getElementById('f_ssl').checked,
        docker_socket: document.getElementById('f_socket').value || null,
    };
    try {
        if (id) {
            await api.put(`/connections/${id}`, data);
            showToast('Connection updated');
        } else {
            await api.post('/connections', data);
            showToast('Connection created');
        }
        closeConnForm();
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}

async function testConn(id) {
    try {
        const r = await api.post(`/connections/${id}/test`);
        if (r.connected) showToast('Connection successful!');
        else showToast('Connection failed: ' + r.message, 'error');
    } catch(e) { showToast(e.message, 'error'); }
}

async function editConn(id) {
    try {
        const r = await api.get(`/connections/${id}`);
        showConnForm(r);
    } catch(e) { showToast(e.message, 'error'); }
}

async function deleteConn(id) {
    if (!confirm('Delete this connection?')) return;
    try {
        await api.del(`/connections/${id}`);
        showToast('Connection deleted');
        renderPage();
    } catch(e) { showToast(e.message, 'error'); }
}
