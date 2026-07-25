# StudyMate AI MVP 技术实现方案

## 1. 实现目标

StudyMate AI MVP 采用 Streamlit + Python 实现，面向本地可演示场景。第一版目标是跑通完整学习闭环：

```text
资料上传 -> 文档解析 -> 本地检索 -> AI 问答 -> 保存知识卡片 -> 复习中心
```

本版本默认可以在没有 API Key 的情况下运行：系统会使用本地检索结果生成模拟回答。配置 DeepSeek API Key 后，可切换为真实大模型回答。

## 2. 技术栈

| 模块 | 方案 |
| --- | --- |
| 应用框架 | Streamlit |
| 开发语言 | Python 3.10+ |
| 数据库 | SQLite |
| 文档解析 | PyMuPDF + TXT/Markdown 原生读取 |
| 检索 | 本地轻量检索，预留 Chroma 扩展目录 |
| 大模型 | DeepSeek API，可无 Key 降级为模拟回答 |
| 配置 | `.env` + 设置页 |
| 部署 | 本地优先，后续可迁移到 Streamlit Cloud / Hugging Face Spaces |

## 3. 项目目录结构

```text
studymate AI
├── app.py
├── requirements.txt
├── .env.example
├── README.md
├── docs
├── src
│   ├── config.py
│   ├── database.py
│   ├── document_loader.py
│   ├── text_splitter.py
│   ├── vector_store.py
│   ├── rag_engine.py
│   ├── llm_client.py
│   ├── card_agent.py
│   ├── review_service.py
│   └── demo_data.py
├── pages
│   ├── 1_Dashboard.py
│   ├── 2_Documents.py
│   ├── 3_AI_QA.py
│   ├── 4_Knowledge_Cards.py
│   ├── 5_Review_Center.py
│   └── 6_Settings.py
├── data
│   ├── uploads
│   ├── chroma
│   └── studymate.db
└── assets
    └── sample_docs
```

## 4. 核心模块说明

### 4.1 数据层

`src/database.py` 负责 SQLite 初始化和 CRUD，包含：

- documents
- chunks
- qa_records
- knowledge_cards
- review_logs
- settings

### 4.2 文档处理

`src/document_loader.py` 支持：

- PDF 文本提取
- TXT 读取
- Markdown 读取
- 简单中英文语言识别

`src/text_splitter.py` 负责将文本切分为 chunk。

### 4.3 检索问答

`src/vector_store.py` 当前实现轻量本地检索：

- 使用中文字符和英文词 token
- 使用余弦相似度做匹配
- 将索引保存在 `data/chroma/local_index.json`

`src/rag_engine.py` 完成：

- 用户问题输入
- 检索相关 chunk
- 组装引用来源
- 调用 LLM 或本地模拟回答
- 保存问答记录

### 4.4 知识卡片 Agent

`src/card_agent.py` 支持两种卡片生成方式：

- 从问答结果保存为卡片
- 从指定文档批量生成卡片

第一版使用启发式抽取，后续可以升级为大模型结构化输出。

### 4.5 复习中心

`src/review_service.py` 支持：

- 获取待复习卡片
- 记录复习反馈
- 更新掌握状态：不熟、模糊、已掌握

## 5. 运行方式

```bash
pip install -r requirements.txt
streamlit run app.py
```

如需使用 DeepSeek：

```bash
copy .env.example .env
```

然后在 `.env` 中填写：

```text
DEEPSEEK_API_KEY=你的 API Key
```

## 6. MVP 验收路径

推荐演示路径：

```text
1. 打开首页 Dashboard，查看样例数据概览。
2. 进入资料库，上传 PDF/TXT/Markdown。
3. 等待文档解析完成。
4. 进入 AI 问答，提问“这份资料主要讲了什么？”
5. 查看回答和引用来源。
6. 将回答保存为知识卡片。
7. 进入知识卡片页查看卡片。
8. 进入复习中心，完成一次复习并更新掌握状态。
```

## 7. 后续增强方向

- 接入真正的 Chroma embedding collection。
- 使用 sentence-transformers 或云端 embedding 服务。
- 使用 LLM 结构化输出生成更高质量卡片。
- 支持可选 PaddleOCR fallback 解析中文扫描件 PDF。
- 支持导出卡片为 CSV / Markdown。
- 增加问答满意度、卡片采纳率、复习完成率统计。
