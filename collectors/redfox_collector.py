"""
红狐数据采集模块
通过红狐数据 API (redfox.hk) 采集抖音、小红书、公众号平台的 AI 相关热点数据
"""
import json
import time
import random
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
    print(f'[{ts}] [RedFox] {msg}')


def _delay():
    """API 调用之间的随机延迟，避免触发限流"""
    time.sleep(random.uniform(config.API_DELAY_MIN, config.API_DELAY_MAX))


class RedFoxCollector:
    """红狐数据采集器"""

    def __init__(self, api_key=None):
        self.api_key = api_key or config.REDFOX_API_KEY
        self.base_url = config.REDFOX_BASE_URL
        self.timeout = config.REQUEST_TIMEOUT

    def _request(self, endpoint, payload):
        """
        发送 POST + JSON 请求到红狐 API（使用 http.client 避免 urllib SSL 兼容问题）
        返回解析后的 JSON dict，失败返回 None
        """
        import http.client
        from urllib.parse import urlparse

        url = f'{self.base_url}/{endpoint}'
        parsed = urlparse(url)
        data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        headers = {
            'Content-Type': 'application/json',
            'X-API-KEY': self.api_key,
        }
        try:
            conn = http.client.HTTPSConnection(parsed.hostname, timeout=self.timeout)
            conn.request('POST', parsed.path, body=data, headers=headers)
            resp = conn.getresponse()
            body = resp.read().decode('utf-8')
            conn.close()

            if resp.status != 200:
                _log(f'HTTP 错误 {resp.status} {endpoint}: {body[:200]}')
                return None

            result = json.loads(body)
            return result
        except Exception as e:
            _log(f'请求异常 {endpoint}: {e}')
            return None

    def collect_douyin(self, keyword='AI', count=5):
        """
        采集抖音作品
        先搜索，再对前 count 条调 queryWork 补全详情
        返回 (items, error_msg)
        """
        _log(f'开始采集抖音，关键词: {keyword}，数量: {count}')
        items = []
        error_msg = None

        try:
            # 第一步：搜索
            search_result = self._request('dyData/searchArticle', {
                'keyword': keyword,
                'offset': 0,
                'count': count,
            })
            if not search_result:
                return [], '抖音搜索请求失败'

            # 提取搜索结果列表
            search_data = search_result.get('data') or {}
            work_list = search_data.get('list', []) or search_data.get('works', []) or []
            if not work_list and isinstance(search_data, list):
                work_list = search_data

            if not work_list:
                _log('抖音搜索结果为空')
                return [], None

            # 取前 count 条
            work_list = work_list[:count]
            _log(f'抖音搜索到 {len(work_list)} 条，开始补全详情')

            # 第二步：逐条补全详情
            for i, work in enumerate(work_list):
                _delay()
                # 获取作品标识
                aweme_id = (work.get('workId') or work.get('awemeId') or work.get('aweme_id')
                            or work.get('id') or work.get('awemeIdStr', ''))
                if not aweme_id:
                    continue

                detail_result = self._request('dyData/queryWork', {
                    'workId': str(aweme_id),
                })
                if detail_result:
                    detail_data = detail_result.get('data') or {}
                    # 合并搜索数据和详情数据
                    merged = {**work, **detail_data} if isinstance(detail_data, dict) else work
                    items.append(self._normalize_douyin(merged))
                else:
                    # 详情获取失败，用搜索数据兜底
                    items.append(self._normalize_douyin(work))

                if i < len(work_list) - 1:
                    _delay()

            _log(f'抖音采集完成，共 {len(items)} 条')
        except Exception as e:
            error_msg = f'抖音采集异常: {e}'
            _log(error_msg)

        return items, error_msg

    def _normalize_douyin(self, raw):
        """标准化抖音数据字段"""
        return {
            'platform': 'douyin',
            'title': raw.get('desc') or raw.get('title') or '',
            'author': (raw.get('author', {}) or {}).get('nickname', '') or raw.get('authorName', ''),
            'authorId': (raw.get('author', {}) or {}).get('uid', '') or raw.get('authorId', ''),
            'awemeId': raw.get('awemeId') or raw.get('aweme_id') or raw.get('awemeIdStr', ''),
            'diggCount': raw.get('diggCount') or raw.get('digg_count') or 0,
            'commentCount': raw.get('commentCount') or raw.get('comment_count') or 0,
            'shareCount': raw.get('shareCount') or raw.get('share_count') or 0,
            'collectCount': raw.get('collectCount') or raw.get('collect_count') or 0,
            'playCount': raw.get('playCount') or raw.get('play_count') or 0,
            'createTime': raw.get('createTime') or raw.get('create_time') or 0,
            'url': raw.get('shareUrl') or raw.get('share_url') or raw.get('url') or '',
            'cover': raw.get('cover') or raw.get('video', {}).get('cover', '') if isinstance(raw.get('video'), dict) else raw.get('cover', ''),
            'duration': raw.get('duration') or raw.get('video', {}).get('duration', 0) if isinstance(raw.get('video'), dict) else raw.get('duration', 0),
            'raw': raw,
        }

    def collect_xiaohongshu(self, keywords=None, count=5):
        """
        采集小红书爆款笔记
        对每个关键词搜索，合并结果取 top count
        返回 (items, error_msg)
        """
        keywords = keywords or config.KEYWORDS.get('xiaohongshu', [])
        _log(f'开始采集小红书，关键词: {keywords}，数量: {count}')
        all_items = []
        error_msg = None

        try:
            for i, kw in enumerate(keywords):
                result = self._request('xhsUser/searchArticle', {
                    'keyword': kw,
                    'offset': 0,
                    'count': count,
                })
                if not result:
                    _log(f'小红书关键词 "{kw}" 搜索失败，跳过')
                    continue

                data = result.get('data') or {}
                note_list = data.get('list', []) or data.get('notes', []) or []
                if not note_list and isinstance(data, list):
                    note_list = data

                for note in note_list:
                    normalized = self._normalize_xiaohongshu(note)
                    normalized['searchKeyword'] = kw
                    all_items.append(normalized)

                if i < len(keywords) - 1:
                    _delay()

            # 去重（按 noteId）并按互动量排序
            all_items = self._deduplicate(all_items, key='noteId')
            all_items = self._sort_by_engagement(all_items)
            all_items = all_items[:count]

            _log(f'小红书采集完成，共 {len(all_items)} 条')
        except Exception as e:
            error_msg = f'小红书采集异常: {e}'
            _log(error_msg)

        return all_items, error_msg

    def _normalize_xiaohongshu(self, raw):
        """标准化小红书数据字段"""
        interact = raw.get('interactInfo', {}) or {}
        return {
            'platform': 'xiaohongshu',
            'title': raw.get('displayTitle') or raw.get('title') or raw.get('desc', ''),
            'noteId': raw.get('noteId') or raw.get('id', ''),
            'author': (raw.get('user', {}) or {}).get('nickname', '') or raw.get('nickname', ''),
            'authorId': (raw.get('user', {}) or {}).get('userId', '') or raw.get('userId', ''),
            'likedCount': int(interact.get('likedCount', '0').replace('万', '0000') if isinstance(interact.get('likedCount'), str) else (interact.get('likedCount') or raw.get('likedCount') or 0)),
            'commentCount': int(interact.get('commentCount', '0') if isinstance(interact.get('commentCount'), str) else (interact.get('commentCount') or raw.get('commentCount') or 0)),
            'sharedCount': int(interact.get('sharedCount', '0') if isinstance(interact.get('sharedCount'), str) else (interact.get('sharedCount') or raw.get('sharedCount') or 0)),
            'collectedCount': int(interact.get('collectedCount', '0') if isinstance(interact.get('collectedCount'), str) else (interact.get('collectedCount') or raw.get('collectedCount') or 0)),
            'type': raw.get('type', ''),
            'url': raw.get('url') or f"https://www.xiaohongshu.com/explore/{raw.get('noteId', '')}",
            'cover': raw.get('cover', {}).get('url', '') if isinstance(raw.get('cover'), dict) else raw.get('cover', ''),
            'tagList': raw.get('tagList', []) or [],
            'raw': raw,
        }

    def collect_wechat(self, keywords=None, count=5):
        """
        采集公众号热门文章
        对每个关键词搜索，合并结果取 top count
        _4 表示按阅读数倒序
        返回 (items, error_msg)
        """
        keywords = keywords or config.KEYWORDS.get('wechat', [])
        _log(f'开始采集公众号，关键词: {keywords}，数量: {count}')
        all_items = []
        error_msg = None

        try:
            for i, kw in enumerate(keywords):
                result = self._request('gzhData/searchArticle', {
                    'keyword': kw,
                    'offset': 0,
                    'sortType': '_4',
                })
                if not result:
                    _log(f'公众号关键词 "{kw}" 搜索失败，跳过')
                    continue

                data = result.get('data') or {}
                article_list = data.get('list', []) or data.get('articles', []) or []
                if not article_list and isinstance(data, list):
                    article_list = data

                for article in article_list:
                    normalized = self._normalize_wechat(article)
                    normalized['searchKeyword'] = kw
                    all_items.append(normalized)

                if i < len(keywords) - 1:
                    _delay()

            # 去重（按 url 或 title）并按阅读量排序
            all_items = self._deduplicate(all_items, key='url')
            all_items = self._sort_by_readcount(all_items)
            all_items = all_items[:count]

            _log(f'公众号采集完成，共 {len(all_items)} 条')
        except Exception as e:
            error_msg = f'公众号采集异常: {e}'
            _log(error_msg)

        return all_items, error_msg

    def _normalize_wechat(self, raw):
        """标准化公众号数据字段"""
        return {
            'platform': 'wechat',
            'title': raw.get('title') or raw.get('msgTitle') or '',
            'author': raw.get('accountName') or raw.get('nickname') or (raw.get('account', {}) or {}).get('name', ''),
            'accountId': raw.get('accountId') or raw.get('fakeid') or (raw.get('account', {}) or {}).get('fakeid', ''),
            'url': raw.get('url') or raw.get('contentUrl') or '',
            'readCount': raw.get('readCount') or raw.get('readNum') or 0,
            'likeCount': raw.get('likeCount') or raw.get('likeNum') or 0,
            'oldLikeCount': raw.get('oldLikeCount') or 0,
            'commentCount': raw.get('commentCount') or 0,
            'publishTime': raw.get('publishTime') or raw.get('createTime') or raw.get('datetime') or 0,
            'digest': raw.get('digest') or raw.get('summary') or '',
            'cover': raw.get('cover') or raw.get('coverUrl') or raw.get('thumbUrl') or '',
            'raw': raw,
        }

    def _deduplicate(self, items, key='id'):
        """根据指定字段去重"""
        seen = set()
        result = []
        for item in items:
            val = item.get(key, '')
            if not val or val not in seen:
                if val:
                    seen.add(val)
                result.append(item)
        return result

    def _sort_by_engagement(self, items):
        """按互动量（点赞+评论+分享+收藏）降序排序"""
        def score(item):
            return (
                int(item.get('likedCount', 0) or 0)
                + int(item.get('commentCount', 0) or 0)
                + int(item.get('sharedCount', 0) or 0)
                + int(item.get('collectedCount', 0) or 0)
            )
        return sorted(items, key=score, reverse=True)

    def _sort_by_readcount(self, items):
        """按阅读数降序排序"""
        def score(item):
            return int(item.get('readCount', 0) or 0)
        return sorted(items, key=score, reverse=True)

    def collect_all(self):
        """
        并行采集三个平台（此处使用线程池实现并行）
        返回 {douyin: [], xiaohongshu: [], wechat: [], errors: []}
        """
        import concurrent.futures

        result = {
            'douyin': [],
            'xiaohongshu': [],
            'wechat': [],
            'errors': [],
        }

        def _collect_douyin():
            return self.collect_douyin(
                keyword=config.KEYWORDS['douyin'][0],
                count=config.COLLECT_COUNT,
            )

        def _collect_xhs():
            return self.collect_xiaohongshu(
                keywords=config.KEYWORDS['xiaohongshu'],
                count=config.COLLECT_COUNT,
            )

        def _collect_wechat():
            return self.collect_wechat(
                keywords=config.KEYWORDS['wechat'],
                count=config.COLLECT_COUNT,
            )

        _log('开始并行采集三个平台')
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = {
                executor.submit(_collect_douyin): 'douyin',
                executor.submit(_collect_xhs): 'xiaohongshu',
                executor.submit(_collect_wechat): 'wechat',
            }

            for future in concurrent.futures.as_completed(futures):
                platform = futures[future]
                try:
                    items, err = future.result()
                    result[platform] = items
                    if err:
                        result['errors'].append({'platform': platform, 'error': err})
                    if not items:
                        _log(f'警告: {platform} 返回 0 条数据')
                except Exception as e:
                    err_msg = f'{platform} 采集线程异常: {e}'
                    _log(err_msg)
                    result['errors'].append({'platform': platform, 'error': err_msg})

        total = len(result['douyin']) + len(result['xiaohongshu']) + len(result['wechat'])
        _log(f'全部采集完成，共 {total} 条数据，{len(result["errors"])} 个错误')
        return result
