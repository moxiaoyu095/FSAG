# LLM 财务分析器 — 中文使用手册

## 目录

1. [项目简介](#1-项目简介)
2. [系统架构](#2-系统架构)
3. [环境要求](#3-环境要求)
4. [快速开始](#4-快速开始)
5. [配置说明](#5-配置说明)
6. [功能模块](#6-功能模块)
7. [API 接口文档](#7-api-接口文档)
8. [前端使用指南](#8-前端使用指南)
9. [Docker 部署](#9-docker-部署)
10. [生产环境部署](#10-生产环境部署)
11. [常见问题](#11-常见问题)
12. [开发指南](#12-开发指南)

---

## 1. 项目简介

**LLM 财务分析器** 是一款基于多大语言模型（LLM）的财务报告智能分析 Web 应用。用户可上传或输入财务报告文本，系统将同时调用多个 LLM API（OpenAI GPT、Anthropic Claude、Google Gemini）对报告进行分析，并通过投票机制生成综合结论。

### 核心功能

| 功能 | 说明 |
|------|------|
| 财务报告输入 | 支持文本粘贴或文件上传，提交财务数据 |
| 多模型并发分析 | 同时调用 OpenAI、Anthropic、Gemini 进行分析 |
| 投票聚合机制 | 对多个模型的结论进行加权投票，生成最终报告 |
| 分析历史管理 | 保存并查阅历史分析记录 |
| 自定义提示词 | 支持配置专属分析提示模板 |

---

## 2. 系统架构

```
llm-financial-analyzer/
├── frontend/                  # 前端（React + TypeScript）
│   └── src/
│       ├── pages/             # 页面组件
│       │   ├── DashboardPage.tsx   # 仪表盘
│       │   ├── AnalysisPage.tsx    # 分析结果页
│       │   └── PromptPage.tsx      # 提示词配置页
│       ├── components/        # 公共组件
│       │   ├── analysis/      # 分析相关组件
│       │   ├── prompt/        # 提示词相关组件
│       │   ├── vote/          # 投票相关组件
│       │   └── common/        # 通用组件
│       ├── api/               # API 调用封装
│       ├── hooks/             # 自定义 React Hooks
│       ├── store/             # 状态管理
│       └── types/             # TypeScript 类型定义
│
├── backend/                   # 后端（Python + FastAPI）
│   ├── main.py                # 应用入口
│   ├── requirements.txt       # Python 依赖
│   ├── alembic.ini            # 数据库迁移配置
│   └── app/
│       ├── api/routes/        # API 路由
│       │   ├── analysis.py    # 分析接口
│       │   ├── auth.py        # 认证接口
│       │   ├── prompt.py      # 提示词接口
│       │   └── vote.py        # 投票接口
│       ├── llm/               # LLM 适配器
│       │   ├── adapters/
│       │   │   ├── openai_adapter.py
│       │   │   ├── anthropic_adapter.py
│       │   │   └── gemini_adapter.py
│       │   ├── aggregator.py  # 结果聚合器
│       │   └── prompt_builder.py
│       ├── services/          # 业务逻辑层
│       │   ├── analysis_service.py
│       │   ├── report_service.py
│       │   └── vote_service.py
│       ├── models/            # 数据模型
│       ├── core/              # 核心配置
│       └── db/                # 数据库连接
│
├── docker/                    # Docker 配置
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   └── nginx/nginx.conf
│
├── docker-compose.yml         # 开发环境编排
├── docker-compose.prod.yml    # 生产环境编排
└── .env.example               # 环境变量示例
```

**技术栈总览：**

- **前端：** React、TypeScript、Axios
- **后端：** Python、FastAPI、Alembic
- **数据库：** PostgreSQL 或 MongoDB
- **LLM 接入：** OpenAI GPT、Anthropic Claude、Google Gemini
- **容器化：** Docker、Docker Compose
- **反向代理：** Nginx

---

## 3. 环境要求

| 工具 | 最低版本 | 说明 |
|------|---------|------|
| Node.js | 18.x | 前端运行环境 |
| Python | 3.10+ | 后端运行环境 |
| Docker | 24.x | 容器化部署（可选） |
| Docker Compose | 2.x | 多容器编排（可选） |

**所需 API 密钥（至少配置一个）：**

- [OpenAI API Key](https://platform.openai.com/api-keys)
- [Anthropic API Key](https://console.anthropic.com/)
- [Google Gemini API Key](https://aistudio.google.com/app/apikey)

---

## 4. 快速开始

### 4.1 克隆项目

```bash
git clone <repository-url>
cd llm-financial-analyzer
```

### 4.2 配置环境变量

复制示例配置文件并填写您的 API 密钥：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填写必要的配置项（详见[第 5 节](#5-配置说明)）。

### 4.3 方式一：使用 Docker 启动（推荐）

```bash
# 构建并启动所有服务
docker compose up --build

# 后台运行
docker compose up -d --build
```

启动成功后访问：
- **前端：** http://localhost:3000
- **后端 API：** http://localhost:8000
- **API 文档：** http://localhost:8000/docs

### 4.4 方式二：本地手动启动

**启动后端：**

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt

# 执行数据库迁移
alembic upgrade head

# 启动开发服务器
uvicorn main:app --reload --port 8000
```

**启动前端（新开终端）：**

```bash
cd frontend
npm install
npm run dev
```

前端默认运行在 http://localhost:3000。

---

## 5. 配置说明

将 `.env.example` 复制为 `.env` 并按需填写以下字段：

```dotenv
# ─────────────────────────────────────────
# LLM API 密钥（至少配置一个）
# ─────────────────────────────────────────
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=AIza...

# ─────────────────────────────────────────
# 数据库连接
# ─────────────────────────────────────────
DATABASE_URL=postgresql://user:password@localhost:5432/finanalyzer
# 若使用 MongoDB：
# DATABASE_URL=mongodb://localhost:27017/finanalyzer

# ─────────────────────────────────────────
# 应用配置
# ─────────────────────────────────────────
SECRET_KEY=your-secret-key-here       # JWT 签名密钥，生产环境务必修改
BACKEND_PORT=8000
FRONTEND_PORT=3000

# ─────────────────────────────────────────
# 可选：模型参数
# ─────────────────────────────────────────
OPENAI_MODEL=gpt-4o
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
GEMINI_MODEL=gemini-1.5-pro
```

> **安全提示：** 请勿将含有真实密钥的 `.env` 文件提交至版本控制系统。`.env` 已包含在 `.gitignore` 中。

---

## 6. 功能模块

### 6.1 财务报告输入

用户可通过以下方式提交财务报告：

- **文本输入：** 直接在输入框中粘贴报告内容（财务报表、年报摘要、盈利公告等）
- **文件上传：** 上传 `.txt` 或 `.pdf` 格式报告（视后端支持情况而定）

**使用步骤：**

1. 打开应用，进入**仪表盘（Dashboard）**页面
2. 在报告输入区域粘贴财务文本
3. 选择需要调用的 LLM 模型（可多选）
4. 点击 **"开始分析"** 按钮

### 6.2 多模型并发分析

系统将同时向所有已启用的 LLM 模型发送分析请求，每个模型独立返回分析结论，包括：

- 盈利能力评估
- 流动性与偿债能力分析
- 增长趋势判断
- 风险因素识别
- 综合投资建议

### 6.3 投票聚合机制

在**分析结果（Analysis）**页面，系统将展示每个模型的独立结论。投票机制按以下逻辑工作：

1. 各模型对关键指标（如"看涨/中性/看跌"）分别表态
2. 系统按照置信度加权进行投票统计
3. 生成**综合结论**，标注多数意见及分歧点

用户也可手动对某个模型的结论进行投票，以便后续反馈学习。

### 6.4 提示词配置

进入**提示词（Prompt）**页面，可自定义发送给各 LLM 的分析提示模板，例如：

- 指定分析维度（仅关注现金流、专注债务结构等）
- 设置输出格式（结构化 JSON、自然语言段落等）
- 选择分析深度（概要 / 详细）

---

## 7. API 接口文档

后端启动后，可通过以下地址访问交互式 API 文档：

- **Swagger UI：** http://localhost:8000/docs
- **ReDoc：** http://localhost:8000/redoc

### 主要接口概览

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/analysis` | 提交财务报告并触发多模型分析 |
| `GET` | `/api/analysis/{id}` | 获取指定分析任务的结果 |
| `GET` | `/api/analysis` | 获取历史分析记录列表 |
| `POST` | `/api/vote` | 提交用户对分析结论的投票 |
| `GET` | `/api/vote/{analysis_id}` | 获取某次分析的投票汇总 |
| `GET` | `/api/prompt` | 获取当前提示词模板列表 |
| `POST` | `/api/prompt` | 创建新的提示词模板 |
| `PUT` | `/api/prompt/{id}` | 更新提示词模板 |
| `POST` | `/api/auth/register` | 用户注册 |
| `POST` | `/api/auth/login` | 用户登录，获取 JWT Token |

### 示例请求：提交分析

```bash
curl -X POST http://localhost:8000/api/analysis \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-token>" \
  -d '{
    "report_text": "公司2024年营收同比增长15%，净利润率为12%...",
    "models": ["openai", "anthropic", "gemini"],
    "prompt_template_id": null
  }'
```

**响应示例：**

```json
{
  "analysis_id": "a1b2c3d4",
  "status": "processing",
  "results": {
    "openai": { "summary": "...", "sentiment": "bullish", "confidence": 0.85 },
    "anthropic": { "summary": "...", "sentiment": "neutral", "confidence": 0.72 },
    "gemini": { "summary": "...", "sentiment": "bullish", "confidence": 0.78 }
  },
  "aggregated_conclusion": {
    "majority_sentiment": "bullish",
    "agreement_rate": 0.67,
    "final_summary": "..."
  }
}
```

---

## 8. 前端使用指南

### 8.1 页面导航

| 页面 | 路由 | 功能 |
|------|------|------|
| 仪表盘 | `/` | 提交报告、查看最近分析 |
| 分析详情 | `/analysis/:id` | 查看多模型分析结果与投票 |
| 提示词管理 | `/prompt` | 配置与管理分析提示模板 |

### 8.2 操作流程

```
输入财务报告文本
        │
        ▼
选择 LLM 模型（可勾选多个）
        │
        ▼
（可选）选择提示词模板
        │
        ▼
点击「开始分析」
        │
        ▼
等待各模型返回结果（实时进度展示）
        │
        ▼
查看各模型独立结论
        │
        ▼
查看聚合投票综合结论
        │
        ▼
（可选）手动投票 / 导出报告
```

### 8.3 导出分析结果

在分析详情页，支持将综合分析报告导出为：

- **PDF** — 适合存档或分享
- **JSON** — 适合程序化处理

---

## 9. Docker 部署

### 9.1 开发环境

```bash
# 启动（含热重载）
docker compose up --build

# 查看日志
docker compose logs -f

# 仅重启某个服务
docker compose restart backend

# 停止并清理
docker compose down
```

### 9.2 容器说明

| 服务名 | 镜像 | 说明 |
|--------|------|------|
| `frontend` | `docker/frontend.Dockerfile` | React 开发服务器，端口 3000 |
| `backend` | `docker/backend.Dockerfile` | FastAPI 后端，端口 8000 |
| `db` | `postgres:15` / `mongo` | 数据库服务 |
| `nginx` | `nginx:alpine` | 反向代理（生产环境） |

### 9.3 数据持久化

数据库数据通过 Docker Volume 持久化，即使容器重启也不会丢失数据：

```bash
# 查看 Volumes
docker volume ls

# 数据备份示例（PostgreSQL）
docker exec <db-container> pg_dump -U user finanalyzer > backup.sql
```

---

## 10. 生产环境部署

### 10.1 使用生产配置启动

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

生产配置包含：
- Nginx 反向代理与 SSL 终止
- 前端静态资源构建与缓存
- 后端 Gunicorn/Uvicorn 多进程模式
- 数据库连接池优化

### 10.2 部署至云服务

**推荐云平台：**

| 平台 | 适用场景 |
|------|---------|
| AWS ECS / EC2 | 大规模、高可用部署 |
| DigitalOcean Droplet | 中小规模、成本可控 |
| Heroku | 快速原型验证 |
| Railway / Render | 零配置简易部署 |

**基本步骤：**

1. 在云平台创建服务器实例（推荐 2 核 4GB 以上）
2. 安装 Docker 与 Docker Compose
3. 上传项目代码（或配置 CI/CD 流水线）
4. 配置生产环境 `.env` 文件
5. 注册并配置 SSL 证书（推荐使用 Let's Encrypt）
6. 启动生产容器

### 10.3 安全检查清单

在上线前请确认以下事项：

- [ ] `SECRET_KEY` 已替换为强随机字符串（至少 32 位）
- [ ] 所有 API 密钥已妥善保存，未提交至代码仓库
- [ ] 数据库密码已修改，未使用默认值
- [ ] Nginx 已配置 HTTPS（HTTP 自动跳转至 HTTPS）
- [ ] CORS 策略已限制为允许的域名
- [ ] 已关闭 API 的 Debug 模式（`DEBUG=false`）
- [ ] 已配置请求频率限制（Rate Limiting）

---

## 11. 常见问题

### Q1：启动后前端页面空白或报 404

**可能原因：** 前端未成功连接后端 API。

**解决方法：**

1. 确认后端服务已正常启动（访问 http://localhost:8000/docs 验证）
2. 检查前端 `.env` 或配置文件中的 `VITE_API_BASE_URL` 是否正确指向 `http://localhost:8000`
3. 确认浏览器控制台无 CORS 错误

---

### Q2：LLM API 调用失败，返回 401 或 403

**可能原因：** API 密钥未配置或已失效。

**解决方法：**

1. 检查 `.env` 文件中对应密钥是否填写正确
2. 登录对应平台控制台验证密钥状态及余额
3. 重启后端服务以重新加载环境变量：
   ```bash
   docker compose restart backend
   ```

---

### Q3：数据库迁移失败

**解决方法：**

```bash
# 进入后端容器（Docker 模式）
docker exec -it <backend-container> bash

# 重新执行迁移
alembic upgrade head

# 若迁移冲突，可回滚后重试
alembic downgrade -1
alembic upgrade head
```

---

### Q4：分析长时间无响应

**可能原因：** LLM API 响应较慢或请求超时。

**解决方法：**

1. 检查后端日志排查具体错误：
   ```bash
   docker compose logs backend -f
   ```
2. 适当增大后端超时配置（`REQUEST_TIMEOUT` 环境变量）
3. 减少同时调用的模型数量，分批次分析

---

### Q5：如何仅使用某一个 LLM？

在前端分析页面，取消勾选不需要的模型，仅保留一个即可。也可在后端 `.env` 中不配置某个模型的 API 密钥，系统将自动跳过该模型。

---

## 12. 开发指南

### 12.1 添加新的 LLM 适配器

在 `backend/app/llm/adapters/` 下新建适配器文件，继承 `base_adapter.py` 中的基类：

```python
# backend/app/llm/adapters/my_llm_adapter.py
from .base_adapter import BaseLLMAdapter

class MyLLMAdapter(BaseLLMAdapter):
    def analyze(self, report_text: str, prompt: str) -> dict:
        # 调用第三方 LLM API
        response = my_llm_client.generate(prompt + report_text)
        return {
            "summary": response.text,
            "sentiment": self._parse_sentiment(response.text),
            "confidence": response.confidence,
        }
```

然后在 `aggregator.py` 中注册新适配器即可。

### 12.2 运行测试

```bash
# 后端测试
cd backend
pytest tests/ -v

# 前端测试
cd frontend
npm run test
```

### 12.3 代码规范

- **Python：** 遵循 PEP 8，推荐使用 `ruff` 进行 Lint
- **TypeScript：** 遵循项目 ESLint 配置，运行 `npm run lint` 检查
- **提交信息：** 使用 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/) 规范

```bash
# 提交示例
git commit -m "feat(llm): 新增 Cohere 适配器"
git commit -m "fix(api): 修复分析接口超时问题"
git commit -m "docs: 更新中文使用手册"
```

---

## 许可证

本项目采用 MIT 许可证。详见项目根目录 `LICENSE` 文件。

---

*如有问题或建议，欢迎提交 Issue 或 Pull Request。*
