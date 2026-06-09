"""
LLM 分析模块
调用 OpenAI-compatible API（默认 DeepSeek）对采集数据进行结构化分析
"""
import json
import re
import urllib.request
import urllib.error
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import config


def _log(msg):
    """打印带时间戳的日志"""
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f'[{ts}] [LLM] {msg}')


class LlmAnalyzer:
    """LLM 分析器"""

    def __init__(self, api_key=None, base_url=None, model=None):
        self.api_key = api_key or config.LLM_API_KEY
        self.base_url = (base_url or config.LLM_BASE_URL).rstrip('/')
        self.model = model or config.LLM_MODEL
        self.timeout = config.REQUEST_TIMEOUT

    def _chat(self, system_prompt, user_prompt):
        """
        调用 OpenAI-compatible chat completions API（使用 http.client 避免 SSL 兼容问题）
        返回回复文本，失败返回 None
        """
        import http.client
        from urllib.parse import urlparse

        if not self.api_key:
            _log('未配置 LLM_API_KEY，跳过 LLM 调用')
            return None

        url = f'{self.base_url}/v1/chat/completions'
        parsed = urlparse(url)
        payload = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
            'temperature': 0.7,
            'max_tokens': 4096,
            'response_format': {'type': 'json_object'},
        }

        data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}',
        }

        try:
            conn = http.client.HTTPSConnection(parsed.hostname, timeout=self.timeout)
            conn.request('POST', parsed.path, body=data, headers=headers)
            resp = conn.getresponse()
            body = resp.read().decode('utf-8')
            conn.close()

            if resp.status != 200:
                _log(f'LLM HTTP 错误 {resp.status}: {body[:300]}')
                return None

            result = json.loads(body)
            content = result['choices'][0]['message']['content']
            return content
        except Exception as e:
            _log(f'LLM 请求异常: {e}')
            return None

    def _calc_base_score(self, item):
        """
        计算基础机会评分 (40-96)
        基于关键词匹配度和互动数据
        """
        score = 40

        # 关键词匹配度加分 (0-25)
        title = (item.get('title') or '').lower()
        hot_keywords = ['ai', 'chatgpt', 'gpt', 'agent', '智能体', '大模型',
                        'deepseek', 'claude', 'gemini', 'llm', 'copilot',
                        'ai编程', 'ai工具', 'cursor', 'midjourney', 'sora',
                        'agi', '多模态', 'rag', 'langchain', 'workflow']
        match_count = sum(1 for kw in hot_keywords if kw in title)
        score += min(25, match_count * 8)

        # 互动数据加分 (0-30)
        # 抖音
        digg = int(item.get('diggCount', 0) or 0)
        comment = int(item.get('commentCount', 0) or 0)
        share = int(item.get('shareCount', 0) or 0)
        play = int(item.get('playCount', 0) or 0)
        if digg > 10000:
            score += 15
        elif digg > 1000:
            score += 10
        elif digg > 100:
            score += 5
        if comment > 500:
            score += 8
        elif comment > 50:
            score += 4
        if share > 500:
            score += 7
        elif share > 50:
            score += 3

        # 小红书
        liked = int(item.get('likedCount', 0) or 0)
        collected = int(item.get('collectedCount', 0) or 0)
        if liked > 5000:
            score += 12
        elif liked > 500:
            score += 7
        elif liked > 50:
            score += 3
        if collected > 1000:
            score += 8
        elif collected > 100:
            score += 4

        # 公众号
        read_count = int(item.get('readCount', 0) or 0)
        if read_count > 100000:
            score += 15
        elif read_count > 10000:
            score += 10
        elif read_count > 1000:
            score += 5

        return min(96, score)

    def _build_data_summary(self, data):
        """将采集数据构建为给 LLM 的摘要文本"""
        lines = []

        # 抖音
        douyin = data.get('douyin', [])
        lines.append(f'## 抖音热门视频 ({len(douyin)} 条)')
        for i, item in enumerate(douyin, 1):
            lines.append(
                f'{i}. 标题: {item.get("title", "无标题")[:80]}'
                f' | 作者: {item.get("author", "")}'
                f' | 点赞: {item.get("diggCount", 0)}'
                f' | 评论: {item.get("commentCount", 0)}'
                f' | 分享: {item.get("shareCount", 0)}'
                f' | 播放: {item.get("playCount", 0)}'
            )

        # 小红书
        xhs = data.get('xiaohongshu', [])
        lines.append(f'\n## 小红书爆款笔记 ({len(xhs)} 条)')
        for i, item in enumerate(xhs, 1):
            lines.append(
                f'{i}. 标题: {item.get("title", "无标题")[:80]}'
                f' | 作者: {item.get("author", "")}'
                f' | 点赞: {item.get("likedCount", 0)}'
                f' | 评论: {item.get("commentCount", 0)}'
                f' | 收藏: {item.get("collectedCount", 0)}'
                f' | 关键词: {item.get("searchKeyword", "")}'
            )

        # 公众号
        wechat = data.get('wechat', [])
        lines.append(f'\n## 公众号热门文章 ({len(wechat)} 条)')
        for i, item in enumerate(wechat, 1):
            lines.append(
                f'{i}. 标题: {item.get("title", "无标题")[:80]}'
                f' | 公众号: {item.get("author", "")}'
                f' | 阅读: {item.get("readCount", 0)}'
                f' | 点赞: {item.get("likeCount", 0)}'
                f' | 关键词: {item.get("searchKeyword", "")}'
            )

        return '\n'.join(lines)

    def analyze(self, data):
        """
        分析采集数据，返回结构化分析结果
        如果 LLM 调用失败，用模板生成基础分析结果
        """
        _log('开始 LLM 分析')

        # 计算基础评分
        base_scores = {}
        for platform in ['douyin', 'xiaohongshu', 'wechat']:
            for item in data.get(platform, []):
                item_id = item.get('awemeId') or item.get('noteId') or item.get('url', '')
                if item_id:
                    base_scores[item_id] = self._calc_base_score(item)

        data_summary = self._build_data_summary(data)

        system_prompt = (
            '你是一个专业的 AI 领域内容分析师和趋势研究员。'
            '你需要分析来自抖音、小红书、公众号三个平台的 AI 相关热点数据，'
            '并返回严格的结构化 JSON 分析结果。'
        )

        scores_text = json.dumps(base_scores, ensure_ascii=False)
        user_prompt = f"""以下是今天采集到的 AI 相关热点数据：

{data_summary}

各条目的基础机会评分（仅供参考，你可以根据内容质量微调 ±10 分）：
{scores_text}

请返回以下 JSON 格式的分析结果：
{{
  "dailySummary": "今日 AI 热点整体概述，200-400字，包含趋势洞察和内容方向建议",
  "topPicks": [
    {{
      "platform": "来源平台",
      "title": "标题",
      "reason": "推荐理由",
      "opportunityScore": 85,
      "contentAngles": ["内容角度1", "内容角度2"],
      "riskNotes": "风险提示，没有则为空字符串"
    }}
  ],
  "platformInsights": {{
    "douyin": "抖音平台策略洞察，100-200字",
    "xiaohongshu": "小红书平台策略洞察，100-200字",
    "wechat": "公众号平台策略洞察，100-200字"
  }},
  "contentAngles": ["整体内容切入角度1", "整体内容切入角度2", "整体内容切入角度3"],
  "riskNotes": ["整体风险提醒1", "整体风险提醒2"]
}}

要求：
1. topPicks 选 5 条最有内容创作价值或商业机会的，跨平台选择
2. opportunityScore 范围 0-100，参考基础评分微调
3. contentAngles 每个条目给 2-3 个具体的内容切入角度
4. 所有分析用中文
5. 只返回 JSON，不要其他文字"""

        _log('发送请求到 LLM')
        response_text = self._chat(system_prompt, user_prompt)

        if response_text:
            try:
                # 尝试提取 JSON
                analysis = self._extract_json(response_text)
                if analysis:
                    _log('LLM 分析成功')
                    return analysis
                else:
                    _log('LLM 返回内容无法解析为 JSON，降级为模板分析')
            except Exception as e:
                _log(f'解析 LLM 返回结果失败: {e}，降级为模板分析')

        # 降级：用模板生成基础分析
        _log('使用模板生成基础分析结果')
        return self._fallback_analysis(data, base_scores)

    def _extract_json(self, text):
        """从 LLM 返回文本中提取 JSON"""
        # 先尝试直接解析
        text = text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 尝试提取 ```json ... ``` 块
        match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 尝试提取第一个 { ... } 块
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass

        return None

    def _fallback_analysis(self, data, base_scores):
        """当 LLM 不可用时，用模板生成基础分析结果"""
        douyin = data.get('douyin', [])
        xhs = data.get('xiaohongshu', [])
        wechat = data.get('wechat', [])
        total = len(douyin) + len(xhs) + len(wechat)

        daily_summary = (
            f'今日共采集到 {total} 条 AI 相关热点内容，'
            f'其中抖音 {len(douyin)} 条、小红书 {len(xhs)} 条、公众号 {len(wechat)} 条。'
        )
        if douyin:
            top_dy = max(douyin, key=lambda x: int(x.get('diggCount', 0) or 0))
            daily_summary += f' 抖音最热内容为「{top_dy.get("title", "")[:30]}」。'
        if xhs:
            top_xhs = max(xhs, key=lambda x: int(x.get('likedCount', 0) or 0))
            daily_summary += f' 小红书最热内容为「{top_xhs.get("title", "")[:30]}」。'
        if wechat:
            top_wx = max(wechat, key=lambda x: int(x.get('readCount', 0) or 0))
            daily_summary += f' 公众号最热内容为「{top_wx.get("title", "")[:30]}」。'

        # 跨平台精选推荐
        top_picks = []
        all_items = []
        for platform_items in [douyin, xhs, wechat]:
            for item in platform_items:
                item_id = item.get('awemeId') or item.get('noteId') or item.get('url', '')
                score = base_scores.get(item_id, 50)
                all_items.append((item, score))

        all_items.sort(key=lambda x: x[1], reverse=True)
        for item, score in all_items[:5]:
            top_picks.append({
                'platform': item.get('platform', ''),
                'title': item.get('title', ''),
                'reason': f'基础评分 {score} 分，互动数据表现较好',
                'opportunityScore': score,
                'contentAngles': ['深度解读该话题', '结合自身产品进行关联'],
                'riskNotes': '',
            })

        return {
            'dailySummary': daily_summary,
            'topPicks': top_picks,
            'platformInsights': {
                'douyin': f'今日抖音采集到 {len(douyin)} 条 AI 相关视频，建议关注高互动内容的选题方向和表达形式。' if douyin else '今日抖音未采集到数据。',
                'xiaohongshu': f'今日小红书采集到 {len(xhs)} 条 AI 相关笔记，建议关注高收藏内容的实用价值切入点。' if xhs else '今日小红书未采集到数据。',
                'wechat': f'今日公众号采集到 {len(wechat)} 条 AI 相关文章，建议关注高阅读量的深度分析类内容。' if wechat else '今日公众号未采集到数据。',
            },
            'contentAngles': [
                'AI 工具实测与教程类内容',
                '行业趋势解读与应用场景分析',
                'AI 对工作和生活效率的影响',
            ],
            'riskNotes': [
                '注意 AI 相关内容的合规性，避免夸大宣传',
                '关注平台对 AI 生成内容的标注要求',
            ],
        }
