# AI 热点雷达 (AI Hot Radar)

基于红狐数据 API + LLM 的 AI 热点聚合与分析平台，每天自动采集抖音、小红书、公众号三大平台的 AI 相关热点数据，结合大模型做结构化分析和机会评分。

## 功能特性

- **每日自动采集**: 通过 GitHub Actions 每天凌晨自动运行，采集三大平台 AI 相关热点
- **LLM 结构化分析**: 使用大模型对采集数据进行分析，生成每日摘要和机会评分
- **三平台数据面板**: 抖音热门视频、小红书爆款笔记、公众号 10w+ 爆文
- **Agent 精选推荐**: LLM 从三个平台数据中精选最值得关注的内容
- **在线 API 查询**: 内置 9 个红狐数据 API 在线查询卡片
- **静态站点部署**: 纯 HTML/CSS/JS 前端，无框架依赖

## 技术栈

| 组件 | 技术选型 | 说明 |
|------|---------|------|
| 数据采集 | Python 3.11+ | 标准库 urllib，无重度依赖 |
| LLM 分析 | OpenAI-compatible API | 默认 DeepSeek，可切换 |
| 前端 | 纯 HTML/CSS/JS | 无框架，单页面应用 |
| 站点生成 | Python 静态输出 | 数据嵌入 HTML，输出到 dist/ |
| 自动化 | GitHub Actions | 每天 00:30 定时执行 |
| 部署 | Nginx + systemd | 静态文件 + API 代理服务 |

## 快速开始

### 1. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的 API Key：

```
REDFOX_API_KEY=ak_your_redfox_api_key
LLM_API_KEY=sk_your_llm_api_key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

红狐数据 API Key 在 [redfox.hk](https://redfox.hk) 注册获取。

### 2. 运行每日采集

```bash
python run_daily_agent.py
```

执行后会在 `dist/` 目录下生成：
- `index.html` — 完整的报告页面
- `data/latest.json` — 最新数据
- `archive/YYYY-MM-DD.json` — 历史归档

### 3. 启动本地预览

```bash
# 启动 API 代理服务（支持在线查询功能）
python api_server.py --port 5173

# 或者直接用 Python 静态服务器预览页面
cd dist && python -m http.server 8080
```

### 4. 部署到服务器（可选）

#### Nginx 配置参考

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        root /home/www/aihot;
        try_files $uri $uri/ /index.html;
    }

    location ^~ /api/ {
        proxy_pass http://127.0.0.1:5173/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # 微信公众号封面图防盗链代理
    location ^~ /wechat-img/ {
        proxy_pass https://mmbiz.qpic.cn/;
        proxy_set_header Host mmbiz.qpic.cn;
        proxy_set_header Referer "https://mp.weixin.qq.com/";
    }
}
```

#### GitHub Actions 自动部署

在 GitHub 仓库 Settings → Secrets 中配置：

| Secret 名称 | 说明 |
|-------------|------|
| REDFOX_API_KEY | 红狐数据 API Key |
| LLM_API_KEY | LLM API Key |
| LLM_BASE_URL | LLM API 地址 |
| LLM_MODEL | 模型名称 |
| DEPLOY_HOST | 服务器地址（可选） |
| DEPLOY_USER | SSH 用户名（可选） |
| DEPLOY_SSH_KEY | SSH 私钥（可选） |

## 项目结构

```
AI-Hot-Radar/
├── run_daily_agent.py        # 主入口脚本
├── config.py                 # 配置管理
├── site_builder.py           # 站点生成
├── api_server.py             # API 代理服务
├── collectors/
│   ├── redfox_collector.py   # 红狐数据采集
│   ├── llm_analyzer.py       # LLM 结构化分析
│   └── validator.py          # 数据校验
├── skills/                   # Agent Skills
│   ├── douyin-search/
│   ├── wechat-10w-hot/
│   ├── xiaohongshu-weeklytop/
│   └── trending-hub/
├── template/                 # 前端模板
│   ├── index.html
│   ├── style.css
│   └── app.js
├── dist/                     # 输出目录（自动生成）
│   ├── index.html
│   ├── data/latest.json
│   └── archive/
├── .github/workflows/
│   └── daily-aihot.yml       # GitHub Actions
├── .env.example
├── requirements.txt
└── README.md
```

## 成本控制

- 红狐数据 API：每天约 15-20 次调用
- LLM：一次结构化分析，token 消耗约 2000-3000
- 服务器：静态文件，资源占用极低

## 数据来源

数据全部来自 [红狐数据](https://redfox.hk) 提供的 API，覆盖抖音、小红书、公众号等平台的内容数据。

## License

MIT
