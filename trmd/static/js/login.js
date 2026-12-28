/* 独立登录页(login.html)的账号密码提交、提示弹窗与文案。 */

var loginAlertResolve = null;

function trmdApplyLoginI18n() {
    document.querySelector('.login-shell .modal-title').textContent = _('Login required');
    document.querySelector('label[for="loginUser"]').textContent = _('Username');
    document.getElementById('loginUser').placeholder = _('Enter account');
    document.querySelector('label[for="loginPass"]').textContent = _('Password');
    document.getElementById('loginPass').placeholder = _('Enter password');
    document.querySelector('.login-shell .login-remember span').textContent = _('Remember me for 30 days');
    document.getElementById('loginSubmit').textContent = _('Log in');
}

function closeLoginAlert(result) {
    var modal = document.getElementById('loginAlertModal');
    if (modal.hidden) {
        return;
    }
    modal.hidden = true;
    if (loginAlertResolve) {
        var resolve = loginAlertResolve;
        loginAlertResolve = null;
        resolve(result);
    }
}

function showLoginAlert(text, title) {
    var modal = document.getElementById('loginAlertModal');
    modal.querySelector('.modal-title').textContent = title || _('Login failed');
    document.getElementById('loginAlertText').textContent = text || '';
    document.getElementById('loginAlertClose').title = _('Cancel');
    document.getElementById('loginAlertOk').textContent = _('OK');
    modal.hidden = false;
    document.getElementById('loginAlertOk').focus();
    return new Promise(function (resolve) {
        loginAlertResolve = resolve;
    });
}

/**
 * @typedef {Object} LoginResponse
 * @property {boolean} status
 * @property {boolean} first_login
 * @property {boolean} telegram_authorized
 * @property {boolean} config_guide
 * @property {string} token
 */

async function submitLoginPage() {
    var button = document.getElementById('loginSubmit');
    if (button.disabled || loginAlertResolve) {
        return;
    }
    button.disabled = true;
    var res = null;
    /** @type {LoginResponse|null} */
    var data = null;
    try {
        res = await fetch('/api/login', {
            method: 'POST',
            cache: 'no-store',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                username: document.getElementById('loginUser').value,
                password: document.getElementById('loginPass').value,
                remember: document.getElementById('loginRemember').checked
            })
        });
        data = await res.json();
    } catch (e) {
        await showLoginAlert(
            _('Unable to connect to the program. Please try again later.'),
            _('Login failed')
        );
        button.disabled = false;
        return;
    }
    if (!res.ok || !data || !data.status) {
        await showLoginAlert(
            _('Incorrect account or password. Please try again.'),
            _('Login failed')
        );
        button.disabled = false;
        return;
    }
    // 会话凭据已由服务端写入HttpOnly Cookie,导航回/时服务端据此直接渲染配置页或面板。
    // 向导仍在时直接进配置页;面板且Telegram已授权时按首登标记保留支持弹窗,TG未授权时只进TG覆盖层不弹支持框。
    window.location.replace(!data.config_guide && data.telegram_authorized === true && data.first_login ? '/?first_login=1' : '/');
}

function bindLoginPage() {
    document.getElementById('loginSubmit').onclick = submitLoginPage;
    document.getElementById('loginUser').onkeydown = function (event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            document.getElementById('loginPass').focus();
        }
    };
    document.getElementById('loginPass').onkeydown = function (event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            submitLoginPage();
        }
    };
    document.getElementById('loginAlertOk').onclick = function () {
        closeLoginAlert(true);
    };
    document.getElementById('loginAlertClose').onclick = function () {
        closeLoginAlert(true);
    };
    document.getElementById('loginAlertModal').onclick = function (event) {
        if (event.target === this) {
            closeLoginAlert(true);
        }
    };
    document.addEventListener('keydown', function (event) {
        if (event.key !== 'Escape') {
            return;
        }
        var modal = document.getElementById('loginAlertModal');
        if (!modal.hidden) {
            closeLoginAlert(false);
            event.stopImmediatePropagation();
        }
    });
    var advance = function () {
        if (typeof bgCtx !== 'undefined' && bgCtx && typeof bgAdvancePosition === 'function') {
            bgAdvancePosition();
        }
    };
    document.getElementById('loginUser').addEventListener('input', advance);
    document.getElementById('loginPass').addEventListener('input', advance);
}

bindLoginPage();
initBackgroundGradient();
loadI18n(trmdApplyLoginI18n, trmdApplyLoginI18n);
