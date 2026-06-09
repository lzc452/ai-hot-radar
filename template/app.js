/**
 * AI 热点雷达 - 前端逻辑
 * 主要功能：
 * 1. 页面加载时获取数据并渲染所有区域
 * 2. 实现 10 个 API 查询功能
 * 3. 数字格式化、日期格式化等工具函数
 */

// ============================================
// API 端点映射
// ============================================
var API_MAP = {
    searchArticle:  '/api/redfox/gzhData/searchArticle',
    searchAccount:  '/api/redfox/gzhData/searchUser',
    getArticleList: '/api/redfox/gzhData/queryWorkList',
    getArticleDetail: '/api/redfox/gzhData/queryArticleDetail',
    getAccountInfo: '/api/redfox/gzhData/queryUser',
    getWorkDetail:  '/api/redfox/gzhData/queryWork',
    douyinSearch:   '/api/redfox/dyData/searchArticle',
    douyinWork:     '/api/redfox/dyData/queryWork',
    douyinAccount:  '/api/redfox/dyData/queryUser',
    xhsSearch:      '/api/redfox/xhsUser/searchArticle',
    xhsAccount:     '/api/redfox/xhsUser/queryAccountDetail',
    xhsWork:        '/api/redfox/xhsUser/queryWorkDetail'
};

// API 查询参数名映射
var API_PARAM_MAP = {
    searchArticle:  'keyword',
    searchAccount:  'keyword',
    getArticleList: 'accountName',
    getArticleDetail: 'url',
    getAccountInfo: 'wxId',
    getWorkDetail:  'uuid',
    douyinWork:     'workId',
    douyinAccount:  'accountId',
    xhsAccount:     'accountId',
    xhsWork:        'workId'
};

// 平台名称映射
var PLATFORM_NAMES = {
    douyin: '抖音',
    xhs: '小红书',
    xiaohongshu: '小红书',
    gzh: '公众号',
    wechat: '公众号',
    weixin: '公众号'
};

// ============================================
// 工具函数
// ============================================

/**
 * 数字格式化：大数字用 "万" 显示
 * 例如：100001 → "10万+", 15000 → "1.5万", 999 → "999"
 */
function formatNumber(num) {
    if (num === null || num === undefined) return '--';
    num = Number(num);
    if (isNaN(num)) return '--';
    if (num >= 100000) {
        return '10万+';
    }
    if (num >= 10000) {
        return (num / 10000).toFixed(1).replace(/\.0$/, '') + '万';
    }
    return num.toLocaleString('zh-CN');
}

/**
 * 日期格式化
 */
function formatDate(dateStr) {
    if (!dateStr) {
        var now = new Date();
        return now.getFullYear() + '年' + (now.getMonth() + 1) + '月' + now.getDate() + '日';
    }
    var parts = dateStr.split('-');
    if (parts.length === 3) {
        return parts[0] + '年' + parseInt(parts[1]) + '月' + parseInt(parts[2]) + '日';
    }
    return dateStr;
}

/**
 * 获取今天的日期字符串 YYYY-MM-DD
 */
function getTodayStr() {
    var now = new Date();
    var y = now.getFullYear();
    var m = String(now.getMonth() + 1).padStart(2, '0');
    var d = String(now.getDate()).padStart(2, '0');
    return y + '-' + m + '-' + d;
}

/**
 * 获取星期几
 */
function getWeekDay(dateStr) {
    var days = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];
    var date = dateStr ? new Date(dateStr) : new Date();
    return days[date.getDay()];
}

/**
 * HTML 转义，防止 XSS
 */
function escapeHtml(str) {
    if (!str) return '';
    var div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
}

/**
 * 安全获取嵌套属性
 */
function safeGet(obj, path, defaultVal) {
    if (!obj) return defaultVal || null;
    var keys = path.split('.');
    var cur = obj;
    for (var i = 0; i < keys.length; i++) {
        if (cur === null || cur === undefined) return defaultVal || null;
        cur = cur[keys[i]];
    }
    return cur !== undefined && cur !== null ? cur : (defaultVal || null);
}

// ============================================
// 数据加载
// ============================================

/**
 * 尝试从内嵌 script 标签获取数据
 */
function getInlineData() {
    try {
        var el = document.getElementById('inlineData');
        if (!el) return null;
        var text = el.textContent.trim();
        if (!text || text === '__DATA_PLACEHOLDER__') return null;
        return JSON.parse(text);
    } catch (e) {
        return null;
    }
}

/**
 * 从 latest.json 获取数据（备选方案）
 */
function fetchLatestData() {
    return fetch('data/latest.json')
        .then(function (res) {
            if (!res.ok) throw new Error('HTTP ' + res.status);
            return res.json();
        });
}

/**
 * 加载数据的主流程
 */
function loadData() {
    // 优先使用内嵌数据
    var inlineData = getInlineData();
    if (inlineData) {
        renderAll(inlineData);
        return;
    }
    // 否则从 latest.json 加载
    fetchLatestData()
        .then(function (data) {
            renderAll(data);
        })
        .catch(function (err) {
            console.error('数据加载失败:', err);
            renderError('数据加载失败，请刷新页面重试。错误信息: ' + err.message);
        });
}

/**
 * 渲染错误提示
 */
function renderError(msg) {
    var ids = ['dailySummary', 'recommendList', 'douyinList', 'xhsList', 'gzhList'];
    ids.forEach(function (id) {
        var el = document.getElementById(id);
        if (el) {
            el.innerHTML = '<div class="empty-placeholder">' + escapeHtml(msg) + '</div>';
        }
    });
}

// ============================================
// 渲染函数
// ============================================

/**
 * 渲染所有区域
 */
function renderAll(data) {
    renderDate(data);
    renderStatCards(data);
    renderDailySummary(data);
    renderRecommendations(data);
    renderDouyinList(data);
    renderXhsList(data);
    renderGzhList(data);
}

/**
 * 渲染顶部日期
 */
function renderDate(data) {
    var dateStr = safeGet(data, 'date') || getTodayStr();
    var el = document.getElementById('headerDate');
    if (el) {
        el.textContent = '📅 ' + formatDate(dateStr) + ' ' + getWeekDay(dateStr);
    }
}

/**
 * 渲染统计卡片
 */
function renderStatCards(data) {
    var summary = safeGet(data, 'summary') || {};

    // 兼容不同的字段名
    var douyinCount = safeGet(summary, 'douyinSampleCount')
        || safeGet(summary, 'douyinCount')
        || (Array.isArray(safeGet(data, 'douyinSamples')) ? data.douyinSamples.length : '--');

    var xhsCount = safeGet(summary, 'xhsInspirationCount')
        || safeGet(summary, 'xhsCount')
        || (Array.isArray(safeGet(data, 'xhsInspirations')) ? data.xhsInspirations.length : '--');

    var gzhCount = safeGet(summary, 'gzhHotArticleCount')
        || safeGet(summary, 'gzhCount')
        || (Array.isArray(safeGet(data, 'gzhHotArticles')) ? data.gzhHotArticles.length : '--');

    var agentCount = safeGet(summary, 'agentRecommendCount')
        || safeGet(summary, 'agentCount')
        || (Array.isArray(safeGet(data, 'agentRecommendations')) ? data.agentRecommendations.length : '--');

    setText('statDouyin', douyinCount);
    setText('statXhs', xhsCount);
    setText('statGzh', gzhCount);
    setText('statAgent', agentCount);
}

function setText(id, val) {
    var el = document.getElementById(id);
    if (el) el.textContent = val;
}

/**
 * 渲染每日摘要
 */
function renderDailySummary(data) {
    var el = document.getElementById('dailySummary');
    if (!el) return;

    var summaryText = safeGet(data, 'summary.dailySummary')
        || safeGet(data, 'dailySummary')
        || safeGet(data, 'summaryText');

    if (!summaryText) {
        el.innerHTML = '<p class="daily-summary__text">暂无今日摘要</p>';
        return;
    }
    el.innerHTML = '<p class="daily-summary__text">' + escapeHtml(summaryText) + '</p>';
}

/**
 * 获取评分样式类名
 */
function getScoreClass(score) {
    score = Number(score);
    if (isNaN(score)) return 'recommend-card__score--mid';
    if (score >= 70) return 'recommend-card__score--high';
    if (score >= 50) return 'recommend-card__score--mid';
    return 'recommend-card__score--low';
}

/**
 * 获取平台标签样式
 */
function getSourceClass(source) {
    if (!source) return '';
    source = source.toLowerCase();
    if (source.indexOf('douyin') !== -1 || source.indexOf('抖音') !== -1) return 'recommend-card__source--douyin';
    if (source.indexOf('xhs') !== -1 || source.indexOf('红书') !== -1) return 'recommend-card__source--xhs';
    if (source.indexOf('gzh') !== -1 || source.indexOf('公众号') !== -1 || source.indexOf('wechat') !== -1) return 'recommend-card__source--gzh';
    return '';
}

/**
 * 获取平台显示名称
 */
function getPlatformName(source) {
    if (!source) return '未知';
    source = source.toLowerCase();
    for (var key in PLATFORM_NAMES) {
        if (source.indexOf(key) !== -1) return PLATFORM_NAMES[key];
    }
    // 也检查中文名
    if (source.indexOf('抖音') !== -1) return '抖音';
    if (source.indexOf('红书') !== -1) return '小红书';
    if (source.indexOf('公众号') !== -1) return '公众号';
    return source;
}

/**
 * 渲染 Agent 精选推荐
 */
function renderRecommendations(data) {
    var el = document.getElementById('recommendList');
    if (!el) return;

    var list = safeGet(data, 'agentRecommendations') || [];
    if (!Array.isArray(list) || list.length === 0) {
        el.innerHTML = '<div class="empty-placeholder">暂无 Agent 推荐数据</div>';
        return;
    }

    var html = '';
    list.forEach(function (item) {
        var score = safeGet(item, 'opportunityScore', 0);
        var title = safeGet(item, 'title', '无标题');
        var source = safeGet(item, 'source') || safeGet(item, 'platform') || '';
        var angles = safeGet(item, 'contentAngles') || [];
        var risk = safeGet(item, 'riskNote') || safeGet(item, 'risk');
        var url = safeGet(item, 'originalUrl') || safeGet(item, 'url') || '';

        html += '<div class="recommend-card">';
        html += '  <div class="recommend-card__header">';
        html += '    <div class="recommend-card__score ' + getScoreClass(score) + '">' + Math.round(score) + '</div>';
        html += '    <div class="recommend-card__title-area">';
        html += '      <div class="recommend-card__title">' + escapeHtml(title) + '</div>';
        if (source) {
            html += '      <span class="recommend-card__source ' + getSourceClass(source) + '">' + escapeHtml(getPlatformName(source)) + '</span>';
        }
        html += '    </div>';
        html += '  </div>';

        if (Array.isArray(angles) && angles.length > 0) {
            html += '  <ul class="recommend-card__angles">';
            angles.forEach(function (angle) {
                html += '    <li>' + escapeHtml(angle) + '</li>';
            });
            html += '  </ul>';
        }

        if (risk) {
            html += '  <div class="recommend-card__risk">⚠️ ' + escapeHtml(risk) + '</div>';
        }

        if (url) {
            html += '  <a class="recommend-card__link" href="' + escapeHtml(url) + '" target="_blank" rel="noopener">🔗 查看原文</a>';
        }

        html += '</div>';
    });

    el.innerHTML = html;
}

/**
 * 渲染抖音样本列表
 */
function renderDouyinList(data) {
    var el = document.getElementById('douyinList');
    if (!el) return;

    var list = safeGet(data, 'douyinSamples') || [];
    if (!Array.isArray(list) || list.length === 0) {
        el.innerHTML = '<div class="empty-placeholder">暂无抖音数据</div>';
        return;
    }

    var html = '';
    list.forEach(function (item) {
        var cover = safeGet(item, 'coverUrl') || safeGet(item, 'cover') || '';
        var title = safeGet(item, 'title', '无标题');
        var author = safeGet(item, 'author') || safeGet(item, 'nickname') || '';
        var likes = safeGet(item, 'likeCount') || safeGet(item, 'likes') || 0;
        var comments = safeGet(item, 'commentCount') || safeGet(item, 'comments') || 0;
        var shares = safeGet(item, 'shareCount') || safeGet(item, 'shares') || 0;
        var collects = safeGet(item, 'collectCount') || safeGet(item, 'collects') || 0;

        html += '<div class="douyin-item">';
        if (cover) {
            html += '  <img class="douyin-item__cover" src="' + escapeHtml(cover) + '" alt="" loading="lazy" onerror="this.style.display=\'none\'">';
        }
        html += '  <div class="douyin-item__info">';
        html += '    <div class="douyin-item__title">' + escapeHtml(title) + '</div>';
        if (author) {
            html += '    <div class="douyin-item__author">@' + escapeHtml(author) + '</div>';
        }
        html += '    <div class="douyin-item__stats">';
        html += '      <span class="douyin-item__stat">❤️ ' + formatNumber(likes) + '</span>';
        html += '      <span class="douyin-item__stat">💬 ' + formatNumber(comments) + '</span>';
        html += '      <span class="douyin-item__stat">🔄 ' + formatNumber(shares) + '</span>';
        html += '      <span class="douyin-item__stat">⭐ ' + formatNumber(collects) + '</span>';
        html += '    </div>';
        html += '  </div>';
        html += '</div>';
    });

    el.innerHTML = html;
}

/**
 * 渲染小红书灵感列表
 */
function renderXhsList(data) {
    var el = document.getElementById('xhsList');
    if (!el) return;

    var list = safeGet(data, 'xhsInspirations') || [];
    if (!Array.isArray(list) || list.length === 0) {
        el.innerHTML = '<div class="empty-placeholder">暂无小红书数据</div>';
        return;
    }

    var html = '';
    list.forEach(function (item) {
        var title = safeGet(item, 'title', '无标题');
        var author = safeGet(item, 'author') || safeGet(item, 'nickname') || '';
        var likes = safeGet(item, 'likeCount') || safeGet(item, 'likes') || 0;
        var comments = safeGet(item, 'commentCount') || safeGet(item, 'comments') || 0;
        var collects = safeGet(item, 'collectCount') || safeGet(item, 'collects') || 0;

        html += '<div class="xhs-item">';
        html += '  <div class="xhs-item__title">' + escapeHtml(title) + '</div>';
        if (author) {
            html += '  <div class="xhs-item__author">@' + escapeHtml(author) + '</div>';
        }
        html += '  <div class="xhs-item__stats">';
        html += '    <span class="xhs-item__stat">❤️ ' + formatNumber(likes) + '</span>';
        html += '    <span class="xhs-item__stat">💬 ' + formatNumber(comments) + '</span>';
        html += '    <span class="xhs-item__stat">⭐ ' + formatNumber(collects) + '</span>';
        html += '  </div>';
        html += '</div>';
    });

    el.innerHTML = html;
}

/**
 * 渲染公众号爆文列表
 */
function renderGzhList(data) {
    var el = document.getElementById('gzhList');
    if (!el) return;

    var list = safeGet(data, 'gzhHotArticles') || [];
    if (!Array.isArray(list) || list.length === 0) {
        el.innerHTML = '<div class="empty-placeholder">暂无公众号数据</div>';
        return;
    }

    var html = '';
    list.forEach(function (item) {
        var title = safeGet(item, 'title', '无标题');
        var author = safeGet(item, 'accountName') || safeGet(item, 'author') || '';
        var reads = safeGet(item, 'readCount') || safeGet(item, 'reads') || 0;
        var likes = safeGet(item, 'likeCount') || safeGet(item, 'likes') || 0;
        var wow = safeGet(item, 'wowCount') || safeGet(item, 'wows') || 0;
        var comments = safeGet(item, 'commentCount') || safeGet(item, 'comments') || 0;
        var shares = safeGet(item, 'shareCount') || safeGet(item, 'shares') || 0;

        html += '<div class="gzh-item">';
        html += '  <div class="gzh-item__title">' + escapeHtml(title) + '</div>';
        if (author) {
            html += '  <div class="gzh-item__author">' + escapeHtml(author) + '</div>';
        }
        html += '  <div class="gzh-item__stats">';
        html += '    <span class="gzh-item__stat">👁️ ' + formatNumber(reads) + '</span>';
        html += '    <span class="gzh-item__stat">👍 ' + formatNumber(likes) + '</span>';
        html += '    <span class="gzh-item__stat">👀 ' + formatNumber(wow) + '</span>';
        html += '    <span class="gzh-item__stat">💬 ' + formatNumber(comments) + '</span>';
        html += '    <span class="gzh-item__stat">🔄 ' + formatNumber(shares) + '</span>';
        html += '  </div>';
        html += '</div>';
    });

    el.innerHTML = html;
}

// ============================================
// API 查询功能
// ============================================

/**
 * 执行查询
 * @param {string} queryType - 查询类型，对应 API_MAP 中的键
 */
function doQuery(queryType) {
    var inputEl = document.getElementById('q_' + queryType);
    var resultEl = document.getElementById('r_' + queryType);
    if (!inputEl || !resultEl) return;

    var value = inputEl.value.trim();
    if (!value) {
        showQueryResult(resultEl, '<div class="query-error">请输入查询内容</div>');
        return;
    }

    var apiUrl = API_MAP[queryType];
    var paramName = API_PARAM_MAP[queryType];
    if (!apiUrl || !paramName) {
        showQueryResult(resultEl, '<div class="query-error">未知的查询类型</div>');
        return;
    }

    // 显示加载状态
    showQueryResult(resultEl, '<div class="query-loading">⏳ 查询中...</div>');

    // 构建请求参数
    var params = {};
    params[paramName] = value;

    // 构建 URL
    var queryString = Object.keys(params).map(function (k) {
        return encodeURIComponent(k) + '=' + encodeURIComponent(params[k]);
    }).join('&');

    var fullUrl = apiUrl + '?' + queryString;

    fetch(fullUrl)
        .then(function (res) {
            if (!res.ok) throw new Error('HTTP ' + res.status);
            return res.json();
        })
        .then(function (data) {
            renderQueryResult(resultEl, data, queryType);
        })
        .catch(function (err) {
            showQueryResult(resultEl, '<div class="query-error">查询失败: ' + escapeHtml(err.message) + '</div>');
        });
}

/**
 * 显示查询结果
 */
function showQueryResult(el, html) {
    el.innerHTML = html;
    el.classList.add('is-visible');
}

/**
 * 渲染查询结果
 */
function renderQueryResult(el, data, queryType) {
    if (!data) {
        showQueryResult(el, '<div class="query-error">未获取到数据</div>');
        return;
    }

    // 检查是否有错误
    if (data.code && data.code !== 0 && data.code !== 200) {
        showQueryResult(el, '<div class="query-error">' + escapeHtml(data.msg || data.message || '查询返回错误') + '</div>');
        return;
    }

    var content = data.data || data.result || data;

    // 根据查询类型渲染不同结果
    var html = '<div class="query-result-box">';

    if (Array.isArray(content)) {
        if (content.length === 0) {
            html += '<p>未找到相关数据</p>';
        } else {
            html += renderResultArray(content, queryType);
        }
    } else if (typeof content === 'object' && content !== null) {
        html += renderResultObject(content, queryType);
    } else {
        html += '<pre>' + escapeHtml(JSON.stringify(data, null, 2)) + '</pre>';
    }

    html += '</div>';
    showQueryResult(el, html);
}

/**
 * 渲染数组类型的查询结果
 */
function renderResultArray(arr, queryType) {
    var html = '<p style="margin-bottom:10px;color:#666;">共找到 ' + arr.length + ' 条结果</p>';

    // 搜索文章/文章列表类查询
    if (queryType === 'searchArticle' || queryType === 'getArticleList') {
        html += '<table class="query-table">';
        html += '<thead><tr><th>标题</th><th>来源</th><th>阅读量</th></tr></thead>';
        html += '<tbody>';
        arr.forEach(function (item) {
            var title = safeGet(item, 'title') || safeGet(item, 'name') || '--';
            var source = safeGet(item, 'accountName') || safeGet(item, 'author') || safeGet(item, 'source') || '--';
            var reads = safeGet(item, 'readCount') || safeGet(item, 'reads') || '--';
            html += '<tr>';
            html += '<td>' + escapeHtml(title) + '</td>';
            html += '<td>' + escapeHtml(source) + '</td>';
            html += '<td>' + (reads === '--' ? '--' : formatNumber(reads)) + '</td>';
            html += '</tr>';
        });
        html += '</tbody></table>';
    }
    // 搜索公众号
    else if (queryType === 'searchAccount') {
        html += '<table class="query-table">';
        html += '<thead><tr><th>公众号名称</th><th>微信号</th><th>简介</th></tr></thead>';
        html += '<tbody>';
        arr.forEach(function (item) {
            var name = safeGet(item, 'name') || safeGet(item, 'accountName') || '--';
            var wxId = safeGet(item, 'wxId') || safeGet(item, 'wechatId') || '--';
            var intro = safeGet(item, 'introduction') || safeGet(item, 'description') || safeGet(item, 'intro') || '--';
            html += '<tr>';
            html += '<td>' + escapeHtml(name) + '</td>';
            html += '<td>' + escapeHtml(wxId) + '</td>';
            html += '<td>' + escapeHtml(intro) + '</td>';
            html += '</tr>';
        });
        html += '</tbody></table>';
    }
    // 通用数组渲染
    else {
        arr.forEach(function (item, idx) {
            html += '<div style="padding:8px 0;border-bottom:1px solid #eee;">';
            html += '<strong>#' + (idx + 1) + '</strong> ';
            if (typeof item === 'object') {
                var mainTitle = safeGet(item, 'title') || safeGet(item, 'name') || '';
                if (mainTitle) {
                    html += escapeHtml(mainTitle);
                } else {
                    html += '<pre>' + escapeHtml(JSON.stringify(item, null, 2)) + '</pre>';
                }
            } else {
                html += escapeHtml(String(item));
            }
            html += '</div>';
        });
    }

    return html;
}

/**
 * 渲染对象类型的查询结果
 */
function renderResultObject(obj, queryType) {
    var html = '';

    // 账号详情类查询
    if (queryType === 'getAccountInfo' || queryType === 'douyinAccount' || queryType === 'xhsAccount') {
        html += renderAccountDetail(obj, queryType);
    }
    // 作品/文章详情类查询
    else if (queryType === 'getArticleDetail' || queryType === 'getWorkDetail' || queryType === 'douyinWork' || queryType === 'xhsWork') {
        html += renderWorkDetail(obj, queryType);
    }
    // 通用对象渲染
    else {
        html += '<table class="query-table">';
        var keys = Object.keys(obj);
        keys.forEach(function (key) {
            var val = obj[key];
            if (typeof val === 'object' && val !== null) {
                val = JSON.stringify(val, null, 2);
            }
            html += '<tr><th style="width:120px;">' + escapeHtml(key) + '</th><td>' + escapeHtml(String(val)) + '</td></tr>';
        });
        html += '</table>';
    }

    return html;
}

/**
 * 渲染账号详情
 */
function renderAccountDetail(obj, queryType) {
    var html = '<table class="query-table">';

    // 通用字段
    var fields = [
        { key: 'name', label: '名称' },
        { key: 'nickname', label: '昵称' },
        { key: 'accountName', label: '账号名称' },
        { key: 'wxId', label: '微信号' },
        { key: 'wechatId', label: '微信号' },
        { key: 'introduction', label: '简介' },
        { key: 'description', label: '描述' },
        { key: 'followerCount', label: '粉丝数' },
        { key: 'fansCount', label: '粉丝数' },
        { key: 'followCount', label: '关注数' },
        { key: 'workCount', label: '作品数' },
        { key: 'articleCount', label: '文章数' },
        { key: 'likeCount', label: '获赞数' },
        { key: 'totalLikes', label: '总点赞' },
        { key: 'totalCollects', label: '总收藏' },
        { key: 'avatarUrl', label: '头像' },
        { key: 'profileUrl', label: '主页' }
    ];

    var rendered = {};
    fields.forEach(function (f) {
        var val = obj[f.key];
        if (val !== undefined && val !== null && val !== '' && !rendered[f.label]) {
            rendered[f.label] = true;
            if (f.key === 'avatarUrl' && val) {
                html += '<tr><th>' + f.label + '</th><td><img src="' + escapeHtml(val) + '" style="width:40px;height:40px;border-radius:50%;"></td></tr>';
            } else if (f.key === 'profileUrl' && val) {
                html += '<tr><th>' + f.label + '</th><td><a href="' + escapeHtml(val) + '" target="_blank">' + escapeHtml(val) + '</a></td></tr>';
            } else {
                var displayVal = typeof val === 'number' ? formatNumber(val) : escapeHtml(String(val));
                html += '<tr><th>' + f.label + '</th><td>' + displayVal + '</td></tr>';
            }
        }
    });

    // 渲染未在上述字段列表中的属性
    Object.keys(obj).forEach(function (key) {
        var val = obj[key];
        if (val === undefined || val === null || val === '') return;
        // 检查是否已经渲染过
        var alreadyRendered = fields.some(function (f) { return f.key === key; });
        if (alreadyRendered) return;

        if (typeof val === 'object') {
            val = JSON.stringify(val, null, 2);
        }
        html += '<tr><th>' + escapeHtml(key) + '</th><td>' + escapeHtml(String(val)) + '</td></tr>';
    });

    html += '</table>';
    return html;
}

/**
 * 渲染作品/文章详情
 */
function renderWorkDetail(obj, queryType) {
    var html = '<table class="query-table">';

    var fields = [
        { key: 'title', label: '标题' },
        { key: 'author', label: '作者' },
        { key: 'accountName', label: '来源' },
        { key: 'publishTime', label: '发布时间' },
        { key: 'readCount', label: '阅读量' },
        { key: 'likeCount', label: '点赞数' },
        { key: 'commentCount', label: '评论数' },
        { key: 'shareCount', label: '分享数' },
        { key: 'collectCount', label: '收藏数' },
        { key: 'wowCount', label: '在看数' },
        { key: 'url', label: '链接' },
        { key: 'coverUrl', label: '封面' },
        { key: 'content', label: '内容' },
        { key: 'digest', label: '摘要' }
    ];

    var rendered = {};
    fields.forEach(function (f) {
        var val = obj[f.key];
        if (val !== undefined && val !== null && val !== '' && !rendered[f.label]) {
            rendered[f.label] = true;
            if (f.key === 'url' && val) {
                html += '<tr><th>' + f.label + '</th><td><a href="' + escapeHtml(val) + '" target="_blank">' + escapeHtml(val) + '</a></td></tr>';
            } else if (f.key === 'coverUrl' && val) {
                html += '<tr><th>' + f.label + '</th><td><img src="' + escapeHtml(val) + '" style="max-width:200px;border-radius:4px;"></td></tr>';
            } else if (f.key === 'content' && val) {
                var shortContent = String(val).length > 500 ? String(val).substring(0, 500) + '...' : String(val);
                html += '<tr><th>' + f.label + '</th><td style="white-space:pre-wrap;">' + escapeHtml(shortContent) + '</td></tr>';
            } else {
                var displayVal = typeof val === 'number' ? formatNumber(val) : escapeHtml(String(val));
                html += '<tr><th>' + f.label + '</th><td>' + displayVal + '</td></tr>';
            }
        }
    });

    // 渲染未在上述字段列表中的属性
    Object.keys(obj).forEach(function (key) {
        var val = obj[key];
        if (val === undefined || val === null || val === '') return;
        var alreadyRendered = fields.some(function (f) { return f.key === key; });
        if (alreadyRendered) return;

        if (typeof val === 'object') {
            val = JSON.stringify(val, null, 2);
        }
        html += '<tr><th>' + escapeHtml(key) + '</th><td>' + escapeHtml(String(val)) + '</td></tr>';
    });

    html += '</table>';
    return html;
}

// ============================================
// 回车键触发查询
// ============================================
function bindEnterKeyEvents() {
    var inputs = document.querySelectorAll('.query-card__input');
    inputs.forEach(function (input) {
        input.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' || e.keyCode === 13) {
                var btn = input.parentElement.querySelector('.query-card__btn');
                if (btn) btn.click();
            }
        });
    });
}

// ============================================
// 页面初始化
// ============================================
document.addEventListener('DOMContentLoaded', function () {
    loadData();
    bindEnterKeyEvents();
});
