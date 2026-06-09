"""
API 代理服务
供 Nginx 反向代理使用，将前端请求转发到红狐数据 API
自动添加 X-API-KEY 请求头，支持 CORS
"""
import json
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))
import config


def _log(msg):
    """打印带时间戳的日志"""
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f'[{ts}] [API] {msg}')


# CORS 头
CORS_HEADERS = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-Requested-With',
    'Access-Control-Max-Age': '86400',
}

# 红狐 API 基础地址
REDFOX_API_BASE = 'https://redfox.hk/story/api'


class ProxyHandler(BaseHTTPRequestHandler):
    """API 代理请求处理器"""

    def log_message(self, format, *args):
        """重写日志输出"""
        _log(f'{self.client_address[0]} - {format % args}')

    def _send_cors_headers(self):
        """发送 CORS 头"""
        for key, value in CORS_HEADERS.items():
            self.send_header(key, value)

    def _send_json_response(self, code, data):
        """发送 JSON 响应"""
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, code, message):
        """发送错误响应"""
        self._send_json_response(code, {'error': message})

    def do_OPTIONS(self):
        """处理 CORS 预检请求"""
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        """处理 GET 请求"""
        if self.path == '/health':
            self._send_json_response(200, {
                'status': 'ok',
                'service': 'ai-hot-radar-api-proxy',
            })
            return

        if self.path.startswith('/api/redfox/'):
            self._proxy_to_redfox('GET')
            return

        self._send_error(404, 'Not Found')

    def do_POST(self):
        """处理 POST 请求"""
        if self.path.startswith('/api/redfox/'):
            self._proxy_to_redfox('POST')
            return

        self._send_error(404, 'Not Found')

    def _proxy_to_redfox(self, method):
        """
        代理请求到红狐 API
        /api/redfox/* → https://redfox.hk/story/api/*
        """
        # 提取 API 路径
        # /api/redfox/douyinData/searchWork → douyinData/searchWork
        api_path = self.path[len('/api/redfox/'):]
        if not api_path:
            self._send_error(400, '缺少 API 路径')
            return

        target_url = f'{REDFOX_API_BASE}/{api_path}'

        # 检查 API Key
        if not config.REDFOX_API_KEY:
            self._send_error(500, '未配置 REDFOX_API_KEY')
            return

        try:
            # 读取请求体
            body = None
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 0:
                body = self.rfile.read(content_length)

            # 构建转发请求
            headers = {
                'Content-Type': self.headers.get('Content-Type', 'application/json'),
                'X-API-KEY': config.REDFOX_API_KEY,
            }

            req = urllib.request.Request(
                target_url,
                data=body,
                headers=headers,
                method=method,
            )

            # 发送请求
            with urllib.request.urlopen(req, timeout=config.REQUEST_TIMEOUT) as resp:
                resp_body = resp.read()
                resp_content_type = resp.headers.get('Content-Type', 'application/json')

                self.send_response(resp.status)
                self.send_header('Content-Type', resp_content_type)
                self.send_header('Content-Length', str(len(resp_body)))
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(resp_body)

        except urllib.error.HTTPError as e:
            resp_body = b''
            try:
                resp_body = e.read()
            except Exception:
                pass
            self.send_response(e.code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(resp_body)))
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(resp_body)

        except urllib.error.URLError as e:
            _log(f'代理请求网络错误: {e.reason}')
            self._send_error(502, f'上游服务不可达: {e.reason}')

        except Exception as e:
            _log(f'代理请求异常: {e}')
            self._send_error(500, f'代理请求失败: {str(e)}')


def run_server(host='0.0.0.0', port=5173):
    """启动 API 代理服务"""
    _log(f'AI 热点雷达 API 代理服务启动中...')
    _log(f'监听地址: http://{host}:{port}')
    _log(f'代理路由: /api/redfox/* → {REDFOX_API_BASE}/*')
    _log(f'健康检查: http://{host}:{port}/health')

    if not config.REDFOX_API_KEY:
        _log('警告: REDFOX_API_KEY 未配置，代理请求将返回 500')

    server = HTTPServer((host, port), ProxyHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        _log('收到中断信号，正在关闭服务...')
        server.server_close()
        _log('服务已关闭')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='AI 热点雷达 API 代理服务')
    parser.add_argument('--host', default='0.0.0.0', help='监听地址 (默认 0.0.0.0)')
    parser.add_argument('--port', type=int, default=5173, help='监听端口 (默认 5173)')
    args = parser.parse_args()
    run_server(host=args.host, port=args.port)
