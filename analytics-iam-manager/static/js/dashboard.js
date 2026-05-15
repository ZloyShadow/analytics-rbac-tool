// Analytics IAM Manager - Dashboard JavaScript

// Modal functions
function showModal(modalId) {
    document.getElementById(modalId).style.display = 'block';
}

function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// Close modal when clicking outside
window.onclick = function(event) {
    if (event.target.classList.contains('modal')) {
        event.target.style.display = 'none';
    }
};

// Load data on page load
document.addEventListener('DOMContentLoaded', function() {
    loadClickHouseConnections();
    loadSupersetConnections();
    loadIamConfig();
});

// ClickHouse Functions
async function loadClickHouseConnections() {
    try {
        const response = await fetch('/api/clickhouse/connections');
        const connections = await response.json();
        
        const tableBody = document.querySelector('#clickhouseConnectionsTable tbody');
        const selectElements = ['clickhouseConnectionSelect', 'clickhousePermConnectionSelect', 
                                'clickhouseUserConnectionSelect', 'provisionConnectionSelect'];
        
        tableBody.innerHTML = '';
        
        // Clear and populate select elements
        selectElements.forEach(id => {
            const select = document.getElementById(id);
            if (select) select.innerHTML = '<option value="">Select Connection</option>';
        });
        
        connections.forEach(conn => {
            // Add to table
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${conn.name}</td>
                <td>${conn.host}</td>
                <td>${conn.port}</td>
                <td>${conn.username}</td>
                <td>${conn.secure ? 'Yes' : 'No'}</td>
                <td>${conn.use_docker_socket ? 'Yes' : 'No'}</td>
                <td>
                    <button class="btn btn-danger btn-sm" onclick="deleteClickHouseConnection(${conn.id})">Delete</button>
                </td>
            `;
            tableBody.appendChild(row);
            
            // Add to selects
            const option = `<option value="${conn.id}">${conn.name}</option>`;
            selectElements.forEach(id => {
                const select = document.getElementById(id);
                if (select) select.innerHTML += option;
            });
        });
    } catch (error) {
        console.error('Error loading ClickHouse connections:', error);
    }
}

async function createClickHouseConnection(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const data = {
        name: formData.get('name'),
        host: formData.get('host'),
        port: parseInt(formData.get('port')),
        username: formData.get('username'),
        password: formData.get('password'),
        secure: formData.get('secure') === 'on',
        use_docker_socket: formData.get('use_docker_socket') === 'on',
        docker_socket_path: formData.get('docker_socket_path')
    };
    
    try {
        const response = await fetch('/api/clickhouse/connections', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            closeModal('clickhouseConnectionModal');
            form.reset();
            loadClickHouseConnections();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error creating connection:', error);
        alert('Failed to create connection');
    }
}

async function deleteClickHouseConnection(connId) {
    if (!confirm('Are you sure you want to delete this connection?')) return;
    
    try {
        const response = await fetch(`/api/clickhouse/connections/${connId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            loadClickHouseConnections();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error deleting connection:', error);
        alert('Failed to delete connection');
    }
}

async function loadClickHouseUsers() {
    const connId = document.getElementById('clickhouseConnectionSelect').value;
    if (!connId) {
        alert('Please select a connection');
        return;
    }
    
    try {
        const response = await fetch(`/api/clickhouse/users?connection_id=${connId}`);
        const data = await response.json();
        
        const tableBody = document.querySelector('#clickhouseUsersTable tbody');
        const userSelect = document.getElementById('clickhouseUserSelect');
        const permUserSelect = document.getElementById('clickhousePermUserSelect');
        
        tableBody.innerHTML = '';
        userSelect.innerHTML = '<option value="">Select User</option>';
        permUserSelect.innerHTML = '<option value="">Select User</option>';
        
        if (data.users) {
            data.users.forEach(username => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${username}</td>
                    <td>
                        <button class="btn btn-danger btn-sm" onclick="deleteClickHouseUser('${username}')">Delete</button>
                    </td>
                `;
                tableBody.appendChild(row);
                
                const option = `<option value="${username}">${username}</option>`;
                userSelect.innerHTML += option;
                permUserSelect.innerHTML += option;
            });
        }
    } catch (error) {
        console.error('Error loading users:', error);
        alert('Failed to load users');
    }
}

async function createClickHouseUser(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const data = {
        connection_id: formData.get('connection_id') || document.getElementById('clickhouseUserConnectionSelect').value,
        username: formData.get('username'),
        password: formData.get('password')
    };
    
    try {
        const response = await fetch('/api/clickhouse/users', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            closeModal('clickhouseUserModal');
            form.reset();
            loadClickHouseUsers();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error creating user:', error);
        alert('Failed to create user');
    }
}

async function deleteClickHouseUser(username) {
    if (!confirm(`Are you sure you want to delete user ${username}?`)) return;
    
    const connId = document.getElementById('clickhouseConnectionSelect').value;
    if (!connId) {
        alert('Please select a connection');
        return;
    }
    
    try {
        const response = await fetch(`/api/clickhouse/users/${username}?connection_id=${connId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            loadClickHouseUsers();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error deleting user:', error);
        alert('Failed to delete user');
    }
}

async function loadClickHousePermissions() {
    const connId = document.getElementById('clickhousePermConnectionSelect').value;
    const username = document.getElementById('clickhouseUserSelect').value;
    
    if (!connId || !username) {
        alert('Please select both connection and user');
        return;
    }
    
    try {
        const response = await fetch(`/api/clickhouse/permissions?connection_id=${connId}&username=${username}`);
        const permissions = await response.json();
        
        // Display grants
        const grantsBody = document.querySelector('#clickhouseGrantsTable tbody');
        grantsBody.innerHTML = '';
        
        if (permissions.grants) {
            permissions.grants.forEach(grant => {
                // Parse grant statement (simplified)
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${grant}</td>
                    <td>-</td>
                    <td>-</td>
                    <td>-</td>
                    <td>-</td>
                `;
                grantsBody.appendChild(row);
            });
        }
        
        // Display row policies
        const policiesBody = document.querySelector('#clickhousePoliciesTable tbody');
        policiesBody.innerHTML = '';
        
        if (permissions.row_policies) {
            permissions.row_policies.forEach(policy => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${policy}</td>
                    <td>-</td>
                    <td>-</td>
                    <td>-</td>
                    <td>-</td>
                `;
                policiesBody.appendChild(row);
            });
        }
    } catch (error) {
        console.error('Error loading permissions:', error);
        alert('Failed to load permissions');
    }
}

async function addClickHousePermission(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const columnsStr = formData.get('columns');
    const columns = columnsStr ? columnsStr.split(',').map(c => c.trim()) : null;
    
    const data = {
        connection_id: document.getElementById('clickhousePermConnSelect').value,
        username: document.getElementById('clickhousePermUserSelect').value,
        grants: [{
            privilege: formData.get('privilege'),
            database: formData.get('database'),
            table: formData.get('table'),
            columns: columns
        }]
    };
    
    try {
        const response = await fetch('/api/clickhouse/permissions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            closeModal('clickhousePermissionModal');
            form.reset();
            loadClickHousePermissions();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error adding permission:', error);
        alert('Failed to add permission');
    }
}

// Superset Functions
async function loadSupersetConnections() {
    try {
        const response = await fetch('/api/superset/connections');
        const connections = await response.json();
        
        const tableBody = document.querySelector('#supersetConnectionsTable tbody');
        const selectElements = ['supersetConnectionSelect', 'supersetPermConnectionSelect', 
                                'supersetUserConnectionSelect'];
        
        tableBody.innerHTML = '';
        
        selectElements.forEach(id => {
            const select = document.getElementById(id);
            if (select) select.innerHTML = '<option value="">Select Connection</option>';
        });
        
        connections.forEach(conn => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${conn.name}</td>
                <td>${conn.base_url}</td>
                <td>${conn.username}</td>
                <td>${conn.use_docker_socket ? 'Yes' : 'No'}</td>
                <td>
                    <button class="btn btn-danger btn-sm" onclick="deleteSupersetConnection(${conn.id})">Delete</button>
                </td>
            `;
            tableBody.appendChild(row);
            
            const option = `<option value="${conn.id}">${conn.name}</option>`;
            selectElements.forEach(id => {
                const select = document.getElementById(id);
                if (select) select.innerHTML += option;
            });
        });
    } catch (error) {
        console.error('Error loading Superset connections:', error);
    }
}

async function createSupersetConnection(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const data = {
        name: formData.get('name'),
        base_url: formData.get('base_url'),
        username: formData.get('username'),
        password: formData.get('password'),
        use_docker_socket: formData.get('use_docker_socket') === 'on',
        docker_socket_path: formData.get('docker_socket_path')
    };
    
    try {
        const response = await fetch('/api/superset/connections', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            closeModal('supersetConnectionModal');
            form.reset();
            loadSupersetConnections();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error creating connection:', error);
        alert('Failed to create connection');
    }
}

async function deleteSupersetConnection(connId) {
    if (!confirm('Are you sure you want to delete this connection?')) return;
    
    try {
        const response = await fetch(`/api/superset/connections/${connId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            loadSupersetConnections();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error deleting connection:', error);
        alert('Failed to delete connection');
    }
}

async function loadSupersetUsers() {
    const connId = document.getElementById('supersetConnectionSelect').value;
    if (!connId) {
        alert('Please select a connection');
        return;
    }
    
    try {
        const response = await fetch(`/api/superset/users?connection_id=${connId}`);
        const data = await response.json();
        
        const tableBody = document.querySelector('#supersetUsersTable tbody');
        const userSelect = document.getElementById('supersetPermUserSelect');
        
        tableBody.innerHTML = '';
        userSelect.innerHTML = '<option value="">Select User</option>';
        
        if (data.users) {
            data.users.forEach(user => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${user.username}</td>
                    <td>${user.email || '-'}</td>
                    <td>${(user.roles || []).map(r => r.name).join(', ')}</td>
                    <td>
                        <button class="btn btn-danger btn-sm" onclick="deleteSupersetUser(${user.id})">Delete</button>
                    </td>
                `;
                tableBody.appendChild(row);
                
                userSelect.innerHTML += `<option value="${user.id}">${user.username}</option>`;
            });
        }
    } catch (error) {
        console.error('Error loading users:', error);
        alert('Failed to load users');
    }
}

async function createSupersetUser(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const data = {
        connection_id: document.getElementById('supersetUserConnectionSelect').value,
        username: formData.get('username'),
        email: formData.get('email'),
        first_name: formData.get('first_name'),
        last_name: formData.get('last_name'),
        password: formData.get('password')
    };
    
    try {
        const response = await fetch('/api/superset/users', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            closeModal('supersetUserModal');
            form.reset();
            loadSupersetUsers();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error creating user:', error);
        alert('Failed to create user');
    }
}

async function deleteSupersetUser(userId) {
    if (!confirm('Are you sure you want to delete this user?')) return;
    
    const connId = document.getElementById('supersetConnectionSelect').value;
    if (!connId) {
        alert('Please select a connection');
        return;
    }
    
    try {
        const response = await fetch(`/api/superset/users/${userId}?connection_id=${connId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            loadSupersetUsers();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error deleting user:', error);
        alert('Failed to delete user');
    }
}

async function loadSupersetPermissions() {
    const connId = document.getElementById('supersetPermConnectionSelect').value;
    const userId = document.getElementById('supersetPermUserSelect').value;
    
    if (!connId || !userId) {
        alert('Please select both connection and user');
        return;
    }
    
    try {
        const response = await fetch(`/api/superset/permissions?connection_id=${connId}&user_id=${userId}`);
        const permissions = await response.json();
        
        // Display roles
        const rolesList = document.getElementById('supersetRolesList');
        if (permissions.roles) {
            rolesList.innerHTML = permissions.roles.map(r => 
                `<span class="btn btn-secondary btn-sm">${r.name || r}</span>`
            ).join(' ');
        }
        
        // Display datasets
        const datasetsBody = document.querySelector('#supersetDatasetsTable tbody');
        datasetsBody.innerHTML = '';
        
        if (permissions.datasets) {
            permissions.datasets.forEach(dataset => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${dataset.name || dataset}</td>
                    <td>-</td>
                    <td>-</td>
                `;
                datasetsBody.appendChild(row);
            });
        }
    } catch (error) {
        console.error('Error loading permissions:', error);
        alert('Failed to load permissions');
    }
}

async function addSupersetPermission(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    const rolesStr = formData.get('roles');
    const roles = rolesStr ? rolesStr.split(',').map(r => r.trim()) : [];
    
    const data = {
        connection_id: document.getElementById('supersetPermConnSelect').value,
        user_id: document.getElementById('supersetPermUserSelect').value,
        roles: roles
    };
    
    try {
        const response = await fetch('/api/superset/permissions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
            closeModal('supersetPermissionModal');
            form.reset();
            loadSupersetPermissions();
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error adding permission:', error);
        alert('Failed to add permission');
    }
}

// IAM Integration Functions
async function loadIamConfig() {
    try {
        const response = await fetch('/api/iam/config');
        const config = await response.json();
        
        if (config.provider_type) {
            document.getElementById('iamProviderType').value = config.provider_type;
            document.getElementById('iamConfigJson').value = JSON.stringify(config.config_json, null, 2);
            document.getElementById('iamEnabled').checked = config.enabled;
        }
    } catch (error) {
        console.error('Error loading IAM config:', error);
    }
}

async function saveIamConfig(event) {
    event.preventDefault();
    
    const data = {
        provider_type: document.getElementById('iamProviderType').value,
        config_json: JSON.parse(document.getElementById('iamConfigJson').value),
        enabled: document.getElementById('iamEnabled').checked
    };
    
    try {
        const response = await fetch('/api/iam/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            alert(result.message);
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error saving IAM config:', error);
        alert('Failed to save configuration');
    }
}

async function syncIamUsers() {
    const targetTool = document.getElementById('provisionTargetTool').value;
    const connectionId = document.getElementById('provisionConnectionSelect').value;
    const defaultPassword = document.getElementById('provisionDefaultPassword').value;
    
    if (!connectionId || !defaultPassword) {
        alert('Please select a connection and enter a default password');
        return;
    }
    
    const data = {
        target_tool: targetTool,
        connection_id: connectionId,
        default_password: defaultPassword
    };
    
    try {
        const response = await fetch('/api/iam/sync', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            const resultsDiv = document.getElementById('provisionResults');
            resultsDiv.innerHTML = `
                <div class="success-message">
                    <strong>${result.message}</strong><br>
                    Provisioned: ${result.provisioned.join(', ')}<br>
                    ${result.failed.length > 0 ? 'Failed: ' + result.failed.map(f => `${f.username} (${f.error})`).join(', ') : ''}
                </div>
            `;
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error syncing users:', error);
        alert('Failed to sync users');
    }
}
