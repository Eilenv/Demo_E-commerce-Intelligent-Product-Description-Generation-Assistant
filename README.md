# 电商智能商品描述生成助手

> 基于 AI 的跨境电商商品描述自动生成工具，支持单商品和批量模式，多语言多风格输出。
> 技术栈：LangChain + 通义千问 + Streamlit。

## 功能特性

- **单商品生成** — 输入商品名称和核心卖点，自动生成 SEO 优化标题、5段详情描述、带 emoji 卖点列表、关键词标签
- **批量生成** — 上传 Excel（最多 50 行），一键下载包含所有生成结果的 Excel 文件
- **历史记录与重试** — session 内保留最近 10 条记录，支持一键重新生成
- **多平台适配** — Amazon / 淘宝 / Shopify
- **多语言输出** — 中文 / 英文
- **多风格可选** — 专业 / 活泼 / 促销
- **交互反馈** — API 调用时显示 spinner 和进度条

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端界面 | Streamlit |
| LLM 编排 | LangChain + langchain-openai |
| 大语言模型 | 通义千问（qwen-plus，通过 DashScope API） |
| 数据处理 | Pandas / openpyxl |
| 配置管理 | python-dotenv |

## 项目结构

```
├── app.py                  # Streamlit 主程序
├── requirements.txt        # Python 依赖清单
├── .env.example            # API Key 配置模板（可安全提交）
├── .gitignore
├── README.md
└── 批量上传模板.xlsx        # 批量上传 Excel 模板
```

## 快速开始

```bash
# 1. 克隆项目并安装依赖
git clone <repo-url>
cd <project-dir>
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env 文件，填入你的 DashScope API Key：
#   DASHSCOPE_API_KEY=sk-你的密钥

# 3. 启动应用
streamlit run app.py
```

## API Key 获取

在 [阿里云 DashScope 控制台](https://dashscope.console.aliyun.com) 免费开通 DashScope 服务并获取 API Key。

也支持任意 OpenAI 兼容的 API —— 在 `.env` 中设置 `OPENAI_API_BASE`、`OPENAI_API_KEY`、`OPENAI_MODEL` 即可自动切换。

## 批量上传格式

Excel 文件列名格式：`商品名称`、`卖点1`、`卖点2`、`卖点3`...

可直接使用项目中的 `批量上传模板.xlsx` 作为参考。
