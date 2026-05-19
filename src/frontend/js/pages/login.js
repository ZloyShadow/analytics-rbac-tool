function renderLogin(main) {
    main.innerHTML = `
    <div class="login-page">
        <div class="login-card">
            <h1>Analytics RBAC</h1>
            <p>Sign in to manage access control</p>
            <div class="error-msg" id="loginError"></div>
            <div class="form-group">
                <label>Username</label>
                <input class="form-control" id="loginUser" value="admin" autocomplete="username">
            </div>
            <div class="form-group">
                <label>Password</label>
                <input class="form-control" id="loginPass" type="password" value="admin" autocomplete="current-password">
            </div>
            <button class="btn btn-primary" style="width:100%" onclick="handleLogin()">Sign In</button>
        </div>
    </div>`;
    const passInput = document.getElementById('loginPass');
    passInput.addEventListener('keydown', e => {
        if (e.key === 'Enter') handleLogin();
    });
    const userInput = document.getElementById('loginUser');
    userInput.addEventListener('keydown', e => {
        if (e.key === 'Enter') handleLogin();
    });
    const err = document.getElementById('loginError');
    userInput.addEventListener('input', () => { err.style.display = 'none'; });
    passInput.addEventListener('input', () => { err.style.display = 'none'; });
}

async function handleLogin() {
    const user = document.getElementById('loginUser').value;
    const pass = document.getElementById('loginPass').value;
    const err = document.getElementById('loginError');
    err.style.display = 'none';

    if (!user || !pass) {
        err.textContent = 'Please enter username and password';
        err.style.display = 'block';
        return;
    }

    try {
        const res = await api.login(user, pass);
        token = res.access_token;
        localStorage.setItem('token', token);
        currentUser = res.user;
        navigate('dashboard');
    } catch(e) {
        err.textContent = e.message || 'Login failed. Check credentials.';
        err.style.display = 'block';
    }
}
