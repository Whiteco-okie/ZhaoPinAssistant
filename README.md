# 🎙️ 直播招聘小助手

自动爬取智联招聘的直播行业岗位信息，通过 AI 对话的方式帮助筛选合适的职位。

> **目标用户**：找直播行业工作的人（主播、直播运营、带货主播等）
> **适用地区**：广东省（广州、深圳、珠海、佛山、东莞等地）

---

## 目录

- [快速开始](#快速开始)
- [使用指南](#使用指南)
- [项目架构](#项目架构)
- [API 接口文档](#api-接口文档)
- [数据库说明](#数据库说明)
- [爬虫模块](#爬虫模块)
- [AI 对话模块](#ai-对话模块)
- [前端说明](#前端说明)
- [开发指南](#开发指南)
- [常见问题](#常见问题)

---

## 快速开始

### 环境要求

- **Python 3.13+**（推荐 3.13 或 3.14）
- **macOS / Linux**（Windows 需自行调整）
- 一个 **API Key**（二选一，推荐国内大模型）：
  - [DeepSeek API Key](https://platform.deepseek.com/)（国内，便宜）
  - [Claude API Key](https://console.anthropic.com/)（国外，需科学上网）

### 第一步：获取项目

```bash
cd /Users/jabari/Documents/develop/ZhaoPinAssistant
```

### 第二步：配置 API Key

复制配置文件并填入你的 API Key：

```bash
cp .env.example .env
```

然后编辑 `.env` 文件：

**方式一：使用 DeepSeek（推荐，国内直连）**
```ini
LLM_PROVIDER=openai
LLM_API_KEY=sk-你的DeepSeekKey
LLM_MODEL=deepseek-chat
LLM_API_BASE=https://api.deepseek.com
```

**方式二：使用 Claude**
```ini
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-你的ClaudeKey
```

### 第三步：一键启动

```bash
bash start.sh
```

首次启动会自动完成：
1. 创建 Python 虚拟环境 `.venv`
2. 安装所有依赖包
3. 安装 Playwright 浏览器（用于爬虫）
4. 初始化 SQLite 数据库
5. 启动网页服务

启动后打开浏览器访问 **http://localhost:8000**

### 第四步：开始使用

1. 页面加载后，系统会自动爬取智联招聘的"直播"相关岗位
2. 等几秒钟到几分钟，右上角会显示岗位数量
3. 在聊天框输入需求，和 AI 对话筛选岗位

---

## 使用指南

### 聊天示例

你可以像这样和 AI 对话：

| 你问 | AI 会做什么 |
|------|-----------|
| "帮我在广州找直播主播的工作" | 搜索广州的"主播"岗位 |
| "深圳月薪1万以上的直播运营" | 搜索深圳"直播运营"，过滤月薪 ≥ 1 万 |
| "广州天河区有哪些带货主播的工作？" | 搜索广州天河区"带货主播" |
| "找大专学历、经验不限的直播岗位" | 搜索并筛选学历和经验条件 |
| "这个公司的详细介绍是什么？" | 查看岗位详情（需要先搜索出来） |

### 界面布局

```
┌──────────────────────────────────────────────────┐
│  侧边栏             │  主区域                      │
│  ┌──────────┐       │  ┌────────────────────┐     │
│  │ 对话列表  │       │  │  聊天消息区域       │     │
│  │          │       │  │                    │     │
│  │ 对话1     │       │  │  (AI 回复在这里)    │     │
│  │ 对话2     │       │  │                    │     │
│  │ 对话3     │       │  ├────────────────────┤     │
│  │          │       │  │  输入框  [发送]     │     │
│  ├──────────┤       │  └────────────────────┘     │
│  │ 岗位数量  │       │  ┌─── 右侧面板（搜索结果）─┐ │
│  │ [设置]   │       │  │  岗位卡片列表          │ │
│  └──────────┘       │  │  点击查看详情          │ │
│                     │  └──────────────────────┘ │
└──────────────────────────────────────────────────┘
```

- **左侧**：对话列表，点击切换对话，顶部按钮新建对话
- **中间**：聊天区，显示与 AI 的对话内容
- **右侧**：搜索结果面板，AI 搜索到岗位后会显示在这里
- **底部状态栏**：显示数据库中的岗位总数，⚙️ 按钮可设置 API Key

### 设置 API Key

点击左下角 ⚙️ 按钮，输入你的 API Key 保存即可。
也可以在 `.env` 文件中设置（优先级：浏览器设置 > LLM_API_KEY > ANTHROPIC_API_KEY）。

---

## 项目架构

```
ZhaoPinAssistant/
├── start.sh                     # 一键启动脚本
├── requirements.txt             # Python 依赖
├── .env                         # 环境配置（API Key 等）
├── .env.example                 # 配置模板
├── README.md
├── data/
│   └── zhaopin.db               # SQLite 数据库（自动生成）
│
└── app/
    ├── main.py                  # FastAPI 入口，路由挂载
    ├── config.py                # 配置加载（读取 .env）
    │
    ├── database/                # 数据库层
    │   ├── connection.py        # SQLite 连接管理（异步连接池）
    │   └── schema.py            # 建表语句（6 张表）
    │
    ├── models/
    │   └── models.py            # Pydantic 数据模型（API 序列化）
    │
    ├── routers/                 # API 路由
    │   ├── jobs.py              # 岗位搜索/详情/统计
    │   ├── chat.py              # 对话管理 + SSE 流式消息
    │   └── admin.py             # 爬虫管理
    │
    ├── services/                # 业务逻辑
    │   ├── job_service.py       # 岗位 CRUD + 搜索（SQL）
    │   ├── search_service.py    # Claude 工具调用 → SQL 查询
    │   ├── chat_service.py      # AI 对话核心逻辑 + Tool Use 循环
    │   └── llm_client.py        # LLM 多供应商适配层
    │
    ├── scraper/                 # 爬虫模块
    │   ├── base.py              # ScrapedJob 数据类 + 抽象基类
    │   ├── browser.py           # Playwright 浏览器管理
    │   ├── rate_limiter.py      # 请求频率控制
    │   ├── parsers.py           # 薪资/经验/学历解析
    │   ├── platform_zhaopin.py  # 智联招聘爬虫
    │   ├── platform_51job.py    # 前程无忧爬虫（已失效）
    │   └── scheduler.py         # 爬取调度器
    │
    └── static/                  # 前端单页应用
        ├── index.html           # 主页面
        ├── css/style.css        # 全部样式
        └── js/
            ├── app.js           # 应用初始化、设置弹窗
            ├── api.js           # 后端 API 调用封装
            ├── chat.js          # 聊天界面控制器
            └── jobs.js          # 岗位面板控制器
```

### 数据流

```
用户输入 → 前端 fetch SSE → chat.py 路由 → chat_service.process_message()
                                                      │
                                             ┌────────┴────────┐
                                             │  多轮循环（最多5轮）│
                                             └────────┬────────┘
                                                      │
                                              LLM API 调用（AnthropicClient / OpenAIClient）
                                                      │
                                              ┌───────┴───────┐
                                              │  有 tool_call  │  无 tool_call
                                              └───────┬───────┘  └──→ 流式返回文本
                                                      │
                                              search_service.search_jobs_tool()
                                                      │
                                              job_service.search_jobs() → SQLite
                                                      │
                                              ┌───────┴───────┐
                                              │ 结果喂回 LLM   │
                                              │ 生成自然语言    │
                                              └───────────────┘
```

---

## API 接口文档

所有接口前缀 `/api/v1`。

### 岗位相关

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/jobs` | 岗位列表（分页+多维度筛选） |
| `GET` | `/jobs/stats` | 统计数据（各城市/平台岗位数） |
| `GET` | `/jobs/{id}` | 岗位详情 |

**GET /jobs 查询参数：**
- `keyword` — 搜索关键词（模糊匹配标题和描述）
- `city` — 城市名（如"广州"）
- `district` — 区/县（如"天河区"）
- `salary_min` — 最低月薪
- `salary_max` — 最高月薪
- `education` — 学历要求（不限/大专/本科/硕士）
- `platform` — 平台（zhaopin/51job/boss/lagou）
- `page` — 页码（默认 1）
- `per_page` — 每页数量（默认 20，最大 100）

### 对话相关

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/chat/conversations` | 获取所有对话列表 |
| `POST` | `/chat/conversations` | 创建新对话 |
| `GET` | `/chat/conversations/{id}/messages` | 获取历史消息 |
| `POST` | `/chat/conversations/{id}/messages` | 发送消息（SSE 流式返回） |
| `DELETE` | `/chat/conversations/{id}` | 删除对话 |

**POST /chat/conversations/{id}/messages 请求体：**
```json
{"content": "帮我在广州找直播主播的工作"}
```

**SSE 响应格式（前端逐行解析 `data: ` 前缀）：**
```
data: {"token": "🤔 正在为你查找合适的岗位..."}

data: {"token": "好的姐姐，我帮你搜索了..."}

data: {"job_results": [{"id": 1, "title": "直播主播", ...}]}

data: {"token": "以下是找到的岗位..."}

data: {"done": true}
```

- `token` — AI 回复的文本片段
- `job_results` — 搜索结果（触发前端岗位面板显示）
- `done` — 流结束

### 管理员

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/admin/scrape/start` | 手动触发爬取 |
| `GET` | `/admin/scrape/status` | 查看爬取状态 |

**POST /admin/scrape/start 请求体：**
```json
{
  "platform": "zhaopin",
  "keyword": "直播",
  "max_pages": 5
}
```

---

## 数据库说明

使用 SQLite，文件在 `data/zhaopin.db`，共 6 张表。

### 表结构

#### companies（公司信息）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| name | TEXT | 公司名称（唯一） |
| industry | TEXT | 行业 |
| size | TEXT | 公司规模 |
| financing_stage | TEXT | 融资阶段 |
| description | TEXT | 公司描述 |

#### jobs（核心岗位表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| external_id | TEXT | 平台原始 ID（与 platform 联合唯一） |
| platform | TEXT | 来源平台 |
| title | TEXT | 职位名称 |
| company_id | INTEGER | 关联 companies 表 |
| salary_min/max | INTEGER | 最低/最高月薪（元） |
| salary_text | TEXT | 原始薪资文本 |
| city / district / address | TEXT | 地点 |
| experience_years_min | INTEGER | 最低经验年限 |
| experience_text | TEXT | 原始经验文本 |
| education | TEXT | 学历要求 |
| description | TEXT | 职位描述 |
| welfare_tags | TEXT | 福利标签（JSON 数组） |
| job_url | TEXT | 原始链接 |
| publish_date | TEXT | 发布日期 |
| is_active | INTEGER | 是否有效（1=有效） |

> 索引：`idx_jobs_search` 复合索引覆盖 city, salary, experience, education, is_active

#### chat_conversations（对话会话）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| title | TEXT | 对话标题 |
| created_at / updated_at | TIMESTAMP | 时间戳 |

#### chat_messages（聊天消息）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| conversation_id | INTEGER | 关联对话（级联删除） |
| role | TEXT | "user" 或 "assistant" |
| content | TEXT | 消息内容 |
| metadata | TEXT | 元数据（JSON） |

#### search_history（搜索历史）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| conversation_id | INTEGER | 关联对话 |
| query_text | TEXT | 查询文本 |
| structured_json | TEXT | 结构化参数 |
| result_count | INTEGER | 结果数量 |

#### scrape_runs（爬取记录）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| platform | TEXT | 平台 |
| start_time / end_time | TIMESTAMP | 起止时间 |
| status | TEXT | running / success / failed |
| jobs_found / jobs_inserted | INTEGER | 找到/新增数量 |
| error_message | TEXT | 错误信息 |

---

## 爬虫模块

### 当前状态

| 平台 | 状态 | 说明 |
|------|------|------|
| **智联招聘** (zhaopin) | ✅ 正常工作 | 通过 Playwright 提取页面内嵌的 `__INITIAL_STATE__` JSON 数据 |
| 前程无忧 (51job) | ❌ 已失效 | 反爬检测严格，返回空内容 |

### 爬虫流程

```
scheduler.run_scrape() → BrowserManager.start() → 打开 Playwright 浏览器
    → ScraperZhaopin.search() → 逐页请求
        → 每页: page.goto() → 等待渲染 → JS 提取 __INITIAL_STATE__
        → _parse_jobs() → 解析/过滤/转换
    → bulk_upsert_jobs() → 写入数据库
```

### 添加新平台

继承 `BaseScraper` 实现子类：

```python
from app.scraper.base import BaseScraper, ScrapedJob

class ScraperBoss(BaseScraper):
    PLATFORM_NAME = "boss"

    async def search(self, keyword, city="", max_pages=3) -> list[ScrapedJob]:
        # 你的爬取逻辑
        ...
        return jobs
```

然后在 `scheduler.py` 的 `run_scrape()` 中添加分支逻辑即可。

### 反爬策略

- Playwright 启动时注入 stealth JS（隐藏 `webdriver`、`chrome.runtime` 等特征）
- 设置中文浏览器指纹（`zh-CN` 语言、`Asia/Shanghai` 时区）
- 请求间隔 2.5 秒（`BASE_DELAY`）
- 每个平台独立浏览器上下文（隔离 cookie）

---

## AI 对话模块

### 大模型供应商支持

通过 `app/services/llm_client.py` 统一适配，支持两种模式：

| 供应商 | provider 值 | 说明 |
|--------|-----------|------|
| **Claude** (Anthropic) | `anthropic` | 默认，需科学上网 |
| **OpenAI 兼容** | `openai` | DeepSeek / 通义千问 / GLM / Kimi 等 |

切换方式：修改 `.env` 中的 `LLM_PROVIDER`。

### 适配层工作原理

```
llm_client.py
├── get_llm_client(provider, api_key, model, api_base)
│   ├── → AnthropicClient  (provider == "anthropic")
│   │   ├── create_message() → 调用 anthropic SDK
│   │   ├── _to_provider_messages() → 归一化格式 → Anthropic 消息格式
│   │   └── _parse_response() → Anthropic 响应 → 归一化 LLMResponse
│   │
│   └── → OpenAIClient  (provider == "openai")
│       ├── create_message() → 调用 openai SDK
│       ├── _to_provider_messages() → 归一化格式 → OpenAI 消息格式
│       ├── _to_provider_tools() → input_schema → parameters
│       └── _parse_response() → ChatCompletion → 归一化 LLMResponse
```

### 工具函数定义

在 `chat_service.py` 的 `TOOLS` 列表中定义，采用 Anthropic 原生格式（`input_schema`），OpenAI 模式下自动转换为 `parameters`。

定义了 3 个函数：
- **search_jobs** — 搜索岗位（支持 keyword, city, salary_min, education 等参数）
- **get_job_detail** — 获取岗位详情
- **get_stats** — 获取统计数据

### 对话循环

`process_message()` 中维护一个最多 5 轮的多轮循环：

```
1. 调用 LLM API（传入 system prompt + 对话历史 + 工具定义）
2. 解析响应：
   a. 如果有 tool_call → 执行 → 结果追加到消息历史 → 回到步骤 1
   b. 如果没有 tool_call → 流式返回文本 → 结束
```

### API Key 优先级

```
请求头 X-Api-Key（前端设置页） > LLM_API_KEY（.env） > ANTHROPIC_API_KEY（.env）
```

---

## 前端说明

纯 HTML/CSS/JS，无构建工具、无框架依赖，直接在浏览器中运行。

### 文件功能

| 文件 | 作用 |
|------|------|
| `index.html` | 页面结构（侧边栏 + 聊天区 + 岗位面板） |
| `css/style.css` | 全部样式（含响应式 @media） |
| `js/api.js` | 所有后端 API 调用（fetch 封装） |
| `js/chat.js` | 聊天控制器：消息渲染、SSE 流式读取、对话管理 |
| `js/jobs.js` | 岗位面板：卡片渲染、详情弹窗 |
| `js/app.js` | 初始化、设置弹窗、自动爬取 |

### SSE 流式读取

前端通过 `fetch` + `ReadableStream` 读取 SSE：

```javascript
const response = await API.sendMessage(convId, text);
const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  // 解析 "data: {...}" 行
  // token → 追加到气泡
  // job_results → 显示岗位面板
  // done → 流结束
}
```

### 数据流

```
用户输入 → API.sendMessage() → fetch POST /api/v1/chat/...
  → 后端 SSE 流 → ReadableStream 逐行解析
    → token → 实时追加到聊天气泡
    → job_results → 更新右侧岗位面板
    → done → 刷新对话列表（标题更新）
```

---

## 开发指南

### 本地开发

```bash
# 激活虚拟环境
source .venv/bin/activate

# 以热重载模式启动（代码修改后自动重启）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 访问 http://localhost:8000
```

### 常用调试命令

```bash
# 检查数据库
python3 -c "from app.database.connection import get_db; import asyncio; print(asyncio.run(get_db()))"

# 查看岗位数量
python3 -c "
import asyncio
from app.services.job_service import get_stats
print(asyncio.run(get_stats()))
"

# 手动测试爬虫
python3 -c "
import asyncio
from app.scraper.scheduler import run_scrape
print(asyncio.run(run_scrape('zhaopin', '直播', '', 2)))
"

# 测试 API
curl http://localhost:8000/api/v1/jobs/stats
curl http://localhost:8000/api/v1/jobs?city=广州&keyword=主播
```

### 添加新功能

**添加新的 AI 工具函数：**

1. 在 `chat_service.py` 的 `TOOLS` 列表中添加工具定义
2. 在 `chat_service.py` 的 tool 执行分支中添加处理逻辑
3. 如果需要后端服务函数，在 `services/` 下添加

**添加新的爬虫平台：**

1. 在 `scraper/` 下新建文件（参考 `platform_zhaopin.py`）
2. 实现 `BaseScraper` 子类
3. 在 `scheduler.py` 的 `run_scrape()` 中添加分支

**扩展数据库：**

1. 在 `schema.py` 的 `CREATE_TABLES` 中添加建表语句
2. 在 `models.py` 中添加对应的 Pydantic 模型
3. 在 `services/job_service.py` 中添加 CRUD 函数

### 项目依赖

```
fastapi>=0.110.0      # Web 框架
uvicorn[standard]      # ASGI 服务器
aiosqlite>=0.20.0     # 异步 SQLite
playwright>=1.48.0    # 浏览器自动化（爬虫）
httpx>=0.27.0         # HTTP 客户端
anthropic>=0.45.0     # Claude API SDK
openai>=1.0.0         # OpenAI 兼容 API SDK（DeepSeek 等）
python-dotenv>=1.1.0  # .env 文件加载
pydantic>=2.7.0       # 数据验证
```

### 代码风格

- 后端：Python 3.13+，全部使用 `async/await`
- 前端：原生 ES6+，无框架
- 文件编码：UTF-8
- 行尾：LF
- 缩进：4 空格（Python）/ 2 空格（JS/CSS）

---

## 常见问题

### Q: 启动报错 "libexpat" 相关

**现象：**
```
Symbol not found: _XML_SetHashSalt
Referenced from: .../pyexpat.cpython-314-darwin.so
```

**解决：** `start.sh` 已自动处理。如果手动启动，执行：
```bash
export DYLD_LIBRARY_PATH="/opt/homebrew/opt/expat/lib:$DYLD_LIBRARY_PATH"
```

### Q: 浏览器打开后一片空白

- 检查终端是否有报错
- 确认 `.env` 中有正确的 API Key
- 刷新页面或重新启动

### Q: 爬虫爬不到数据

- 智联招聘的页面结构可能会变，检查 `__INITIAL_STATE__` JSON 提取是否正常
- 尝试手动访问智联招聘确认网站可访问
- 检查终端的爬虫日志

### Q: AI 回复报 "API Key 无效"

- 检查 `.env` 中 API Key 是否正确
- 如果用前端设置页输入的 key，检查 localStorage 是否保存成功
- 确认选择的 LLM 供应商和 API Key 匹配（Claude Key 不能用于 DeepSeek）

### Q: 如何更换 AI 模型？

编辑 `.env` 文件：

```ini
# 用 DeepSeek
LLM_PROVIDER=openai
LLM_API_KEY=sk-your-key
LLM_MODEL=deepseek-chat
LLM_API_BASE=https://api.deepseek.com

# 用通义千问
LLM_PROVIDER=openai
LLM_API_KEY=sk-your-key
LLM_MODEL=qwen-plus
LLM_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1
```

### Q: 如何重置数据？

```bash
rm -f data/zhaopin.db
# 重启应用后会自动重新创建数据库
```

### Q: 支持手机访问吗？

前端做了响应式适配（768px 断点），手机浏览器访问时自动隐藏侧边栏，聊天界面适配窄屏。
如果需要在手机上从局域网访问，修改 `start.sh` 中的 `--host 0.0.0.0` 即可。
