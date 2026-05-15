# Analytics RBAC Tool - UI Design & Wireframes

## Overview
This document describes the user interface design for the Analytics RBAC Tool. The UI is built with vanilla JavaScript and CSS, providing a clean, responsive interface for managing RBAC across ClickHouse and Superset.

## Design Principles

1. **Simplicity**: Clean, intuitive interface with minimal clutter
2. **Consistency**: Uniform design patterns across all pages
3. **Responsiveness**: Works on desktop and tablet screens
4. **Accessibility**: WCAG 2.1 AA compliant
5. **Performance**: Fast loading with minimal dependencies

## Color Scheme

| Color | Hex | Usage |
|-------|-----|-------|
| Primary Blue | #2563eb | Primary buttons, active states |
| Secondary Gray | #6b7280 | Secondary elements, text |
| Success Green | #10b981 | Success messages, positive actions |
| Warning Orange | #f59e0b | Warnings, cautionary elements |
| Error Red | #ef4444 | Error messages, destructive actions |
| Background Light | #f9fafb | Page background |
| Background White | #ffffff | Card backgrounds |
| Border | #e5e7eb | Borders, dividers |

## Typography

- **Primary Font**: System font stack (`-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif`)
- **Font Sizes**:
  - H1: 2rem (32px)
  - H2: 1.5rem (24px)
  - H3: 1.25rem (20px)
  - Body: 1rem (16px)
  - Small: 0.875rem (14px)
- **Font Weights**: Regular (400), Medium (500), Semibold (600), Bold (700)

## Layout Structure

### Main Layout
```
┌─────────────────────────────────────────────────────┐
│  Header: Logo, Navigation, User Menu                │
├─────────────────────────────────────────────────────┤
│                                                     │
│  Main Content Area                                  │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │  Content Cards / Tables / Forms             │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
└─────────────────────────────────────────────────────┘
│  Footer: Version, Status, Links                    │
└─────────────────────────────────────────────────────┘
```

## Component Library

### 1. Header Component
```html
<header class="header">
  <div class="header-logo">
    <img src="/assets/logo.svg" alt="Analytics RBAC Tool">
    <span>Analytics RBAC Tool</span>
  </div>
  
  <nav class="header-nav">
    <a href="/dashboard" class="nav-link active">Dashboard</a>
    <a href="/connections" class="nav-link">Connections</a>
    <div class="nav-dropdown">
      <button class="nav-link">ClickHouse</button>
      <div class="dropdown-menu">
        <a href="/clickhouse/users">Users</a>
        <a href="/clickhouse/roles">Roles</a>
        <a href="/clickhouse/permissions">Permissions</a>
      </div>
    </div>
    <div class="nav-dropdown">
      <button class="nav-link">Superset</button>
      <div class="dropdown-menu">
        <a href="/superset/users">Users</a>
        <a href="/superset/roles">Roles</a>
        <a href="/superset/permissions">Permissions</a>
      </div>
    </div>
    <a href="/templates" class="nav-link">Templates</a>
    <a href="/audit" class="nav-link">Audit Log</a>
  </nav>
  
  <div class="header-user">
    <div class="user-menu">
      <span class="username">admin</span>
      <button class="user-avatar">A</button>
      <div class="dropdown-menu">
        <a href="/profile">Profile</a>
        <a href="/settings">Settings</a>
        <div class="divider"></div>
        <button class="logout-btn">Logout</button>
      </div>
    </div>
  </div>
</header>
```

### 2. Card Component
```html
<div class="card">
  <div class="card-header">
    <h3 class="card-title">Connection Details</h3>
    <div class="card-actions">
      <button class="btn-icon" title="Edit">
        <svg>...</svg>
      </button>
      <button class="btn-icon" title="Delete">
        <svg>...</svg>
      </button>
    </div>
  </div>
  <div class="card-body">
    <!-- Card content -->
  </div>
  <div class="card-footer">
    <!-- Footer actions -->
  </div>
</div>
```

### 3. Data Table Component
```html
<div class="table-container">
  <div class="table-header">
    <h3>ClickHouse Users</h3>
    <div class="table-actions">
      <button class="btn btn-primary">Add User</button>
      <button class="btn btn-secondary">Refresh</button>
    </div>
  </div>
  
  <table class="data-table">
    <thead>
      <tr>
        <th><input type="checkbox" class="select-all"></th>
        <th>Username</th>
        <th>Host</th>
        <th>Roles</th>
        <th>Created</th>
        <th>Status</th>
        <th>Actions</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><input type="checkbox"></td>
        <td>analyst_user</td>
        <td>%</td>
        <td><span class="badge">analyst_role</span></td>
        <td>2024-01-15 10:30</td>
        <td><span class="status-badge active">Active</span></td>
        <td>
          <button class="btn-icon-sm" title="Edit">✏️</button>
          <button class="btn-icon-sm" title="Delete">🗑️</button>
        </td>
      </tr>
    </tbody>
  </table>
  
  <div class="table-footer">
    <div class="pagination">
      <button class="pagination-btn" disabled>Previous</button>
      <span class="pagination-info">Page 1 of 5</span>
      <button class="pagination-btn">Next</button>
    </div>
  </div>
</div>
```

### 4. Form Components
```html
<div class="form-group">
  <label for="username" class="form-label">Username *</label>
  <input type="text" id="username" class="form-input" placeholder="Enter username">
  <div class="form-hint">Minimum 3 characters</div>
</div>

<div class="form-group">
  <label for="password" class="form-label">Password *</label>
  <input type="password" id="password" class="form-input" placeholder="Enter password">
  <div class="form-hint">Minimum 8 characters with letters and numbers</div>
</div>

<div class="form-group">
  <label class="form-label">Permissions</label>
  <div class="checkbox-group">
    <label class="checkbox-label">
      <input type="checkbox" name="permissions" value="select">
      <span>SELECT</span>
    </label>
    <label class="checkbox-label">
      <input type="checkbox" name="permissions" value="insert">
      <span>INSERT</span>
    </label>
    <label class="checkbox-label">
      <input type="checkbox" name="permissions" value="update">
      <span>UPDATE</span>
    </label>
  </div>
</div>
```

## Page Wireframes

### 1. Login Page
```
┌─────────────────────────────────────────────────────┐
│                                                     │
│                  Analytics RBAC Tool                │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │  Login Form                                │   │
│  │                                             │   │
│  │  Username: [______________]                │   │
│  │                                             │   │
│  │  Password: [______________]                │   │
│  │                                             │   │
│  │  [ Remember me ]                           │   │
│  │                                             │   │
│  │  [           Login           ]             │   │
│  │                                             │   │
│  │  Default: admin / admin                    │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 2. Dashboard
```
┌─────────────────────────────────────────────────────┐
│ Header with navigation                              │
├─────────────────────────────────────────────────────┤
│                                                     │
│  Welcome back, admin!                               │
│                                                     │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │ Connections │ │ Active Roles│ │ Recent Audit│   │
│  │     5       │ │     12      │ │     24      │   │
│  └─────────────┘ └─────────────┘ └─────────────┘   │
│                                                     │
│  Quick Actions:                                     │
│  [Add Connection] [Create Role] [View Templates]    │
│                                                     │
│  Recent Activity                                    │
│  ┌─────────────────────────────────────────────┐   │
│  │ • User 'analyst' created - 2 hours ago      │   │
│  │ • Role 'viewer' updated - 4 hours ago       │   │
│  │ • Connection test failed - 6 hours ago      │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 3. Connections Management
```
┌─────────────────────────────────────────────────────┐
│ Header                                              │
├─────────────────────────────────────────────────────┤
│ Connections > All Connections                       │
│                                                     │
│  [Add New Connection] [Filter] [Export]            │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │ Name         Type       Host        Status  │   │
│  ├─────────────────────────────────────────────┤   │
│  │ Prod CH      ClickHouse 10.0.1.100  ✅      │   │
│  │ Test Superset Superset  10.0.1.101  ⚠️      │   │
│  │ Analytics CH ClickHouse localhost   ✅      │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  Connection Details (on selection)                  │
│  ┌─────────────────────────────────────────────┐   │
│  │ • Type: ClickHouse                          │   │
│  │ • Host: 10.0.1.100:8123                     │   │
│  │ • Database: analytics                       │   │
│  │ • SSL: Enabled                              │   │
│  │                                             │   │
│  │ [Test Connection] [Edit] [Delete]           │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 4. ClickHouse Role Management
```
┌─────────────────────────────────────────────────────┐
│ Header                                              │
├─────────────────────────────────────────────────────┤
│ ClickHouse > Roles > analyst_role                   │
│                                                     │
│  Role Configuration                                │
│  ┌─────────────────────────────────────────────┐   │
│  │ Role Name: [analyst_role______________]     │   │
│  │ Description: [_________________________]     │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  Database Permissions                              │
│  ┌─────────────────────────────────────────────┐   │
│  │ Database    SELECT INSERT UPDATE DELETE ... │   │
│  ├─────────────────────────────────────────────┤   │
│  │ analytics   ☑     ☐      ☐      ☐          │   │
│  │ reporting   ☑     ☐      ☐      ☐          │   │
│  │ logs        ☐     ☐      ☐      ☐          │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  Table-Level Permissions                           │
│  ┌─────────────────────────────────────────────┐   │
│  │ Table              SELECT INSERT ...        │   │
│  ├─────────────────────────────────────────────┤   │
│  │ analytics.sales    ☑     ☐                 │   │
│  │ analytics.users    ☑     ☐                 │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  [Save Role] [Cancel] [Apply to Users]             │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 5. Permission Matrix Editor
```
┌─────────────────────────────────────────────────────┐
│ Header                                              │
├─────────────────────────────────────────────────────┤
│ Permission Matrix > ClickHouse                      │
│                                                     │
│  Select Role: [analyst_role ▽]                     │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │ Resource Hierarchy Tree                    │   │
│  │                                             │   │
│  │ ► analytics (database)                     │   │
│  │   ► sales (table)                          │   │
│  │     • id (column)                          │   │
│  │     • amount (column)                      │   │
│  │   ► users (table)                          │   │
│  │ ► reporting (database)                     │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  Permission Details                                │
│  ┌─────────────────────────────────────────────┐   │
│  │ Selected: analytics.sales.amount            │   │
│  │                                             │   │
│  │ Permissions:                               │   │
│  │ ☑ SELECT    ☐ INSERT    ☐ UPDATE           │   │
│  │ ☐ DELETE    ☐ ALTER     ☐ TRUNCATE         │   │
│  │                                             │   │
│  │ Row Policy:                                │   │
│  │ [user_id = currentUser()_______________]   │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  [Save Permissions] [Reset] [Export as SQL]        │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### 6. Audit Log View
```
┌─────────────────────────────────────────────────────┐
│ Header                                              │
├─────────────────────────────────────────────────────┤
│ Audit Log                                           │
│                                                     │
│  Filters:                                           │
│  [Date Range] [User: All ▽] [Action: All ▽]       │
│  [Resource: All ▽] [Search...]                    │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │ Time         User    Action   Resource      │   │
│  ├─────────────────────────────────────────────┤   │
│  │ 10:30 admin  CREATE  connection:Prod CH     │   │
│  │ 11:15 admin  GRANT   role:analyst→user:jane │   │
│  │ 12:45 system SYSTEM  backup:completed       │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  Audit Details (on selection)                      │
│  ┌─────────────────────────────────────────────┐   │
│  │ Before: {username: null}                    │   │
│  │ After:  {username: "jane"}                  │   │
│  │ IP: 192.168.1.100                           │   │
│  │ User Agent: Chrome/120.0...                 │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  [Export CSV] [Clear Old Logs]                    │
│                                                     │
└─────────────────────────────────────────────────────┘
```

## Responsive Design

### Mobile Breakpoints
- **Desktop**: > 1024px (full navigation)
- **Tablet**: 768px - 1024px (collapsed navigation)
- **Mobile**: < 768px (hamburger menu, stacked layout)

### Mobile Navigation
```html
<header class="header mobile">
  <button class="hamburger-menu">
    <span></span><span></span><span></span>
  </button>
  <div class="header-logo">RBAC Tool</div>
  <div class="header-user">A</div>
  
  <div class="mobile-nav-overlay">
    <nav class="mobile-nav">
      <a href="/dashboard">Dashboard</a>
      <a href="/connections">Connections</a>
      <!-- ... -->
    </nav>
  </div>
</header>
```

## Interactive Elements

### 1. Loading States
```javascript
// Show loading spinner
function showLoading(element) {
  element.innerHTML = '<div class="loading-spinner"></div>';
}

// Button loading state
<button class="btn btn-primary loading">
  <span class="spinner"></span>
  Processing...
</button>
```

### 2. Toast Notifications
```javascript
// Success toast
showToast('Role created successfully', 'success');

// Error toast  
showToast('Connection failed: Invalid credentials', 'error');

// Toast component
<div class="toast-container">
  <div class="toast toast-success">
    <div class="toast-content">Role created successfully</div>
    <button class="toast-close">×</button>
  </div>
</div>
```

### 3. Modal Dialogs
```html
<div class="modal-overlay">
  <div class="modal">
    <div class="modal-header">
      <h3>Confirm Deletion</h3>
      <button class="modal-close">×</button>
    </div>
    <div class="modal-body">
      Are you sure you want to delete this role?
    </div>
    <div class="modal-footer">
      <button class="btn btn-secondary">Cancel</button>
      <button class="btn btn-danger">Delete</button>
    </div>
  </div>
</div>
```

## JavaScript Architecture

### Module Structure
```
js/
├── app.js              # Main application
├── auth.js             # Authentication handling
├── api.js              # API client
├── ui.js               # UI utilities
├── components/         # Reusable components
│   ├── table.js
│   ├── form.js
│   └── modal.js
├── pages/              # Page-specific logic
│   ├── dashboard.js
│   ├── connections.js
│   └── roles.js
└── utils/              # Utilities
    ├── storage.js
    ├── validation.js
    └── helpers.js
```

### API Client Example
```javascript
// api.js
class ApiClient {
  constructor(baseURL) {
    this.baseURL = baseURL;
    this.token = localStorage.getItem('token');
  }

  async request(endpoint, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    const response = await fetch(`${this.baseURL}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    return response.json();
  }

  async login(username, password) {
    const data = await this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    
    if (data.success) {
      this.token = data.data.access_token;
      localStorage.setItem('token', this.token);
    }
    
    return data;
  }

  // ... other methods
}
```

## CSS Architecture

### File Structure
```
css/
├── base.css           # Reset, variables, typography
├── layout.css         # Grid, flexbox, containers
├── components.css     # Buttons, cards, forms, tables
├── utilities.css      # Spacing, colors, display utilities
└── pages.css          # Page-specific styles
```

### CSS Variables
```css
:root {
  /* Colors */
  --color-primary: #2563eb;
  --color-primary-dark: #1d4ed8;
  --color-secondary: #6b7280;
  
  /* Spacing */
  --spacing-xs: 0.25rem;
  --spacing-sm: 0.5rem;
  --spacing-md: 1rem;
  --spacing-lg: 1.5rem;
  
  /* Typography */
  --font-size-sm: 0.875rem;
  --font-size-base: 1rem;
  --font-size-lg: 1.25rem;
  
  /* Borders */
  --border-radius: 0.375rem;
  --border-width: 1px;
  --border-color: #e5e7eb;
}
```

## Accessibility Features

1. **Keyboard Navigation**: All interactive elements accessible via keyboard
2. **Screen Reader Support**: ARIA labels and roles
3. **Focus Management**: Visible focus indicators
4. **Color Contrast**: Minimum 4.5:1 contrast ratio
5. **Form Labels**: All form inputs have associated labels

## Performance Optimizations

1. **Lazy Loading**: Load components as needed
2. **Caching**: API responses cached where appropriate
3. **Minification**: CSS and JavaScript minified for production
4. **Image Optimization**: SVG icons, compressed images
5. **Bundle Splitting**: Separate critical and non-critical CSS

This UI design provides a comprehensive, user-friendly interface for managing RBAC across ClickHouse and Superset systems while maintaining simplicity and performance.