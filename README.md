# StudyMate AI

面向大学生的 RAG + Agent 个人学习助手。项目聚焦论文阅读、课程笔记整理和期末复习场景，支持资料上传、资料类型理解、学习路径分流、知识库问答、引用来源、论文精读、考点复习、学习成果沉淀和复习中心。

这不是一个单纯套大模型 API 的 ChatPDF Demo，而是一个围绕真实学习任务设计的 AI 产品案例：系统会根据用户的学习目标调用不同 skill，把资料转化为可理解、可追问、可复习的学习成果。

## 项目亮点

- 面向大学生学习场景，而不是通用 ChatPDF。
- 跑通“资料上传 -> 学习路径分流 -> 问答理解 -> 学习成果沉淀 -> 复习巩固”的学习闭环。
- 支持三类学习 Agent 路径：快速理解、论文精读、考试复习。
- 论文精读报告会拆解研究问题、方法、证据、贡献、局限和关键公式。
- 关键公式支持 Markdown / LaTeX 形式展示，并对常见符号给出中文解释。
- 支持 PDF、TXT、Markdown 文档解析。
- 问答结果展示引用来源，降低无依据回答。
- 无 API Key 也可本地演示；配置 DeepSeek 后可升级为真实大模型回答。

## AI 产品设计重点

本项目重点展示 AI 产品经理需要关注的几个能力：

- **场景分层**：论文精读、考试复习、快速理解不是同一类任务，因此拆成不同学习路径。
- **Agent 流程设计**：从资料识别、skill 调用、报告生成到学习成果沉淀，形成可解释流程。
- **RAG 可靠性**：回答基于资料片段检索，并展示来源引用，方便用户核对。
- **输出结构化**：不是让模型自由聊天，而是把输出组织成报告、考点、自测题、公式说明等可用结果。
- **学习闭环**：AI 输出可以保存为学习成果，并进入复习中心继续使用。

## 快速开始

推荐方式：直接双击项目根目录下的 `launch.bat`。

如果 `launch.bat` 打不开，也可以双击 `run_app.bat`。

或者在 PowerShell 中运行：

```powershell
cd "D:\studymate AI"
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

看到类似下面这行后，再打开浏览器：

```text
本地地址： http://localhost:8501
```

首次打开页面时会显示加载进度条。系统会先准备数据库和演示资料，完成后再进入首页。Embedding 和 Reranker 会在首次检索或重建索引时按需加载；如果本地模型不可用，检索会回退到关键词匹配。

停止服务：

```powershell
cd "D:\studymate AI"
powershell -ExecutionPolicy Bypass -File .\stop.ps1
```

手动启动方式：

```bash
cd /d "D:\studymate AI"
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\streamlit.exe run app.py
```

如果还没有虚拟环境：

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\streamlit.exe run app.py
```

浏览器打开 Streamlit 给出的本地地址即可，默认通常是 `http://localhost:8501`。

## 打不开 localhost 怎么办

如果浏览器显示 `localhost 拒绝连接`，说明 Streamlit 服务没有运行，或者终端窗口已经关闭。

请按顺序检查：

1. 双击 `launch.bat`，不要关闭弹出的窗口。
2. 等待窗口里出现 `Local URL: http://localhost:8501`。
3. 再打开 `http://localhost:8501`。
4. 如果提示端口被占用，运行：

```powershell
cd "D:\studymate AI"
powershell -ExecutionPolicy Bypass -File .\stop.ps1
```

然后重新双击 `launch.bat`。

## 手机测试

手机和电脑需要连接同一个 Wi-Fi。推荐双击项目根目录下的 `run_mobile.bat`，或在 PowerShell 中运行：

```powershell
cd "D:\studymate AI"
powershell -ExecutionPolicy Bypass -File .\start_mobile.ps1
```

启动后，窗口会显示电脑的 IPv4 地址。手机浏览器打开：

```text
http://电脑IPv4地址:8501
```

例如电脑 WLAN 地址是 `10.28.172.206`，手机就打开：

```text
http://10.28.172.206:8501
```

如果手机打不开，请检查电脑和手机是否在同一个 Wi-Fi，并允许 Windows 防火墙放行 Python / Streamlit 的专用网络访问。

## 可选增强依赖

当前项目已支持本地 Embedding 检索和 Reranker 重排：优先使用 `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` 将文档片段和用户问题转成向量，先召回候选片段；再使用 `BAAI/bge-reranker-base` 对候选片段重新排序。若模型不可用，会自动回退到本地关键词检索，保证演示不中断。

安装本地 Embedding 依赖：

```bash
.venv\Scripts\python.exe -m pip install -r requirements-optional.txt
```

第一次使用 Embedding 时可能会从 Hugging Face 下载模型。下载完成后，模型会缓存在本机，后续会优先读取本地缓存。

如果需要解析中文扫描件 PDF，可以安装 OCR 增强依赖：

```bash
.venv\Scripts\python.exe -m pip install -r requirements-ocr.txt
```

OCR 使用 PaddleOCR 本地 CPU 版作为兜底：系统会先用 PyMuPDF 提取可复制文本；如果整份 PDF 没有提取到文字，才把页面渲染为图片并进行 OCR。默认最多 OCR 前 30 页，默认渲染精度为 200 DPI，可在 `.env` 中调整：

```text
OCR_MAX_PAGES=30
OCR_DPI=200
```

说明：OCR 首次运行会下载模型，中文扫描件识别速度明显慢于普通文本型 PDF；如果未安装 OCR 依赖，扫描件 PDF 会给出安装提示。

如需更换 Embedding 或 Reranker 模型，可在 `.env` 中配置：

```text
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
RERANKER_MODEL=BAAI/bge-reranker-base
RERANK_CANDIDATES=6
```

RAG 检索流程：

```text
快速模式：用户问题 -> Embedding 检索 -> Top K 引用片段 -> DeepSeek 生成答案
精准模式：用户问题 -> Embedding 召回候选片段 -> BGE Reranker 重排 -> Top K 引用片段 -> DeepSeek 生成答案
```

默认使用 `快速模式`，启动和问答更快；需要展示更强检索能力时，可在设置页切换到 `精准模式`。精准模式默认召回 6 条候选片段进行重排。

说明：当前 MVP 为了部署简单，没有接入 Chroma collection；向量索引保存在 `data/chroma/local_index.json`。Chroma 可以作为后续向量数据库升级方向。

## 配置 API Key

推荐方式：打开网页左侧的 `设置` 页面，在 `DeepSeek API Key` 输入框中填写并保存。设置页保存的 Key 会优先于 `.env` 生效，保存后回到 `AI 问答` 页面即可测试。

模型名称建议先使用 `deepseek-chat`，Base URL 使用 `https://api.deepseek.com`。如果模型名称填错，问答页会提示 API 调用失败，不会生成无依据回答。

也可以使用 `.env` 方式。复制环境变量模板：

```bash
copy .env.example .env
```

填写：

```text
DEEPSEEK_API_KEY=你的 API Key
```

未填写 API Key 时，系统仍可完成资料上传、解析、检索索引、学习 Agent 报告和复习中心演示，但 AI 问答和大模型知识卡片生成需要先配置有效 API Key。

测试问题建议：

- `GPT 和 Transformer 有什么关系？`
- `Token 会影响哪些产品体验？`
- `Embedding 在 RAG 中起什么作用？`

如果 API Key 无效、网络失败或余额不足，系统会提示失败原因。为了避免误导用户，当前版本不会用本地模板伪造 AI 问答结果。

## 检索粒度

设置页不会直接暴露 `chunk size` 和 `chunk overlap` 这类工程参数，而是提供更容易理解的检索粒度。它只影响资料上传后的切分片段大小，不决定学习 Agent 页面里的学习目标。

- `重点检索`：短片段，适合查找定义、概念、公式和具体知识点。
- `均衡检索`：默认粒度，适合大多数课程笔记、论文阅读和普通问答。
- `长文上下文`：长片段，适合长文章、长章节总结，需要保留更多上下文。

学习 Agent 的 `快速理解`、`论文精读`、`考试复习` 是任务目标；设置页的检索粒度是资料切分策略，两者互不覆盖。

## 演示路径

1. 进入首页，查看学习数据概览。
2. 进入资料库，上传论文、笔记或 Markdown。
3. 进入学习 Agent，选择学习目标：快速理解、论文精读或考试复习。
4. 生成学习报告，查看公式、考点、阅读顺序或自测题。
5. 进入 AI 问答，围绕当前资料继续追问并查看引用来源。
6. 将确认有价值的内容保存为学习成果。
7. 进入复习中心，完成一次学习成果复习。

## 文档

- `docs/StudyMate_AI_Product_Portfolio.md`
- `docs/StudyMate_AI_PRD.md`
- `docs/StudyMate_AI_Prototype_and_Flow.md`
- `docs/StudyMate_AI_Low_Fidelity_Wireframe.md`
- `docs/StudyMate_AI_MVP_Tech_Plan.md`

## 简历描述参考

StudyMate AI：面向大学生论文阅读与课程复习的 RAG + Agent 学习助手。独立设计并实现 PDF/TXT/Markdown 资料解析、基于资料的引用问答、论文精读/考试复习/快速理解三类 skill、学习成果沉淀和复习中心，形成从资料输入到理解、追问、复习的完整学习闭环。
