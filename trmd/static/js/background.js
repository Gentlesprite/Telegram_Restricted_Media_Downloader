/*
 * ===== 渐变背景实现 =====
 * 移植自 telegram-tt(web.telegram.org/a)的 util/gradientBackground.ts;
 * 该渐变算法改编自 http://useless.altervista.org/gradient.html(原脚本作者未知)。
 * 原始代码以 GNU GPL-3.0 授权,版权归相应原作者所有。
 * 移植并修改: Gentlesprite, 2026-09
 * 修改内容: 将原 React/TS 实现改写为原生 JS,并适配本项目 DOM 结构。
 * SPDX-License-Identifier: GPL-3.0-only
 */
/* ===== 渐变背景,逐行移植自官方 web.telegram.org/a(telegram-tt)的 util/gradientBackground.ts =====
   注意:官方 Web A 与 Web K(tweb)的渐变是两套实现,色点坐标、混色公式、颜色顺序都不同。 */
var BG_GRADIENT_SIZE = 100;  // 官方 useGradientBackground 的 CANVAS_SIZE = 100,靠 CSS 拉伸获得柔和观感。
var BG_GRADIENT_SPEED = 0.1;  // 官方 ANIMATION_SPEED:色点向目标点移动的每帧插值系数。
var BG_GRADIENT_EPSILON = 0.01;  // 官方 POSITION_EPSILON:色点与目标的距离小于该值视为到位。
var BG_GRADIENT_BLEND_POWER = 3;  // 官方 BLEND_POWER:按"与最近色点的距离差"加权的幂次。
var BG_GRADIENT_STEP = 2;  // 官方 KEY_POINT_STEP:每个颜色点每次前进 2 个索引。
var BG_GRADIENT_POINTS = [  // 官方 KEY_POINTS:8 个色点的归一化坐标。
    [0.265, 0.582],
    [0.176, 0.918],
    [0.415, 0.836],
    [0.644, 0.755],
    [0.735, 0.418],
    [0.824, 0.082],
    [0.585, 0.164],
    [0.356, 0.245]
];
var bgCanvas = null;
var bgCtx = null;
var bgHelperCanvas = null;  // 隐藏的小画布,先写入 ImageData 再拷贝到主画布,与官方两级结构一致。
var bgHelperCtx = null;
var bgColors = [];
var bgKeyShift = 0;
var bgCurrentPositions = [];
var bgTargetPositions = [];
var bgAnimating = false;
var bgLastProgress = -1;  // 上一轮的已完成任务总数,-1 表示尚未记录基数。
// 涂鸦遮罩烘焙相关:把 pattern.svg 光栅化后逐帧用 destination-in 烙进画布,取代 CSS mask-image,
// 从而消除 Chrome 对「带遮罩的 canvas 每帧重绘」的分块闪烁(Edge 不触发此 bug)。
var bgDoodleImg = null;     // 加载并补全尺寸的涂鸦原图。
var bgDoodlePattern = null; // 由遮罩瓦片画布生成的重复图案,用于在设备像素空间 1:1 平铺。
var bgDoodleLoader = null;  // 遮罩图加载器。
var bgDoodleDpr = 0;        // 当前瓦片所用像素密度,用于判断是否需要重建。
var bgDoodleTileW = 0;      // 遮罩瓦片宽(设备像素),对应官方 mask-size 的 26.875rem(430px)。
var bgDoodleTileH = 0;      // 遮罩瓦片高(设备像素),按原图宽高比推算。
var bgDoodleOffX = 0;       // 对应官方 mask-position:center 的平铺原点横向偏移(设备像素)。
var bgDoodleOffY = 0;       // 对应官方 mask-position:center 的平铺原点纵向偏移(设备像素)。
var BG_PATTERN_URL = 'img/pattern.svg';     // 官方涂鸦图案。
var BG_PATTERN_TILE = 430;                   // 官方 26.875rem(1rem=16px)对应的瓦片宽度(CSS px)。
var BG_PATTERN_ASPECT = 2960 / 1440;         // 遮罩原图 viewBox 宽高比,取不到固有尺寸时兜底。

function bgHexToRgb(hex) {  // 把 #rrggbb 颜色解析为 [r, g, b] 数组。
    var value = parseInt(hex.slice(1, 7), 16);
    return [(value >> 16) & 255, (value >> 8) & 255, value & 255];
}

function bgGetPositions(shift) {  // 官方 buildTargetPositions:取 keyPoints[(shift + i × 2) % 8] 的 4 个点。
    var result = [];
    for (var i = 0; i < 4; i++) {
        var point = BG_GRADIENT_POINTS[(shift + i * BG_GRADIENT_STEP) % BG_GRADIENT_POINTS.length];
        result.push([point[0], point[1]]);
    }
    return result;
}

var bgImageData = null;  // 复用的 ImageData:每帧新建会产生大量 GC 压力。

function bgGetGradientImageData() {  // 官方 drawStaticGradient:按与最近色点的距离差 3 次幂加权混合四色。
    // 优化点:复用 ImageData、取消每像素的数组分配、用乘法替代 Math.pow,视觉结果完全一致。
    if (!bgImageData) {
        bgImageData = bgHelperCtx.createImageData(BG_GRADIENT_SIZE, BG_GRADIENT_SIZE);
    }
    var pixels = bgImageData.data;
    var offset = 0;
    var size = BG_GRADIENT_SIZE;
    // 色点坐标与颜色提到循环外,避免每个像素重复读取数组。
    var px0 = bgCurrentPositions[0][0], py0 = bgCurrentPositions[0][1];
    var px1 = bgCurrentPositions[1][0], py1 = bgCurrentPositions[1][1];
    var px2 = bgCurrentPositions[2][0], py2 = bgCurrentPositions[2][1];
    var px3 = bgCurrentPositions[3][0], py3 = bgCurrentPositions[3][1];
    var c0r = bgColors[0][0], c0g = bgColors[0][1], c0b = bgColors[0][2];
    var c1r = bgColors[1][0], c1g = bgColors[1][1], c1b = bgColors[1][2];
    var c2r = bgColors[2][0], c2g = bgColors[2][1], c2b = bgColors[2][2];
    var c3r = bgColors[3][0], c3g = bgColors[3][1], c3b = bgColors[3][2];
    for (var y = 0; y < size; y++) {
        var yRatio = y / size;
        // 行方向的差值在外层算一次,内层复用。
        var ay = yRatio - py0, by = yRatio - py1, cy = yRatio - py2, dy = yRatio - py3;
        var ay2 = ay * ay, by2 = by * by, cy2 = cy * cy, dy2 = dy * dy;
        for (var x = 0; x < size; x++) {
            var xRatio = x / size;
            var ax = xRatio - px0, bx = xRatio - px1, cx = xRatio - px2, dx = xRatio - px3;
            var d0 = Math.sqrt(ax * ax + ay2);
            var d1 = Math.sqrt(bx * bx + by2);
            var d2 = Math.sqrt(cx * cx + cy2);
            var d3 = Math.sqrt(dx * dx + dy2);
            var min = d0;
            if (d1 < min) {
                min = d1;
            }
            if (d2 < min) {
                min = d2;
            }
            if (d3 < min) {
                min = d3;
            }
            // 权重 = (1 - (距离 - 最近距离)) 的 BG_GRADIENT_BLEND_POWER(3) 次幂;
            // 常数 3 用连乘代替 Math.pow,速度快一个量级。
            var k0 = 1 - (d0 - min), k1 = 1 - (d1 - min);
            var k2 = 1 - (d2 - min), k3 = 1 - (d3 - min);
            var w0 = k0 * k0 * k0, w1 = k1 * k1 * k1;
            var w2 = k2 * k2 * k2, w3 = k3 * k3 * k3;
            var total = w0 + w1 + w2 + w3;
            if (total < 0) {
                total = -total;
            }
            if (total === 0) {
                total = 1;
            }  // 避免除零(原实现会产出 NaN)。
            var n0 = w0 / total, n1 = w1 / total, n2 = w2 / total, n3 = w3 / total;
            pixels[offset++] = c0r * n0 + c1r * n1 + c2r * n2 + c3r * n3;
            pixels[offset++] = c0g * n0 + c1g * n1 + c2g * n2 + c3g * n3;
            pixels[offset++] = c0b * n0 + c1b * n1 + c2b * n2 + c3b * n3;
            pixels[offset++] = 255;
        }
    }
    return bgImageData;
}

function bgDrawImageData(id) {  // 先写入隐藏画布,再拉伸拷贝到设备分辨率主画布,随后用 destination-in 烘焙涂鸦。
    var viewW = bgCanvas.width || BG_GRADIENT_SIZE;
    var viewH = bgCanvas.height || BG_GRADIENT_SIZE;
    bgHelperCtx.putImageData(id, 0, 0);
    bgCtx.save();
    bgCtx.globalCompositeOperation = 'source-over';
    bgCtx.clearRect(0, 0, viewW, viewH);
    bgCtx.imageSmoothingEnabled = true;
    bgCtx.drawImage(bgHelperCanvas, 0, 0, BG_GRADIENT_SIZE, BG_GRADIENT_SIZE, 0, 0, viewW, viewH);
    if (bgDoodlePattern) {
        /* 用 destination-in 把涂鸦烘焙进画布像素,取代 CSS mask-image:遮罩不再由浏览器合成层处理,
           每帧只剩两次全屏绘制,Chrome 不再有逐帧重合成遮罩导致的分块闪烁。
           图案在设备像素空间 1:1 平铺,不缩放,清晰度与矢量遮罩一致。 */
        bgCtx.globalCompositeOperation = 'destination-in';
        bgCtx.setTransform(1, 0, 0, 1, 0, 0);
        bgCtx.translate(bgDoodleOffX, bgDoodleOffY);
        bgCtx.fillStyle = bgDoodlePattern;
        bgCtx.fillRect(-bgDoodleOffX, -bgDoodleOffY, viewW, viewH);
    }
    bgCtx.restore();
}

function bgDoodleAspect() {  // 遮罩原图宽高比:优先取固有尺寸,退化成默认 300×150 等异常时按 viewBox 兜底。
    var width = bgDoodleImg.naturalWidth;
    var height = bgDoodleImg.naturalHeight;
    if (width > 0 && height > 0) {
        var ratio = height / width;
        if (ratio > 1.2 && ratio < 3.0) {  // 合理涂鸦宽高比区间,排除浏览器默认 300×150 退化尺寸。
            return ratio;
        }
    }
    return BG_PATTERN_ASPECT;
}

function bgBuildDoodle() {  // 把遮罩原图按当前设备像素密度光栅化为瓦片画布,再生成重复图案。
    if (!bgDoodleImg || !bgCtx) {
        return;
    }
    var dpr = window.devicePixelRatio || 1;  // 不封顶:放大时浏览器 dpr 会升高,按真实值光栅化才 1:1 清晰。
    if (bgDoodlePattern && bgDoodleDpr === dpr) {
        return;  // 像素密度未变化无需重建,避免拖动窗口时反复光栅化 SVG。
    }
    bgDoodleDpr = dpr;
    var tileW = Math.max(1, Math.round(BG_PATTERN_TILE * dpr));
    var tileH = Math.max(1, Math.round(BG_PATTERN_TILE * bgDoodleAspect() * dpr));
    var tile = document.createElement('canvas');
    tile.width = tileW;
    tile.height = tileH;
    var tileCtx = tile.getContext('2d');
    // 瓦片宽高比与 viewBox 一致,SVG 矢量按目标尺寸清晰光栅化,不会出现发虚或留白。
    tileCtx.drawImage(bgDoodleImg, 0, 0, tileW, tileH);
    bgDoodlePattern = bgCtx.createPattern(tile, 'repeat');
}

function bgUpdateDoodleGeometry() {  // 依据瓦片宽高比与画布尺寸计算居中平铺偏移(设备像素)。
    if (!bgDoodleImg || !bgCanvas) {
        return;
    }
    var dpr = window.devicePixelRatio || 1;  // 不封顶:与瓦片光栅化、画布分辨率保持一致,放大才清晰。
    bgDoodleTileW = BG_PATTERN_TILE * dpr;
    bgDoodleTileH = bgDoodleTileW * bgDoodleAspect();
    bgDoodleOffX = ((bgCanvas.width - bgDoodleTileW) / 2) % bgDoodleTileW;
    bgDoodleOffY = ((bgCanvas.height - bgDoodleTileH) / 2) % bgDoodleTileH;
}

function bgResizeCanvas() {  // 按视口设备分辨率设定主画布,并同步遮罩平铺偏移与图案,随后立即重绘。
    if (!bgCanvas || !bgCtx) {
        return;
    }
    var dpr = window.devicePixelRatio || 1;  // 不封顶:画布按真实设备分辨率建立,放大时随 resize 重建且清晰。
    var width = Math.max(1, Math.round((bgCanvas.clientWidth || window.innerWidth || 1) * dpr));
    var height = Math.max(1, Math.round((bgCanvas.clientHeight || window.innerHeight || 1) * dpr));
    if (bgCanvas.width !== width || bgCanvas.height !== height) {
        bgCanvas.width = width;  // 重设宽高会清空画布并重置状态,需重建变换。
        bgCanvas.height = height;
    }
    bgUpdateDoodleGeometry();
    bgBuildDoodle();
    bgDrawImageData(bgGetGradientImageData());
}

function bgEnsureSvgSize(text) {  // 给无固有尺寸的 SVG 补上与 viewBox 一致的 width/height,避免被缩放模糊。
    return text.replace(/<svg([^>]*)>/i, function (match, attrs) {
        if (/\bwidth\s*=/.test(attrs) && /\bheight\s*=/.test(attrs)) {
            return match;
        }
        var box = attrs.match(/viewBox\s*=\s*["']\s*[\d.]+\s+[\d.]+\s+([\d.]+)\s+([\d.]+)/i);
        if (!box) {
            return match;
        }
        return '<svg' + attrs + ' width="' + box[1] + '" height="' + box[2] + '">';
    });
}

function bgLoadDoodle() {  // 异步加载涂鸦遮罩,就绪后烘焙进画布并显示背景,失败则退化为纯渐变。
    bgDoodleLoader = new Image();
    bgDoodleLoader.onload = function () {
        bgDoodleImg = bgDoodleLoader;
        bgUpdateDoodleGeometry();
        bgBuildDoodle();
        bgDrawImageData(bgGetGradientImageData());
        bgCanvas.classList.add('on');
        if (bgDoodleLoader.src.indexOf('blob:') === 0) {
            URL.revokeObjectURL(bgDoodleLoader.src);
        }
    };
    bgDoodleLoader.onerror = function () {  // 遮罩加载失败:退化为无涂鸦的纯渐变背景,至少不再闪。
        bgCanvas.classList.add('on');
    };
    // 直接加载无固有尺寸的 SVG 会让浏览器退化成 300×150 再放大,导致涂鸦模糊;
    // 故先取文本、补上与 viewBox 一致的 width/height 再生成 Blob URL,确保按目标尺寸清晰光栅化。
    if (typeof fetch === 'function') {
        fetch(BG_PATTERN_URL).then(function (response) {
            return response.text();
        }).then(function (text) {
            var blob = new Blob([bgEnsureSvgSize(text)], {type: 'image/svg+xml'});
            bgDoodleLoader.src = URL.createObjectURL(blob);
        }).catch(function () {
            bgDoodleLoader.src = BG_PATTERN_URL;  // 取文本失败则退回直接加载(可能发虚,仅兜底)。
        });
    } else {
        bgDoodleLoader.src = BG_PATTERN_URL;
    }
}

function bgStepPositions() {  // 官方 stepPositions:色点向目标点做 0.1 线性插值,到位后停止。
    var moving = false;
    for (var i = 0; i < 4; i++) {
        var current = bgCurrentPositions[i];
        var target = bgTargetPositions[i];
        if (Math.abs(current[0] - target[0]) > BG_GRADIENT_EPSILON
            || Math.abs(current[1] - target[1]) > BG_GRADIENT_EPSILON) {
            moving = true;
        }
        current[0] = current[0] * (1 - BG_GRADIENT_SPEED) + target[0] * BG_GRADIENT_SPEED;
        current[1] = current[1] * (1 - BG_GRADIENT_SPEED) + target[1] * BG_GRADIENT_SPEED;
    }
    return moving;
}

function bgAnimate() {  // 官方 animate:仅在色点移动期间逐帧重绘,静止后自动停止,开销几乎为零。
    var moving = bgStepPositions();
    bgDrawImageData(bgGetGradientImageData());
    if (moving) {
        requestAnimationFrame(bgAnimate);
    } else {
        bgAnimating = false;
    }
}

function bgAdvancePosition() {  // 官方 advancePosition:推进到下一个目标位并启动补间;官方在发送消息时调用。
    bgTargetPositions = bgGetPositions(bgKeyShift);
    bgKeyShift = (bgKeyShift + 1) % BG_GRADIENT_POINTS.length;
    if (!bgAnimating) {
        bgAnimating = true;
        requestAnimationFrame(bgAnimate);
    }
}

function initBackgroundGradient() {
    bgCanvas = document.getElementById('bgGradient');
    if (!bgCanvas || !bgCanvas.getContext) {
        return;
    }
    bgHelperCanvas = document.createElement('canvas');
    bgHelperCanvas.width = BG_GRADIENT_SIZE;
    bgHelperCanvas.height = BG_GRADIENT_SIZE;
    bgHelperCtx = bgHelperCanvas.getContext('2d', {alpha: false});
    var colors = (bgCanvas.getAttribute('data-colors') || '').split(',');
    for (var i = 0; i < colors.length; i++) {
        var color = colors[i].trim();
        if (/^#[0-9a-fA-F]{6}$/.test(color)) {
            bgColors.push(bgHexToRgb(color));
        }
    }
    if (!bgColors.length) {
        return;
    }
    // 官方初始布点为 keyPoints[0,2,4,6],首个目标与当前位置相同,因此加载后与官方静止状态一致。
    bgCurrentPositions = bgGetPositions(0);
    bgTargetPositions = bgGetPositions(0);
    bgKeyShift = 1;
    // 启用 alpha:涂鸦以外区域透明,露出页面底色,观感与原 CSS mask 一致。
    bgCtx = bgCanvas.getContext('2d', {alpha: true});
    bgResizeCanvas();  // 按设备分辨率建立主画布并完成首次绘制(此时尚无涂鸦,仅渐变)。
    window.addEventListener('resize', bgResizeCanvas);
    bgLoadDoodle();  // 遮罩就绪后再添加 on 类显示背景,避免未遮罩的全屏渐变闪现。
}
