"""
站点生成模块
将采集数据和分析结果生成静态 HTML 报告页面
"""
import json
import shutil
from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))
import config


def _log(msg):
    """打印带时间戳的日志"""
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f'[{ts}] [SiteBuilder] {msg}')


class SiteBuilder:
    """站点生成器"""

    def __init__(self):
        self.project_dir = Path(__file__).parent
        self.template_dir = self.project_dir / 'template'
        self.template_file = self.template_dir / 'index.html'

    def build(self, data, analysis, output_dir=None):
        """
        生成站点文件
        data: 采集的原始数据 {douyin, xiaohongshu, wechat, errors}
        analysis: LLM 分析结果 {dailySummary, topPicks, platformInsights, contentAngles, riskNotes}
        output_dir: 输出目录，默认 config.DIST_DIR
        """
        output_dir = Path(output_dir or config.DIST_DIR)
        _log(f'开始生成站点，输出目录: {output_dir}')

        now = datetime.now()
        today_str = now.strftime('%Y-%m-%d')
        generated_at = now.strftime('%Y-%m-%dT%H:%M:%S')

        # 构建最终 JSON 数据
        json_data = {
            'date': today_str,
            'generatedAt': generated_at,
            'summary': {
                'douyinCount': len(data.get('douyin', [])),
                'xhsCount': len(data.get('xiaohongshu', [])),
                'wechatCount': len(data.get('wechat', [])),
                'agentPickCount': len(analysis.get('topPicks', [])),
            },
            'dailySummary': analysis.get('dailySummary', ''),
            'topPicks': analysis.get('topPicks', []),
            'platformData': {
                'douyin': self._clean_items(data.get('douyin', [])),
                'xiaohongshu': self._clean_items(data.get('xiaohongshu', [])),
                'wechat': self._clean_items(data.get('wechat', [])),
            },
            'platformInsights': analysis.get('platformInsights', {}),
            'contentAngles': analysis.get('contentAngles', []),
            'riskNotes': analysis.get('riskNotes', []),
            'errors': data.get('errors', []),
        }

        # 创建输出目录
        output_dir.mkdir(parents=True, exist_ok=True)
        data_dir = output_dir / 'data'
        data_dir.mkdir(exist_ok=True)
        archive_dir = output_dir / 'archive'
        archive_dir.mkdir(exist_ok=True)

        # 写入 latest.json
        latest_path = data_dir / 'latest.json'
        self._write_json(latest_path, json_data)
        _log(f'已写入 {latest_path}')

        # 归档到 archive/YYYY-MM-DD.json
        archive_path = archive_dir / f'{today_str}.json'
        self._write_json(archive_path, json_data)
        _log(f'已归档 {archive_path}')

        # 生成 HTML
        html_content = self._generate_html(json_data)
        html_path = output_dir / 'index.html'
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        _log(f'已生成 {html_path}')

        return json_data

    def _clean_items(self, items):
        """清理条目数据，移除 raw 字段以减小体积"""
        cleaned = []
        for item in items:
            clean_item = {k: v for k, v in item.items() if k != 'raw'}
            cleaned.append(clean_item)
        return cleaned

    def _write_json(self, path, data):
        """写入 JSON 文件"""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _generate_html(self, json_data):
        """
        生成 HTML 页面
        如果有模板文件则使用模板，否则生成默认页面
        """
        if self.template_file.exists():
            # 使用模板
            with open(self.template_file, 'r', encoding='utf-8') as f:
                template = f.read()
            # 替换数据占位符
            json_str = json.dumps(json_data, ensure_ascii=False)
            html = template.replace('{{DATA_JSON}}', json_str)
            html = html.replace('{{DATE}}', json_data.get('date', ''))
            html = html.replace('{{GENERATED_AT}}', json_data.get('generatedAt', ''))
            return html
        else:
            # 生成默认页面
            _log('未找到模板文件，使用默认 HTML 模板')
            return self._default_html(json_data)

    def _default_html(self, json_data):
        """默认 HTML 模板"""
        json_str = json.dumps(json_data, ensure_ascii=False, indent=2)
        date_str = json_data.get('date', '')
        summary = json_data.get('dailySummary', '')
        top_picks = json_data.get('topPicks', [])
        insights = json_data.get('platformInsights', {})
        counts = json_data.get('summary', {})
        angles = json_data.get('contentAngles', [])
        risks = json_data.get('riskNotes', [])
        platform_data = json_data.get('platformData', {})

        # 生成 topPicks HTML
        picks_html = ''
        for pick in top_picks:
            score = pick.get('opportunityScore', 0)
            score_color = '#10b981' if score >= 80 else '#f59e0b' if score >= 60 else '#6b7280'
            angles_list = pick.get('contentAngles', [])
            angles_html = ''.join(f'<span class="angle-tag">{a}</span>' for a in angles_list)
            risk = pick.get('riskNotes', '')
            risk_html = f'<div class="risk-note">⚠️ {risk}</div>' if risk else ''

            picks_html += f'''
            <div class="pick-card">
                <div class="pick-header">
                    <span class="platform-badge {pick.get("platform", "")}">{pick.get("platform", "")}</span>
                    <span class="score" style="background-color: {score_color}">{score}分</span>
                </div>
                <h3 class="pick-title">{pick.get("title", "")}</h3>
                <p class="pick-reason">{pick.get("reason", "")}</p>
                <div class="pick-angles">{angles_html}</div>
                {risk_html}
            </div>'''

        # 生成平台数据 HTML
        def render_platform_items(platform, items):
            if not items:
                return '<p class="empty-hint">暂无数据</p>'
            rows = ''
            for item in items:
                title = item.get('title', '无标题')[:60]
                author = item.get('author', '')
                metrics = ''
                if platform == 'douyin':
                    metrics = f"点赞 {item.get('diggCount', 0)} · 评论 {item.get('commentCount', 0)} · 播放 {item.get('playCount', 0)}"
                elif platform == 'xiaohongshu':
                    metrics = f"点赞 {item.get('likedCount', 0)} · 评论 {item.get('commentCount', 0)} · 收藏 {item.get('collectedCount', 0)}"
                elif platform == 'wechat':
                    metrics = f"阅读 {item.get('readCount', 0)} · 点赞 {item.get('likeCount', 0)}"
                rows += f'''
                <div class="data-item">
                    <div class="item-title">{title}</div>
                    <div class="item-meta">{author} · {metrics}</div>
                </div>'''
            return rows

        dy_items = render_platform_items('douyin', platform_data.get('douyin', []))
        xhs_items = render_platform_items('xiaohongshu', platform_data.get('xiaohongshu', []))
        wx_items = render_platform_items('wechat', platform_data.get('wechat', []))

        # 平台洞察
        insights_html = ''
        platform_names = {'douyin': '抖音', 'xiaohongshu': '小红书', 'wechat': '公众号'}
        for key, name in platform_names.items():
            text = insights.get(key, '')
            if text:
                insights_html += f'''
                <div class="insight-card">
                    <h3>{name}</h3>
                    <p>{text}</p>
                </div>'''

        # 内容角度
        angles_html = ''.join(f'<div class="angle-item">{a}</div>' for a in angles)

        # 风险提示
        risks_html = ''.join(f'<div class="risk-item">⚠️ {r}</div>' for r in risks)

        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI 热点雷达 - {date_str}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; background: #0f172a; color: #e2e8f0; line-height: 1.6; }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
        header {{ text-align: center; padding: 40px 0 30px; }}
        header h1 {{ font-size: 2.2em; background: linear-gradient(135deg, #60a5fa, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        header .date {{ color: #94a3b8; margin-top: 8px; font-size: 0.95em; }}
        .stats-bar {{ display: flex; gap: 16px; justify-content: center; margin: 20px 0 30px; flex-wrap: wrap; }}
        .stat {{ background: #1e293b; border-radius: 12px; padding: 16px 24px; text-align: center; min-width: 140px; }}
        .stat .num {{ font-size: 1.8em; font-weight: 700; color: #60a5fa; }}
        .stat .label {{ font-size: 0.85em; color: #94a3b8; margin-top: 4px; }}
        .section {{ margin-bottom: 36px; }}
        .section h2 {{ font-size: 1.4em; color: #f1f5f9; margin-bottom: 16px; padding-left: 12px; border-left: 4px solid #60a5fa; }}
        .summary-box {{ background: #1e293b; border-radius: 12px; padding: 24px; font-size: 1em; line-height: 1.8; color: #cbd5e1; }}
        .pick-card {{ background: #1e293b; border-radius: 12px; padding: 20px; margin-bottom: 16px; border: 1px solid #334155; transition: border-color 0.2s; }}
        .pick-card:hover {{ border-color: #60a5fa; }}
        .pick-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }}
        .platform-badge {{ font-size: 0.75em; padding: 3px 10px; border-radius: 20px; font-weight: 600; }}
        .platform-badge.douyin {{ background: #1e3a5f; color: #60a5fa; }}
        .platform-badge.xiaohongshu {{ background: #3b1f2b; color: #f472b6; }}
        .platform-badge.wechat {{ background: #1a3328; color: #4ade80; }}
        .score {{ font-size: 0.85em; padding: 3px 12px; border-radius: 20px; color: white; font-weight: 700; }}
        .pick-title {{ font-size: 1.1em; color: #f1f5f9; margin-bottom: 8px; }}
        .pick-reason {{ color: #94a3b8; font-size: 0.9em; margin-bottom: 10px; }}
        .pick-angles {{ display: flex; gap: 8px; flex-wrap: wrap; }}
        .angle-tag {{ background: #312e81; color: #a5b4fc; font-size: 0.8em; padding: 3px 10px; border-radius: 6px; }}
        .risk-note {{ margin-top: 10px; color: #fbbf24; font-size: 0.85em; }}
        .insights-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }}
        .insight-card {{ background: #1e293b; border-radius: 12px; padding: 20px; }}
        .insight-card h3 {{ color: #60a5fa; margin-bottom: 10px; }}
        .insight-card p {{ color: #94a3b8; font-size: 0.9em; }}
        .angles-list, .risks-list {{ display: flex; flex-direction: column; gap: 10px; }}
        .angle-item {{ background: #1e293b; border-radius: 8px; padding: 14px 20px; color: #cbd5e1; border-left: 3px solid #8b5cf6; }}
        .risk-item {{ background: #1e293b; border-radius: 8px; padding: 14px 20px; color: #fbbf24; }}
        .platform-tabs {{ display: flex; gap: 8px; margin-bottom: 16px; }}
        .tab-btn {{ background: #1e293b; border: 1px solid #334155; color: #94a3b8; padding: 8px 20px; border-radius: 8px; cursor: pointer; font-size: 0.9em; }}
        .tab-btn.active {{ background: #334155; color: #f1f5f9; border-color: #60a5fa; }}
        .tab-panel {{ display: none; }}
        .tab-panel.active {{ display: block; }}
        .data-item {{ background: #1e293b; border-radius: 8px; padding: 14px 18px; margin-bottom: 8px; }}
        .item-title {{ color: #e2e8f0; font-size: 0.95em; margin-bottom: 4px; }}
        .item-meta {{ color: #64748b; font-size: 0.8em; }}
        .empty-hint {{ color: #64748b; text-align: center; padding: 20px; }}
        footer {{ text-align: center; padding: 40px 0 20px; color: #475569; font-size: 0.85em; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🔍 AI 热点雷达</h1>
            <div class="date">{date_str} · 自动生成于 {json_data.get("generatedAt", "")}</div>
        </header>

        <div class="stats-bar">
            <div class="stat"><div class="num">{counts.get("douyinCount", 0)}</div><div class="label">抖音视频</div></div>
            <div class="stat"><div class="num">{counts.get("xhsCount", 0)}</div><div class="label">小红书笔记</div></div>
            <div class="stat"><div class="num">{counts.get("wechatCount", 0)}</div><div class="label">公众号文章</div></div>
            <div class="stat"><div class="num">{counts.get("agentPickCount", 0)}</div><div class="label">精选推荐</div></div>
        </div>

        <div class="section">
            <h2>📋 今日概述</h2>
            <div class="summary-box">{summary}</div>
        </div>

        <div class="section">
            <h2>⭐ 跨平台精选推荐</h2>
            {picks_html}
        </div>

        <div class="section">
            <h2>💡 平台策略洞察</h2>
            <div class="insights-grid">{insights_html}</div>
        </div>

        <div class="section">
            <h2>📊 平台数据明细</h2>
            <div class="platform-tabs">
                <div class="tab-btn active" onclick="switchTab('douyin')">抖音</div>
                <div class="tab-btn" onclick="switchTab('xiaohongshu')">小红书</div>
                <div class="tab-btn" onclick="switchTab('wechat')">公众号</div>
            </div>
            <div id="panel-douyin" class="tab-panel active">{dy_items}</div>
            <div id="panel-xiaohongshu" class="tab-panel">{xhs_items}</div>
            <div id="panel-wechat" class="tab-panel">{wx_items}</div>
        </div>

        <div class="section">
            <h2>🎯 内容切入角度</h2>
            <div class="angles-list">{angles_html}</div>
        </div>

        <div class="section">
            <h2>⚠️ 风险提醒</h2>
            <div class="risks-list">{risks_html}</div>
        </div>

        <footer>
            AI 热点雷达 · 数据仅供参考 · Powered by AI Hot Radar
        </footer>
    </div>

    <script>
        // 内嵌数据，供前端交互使用
        window.__RADAR_DATA__ = {json_str};

        function switchTab(name) {{
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById('panel-' + name).classList.add('active');
        }}
    </script>
</body>
</html>'''
