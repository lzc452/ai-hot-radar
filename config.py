"""
配置管理模块
从环境变量或 .env 文件读取配置
"""
import os
from pathlib import Path


def _load_dotenv():
    """加载 .env 文件到环境变量"""
    env_path = Path(__file__).parent / '.env'
    if not env_path.exists():
        return
    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if '=' not in line:
                continue
            key, _, value = line.partition('=')
            key = key.strip()
            value = value.strip()
            # 去除引号
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            if key and key not in os.environ:
                os.environ[key] = value


# 启动时加载 .env
_load_dotenv()


# --- 红狐数据 API ---
REDFOX_API_KEY = os.environ.get('REDFOX_API_KEY', '')
REDFOX_BASE_URL = 'https://redfox.hk/story/api'

# --- LLM 配置 ---
LLM_API_KEY = os.environ.get('LLM_API_KEY', '')
LLM_BASE_URL = os.environ.get('LLM_BASE_URL', 'https://api.deepseek.com')
LLM_MODEL = os.environ.get('LLM_MODEL', 'deepseek-chat')

# --- 输出目录 ---
DIST_DIR = os.environ.get('DIST_DIR', str(Path(__file__).parent / 'dist'))

# --- 采集关键词配置 ---
KEYWORDS = {
    'douyin': ['AI'],
    'xiaohongshu': ['AI工具', 'AI编程', 'AI智能体', 'Agent', '大模型'],
    'wechat': ['AI工具', 'AI编程', 'AI智能体', 'Agent', '大模型'],
}

# --- 采集数量 ---
COLLECT_COUNT = 5

# --- 网络请求超时（秒） ---
REQUEST_TIMEOUT = 30

# --- API 调用延迟范围（秒） ---
API_DELAY_MIN = 0.15
API_DELAY_MAX = 0.25


def validate_config():
    """校验必填配置，返回 (ok, errors)"""
    errors = []
    if not REDFOX_API_KEY:
        errors.append('缺少 REDFOX_API_KEY 配置')
    if not LLM_API_KEY:
        errors.append('缺少 LLM_API_KEY 配置（LLM 分析将使用模板降级）')
    return (len(errors) == 0, errors)
