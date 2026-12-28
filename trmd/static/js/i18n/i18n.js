/* i18next 标准初始化(i18next + ChainedBackend + LocalStorageBackend + HttpBackend):
   缓存优先 + ETag 条件刷新 + 失败兜底(i18next 官方 cache-and-fallback + HTTP 条件缓存方案)。
   - cacheHitMode: 'refreshAndUpdateStore':localStorage 命中先渲染,同时后台走 HttpBackend
     按 ETag 条件请求验证;译文未变返回304,译文更新则回填缓存并更新 store(触发 loaded 事件)。
   - 后端 /locales/<lng>/<ns>.json 返回 Cache-Control: no-cache + ETag,保证每次重新验证。
   - 缓存 key 按 <lng>-<ns> 自动隔离,换语言不串缓存。
   - msgid 为英文整句,含点号/冒号,必须关闭 keySeparator/nsSeparator 以免被当嵌套路径。 */
// 遵循i18next官方languageChanged事件处理副作用:语言变化时同步HTML的lang属性。
i18next.on('languageChanged', function (lng) {
    document.documentElement.lang = String(lng).replace('_', '-');
});

var i18nReady = i18next.use(i18nextChainedBackend).init({
    initAsync: false,  // 同步初始化:缓存命中时首屏即有译文,消除快刷时闪英文原文(msgid)。
    lng: document.documentElement.getAttribute('data-i18n-lang') || 'en_US',
    fallbackLng: false,
    load: 'currentOnly',  // 只加载当前语言包,不派生 zh / 不请求 fallback 语言文件。
    ns: ['trmd'],
    defaultNS: 'trmd',
    keySeparator: false,
    nsSeparator: false,
    interpolation: {escapeValue: false},
    returnNull: false,
    returnEmptyString: false,
    backend: {
        backends: [i18nextLocalStorageBackend, i18nextHttpBackend],
        backendOptions: [
            {expirationTime: 7 * 24 * 60 * 60 * 1000},  // 缓存 7 天(仅作离线兜底,ETag 刷新不受此限制)。
            {loadPath: '/locales/{{lng}}/{{ns}}.json', requestOptions: {cache: 'no-cache'}}
        ],
        cacheHitMode: 'refreshAndUpdateStore',  // 缓存命中后后台按 ETag 刷新并更新 store/缓存。
        refreshExpirationTime: 0  // 每次加载都触发后台 ETag 验证,译文更新即时生效。
    }
});

// 兼容既有 _() 调用:找不到译文时 i18next 回退 msgid 原文。
function _(msgid) {
    return i18next.t(msgid);
}

// 当前语言译文快照,用于判断译文是否真的变化。
function i18nSnapshot() {
    return JSON.stringify(i18next.getResourceBundle(i18next.language, 'trmd') || {});
}

// 译文就绪(缓存命中或网络加载完成)后执行首次渲染;失败时仍回调,_() 回退 msgid。
function loadI18n(onReady, onUpdated) {
    var lastSnapshot = null;

    function ready() {
        // 首屏以当前 store 建立基线,再由 onReady 渲染。
        lastSnapshot = i18nSnapshot();
        if (onReady) {
            onReady();
        }
    }

    i18nReady.then(ready).catch(ready);
    if (onUpdated) {
        // cacheHitMode 后台按 ETag 刷新走 resourceStore.addResourceBundle,
        // 事件在 i18next.store 上(非 i18next 实例),触发时 store 已是新译文。
        // 对比快照:译文没变不重绘,变了才重绘;与 loaded 次数、fallback 配置无关。
        i18next.store.on('added', function () {
            var current = i18nSnapshot();
            if (current !== lastSnapshot) {
                lastSnapshot = current;
                onUpdated();
            }
        });
    }
}
