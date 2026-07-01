# 🤖 企业内部AI效率工具箱

多Agent/多工具集合平台，集成4大AI工具，开箱即用。

## ✨ 功能一览

| 工具 | 说明 |
|------|------|
| 📋 会议纪要整理 | 上传语音转文字 → AI提取待办事项、决策点、责任人 |
| 📧 邮件生成器 | 输入关键词（如"催供应商交货，语气严厉"）→ 生成专业邮件 |
| 🧹 数据清洗助手 | 上传CSV → 自动检测问题 → 生成清洗代码 → 执行后下载 |
| 💬 FAQ智能回复 | 粘贴客户问题 → 检索知识库 → 生成回复草稿 |

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────┐
│                   Streamlit 前端                  │
│  会议纪要 │ 邮件生成 │ 数据清洗 │ FAQ │ 统计 │ 设置  │
└──────────────────────┬──────────────────────────┘
                       │ REST API
┌──────────────────────┴──────────────────────────┐
│                   FastAPI 后端                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ JWT认证  │ │ LLM服务层 │ │  使用统计(SQLite) │ │
│  └──────────┘ └────┬─────┘ └──────────────────┘ │
│                    │                             │
│         ┌──────────┼──────────┐                  │
│         │          │          │                  │
│      OpenAI    Anthropic   自定义接口             │
└─────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 方式一：Docker 一键部署（推荐）

```bash
# 1. 复制环境变量
cp .env.example .env
# 2. 编辑 .env，填入你的 API Key
vim .env
# 3. 启动
cd docker && docker-compose up -d --build
# 4. 访问
# 前端: http://localhost:8501
# API:  http://localhost:8000/docs
```

### 方式二：本地开发

```bash
# 后端
cd backend
pip install -r requirements.txt
cp ../.env.example .env  # 编辑 .env
uvicorn app.main:app --reload --port 8000

# 前端（另一个终端）
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

## 📁 项目结构

```
ai-toolbox/
├── backend/
│   ├── app/
│   │   ├── api/           # API路由 (auth, tools, admin)
│   │   ├── core/          # 配置、数据库、安全
│   │   ├── models/        # SQLAlchemy模型
│   │   ├── services/      # LLM服务、Prompt加载器
│   │   ├── tools/         # 4个工具实现
│   │   ├── prompt_templates/  # Jinja2提示词模板
│   │   └── main.py        # FastAPI入口
│   └── requirements.txt
├── frontend/
│   ├── app.py             # Streamlit前端
│   └── requirements.txt
├── docker/
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── docker-compose.yml
├── .env.example
└── README.md
```

## 🔑 认证系统

- **JWT Token** 认证，支持注册/登录
- **用户级 API Key** 管理：每个用户可配置自己的 LLM API Key
- 默认管理员：`admin` / `admin123`（请在生产环境修改）

## 📊 使用统计

所有 LLM 调用自动记录到 SQLite：
- 调用次数、Token消耗、费用估算
- 按工具/用户/时间维度统计
- 管理员可在前端查看可视化报表

## 🎯 Prompt 模板系统

每个工具使用独立的 Jinja2 Markdown 模板（`prompt_templates/`），支持：
- 动态变量注入
- 不同场景自动调整语气
- 可自行修改模板以适应业务需求

## 🔧 支持的 LLM 提供商

| 提供商 | 模型示例 |
|--------|---------|
| OpenAI | gpt-4o, gpt-4o-mini, gpt-3.5-turbo |
| Anthropic | claude-3-5-sonnet, claude-3-haiku |
| 自定义 | 任何 OpenAI 兼容接口（国内中转等） |

## License

MIT
