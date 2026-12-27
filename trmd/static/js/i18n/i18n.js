/* i18next 标准初始化(i18next + ChainedBackend + LocalStorageBackend + HttpBackend):
   缓存优先 + 过期更新 + 失败兜底(i18next 官方 cache-and-fallback 方案),
   缓存 key 按 <lng>-<ns> 自动隔离,换语言不串缓存。
   msgid 为英文整句,含点号/冒号,必须关闭 keySeparator/nsSeparator 以免被当嵌套路径。 */
var i18nReady = i18next.use(i18nextChainedBackend).init({
    lng: document.documentElement.getAttribute('data-i18n-lang') || 'en_US',
    fallbackLng: 'en_US',
    load: 'currentOnly',  // 只加载当前语言包,不派生 zh / 不请求 fallback 语言文件。
    ns: ['translation'],
    defaultNS: 'translation',
    keySeparator: false,
    nsSeparator: false,
    interpolation: {escapeValue: false},
    returnNull: false,
    returnEmptyString: false,
    backend: {
        backends: [i18nextLocalStorageBackend, i18nextHttpBackend],
        backendOptions: [
            {expirationTime: 7 * 24 * 60 * 60 * 1000},  // 缓存 7 天,过期后后台重新拉取。
            {loadPath: '/locales/{{lng}}/{{ns}}.json'}
        ]
    }
});

// 兼容既有 _() 调用:找不到译文时 i18next 回退 msgid 原文。
function _(msgid) {
    return i18next.t(msgid);
}

// 译文就绪(缓存命中或网络加载完成)后执行首次渲染;失败时仍回调,_() 回退 msgid。
function loadI18n(onReady, onUpdated) {
    i18nReady.then(function () {
        if (onReady) {
            onReady();
        }
    }).catch(function () {
        if (onReady) {
            onReady();
        }
    });
    if (onUpdated) {
        i18next.on('languageChanged', onUpdated);
    }
}
