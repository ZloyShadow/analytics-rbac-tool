async function renderDashboard(main) {
    main.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading...</p></div>';

    let conns = [], chUsers = [], ssUsers = [];
    try {
        const cr = await api.get('/connections');
        conns = cr.connections || [];
        if (conns.length > 0) {
            for (const c of conns) {
                if (c.type === 'clickhouse') {
                    try {
                        const r = await api.get(`/clickhouse/${c.id}/users`);
                        chUsers = chUsers.concat(r.users || []);
                    } catch(e) {}
                }
                if (c.type === 'superset') {
                    try {
                        const r = await api.get(`/superset/${c.id}/users`);
                        ssUsers = ssUsers.concat(r.users || []);
                    } catch(e) {}
                }
            }
        }
    } catch(e) {}

    main.innerHTML = `
        <h2 style="margin-bottom:1rem">Dashboard</h2>
        <div class="stat-grid">
            <div class="stat-card"><div class="stat-value">${conns.length}</div><div class="stat-label">Connections</div></div>
            <div class="stat-card"><div class="stat-value">${chUsers.length}</div><div class="stat-label">ClickHouse Users</div></div>
            <div class="stat-card"><div class="stat-value">${ssUsers.length}</div><div class="stat-label">Superset Users</div></div>
        </div>
        <div class="grid-2">
            <div class="card">
                <div class="card-header"><div class="card-title">Connections</div></div>
                <div class="card-body">
                    ${conns.length === 0 ? '<div class="empty">No connections configured. <a href="#/connections">Add one</a>.</div>' :
                    `<table><tr><th>Name</th><th>Type</th><th>Host</th><th>Status</th></tr>
                    ${conns.map(c => `<tr><td>${c.name}</td><td><span class="badge badge-blue">${c.type}</span></td><td>${c.host}:${c.port}</td>
                    <td><span class="badge ${c.is_active ? 'badge-green' : 'badge-red'}">${c.is_active ? 'active' : 'inactive'}</span></td></tr>`).join('')}</table>`}
                </div>
            </div>
            <div class="card">
                <div class="card-header"><div class="card-title">Quick Actions</div></div>
                <div class="card-body">
                    <button class="btn btn-primary" style="width:100%;margin-bottom:.5rem" onclick="navigate('connections')">Manage Connections</button>
                    <button class="btn btn-outline" style="width:100%;margin-bottom:.5rem" onclick="navigate('clickhouse')">ClickHouse RBAC</button>
                    <button class="btn btn-outline" style="width:100%" onclick="navigate('superset')">Superset RBAC</button>
                </div>
            </div>
        </div>`;
}
