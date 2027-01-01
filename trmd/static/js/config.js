/* 配置向导前端逻辑:与主面板共用 i18next 翻译机制(i18n.js)。 */
var WZ_ERROR_KEYS = {
    invalid_api_id: 'API ID must be digits and less than 32 characters.',
    invalid_api_hash: 'API Hash must be 32 characters.',
    invalid_bot_token: 'Bot Token must contain ":".',
    invalid_links: 'Links must be an existing .txt file.',
    invalid_save_directory: 'Save directory is invalid or cannot be created.',
    invalid_positive: 'Must be a positive integer.',
    invalid_download_type: 'Select at least one download type.',
    invalid_proxy_scheme: 'Select a valid proxy scheme.',
    invalid_proxy_hostname: 'The proxy hostname must be an IPv4 address.',
    invalid_proxy_port: 'The proxy port must be between 1 and 65535.',
    proxy_password_required: 'The proxy password must be provided together with the proxy username.',
    proxy_username_required: 'The proxy username must be provided together with the proxy password.'
};

var WZ_PROXY_SOURCE = 'manual';
var WZ_SYS_PROXY = null;
var WZ_PROXY_TIP_TIMER = null;
var WZ_INITIAL_SNAPSHOT = null;
var WZ_STATE_TIMER = null;
var WZ_STATE_POLL_INTERVAL_MS = 1000;
var WZ_CLOSED_HANDLED = false;
var WZ_SUBMITTING = false;
var WZ_RUNTIME = Boolean(typeof CONFIG_DATA !== 'undefined' && CONFIG_DATA && CONFIG_DATA.runtime);
var WZ_RUNTIME_ORIGIN = null;
var WZ_SKIP_UNLOAD = false;
var WZ_CONFIRM_RESOLVE = null;

function wzSyncSchemeDisplay() {
    var sel = document.getElementById('proxyScheme');
    var val = document.getElementById('proxySchemeVal');
    var pop = document.getElementById('proxySchemePop');
    var wrap = document.getElementById('proxySchemeSelect');
    if (!sel || !val || !pop || !wrap) {
        return;
    }
    val.textContent = sel.value;
    var opts = pop.querySelectorAll('.pager-select-opt');
    for (var i = 0; i < opts.length; i++) {
        opts[i].classList.toggle('active', opts[i].getAttribute('data-scheme') === sel.value);
    }
}

function wzFill(id, value) {
    var node = document.getElementById(id);
    if (node && value !== null && value !== undefined) {
        node.value = value;
        if (id === 'proxyScheme') {
            wzSyncSchemeDisplay();
        }
    }
}

function wzPick(current, fallback) {
    if (current !== null && current !== undefined && current !== '') {
        return current;
    }
    return fallback;
}

var WZ_DTYPE_MSGID = {
    video: 'Video',
    photo: 'Photo',
    document: 'Document',
    audio: 'Audio',
    voice: 'Voice',
    animation: 'Animation',
    video_note: 'Video note',
    live_photo: 'Live photo'
};

function wzBuildDtypeChecks(selected) {
    var box = document.getElementById('dtypeChecks');
    var types = CONFIG_DATA.download_types || [];
    var chosen = Array.isArray(selected) ? selected : types;
    var html = '';
    for (var i = 0; i < types.length; i++) {
        var dtype = types[i];
        var checked = chosen.indexOf(dtype) >= 0 ? ' checked' : '';
        var label = _(WZ_DTYPE_MSGID[dtype] || dtype);
        html += '<label class="config-check"><input type="checkbox" name="dtype" value="' + dtype + '"' + checked + '>' + label + '</label>';
    }
    box.innerHTML = html;
}

function wzBuildPrefixTable() {
    var table = document.getElementById('prefixTable');
    var rows = [
        ['%CHAT_ID%', 'Filled with the actual chat ID as the specified path.'],
        ['%CHAT_NAME%', 'Filled with the actual chat name as the specified path.'],
        ['%MIME_TYPE%', 'Filled with the actual file type as the specified path.'],
        ['%MESSAGE_ID%', 'Filled with the actual message ID as the specified path; a media group uses the min-max range of member IDs (for example 123-129).'],
        ['%MESSAGE_ID_WITH_ENTITIES%', 'Same filling rule as %MESSAGE_ID%, and additionally serializes the message text and formatting entities into a json file ({range or ID}_entities.json) saved to disk.']
    ];
    var html = '<thead><tr><th>' + _('Wildcard') + '</th><th>' + _('Meaning') + '</th></tr></thead><tbody>';
    for (var i = 0; i < rows.length; i++) {
        html += '<tr><td><code>' + rows[i][0] + '</code></td><td>' + _(rows[i][1]) + '</td></tr>';
    }
    table.innerHTML = html + '</tbody>';
}

// 只填充配置页静态译文,不绑定事件。
function wzApplyI18n() {
    if (WZ_RUNTIME) {
        document.getElementById('configTitle').textContent = _('Edit configuration');
    } else {
        document.getElementById('configTitle').textContent = _('Setup Guide');
    }
    if (WZ_RUNTIME) {
        document.getElementById('configSubmit').textContent = _('Apply');
    } else {
        document.getElementById('configSubmit').textContent = _('Save and continue');
    }
    var cancelBtn = document.getElementById('configCancel');
    cancelBtn.hidden = !WZ_RUNTIME;
    cancelBtn.textContent = _('Cancel');
    if (!WZ_RUNTIME) {
        document.getElementById('configDone').textContent = WZ_CLOSED_HANDLED
            ? _('Configuration saved by another device, entering the web panel.')
            : _('Configuration saved, starting.');
    }
    if (document.getElementById('confirmModal')) {
        document.getElementById('confirmTitle').textContent = _('Edit configuration');
        document.getElementById('confirmClose').title = _('Cancel');
        document.getElementById('confirmCancel').textContent = _('Cancel');
        document.getElementById('confirmOk').textContent = _('OK');
    }
    document.getElementById('detectProxy').textContent = _('Detect system proxy');
    var tags = document.querySelectorAll('[data-i18n]');
    for (var i = 0; i < tags.length; i++) {
        tags[i].textContent = _(tags[i].getAttribute('data-i18n'));
    }
    // 只处理生效方式标签的显隐与文本,可选标签的数据由data-i18n与linksOptional联动各自控制。
    var modeTags = document.querySelectorAll('.cfg-tag[data-mode="live"], .cfg-tag[data-mode="restart"]');
    for (var m = 0; m < modeTags.length; m++) {
        modeTags[m].hidden = !WZ_RUNTIME;
        if (modeTags[m].getAttribute('data-mode') === 'live') {
            modeTags[m].textContent = _('Effective immediately');
        } else {
            modeTags[m].textContent = _('Requires restart');
        }
    }
    wzBuildPrefixTable();
}

// ETag 后台刷新后按当前状态重绘对应文案。
function wzRefreshI18n() {
    wzApplyI18n();
}

function wzInit() {
    var data = CONFIG_DATA || {};
    var config = data.config || {};
    wzApplyI18n();
    wzFillForm(data, config);
    var segButtons = document.querySelectorAll('.config-seg-btn');
    for (var s = 0; s < segButtons.length; s++) {
        segButtons[s].addEventListener('click', wzSelectProxySource);
    }
    document.getElementById('enableProxy').addEventListener('change', wzToggleProxy);
    document.getElementById('detectProxy').addEventListener('click', wzDetectProxy);
    document.getElementById('proxyUsername').addEventListener('input', wzToggleProxyCredential);
    document.getElementById('proxyPassword').addEventListener('input', wzToggleProxyCredential);
    document.getElementById('botToken').addEventListener('input', wzToggleLinksOptional);
    document.getElementById('configForm').addEventListener('submit', wzSubmit);
    document.getElementById('configCancel').addEventListener('click', function () {
        WZ_SKIP_UNLOAD = true;
        window.location.replace('/');
    });
    document.getElementById('configForm').addEventListener('input', wzAdvanceBackground);
    document.getElementById('configForm').addEventListener('change', wzAdvanceBackground);
    var hintTags = document.querySelectorAll('.cfg-wildcard-tag');
    for (var h = 0; h < hintTags.length; h++) {
        hintTags[h].addEventListener('click', wzToggleHint);
    }
    document.addEventListener('click', wzCloseHints);
    wzBindSchemeSelect();
    wzBindErrorClear();
    var cfgTags = document.querySelectorAll('.cfg-tag');
    for (var t = 0; t < cfgTags.length; t++) {
        cfgTags[t].addEventListener('click', wzPreventTagFocus);
    }
    WZ_INITIAL_SNAPSHOT = wzSnapshot();
    window.addEventListener('beforeunload', wzBeforeUnload);
    if (WZ_RUNTIME) {
        // 基准与提交前live值同用wzConfigToValues转换,保证后台未变时两者恒一致。
        WZ_RUNTIME_ORIGIN = wzConfigToValues(data, config);
        wzBindConfirmModal();
    } else {
        wzStartStatePolling();
    }
}

function wzFillForm(data, config) {
    var defaults = data.defaults || {};
    wzFill('apiId', wzPick(config.api_id, ''));
    wzFill('apiHash', wzPick(config.api_hash, ''));
    wzFill('botToken', wzPick(config.bot_token, ''));
    wzFill('links', wzPick(config.links, ''));
    wzToggleLinksOptional();
    wzFill('saveDirectory', wzPick(config.save_directory, defaults.save_directory));
    wzFill('sessionDirectory', wzPick(config.session_directory, defaults.session_directory));
    wzFill('tempDirectory', wzPick(config.temp_directory, defaults.temp_directory));

    var tasks = config.max_tasks || {};
    var retries = config.max_retries || {};
    wzFill('maxTaskDownload', tasks.download || 3);
    wzFill('maxTaskUpload', tasks.upload || 3);
    wzFill('maxRetryDownload', retries.download || 5);
    wzFill('maxRetryUpload', retries.upload || 3);
    wzBuildDtypeChecks(wzPick(config.download_type, data.download_types));
    document.getElementById('isShutdown').checked = Boolean(config.is_shutdown);

    var proxy = config.proxy || {};
    WZ_SYS_PROXY = data.proxy || null;
    // 初始固定为manual展示config.proxy参数,避免system分支覆盖输入框使初值偏离后台配置;
    // 仅向导模式在配置未启用而检测到系统代理时自动启用并把来源切到系统,运行时配置页不代用户做主。
    var autoEnable = Boolean(WZ_SYS_PROXY) && !WZ_RUNTIME;
    WZ_PROXY_SOURCE = (!proxy.enable_proxy && autoEnable) ? 'system' : 'manual';
    document.getElementById('enableProxy').checked = Boolean(proxy.enable_proxy) || autoEnable;
    wzFill('proxyScheme', proxy.scheme || (WZ_SYS_PROXY && WZ_SYS_PROXY.scheme) || 'http');
    wzFill('proxyHostname', proxy.hostname || (WZ_SYS_PROXY && WZ_SYS_PROXY.hostname) || '');
    wzFill('proxyPort', proxy.port || (WZ_SYS_PROXY && WZ_SYS_PROXY.port) || '');
    wzFill('proxyUsername', proxy.username || '');
    wzFill('proxyPassword', proxy.password || '');
    wzToggleProxy();
    wzToggleProxyCredential();
}

function wzToggleLinksOptional() {
    var hasBot = Boolean(document.getElementById('botToken').value.trim());
    document.getElementById('links').required = !hasBot;
    document.getElementById('linksOptional').hidden = !hasBot;
}

function wzAdvanceBackground() {
    if (!bgCtx) {
        return;
    }
    bgAdvancePosition();
}

function wzPreventTagFocus(event) {
    // 标签位于label内部,阻止默认行为避免点击标签时连带聚焦对应输入框。
    event.preventDefault();
}

function wzToggleHint(event) {
    event.preventDefault();
    var pop = document.getElementById(event.currentTarget.getAttribute('data-popover'));
    if (!pop) {
        return;
    }
    pop.hidden = !pop.hidden;
    wzAdvanceBackground();
}

function wzCloseHints(event) {
    var pops = document.querySelectorAll('.config-popover');
    for (var i = 0; i < pops.length; i++) {
        var pop = pops[i];
        if (pop.hidden || pop.contains(event.target)) {
            continue;
        }
        var help = document.querySelector('.cfg-wildcard-tag[data-popover="' + pop.id + '"]');
        if (help && help.contains(event.target)) {
            continue;
        }
        pop.hidden = true;
    }
}

/* 代理 scheme 自定义下拉:交互与主站 .pager-select 一致,值仍存于隐藏 select,
   wzFill / wzCollect / WZ_ERROR_KEYS 均无需改动。 */
function wzBindSchemeSelect() {
    var wrap = document.getElementById('proxySchemeSelect');
    var btn = document.getElementById('proxySchemeBtn');
    var pop = document.getElementById('proxySchemePop');
    var sel = document.getElementById('proxyScheme');
    if (!wrap || !btn || !pop || !sel) {
        return;
    }
    wzSyncSchemeDisplay();
    btn.onclick = function (event) {
        event.stopPropagation();
        pop.hidden = !pop.hidden;
        wrap.classList.toggle('open', !pop.hidden);
    };
    var opts = pop.querySelectorAll('.pager-select-opt');
    for (var i = 0; i < opts.length; i++) {
        opts[i].onclick = function (event) {
            event.stopPropagation();
            sel.value = this.getAttribute('data-scheme');
            wzSyncSchemeDisplay();
            pop.hidden = true;
            wrap.classList.remove('open');
            wzAdvanceBackground();
        };
    }
    document.addEventListener('click', function (event) {
        if (wrap.contains(event.target)) {
            return;
        }
        pop.hidden = true;
        wrap.classList.remove('open');
    });
}

function wzSetProxyTip(text) {
    var tip = document.getElementById('proxyTip');
    if (WZ_PROXY_TIP_TIMER !== null) {
        clearTimeout(WZ_PROXY_TIP_TIMER);
        WZ_PROXY_TIP_TIMER = null;
    }
    tip.textContent = text || '';
    if (text) {
        WZ_PROXY_TIP_TIMER = setTimeout(function () {
            tip.textContent = '';
            WZ_PROXY_TIP_TIMER = null;
        }, 1500);
    }
}

function wzToggleProxy() {
    var enabled = document.getElementById('enableProxy').checked;
    document.getElementById('proxyPanel').hidden = !enabled;
    if (!enabled) {
        wzSetProxyTip('');
    }
    wzApplyProxySource();
    wzToggleProxyCredential();
    if (enabled && WZ_PROXY_SOURCE === 'system') {
        wzDetectProxy();
    }
}

/* 代理凭据成对联动:填了账号则密码必填,填了密码则账号必填,均未填保持可选,与2.2.4终端向导逻辑一致。
   仅在代理开关启用时生效,避免面板隐藏时残留凭据触发required拦截提交。 */
function wzToggleProxyCredential() {
    var enabled = document.getElementById('enableProxy').checked;
    var username = document.getElementById('proxyUsername').value.trim();
    var password = document.getElementById('proxyPassword').value;
    document.getElementById('proxyPassword').required = enabled && Boolean(username);
    document.getElementById('proxyUsername').required = enabled && Boolean(password) && !username;
    // 任一凭据已填则两者均不再可选(另一项已转必填),填入后隐藏「可选」标签。
    var showOptional = !username && !password;
    document.getElementById('proxyUsernameOptional').hidden = !showOptional;
    document.getElementById('proxyPasswordOptional').hidden = !showOptional;
}

function wzSyncProxySource() {
    var segButtons = document.querySelectorAll('.config-seg-btn');
    for (var i = 0; i < segButtons.length; i++) {
        segButtons[i].classList.toggle('active', segButtons[i].getAttribute('data-source') === WZ_PROXY_SOURCE);
    }
    var isSystem = WZ_PROXY_SOURCE === 'system';
    document.getElementById('proxyFields').hidden = isSystem;
    var preview = document.getElementById('proxyPreview');
    preview.hidden = !(isSystem && WZ_SYS_PROXY);
    if (isSystem && WZ_SYS_PROXY) {
        preview.textContent = WZ_SYS_PROXY.scheme + '://' + WZ_SYS_PROXY.hostname + ':' + WZ_SYS_PROXY.port;
    }
}

function wzApplyProxySource() {
    wzClearErrors();
    wzSyncProxySource();
    if (WZ_PROXY_SOURCE === 'system') {
        wzFill('proxyScheme', WZ_SYS_PROXY ? WZ_SYS_PROXY.scheme : 'http');
        wzFill('proxyHostname', WZ_SYS_PROXY ? WZ_SYS_PROXY.hostname : '');
        wzFill('proxyPort', WZ_SYS_PROXY ? WZ_SYS_PROXY.port : '');
        wzFill('proxyUsername', '');
        wzFill('proxyPassword', '');
    }
    wzToggleProxyCredential();  // 来源切换/检测回填后按新值重算required,避免隐藏必填字段拦截提交。
}

function wzSelectProxySource(event) {
    WZ_PROXY_SOURCE = event.currentTarget.getAttribute('data-source');
    wzApplyProxySource();
    wzAdvanceBackground();
}

async function wzDetectProxy() {
    wzSetProxyTip('');
    try {
        var res = await fetch('/api/config/proxy', {cache: 'no-store'});
        var data = await res.json();
        if (!res.ok) {
            wzSetProxyTip(_('Detection failed. Please fill in manually.'));
            return;
        }
        if (!data.enable_proxy) {
            WZ_SYS_PROXY = null;
            wzSetProxyTip(_('No system proxy detected.'));
            if (WZ_PROXY_SOURCE === 'system') {
                WZ_PROXY_SOURCE = 'manual';  // 实时检测未发现系统代理时退回手动来源,避免停留在清空的系统分支。
            }
            wzApplyProxySource();
            return;
        }
        WZ_SYS_PROXY = {
            scheme: data.scheme,
            hostname: data.hostname,
            port: data.port,
            username: data.username,
            password: data.password
        };
        wzFill('proxyScheme', data.scheme || 'http');
        wzFill('proxyHostname', data.hostname || '');
        wzFill('proxyPort', data.port || '');
        wzFill('proxyUsername', data.username || '');
        wzFill('proxyPassword', data.password || '');
        document.getElementById('enableProxy').checked = true;  // 检测到系统代理自动启用代理开关。
        wzApplyProxySource();  // 保持当前来源回填:手动页不跳系统,system页用检测值刷新。
        wzSetProxyTip(_('System proxy filled in.'));
    } catch (e) {
        wzSetProxyTip(_('Detection failed. Please fill in manually.'));
    }
    wzAdvanceBackground();
}

/* 后端字段名对应可设置自定义校验气泡的表单控件选择器。 */
var WZ_FIELD_CONTROL = {
    api_id: '#apiId',
    api_hash: '#apiHash',
    bot_token: '#botToken',
    links: '#links',
    save_directory: '#saveDirectory',
    'max_tasks.download': '#maxTaskDownload',
    'max_tasks.upload': '#maxTaskUpload',
    'max_retries.download': '#maxRetryDownload',
    'max_retries.upload': '#maxRetryUpload',
    download_type: '#dtypeChecks input[name="dtype"]',
    'proxy.scheme': '#proxyScheme',
    'proxy.hostname': '#proxyHostname',
    'proxy.port': '#proxyPort',
    'proxy.username': '#proxyUsername',
    'proxy.password': '#proxyPassword'
};

function wzFieldControl(field) {
    var sel = WZ_FIELD_CONTROL[field];
    return sel ? document.querySelector(sel) : null;
}

function wzClearErrors() {
    for (var key in WZ_FIELD_CONTROL) {
        var ctrl = wzFieldControl(key);
        if (ctrl) {
            ctrl.setCustomValidity('');
        }
    }
    document.getElementById('configGlobal').textContent = '';
}

function wzShowErrors(errors) {
    var keys = Object.keys(errors);
    var first = null;
    for (var i = 0; i < keys.length; i++) {
        var field = keys[i];
        var text = _(WZ_ERROR_KEYS[errors[field]] || 'Save failed. Please check your input and try again.');
        var ctrl = wzFieldControl(field);
        if (ctrl) {
            ctrl.setCustomValidity(text);
            if (!first) {
                first = ctrl;
            }
        } else {
            document.getElementById('configGlobal').textContent = text;
        }
    }
    if (first) {
        // 代理字段在折叠面板内,先展开再弹出气泡,否则浏览器无法聚焦。
        if (first.closest && first.closest('#proxyFields')) {
            WZ_PROXY_SOURCE = 'manual';
            wzSyncProxySource();
            document.getElementById('enableProxy').checked = true;
            document.getElementById('proxyPanel').hidden = false;
        }
        first.reportValidity();
    }
}

function wzBindErrorClear() {
    for (var key in WZ_FIELD_CONTROL) {
        (function (ctrl) {
            if (!ctrl) {
                return;
            }
            ctrl.addEventListener('input', function () {
                ctrl.setCustomValidity('');
            });
            ctrl.addEventListener('change', function () {
                ctrl.setCustomValidity('');
            });
        })(wzFieldControl(key));
    }
}

function wzCollect() {
    var checks = document.querySelectorAll('input[name="dtype"]:checked');
    var types = [];
    for (var i = 0; i < checks.length; i++) {
        types.push(checks[i].value);
    }
    return {
        api_id: document.getElementById('apiId').value.trim(),
        api_hash: document.getElementById('apiHash').value.trim(),
        bot_token: document.getElementById('botToken').value.trim(),
        links: document.getElementById('links').value.trim(),
        save_directory: document.getElementById('saveDirectory').value.trim(),
        session_directory: document.getElementById('sessionDirectory').value.trim(),
        temp_directory: document.getElementById('tempDirectory').value.trim(),
        max_tasks: {
            download: document.getElementById('maxTaskDownload').value.trim(),
            upload: document.getElementById('maxTaskUpload').value.trim()
        },
        max_retries: {
            download: document.getElementById('maxRetryDownload').value.trim(),
            upload: document.getElementById('maxRetryUpload').value.trim()
        },
        download_type: types,
        is_shutdown: document.getElementById('isShutdown').checked,
        proxy: {
            enable_proxy: document.getElementById('enableProxy').checked,
            scheme: document.getElementById('proxyScheme').value,
            hostname: document.getElementById('proxyHostname').value.trim(),
            port: document.getElementById('proxyPort').value.trim(),
            username: document.getElementById('proxyUsername').value.trim(),
            password: document.getElementById('proxyPassword').value
        }
    };
}

function wzSnapshot() {
    return JSON.stringify(wzCollect());
}

function wzBeforeUnload(event) {
    if (WZ_SKIP_UNLOAD || WZ_INITIAL_SNAPSHOT === null || wzSnapshot() === WZ_INITIAL_SNAPSHOT) {
        return;
    }
    event.preventDefault();
    event.returnValue = '';
}

function wzEnterPanelFromOther() {
    if (WZ_CLOSED_HANDLED || document.body.classList.contains('logged-out')) {
        return;
    }
    WZ_CLOSED_HANDLED = true;
    if (WZ_STATE_TIMER) {
        clearInterval(WZ_STATE_TIMER);
        WZ_STATE_TIMER = null;
    }
    WZ_INITIAL_SNAPSHOT = wzSnapshot();
    var done = document.getElementById('configDone');
    if (done) {
        done.textContent = _('Configuration saved by another device, entering the web panel.');
        done.hidden = false;
    }
    var button = document.getElementById('configSubmit');
    if (button) {
        button.disabled = true;
    }
    setTimeout(wzWaitPanel, 600);
}

function wzWaitPanel() {
    fetch('/api/telegram/state', {cache: 'no-store'})
        .then(function (res) {
            if (res.status === 401) {
                window.location.replace('/login');
                return;
            }
            if (res.ok) {
                location.replace('/');
                return;
            }
            setTimeout(wzWaitPanel, 1000);
        })
        .catch(function () {
            setTimeout(wzWaitPanel, 1000);
        });
}

async function wzPollState() {
    if (WZ_CLOSED_HANDLED || WZ_SUBMITTING || document.hidden) {
        return;
    }
    try {
        var res = await fetch('/api/config/state', {cache: 'no-store'});
        if (res.status === 401) {
            window.location.replace('/login');
            return;
        }
        if (!res.ok) {
            return;
        }
        var state = await res.json();
        if (WZ_CLOSED_HANDLED || WZ_SUBMITTING) {
            return;
        }
        if (state && state.closed) {
            wzEnterPanelFromOther();
        }
    } catch (e) {
    }
}

function wzStartStatePolling() {
    if (WZ_STATE_TIMER) {
        return;
    }
    wzPollState();
    WZ_STATE_TIMER = setInterval(wzPollState, WZ_STATE_POLL_INTERVAL_MS);
}

async function wzSubmit(event) {
    event.preventDefault();
    if (WZ_RUNTIME) {
        wzSubmitRuntime();
        return;
    }
    wzClearErrors();
    var button = document.getElementById('configSubmit');
    button.disabled = true;
    WZ_SUBMITTING = true;
    try {
        var state = null;
        try {
            var stateRes = await fetch('/api/config/state', {cache: 'no-store'});
            if (stateRes.status === 401) {
                window.location.replace('/login');
                return;
            }
            if (stateRes.ok) {
                state = await stateRes.json();
            }
        } catch (e) {
            state = null;
        }
        if (state && state.closed) {
            // 先查状态再提交,避免看门狗轮询间隙内误提示本端保存成功。
            wzEnterPanelFromOther();
            return;
        }
        var res = await fetch('/api/config/save', {
            method: 'POST',
            cache: 'no-store',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(wzCollect())
        });
        if (res.status === 409) {
            wzEnterPanelFromOther();
            return;
        }
        if (res.status === 401) {
            window.location.replace('/login');
            return;
        }
        var data = await res.json();
        if (!res.ok || !data.status) {
            wzShowErrors(data.errors || {});
            if (!(data.errors && Object.keys(data.errors).length)) {
                document.getElementById('configGlobal').textContent = data.e_code || _('Save failed. Please check your input and try again.');
            }
            button.disabled = false;
            WZ_SUBMITTING = false;
            return;
        }
        WZ_INITIAL_SNAPSHOT = wzSnapshot();
        document.getElementById('configDone').hidden = false;
        setTimeout(wzWaitPanel, 600);
    } catch (e) {
        document.getElementById('configGlobal').textContent = _('Save failed. Please check your input and try again.');
        button.disabled = false;
        WZ_SUBMITTING = false;
    }
}

// 冲突提示使用的字段文案映射,key为配置字段路径,value为msgid或英文专名原文。
var WZ_RUNTIME_LABEL_MSGIDS = {
    download_type: 'Download type',
    api_id: 'API ID',
    api_hash: 'API Hash',
    bot_token: 'Bot Token',
    links: 'Links',
    save_directory: 'Save directory',
    session_directory: 'Session directory',
    temp_directory: 'Temp directory',
    is_shutdown: 'Automatic shutdown on exit',
    'max_tasks.download': 'Max download tasks',
    'max_tasks.upload': 'Max upload tasks',
    'max_retries.download': 'Max download retries',
    'max_retries.upload': 'Max upload retries',
    'proxy.enable_proxy': 'Proxy switch',
    'proxy.scheme': 'Proxy scheme',
    'proxy.hostname': 'Proxy hostname',
    'proxy.port': 'Proxy port',
    'proxy.username': 'Proxy username',
    'proxy.password': 'Proxy password'
};

function wzValueAt(obj, path) {
    var parts = path.split('.');
    var cur = obj;
    for (var i = 0; i < parts.length; i++) {
        if (!cur || typeof cur !== 'object') {
            return undefined;
        }
        cur = cur[parts[i]];
    }
    return cur;
}

// 把后端原始config转成与wzCollect()同结构的表单值,避免数字字符串格式差造成误判冲突。
function wzConfigToValues(data, config) {
    config = config || {};
    var defaults = (data && data.defaults) || {};
    var tasks = config.max_tasks || {};
    var retries = config.max_retries || {};
    var proxy = config.proxy || {};
    var sysProxy = (data && data.proxy) || null;
    var proxyScheme = proxy.scheme;
    if (!proxyScheme) {
        proxyScheme = (sysProxy && sysProxy.scheme) || 'http';
    }
    var proxyHost = proxy.hostname;
    if (!proxyHost) {
        proxyHost = (sysProxy && sysProxy.hostname) || '';
    }
    var proxyPort = proxy.port;
    if (!proxyPort) {
        proxyPort = (sysProxy && sysProxy.port) || '';
    }
    return {
        api_id: String(wzPick(config.api_id, '')),
        api_hash: String(wzPick(config.api_hash, '')),
        bot_token: String(wzPick(config.bot_token, '')),
        links: String(wzPick(config.links, '')),
        save_directory: String(wzPick(config.save_directory, defaults.save_directory) || ''),
        session_directory: String(wzPick(config.session_directory, defaults.session_directory) || ''),
        temp_directory: String(wzPick(config.temp_directory, defaults.temp_directory) || ''),
        max_tasks: {
            download: String(tasks.download || 3),
            upload: String(tasks.upload || 3)
        },
        max_retries: {
            download: String(retries.download || 5),
            upload: String(retries.upload || 3)
        },
        download_type: Array.isArray(config.download_type) ? config.download_type : [],
        is_shutdown: Boolean(config.is_shutdown),
        proxy: {
            enable_proxy: Boolean(proxy.enable_proxy),
            scheme: proxyScheme,
            hostname: String(proxyHost).trim(),
            port: String(proxyPort).trim(),
            username: String(proxy.username || '').trim(),
            password: proxy.password || ''
        }
    };
}

function wzSameValue(a, b) {
    if (Array.isArray(a) || Array.isArray(b)) {
        return JSON.stringify(a || []) === JSON.stringify(b || []);
    }
    return a === b;
}

// 与修改配置弹窗同一口径:只当本次改动的项在别处也被修改时才判为冲突。
function wzRuntimeConflicts(cur) {
    var origin = WZ_RUNTIME_ORIGIN || {};
    var parts = [];
    for (var path in WZ_RUNTIME_LABEL_MSGIDS) {
        if (Object.prototype.hasOwnProperty.call(WZ_RUNTIME_LABEL_MSGIDS, path)) {
            var curVal = wzValueAt(cur, path);
            var originVal = wzValueAt(origin, path);
            var liveVal = wzValueAt(WZ_RUNTIME_LIVE, path);
            if (!wzSameValue(curVal, originVal) && !wzSameValue(liveVal, originVal)) {
                parts.push(_(WZ_RUNTIME_LABEL_MSGIDS[path]));
            }
        }
    }
    return parts;
}

var WZ_RUNTIME_LIVE = null;

function wzBindConfirmModal() {
    var modal = document.getElementById('confirmModal');
    if (!modal) {
        return;
    }
    document.getElementById('confirmCancel').addEventListener('click', function () {
        wzCloseConfirm(false);
    });
    document.getElementById('confirmOk').addEventListener('click', function () {
        wzCloseConfirm(true);
    });
    document.getElementById('confirmClose').addEventListener('click', function () {
        wzCloseConfirm(false);
    });
    modal.addEventListener('click', function (event) {
        if (event.target === modal) {
            wzCloseConfirm(false);
        }
    });
}

function wzCloseConfirm(result) {
    var modal = document.getElementById('confirmModal');
    if (modal) {
        modal.hidden = true;
    }
    if (WZ_CONFIRM_RESOLVE) {
        var resolve = WZ_CONFIRM_RESOLVE;
        WZ_CONFIRM_RESOLVE = null;
        resolve(result);
    }
}

function wzAskConfirm(text) {
    return new Promise(function (resolve) {
        WZ_CONFIRM_RESOLVE = resolve;
        var modal = document.getElementById('confirmModal');
        document.getElementById('confirmText').textContent = text;
        modal.hidden = false;
        document.getElementById('confirmOk').focus();
    });
}

async function wzSubmitRuntime() {
    var button = document.getElementById('configSubmit');
    // 点击应用即视为要求重新连接,无论是否有实际改动都写入标记,回面板后自动触发一次重连并显示过渡态。
    try {
        sessionStorage.setItem('trmdConfigApplied', '1');
    } catch (e) {
        // 会话存储不可用时跳过标记,回面板后由看门狗周期重试兜底。
    }
    // 表单相对初始基准无变化时直接回面板,不落盘也不热应用,避免无改动写入。
    if (WZ_INITIAL_SNAPSHOT !== null && wzSnapshot() === WZ_INITIAL_SNAPSHOT) {
        WZ_SKIP_UNLOAD = true;
        window.location.replace('/#config_applied=1');
        return;
    }
    wzClearErrors();
    button.disabled = true;
    WZ_SUBMITTING = true;
    try {
        // 不启用看门狗主动踢人,只在提交时拉取后台当前配置做冲突比对,与修改配置弹窗一致。
        var liveRes = await fetch('/api/config/current', {cache: 'no-store'});
        if (liveRes.status === 401) {
            window.location.replace('/login');
            return;
        }
        var liveData = await liveRes.json();
        if (!liveRes.ok || !liveData || !liveData.config) {
            document.getElementById('configGlobal').textContent = _('Save failed. Please check your input and try again.');
            button.disabled = false;
            WZ_SUBMITTING = false;
            return;
        }
        WZ_RUNTIME_LIVE = wzConfigToValues(CONFIG_DATA, liveData.config);
        var curPayload = wzCollect();
        var conflictParts = wzRuntimeConflicts(curPayload);
        if (conflictParts.length) {
            var goon = await wzAskConfirm(
                _('Other changes were made to {fields}. Applying your changes will overwrite them. Continue?')
                    .replace('{fields}', conflictParts.join(_(', ')))
            );
            if (!goon) {
                // 取消时用后台最新配置回填表单并刷新基准,用户可直接基于最新值重填。
                wzFillForm(CONFIG_DATA, liveData.config);
                WZ_INITIAL_SNAPSHOT = wzSnapshot();
                WZ_RUNTIME_ORIGIN = wzConfigToValues(CONFIG_DATA, liveData.config);
                button.disabled = false;
                WZ_SUBMITTING = false;
                return;
            }
        }
        var res = await fetch('/api/config/save', {
            method: 'POST',
            cache: 'no-store',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(curPayload)
        });
        if (res.status === 401) {
            window.location.replace('/login');
            return;
        }
        var data = await res.json();
        if (!res.ok || !data.status) {
            wzShowErrors(data.errors || {});
            if (!(data.errors && Object.keys(data.errors).length)) {
                document.getElementById('configGlobal').textContent = data.e_code || _('Save failed. Please check your input and try again.');
            }
            button.disabled = false;
            WZ_SUBMITTING = false;
            return;
        }
        // 保存成功后直接回面板,一次点击完成,不再停留在本页切换为关闭按钮。
        WZ_INITIAL_SNAPSHOT = wzSnapshot();
        WZ_SKIP_UNLOAD = true;
        try {
            sessionStorage.setItem('trmdConfigApplied', '1');
        } catch (e) {
            // 会话存储不可用时跳过标记,回面板后由看门狗周期重试兜底。
        }
        window.location.replace('/#config_applied=1');
    } catch (e) {
        document.getElementById('configGlobal').textContent = _('Save failed. Please check your input and try again.');
        button.disabled = false;
        WZ_SUBMITTING = false;
    }
}

initBackgroundGradient();
loadI18n(function () {
    wzInit();
}, wzRefreshI18n);
