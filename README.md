# AI Skill Analyzer

## 项目简介

基于 Python 和 FastAPI 的技能匹配分析系统，配合 React 前端使用。用户可手填岗位要求，也可从 JD 提取、核对并修正技能要求后再匹配。同一份个人技能可通过 `POST /compare` 比较两个岗位。分析历史、岗位卡、比较快照和已入档的个人档案版本均由后端保存到 MySQL。知识库支持导入正文可读的 PDF、文本预处理与分块、BM25 关键词检索、带引用的模型回答、逐要点语义校验及资料不足拒答，可打开原页核对。配套前端支持从双岗比较中的已确认技能缺口进入知识库，在查询时保留对应岗位、侧别、技能及已保存快照的关联信息。

## 技术栈
Backend:
- Python 
- FastAPI 
- SQLAlchemy 
- MySQL 
- Pydantic
- PyMuPDF（提取 PDF 文本）
- OpenAI兼容Python SDK与DeepSeek API
- Sentence Transformers 与 BGE 中文模型（本地纯向量评测）

## 项目结构

- `main.py`：FastAPI 应用、跨域配置及五组路由注册，保留既有测试使用的兼容导入。
- `routers/analysis.py`：单岗分析、JD 提取 / 三组预览 / 分析及历史记录。
- `routers/compare.py`：双岗比较、比较快照保存与回查。
- `routers/jobs.py`：岗位卡保存与回查。
- `routers/profile.py`：个人档案版本保存与回查。
- `routers/rag.py`：PDF 导入、BM25 搜索、带引用的回答和拒答反馈接口。
- `services/rag/pdf_parser.py`：PDF 文本提取、目录和重复页边文本预处理及重叠分块。
- `services/rag/bm25.py`：分词、BM25 计算和候选检索。
- `services/rag/vector_search.py`：向量校验、余弦相似度计算和 Top-K 排序，供本地评测使用。
- `services/rag/rag_answer.py`：模型请求、回答及缺失证据字段校验、引用关联与语义校验。`generate_answer_result()` 返回回答要点和缺失证据，`generate_answer()` 保留返回列表的兼容入口。
- `rag_answer.py`：旧导入路径的兼容入口，实际实现位于上述 RAG 服务模块。
- `analyzer.py`：技能清洗与匹配核心逻辑。
- `jd_extractor.py`：JD 模型请求、JSON 解析与技能字段校验。
- `database.py`、`models.py`：数据库连接、Session 管理及四张业务表的 ORM 模型。
- `schemas.py`：Pydantic 请求、响应及业务字段模型。
- `sql/`：分析历史、岗位卡、比较快照和个人档案版本的数据表脚本。

### 辅助脚本与学习练习

以下文件不参与正常网页请求链路，不因放在后端目录就成为业务入口：

- `evaluate_vector_search.py`：从本地 PDF 生成片段向量，对单条查询执行纯向量检索。复跑步骤和七题结果见下文「2027-01-02 纯向量检索与 BM25 对照」。
- `evaluate_jd_prompt.py` 是独立提示词评估工具。直接运行会用内置样例生成并读回 `jd_comparison.json`。该文件是可再生输出。主动调用 `evaluate_prompt()` 时才请求模型。
- `check_analyze_jd_empty.py`：用 TestClient、固定三组提取结果与内存 SQLite 检查 HTTP 状态、评分和历史增量。验收时如意外进入真实模型客户端会报错。
- `test_db.py`：在进程内的 SQLite 内存库验证历史记录增改删，删除的是脚本自己创建的测试记录。

正常业务请求由 `main.py` 注册的相应路由处理，各路由按职责调用技能分析、JD 提取、RAG 服务或数据库模块。上述辅助脚本可单独运行以复测。

## 环境与依赖

当前项目已验证使用 Python `3.14.2`。以下命令适用于 Windows PowerShell。

1. 进入后端项目目录，确认将用于创建环境的 Python 版本。项目放在其他位置时，请替换目录路径。

```powershell
cd D:\ai_analyzer
python --version
```

2. 首次使用、尚无 `.venv` 时，创建项目专用的虚拟环境。请先确认上一步显示的是准备使用的 Python 版本；已有可用 `.venv` 时跳过此步。

```powershell
python -m venv .venv
```

3. 使用项目虚拟环境安装依赖，避免安装到其他 Python 环境中。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

上述步骤是环境准备说明，尚未完成全新环境安装验证。日常启动时无需重复创建虚拟环境或安装依赖。

## 数据库连接配置

项目使用 MySQL。`database.py` 启动时先通过 `python-dotenv` 的 `load_dotenv()` 加载本地 `.env` 配置，再用 `os.getenv("DATABASE_URL")` 读取连接地址，不在源码中保存真实凭据。

### 初始化或升级数据库

首次安装时，在 MySQL 中按下列顺序执行四份脚本。

1. [`sql/init.sql`](sql/init.sql) 创建 `ai_analyzer_db` 和 `analysis_history`。
2. [`sql/create_saved_jobs.sql`](sql/create_saved_jobs.sql) 创建岗位卡表 `saved_jobs`。
3. [`sql/create_compare_snapshots.sql`](sql/create_compare_snapshots.sql) 创建比较快照表 `compare_snapshots`。
4. [`sql/create_profile_versions.sql`](sql/create_profile_versions.sql) 创建个人档案版本表 `profile_versions`。

已有数据库时，先用 `SHOW TABLES FROM ai_analyzer_db` 核对现有表，只执行缺失的建表脚本。保留现有数据库与历史记录。启动 FastAPI 时需要四张表已准备好。

当前建表定义包含 `source VARCHAR(20) NULL DEFAULT NULL`。升级旧数据库时，先查看 `SHOW COLUMNS FROM ai_analyzer_db.analysis_history;`；仅在确认缺少source列后，单独执行以下迁移，不要重复执行，也不要重新建表：

```sql
ALTER TABLE ai_analyzer_db.analysis_history
ADD COLUMN source VARCHAR(20) NULL DEFAULT NULL;
```

修改 `models.py` 或保存 `init.sql` 不会自动修改已有表。上述语句保留旧行，旧记录来源保持NULL；不批量回填为manual。本机已完成此字段迁移及结构核对；尚未在全新环境重新初始化验证。

首次在本机使用时，在后端项目目录（与 `database.py` 同级）创建名为 `.env` 的文件，写入一行：

```dotenv
DATABASE_URL=mysql+pymysql://<用户名>:<密码>@<主机>:<端口>/<数据库名>
```

尖括号中的内容仅为占位说明，请在本机替换为有效连接信息，不能照抄为实际配置。真实账号密码只放本机 `.env`，不要写入源码、本说明或公开示例。文件内容使用 `名称=值` 格式，不写 PowerShell 的 `$env:` 前缀或 Python 语句。

`.env` 已加入 `.gitignore`，不随 Git 提交。换电脑或重新下载项目时，需另行创建这份本地配置；配置文件保留且地址有效时，后续新开终端启动无需重新输入连接地址，也不必重建虚拟环境或重装依赖。

默认情况下，终端中已存在的同名环境变量优先于 `.env`。若终端曾设置过旧地址，可在启动前清除该终端的临时值，让程序使用文件配置：

```powershell
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
```

若配置缺失或为空，程序会提示 `RuntimeError: DATABASE_URL环境变量未设置`。请检查本机 `.env` 的文件名、位置和配置内容，不要把真实地址改回源码。

## 运行方法

确认 MySQL 服务可用、数据库初始化已完成，且 `.venv` 依赖和本机 `.env` 均已准备好。在 Windows PowerShell 执行：

```powershell
cd D:\ai_analyzer
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

日常使用只需启动相关服务，无需每次手动设置 `DATABASE_URL`。保持后端终端运行；停止服务时按 `Ctrl+C`。

默认 API 地址是 `http://127.0.0.1:8000`。FastAPI 的 CORS 目前允许浏览器页面来源 `http://localhost:5173`。前端使用 `VITE_API_BASE_URL` 切换 API 端口时，若页面地址保持不变，CORS 来源也保持不变。

启动后，访问 `GET /history`、`GET /saved-jobs`、`GET /compare-snapshot` 和 `GET /profile-versions`，确认四条查询均返回 HTTP 200。新库的列表为空，档案的 `current` 和 `previous` 均为 `null`。

用户已反馈：在新终端清除临时 `DATABASE_URL` 后，通过本机 `.env` 启动并查询历史正常。此前缺少配置时的明确报错也有运行证据，但发生于尚未引入自动读取文件的阶段；不将其冒充为当前版本移除全部配置后的重新测试。这些记录不等于已经完成全新环境安装与数据库初始化的完整复现。

## 接口示例

### POST /analyze

#### 输入校验

请求字段为`position: str`、`user_skills: list[str]`和`required_skills: list[str]`。由FastAPI/Pydantic进行请求校验；缺少必填字段或无法通过请求模型校验时，默认返回HTTP422。

通过请求校验后，岗位名称去掉首尾空白后不能为空；本人技能列表和岗位要求列表各自至少包含一项去掉首尾空白后仍非空的字符串。这里仅检查是否存在非空白文本，不判断技能是否真实。

任一非空白条件不满足时，抛出`HTTPException`，返回HTTP400及提示“岗位名称、我的技能和岗位要求不能为空”，不会继续执行技能匹配和数据库保存。

#### 请求示例

```json
{
  "position":"AI应用工程师",
  "user_skills":[
    "python",
    "react"
  ],
  "required_skills":[
    "python",
    "react",
    "vue"
  ]
}
```

#### 返回结果

```json
{
  "code":200,
  "message":"success",
  "data":{
    "matched":[
      "python",
      "react"
    ],
    "missing":[
      "vue"
    ],
    "rate":0.6666666666666666,
    "required_skills":["python","react","vue"],
    "matched_options":{"python":["python"],"react":["react"]}
  }
}
```
### POST /compare

用同一份个人技能清单比较两个岗位。请求含一个 `user_skills` 数组和恰好两项 `positions`。每项包含 `position` 和 `required_skills`。接口逐岗复用 `analyzer.analyze` 执行规则匹配，按输入顺序返回两份结果。

```json
{
  "user_skills": ["python", "mysql"],
  "positions": [
    {"position": "A", "required_skills": ["python", "mysql"]},
    {"position": "B", "required_skills": ["python", "redis"]}
  ]
}
```

实测成功返回 HTTP 200，响应 `data` 是数组，各项包含 `position`、`matched`、`missing`、`rate` 和 `matched_options`。样例中 A 的 `rate` 为 `1.0`、`missing` 为空；B 的 `rate` 为 `0.5`，缺 `redis`。岗位要求留空时 Swagger 实测返回 HTTP 400，`detail` 为「所需技能不能为空」；浏览器发出空岗位名时，实际返回 HTTP 400，`detail` 为「岗位名称不能为空」。

任选要求使用「或」连接。两侧有空格时支持中文或英文技能，英文技术名也可省略空格，例如 Python或Go、C#或.NET。逻辑或运算这类没有空格的中文技能名保留为一项。用户只有 Python 时，Python或Go 按完整要求记入 `matched`，且只计一条；`matched_options` 为 `{"python或go": ["python"]}`，供前端回查实际命中的证据。

### 岗位卡、比较快照和个人档案版本

`POST /compare` 接收本人技能，以及两个岗位各自的名称和参评要求，按输入顺序返回规则匹配结果。前端在请求成功后关联 A/B 的 JD 原文、招聘来源、手工填写的学历、专业、毕业时间要求，以及所选档案的证据副本。比较页可分别编辑两侧招聘来源，保存时写入 `snapshot.input.jobSources`。硬条件供人工核对，后端按参评技能计算匹配率。

快照保留比较结果和按岗位记录的 `requirementReviews`。新增的可选 `snapshot.partialCoverageDetails` 按 A/B 岗位及技能保存 `jdExcerpt`、`evidenceNote`、`remainingGap`，分别对应 JD 原句、已有个人证据和还缺什么。POST 和 GET 沿用现有快照对象封装，后端原样写入 JSON 列。缺少该字段的旧快照仍可回查。

| 数据 | MySQL 表 | 写入和回查 |
| --- | --- | --- |
| 岗位卡 | `saved_jobs` | `POST /saved-jobs` 接收 `id`、`jd`、`position`、`source`、`requiredSkills` 和可省略的 `city`。`GET /saved-jobs` 返回 `jobs` 列表。 |
| 比较快照 | `compare_snapshots` | `POST /compare-snapshot` 接收 `{"snapshot": {...}}`，其中 `snapshot.id` 使用小写、带连字符的 UUID。`GET /compare-snapshot` 返回 `snapshots` 列表。 |
| 个人档案版本 | `profile_versions` | `POST /profile-versions` 追加简历短摘、核对项、来源、技能与证据副本。`GET /profile-versions` 按版本编号倒序返回最新两份，分别为 `current` 和 `previous`。 |
| 分析历史 | `analysis_history` | 手动分析和一键 JD 分析成功后写入，由 `GET /history` 查询。 |

升级后，从仍存有旧数据的浏览器打开前端，页面会按 ID 补传服务端缺少的旧岗位卡和旧比较快照。档案页面优先读服务端版本。服务端还没有当前版本时，可以回读该浏览器的旧档案。旧档案版本目前保留在原浏览器。操作步骤见 [前端 README](https://github.com/PurL0ve/ai_analyzer_frontend/blob/master/README.md)。

### 从已确认的岗位技能缺口进入知识库

配套前端可从实时比较结果或已保存比较快照中的「已确认缺失」项进入知识库。前端保存岗位、A/B 侧别、技能以及历史快照 ID（如有），自动预填可编辑的查询词，并清理上次查询结果、错误、回答、语义校验和拒答状态。已经导入的 PDF 及片段仍可使用。点击「搜索」或「生成回答」后才发送对应请求。

该联动复用现有比较、快照和 RAG 接口。`/rag/search` 及 `/rag/answer` 的请求仍为 `query` 和 `chunks`，岗位信息、侧别及快照 ID 在前端用于显示关联来源，无需修改后端接口或数据表。操作方法见 [前端 README](https://github.com/PurL0ve/ai_analyzer_frontend/blob/master/README.md)。

### POST /rag/documents

请求体是原始 PDF 字节，请求头为 `Content-Type: application/pdf`。适合导入正文可提取的 PDF。后端逐页提取正文，先识别目录行、重复页边文本及相邻页码，再按目标长度 300 字符、重叠长度 40 字符切分，并在边界处理中保留连续英数标识符。片段保留文档标识和从 1 开始的 PDF 原页码。

| 响应字段 | 含义 |
| --- | --- |
| `byteCount`、`pageCount` | 请求体字节数、PDF 总页数 |
| `doc_id` | 原件字节的 SHA-256（小写），与片段的 `docId` 相同 |
| `chunks` | 片段列表，每项含 `docId`、`page`、`chunkNo`（文档内从 1 递增）、`text` |

后端运行后，可上传本机正文可读的 PDF 检查返回值。请先替换下面的 PDF 路径。

```powershell
$pdf = 'C:\path\to\document.pdf'
$result = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/rag/documents' -Method Post -ContentType 'application/pdf' -InFile $pdf
$result.pageCount
$result.chunks.Count
```

PDF 解析触发 `FileDataError` 时，接口返回 HTTP 400 和 `detail`「无法解析 PDF，请上传可读取的 PDF 文件」。

### POST /rag/search

请求 JSON 包含 `query`（查询字符串）和 `chunks`（本次 `/rag/documents` 返回的片段列表）。后端对查询与片段使用同一分词规则，计算 BM25 分数，过滤零分并降序返回至多五条候选。

- 中文连续段采用字符二元组，连续 ASCII 字母与数字整体保留并区分大小写，其余字符作为分隔符。单个汉字不形成二元组。
- BM25 参数固定为 `k1=1.2`、`b=0.75`。IDF 使用 `ln(1 + (N - df + 0.5)/(df + 0.5))`，查询词项的分数逐项累计。相同输入与配置可复跑。
- 响应为 `{"results": [...]}`，每个结果含 `docId`、`page`、`chunkNo`、`text` 和 `score`。无命中时返回 HTTP 200 与空结果列表。空白查询返回 HTTP 400「请输入查询词」，空片段列表返回 HTTP 400「请先上传 PDF 文件」。

可在上文 PDF 导入成功后继续执行：

```powershell
$body = @{ query = '归零'; chunks = $result.chunks } | ConvertTo-Json -Depth 6
$response = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/rag/search' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes($body))
$response.results | Select-Object chunkNo,page,score
```

### POST /rag/answer

请求 JSON 同样包含 `query` 和本次导入的 `chunks`。服务端先执行 BM25 检索，再将问题及候选片段交给模型生成要点和必要的缺失证据信息；校验回答 JSON 和引用编号并关联原始候选，随后对生成的要点及引用原文执行第二次模型语义校验。候选无法支持任何结论时，生成响应的内部 `missing` 字段须为具体缺失证据的非空字符串。

| 响应字段 | 含义 |
| --- | --- |
| `results` | 本次 BM25 候选，至多五条 |
| `answerPoints` | 仅保留状态为 `supported` 的要点。含 `pointNo`、`text`、`chunkNos`、`sources`、`status` 和 `reason` |
| `semanticChecks` | 全部生成要点的语义判定及理由，保留原始引用。状态为 `supported`、`contradicted` 或 `insufficient` |
| `refusal`（可选） | 有检索候选且最终没有 `supported` 要点时返回。生成阶段判断证据不足时提供统一拒答提示及具体缺失证据；全部要点被语义校验过滤时提供补充资料提示 |

- 无检索候选时直接返回空结果、空回答和空校验列表，模型调用次数为零。正常回答及无检索候选的响应保持原有三个字段。空白问题或空片段返回 HTTP 400。
- 生成或结构、引用、缺失证据字段校验失败返回 HTTP 502「无法生成答案」。语义校验失败返回 HTTP 502「无法验证答案」。缺失证据校验拦截空白、错误类型及已覆盖的笼统拒答文字，证据内容仍需结合问题和候选人工核对。
- 语义判定由模型给出，仍需使用 `sources` 的原文、页码和片段编号人工核对。存在候选时生成回答及语义校验可能调用真实模型。

## JD技能提取与匹配

JD 接口通过 `jd_extractor.py` 的 `extract_jd_sections(jd)` 提取职责、必需技能和加分项。解析器校验三个字段均为字符串列表，各组允许为空。分析接口调用 `analyzer.analyze`，对清洗后的必需技能做规则匹配。`POST /extract-jd` 从三段式提取结果返回必需技能。

### 模型配置

在后端本机 `.env` 中另行配置以下变量，保留已有 `DATABASE_URL`：

```dotenv
DEEPSEEK_API_KEY=<在本机填写有效密钥>
```

上面仅为占位说明，不是有效密钥；不要将真实值写入README或提交Git。当前代码使用 `openai` Python SDK连接 `https://api.deepseek.com`，模型为 `deepseek-flash`，使用非思考模式。服务可用性与额度需在使用时确认。

`extract_jd_sections()` 与离线评估函数 `evaluate_prompt()` 都在构建 SDK 客户端前读取并去除 `DEEPSEEK_API_KEY` 的首尾空白。未配置或配置为空白时记录配置提示并返回 `None`，不会进入模型请求。JD HTTP 接口沿用提取失败的 502 响应。直接运行离线评估脚本仍使用其内置样例。

### 三段式 JD 解析与匹配

`jd_extractor.py` 提供三个可直接调用的函数，用于验证岗位职责、必需技能和加分技能的数据流。

- `parse_jd_sections(content)` 解析 JSON 文本。成功时返回包含 `responsibilities`、`required_skills` 和 `preferred_skills` 的字典，每个字段都是字符串列表。空列表合法。缺少字段、类型不符、条目仅含空白或 JSON 格式错误时返回 `None`。
- `extract_jd_sections_from_response(response)` 读取 `response.choices[0].message.content`，将正文传给三段式解析器。
- `analyze_jd_response(response, user_skills)` 在解析成功后只将必需技能传给现有匹配器。结果的 `sections` 保留三组内容，`analysis` 包含 `matched`、`missing`、`rate` 和实际参评的 `required_skills`。解析失败时返回 `None`。

在后端项目目录使用 PowerShell 复现固定响应对照。示例只调用本地函数，无需启动 FastAPI 或配置模型和数据库。

```powershell
@'
import json
from types import SimpleNamespace
from jd_extractor import analyze_jd_response

for preferred in ["Docker", "Linux"]:
    content = json.dumps({
        "responsibilities": ["Maintain API"],
        "required_skills": ["Python"],
        "preferred_skills": [preferred],
    })
    message = SimpleNamespace(content=content)
    response = SimpleNamespace(choices=[SimpleNamespace(message=message)])
    output = analyze_jd_response(response, ["Python"])
    print("analysis:", output["analysis"])
    print("responsibilities:", output["sections"]["responsibilities"])
    print("preferred_skills:", output["sections"]["preferred_skills"])
'@ | .\.venv\Scripts\python.exe -
```

两组的 `matched` 均为 `['python']`，`missing` 为 `[]`，`rate` 为 `1.0`。职责均为 `['Maintain API']`，加分项分别为 `['Docker']` 和 `['Linux']`。本地解析也已覆盖合法空列表、缺字段、字段值类型错误、空职责条目及非法 JSON。固定响应提取另验证了错误正文返回 `None`。

`POST /extract-jd-sections` 和 `POST /analyze-jd` 共用三组提取函数。`/extract-jd` 仍提供单组提取入口。

### POST /extract-jd

只接收字符串 `jd`。后端复用三组 JD 提取和校验，成功时通过 `data.required_skills` 返回必需项。前端展示原始提取清单并允许增删或恢复，用户确认后可另行提交 `POST /analyze`，按确认的岗位要求匹配并以 `manual` 来源保存历史。

请求示例

```json
{
  "jd": "岗位要求熟悉 Python 和 MySQL。"
}
```

成功响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "required_skills": ["Python", "MySQL"]
  }
}
```

- 合法空列表返回 HTTP 200，`required_skills` 为 `[]`。
- `jd` 只包含空白时返回 HTTP 400，提示“JD不能为空”。
- 缺少 `jd` 或字段类型未通过请求模型时，由 FastAPI 返回 HTTP 422。
- 提取结果为 `None` 时返回 HTTP 502，提示“JD技能提取失败”。
- 职责和加分项保留在三组预览响应中。必需项仍需对照 JD 原文确认。

### POST /extract-jd-sections

接收 `jd`，通过 `data` 返回 `responsibilities`、`required_skills` 和 `preferred_skills`。空白 JD 返回 400，提取结果为 `None` 时返回 502。此接口用于预览，不评分或写入历史。

### POST /analyze-jd

输入岗位名称、JD 原文和本人技能。后端提取三组内容，只将必需技能交给匹配器。成功响应包含去重、清洗后实际参评的 `data.required_skills`，并保存一条 `analysis_history` 记录。请求字段为 `position`、`jd`、`user_skills`。

请求示例（当前请求结构）：

```json
{
  "position": "Python后端实习生",
  "jd": "招聘Python后端开发实习生，要求掌握Python、FastAPI和MySQL。",
  "user_skills": ["Python", "MySQL"]
}
```

成功响应结构示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "matched": ["python", "mysql"],
    "missing": ["fastapi"],
    "rate": 0.6666666666666666,
    "required_skills": ["python", "fastapi", "mysql"]
  }
}
```

示例用于说明当前契约，不表示对上面的新请求重新调用过模型。2026-10-22旧版JD接口已有真实HTTP200和上述66.7%匹配结果，但当时尚无本次必填岗位名称及保存流程；不能把旧结果当作当前版本完整链路的重新验收。模型结果与顺序可能波动，最终匹配结果也不是模型原始回复。匹配率是名称规则下的技能匹配程度，不是岗位胜任度或录用概率。

保存内容为岗位名称、用户技能、提取出的岗位技能、匹配率和创建时间；技能列表沿用现有英文逗号连接格式。手动分析和JD分析共用历史表，来源由后端接口确定：新手动记录为 `source="manual"`，新JD记录为 `source="jd"`；新增字段前的旧记录保留 `NULL`，不推断其来源。仍不保存JD原文。成功响应在 `db.commit()` 完成后返回。

输入与失败处理：

- 空白 `jd`：在提取前返回HTTP400，正文如下。

```json
{"detail": "JD不能为空"}
```

- 空白 `position`：在提取前返回HTTP400，正文如下。

```json
{"detail": "岗位名称不能为空"}
```

- 提取函数返回 `None`：返回HTTP502及 `JD技能提取失败`。提示暂不区分超时和无效回复；2026-10-23旧版接口已有临时替换为None的隔离验证；2026-10-24补充本地实际SDK超时被业务函数捕获并返回None的验证。两者为不同运行，实际SDK超时经过接口返回502的同次联合路径及运行中服务器/网页真实502仍未验收。
- 必需技能为空（例如只有加分项）：返回 HTTP 400，`detail` 为 `未提取到技能，请手填岗位要求后点『开始分析』`，历史新增 0 条。
- 有有效必需项但零匹配：返回 HTTP 200，`data.rate` 为 `0.0`，保存一条历史。
- 添加或提交记录时捕获 `SQLAlchemyError`：调用 `db.rollback()`，返回HTTP500及 `数据库保存失败`。本轮仅用Mock提交异常验证回滚方法被调用及500响应，未制造真实数据库故障。
- 缺少请求字段或类型不符合请求模型：由FastAPI进行请求校验。不要把说明或接口示例当作已经完成全部边界验证。

2026-10-24本人使用TestClient，在提取被固定为Python/FastAPI的条件下，实际得到HTTP200及匹配Python、缺失FastAPI、rate为0.5；随后通过 `/history` 查回数据库记录，并在网页看到对应岗位及50.0%。它验证固定提取结果下的保存、查询与展示，不是浏览器真实模型调用到保存的整条新链路验收。

输入通过校验后，正常调用该接口会请求外部模型并使用API额度；成功时还会新增历史记录，不要反复调用同一个样例。业务提取客户端现显式设置 `timeout=30`、`max_retries=0`：网络操作等待超时为30秒，失败后不自动重试。该设置不保证整个接口严格在30秒内结束；目前作为初始配置，尚未验证其是否适合正常的外部模型请求。此配置位于 `jd_extractor.py`，不自动改变离线评估脚本的客户端配置。


### 超时验证范围与当前配置

2026-10-24 晚间，助手提供模拟异常和本机 SDK 测试步骤，维护者亲自运行三次并保留回执：

- 模拟异常：将模拟客户端的create设为抛出 `APITimeoutError`，运行原提取函数，实际打印超时提示并返回None；证明捕获分支可处理该异常对象，不证明网络真的超时。
- 实际SDK连接超时：真实SDK请求本机8765端口，占位密钥、2秒等待、零重试、禁用环境代理，外层捕获输出 `APITimeoutError` 及直接原因 `ConnectTimeout`；没有人为抛异常，不把连接超时写成读取响应超时。
- 实际SDK超时经过业务函数：真实SDK请求本机8766端口，通过临时替换业务客户端构造、dotenv和getenv，使原提取函数使用该本地客户端；create方法没有被Mock或人为raise，实际打印“请求超时，请稍后再试”并返回None。该轮未打印底层原因类型，不认定为ReadTimeout，也不沿用上一轮ConnectTimeout。

本地测试未请求DeepSeek、未使用真实密钥、未写数据库；临时替换退出后恢复，客户端、连接与监听端均已由本人反馈关闭。未计时，不声称精确2秒。没有经过HTTP接口，不把以上与旧None→502隔离验证拼成一次联合实测。

上述运行使用测试客户端2秒/零重试配置。之后本人在 `jd_extractor.py` 将业务参数设为30秒/零重试，仅做静态核对，原提取、捕获及解析流程保留；未追加外部模型请求。正式等待阈值尚需按实际使用评估，不能从本地测试推出最优参数。

### GET /history

查询现有 `analysis_history` 记录，通过 `ResponseModel` 返回列表，包含已成功保存的手动分析和JD分析记录。历史响应包含可空的 `source` 字段；前端将 `manual` 显示为“手动输入分析”、`jd` 显示为“JD提取分析”，其他值显示“历史未标记”。当前没有分页或显式排序；当前前端显示接口返回的数据库分析编号 `history.id`。前端需点击“加载历史”刷新列表，新记录不会自动出现。

## 当前功能与验证范围

截至2026-10-24，已实现：

- 手动技能输入、清洗去重、名称规则匹配和统一成功响应。
- JD模型提取、JSON顶层对象检查、`skills`列表及字符串元素校验。
- `POST /analyze-jd`接收岗位名称，空白岗位名称/JD在提取前拦截；成功匹配记录保存到现有历史表。
- 手动分析与JD分析的数据库保存、提交异常回滚调用及历史查询代码；新增记录保存manual/jd来源，历史响应允许旧记录source为空。
- React“从JD分析”入口、岗位名称空输入提示，以及后端非空文字detail/通用文案两类错误提示。
- 模型请求捕获 `APITimeoutError`、提示并返回 `None`；本地受控端点下实际SDK超时经过业务捕获已有本人运行证据，外部DeepSeek超时未测。业务客户端显式设置30秒网络操作超时、关闭自动重试。

已有本人运行与页面证据：

- 2026-10-24当前版本网页样例 `JD真实闭环验证_20261024_01`：匹配python/mysql、缺少fastapi、66.7%；网络响应正文code为200、message为success，历史出现同名记录及66.7%。此组截图未展示Headers中的HTTP状态，不把正文code当作HTTP状态实测；这是本次真实网页成功样例，区别于此前固定提取验证。
- 实际数据库已新增允许NULL的 `source VARCHAR(20)`；`models.py`、历史响应和 `sql/init.sql` 定义已同步。旧历史响应source为null，页面显示“历史未标记”；新手动样例历史响应source为manual、rate为0.5，页面显示对应来源；新JD样例临时固定提取Python/FastAPI后返回HTTP200、rate为0.5，网页显示JD来源。临时替换已停止，此JD来源样例不验证真实模型提取效果。

- 历史JD解析正反样例、旧版空白JD HTTP400、旧版真实JD HTTP200及网页66.7%结果；不同版本的证据分开，不当作一次完整回归。
- 2026-10-24前端空岗位名称提示；当前后端在有效JD、空格岗位名称下的TestClient HTTP400及“岗位名称不能为空”。
- 固定提取Python/FastAPI后，JD接口实际保存记录；`/history`查回记录并在网页显示50.0%。
- 模拟JD提交异常时返回HTTP500及“数据库保存失败”，Mock回滚方法调用1次；不证明真实故障后的数据库事务状态。
- 前端临时模拟HTTP502：非空文字detail显示具体提示，缺少detail时显示通用提示；不是实际服务器502或SDK超时。
- 来源展示版本人生产构建通过：Vite8.3.1、18模块、198ms，JS产物index-B2nW8GaZ.js。之后仅调整两处中文来源名称，已有更新后的页面截图，未另提供构建回执。本机单次构建时长不外推性能，也不替代部署、lint或全环境复现。
- 离线评估已保留一条完整产品经理JD的两版真实提取输出，以及一个信息不足样本的空技能输出；有人工参考、差集和JSON保存/读回练习。原始第一次仅岗位名的错误输入不纳入完整JD对照。修改稿并无明确更好证据，业务提示词未替换。

2026-10 的 JD 功能中，维护者编写并修订路由、保存顺序、来源映射和错误处理，执行 Swagger、TestClient 和数据库查询。AI 助手定位流程及校验问题，直接提供来源列 SQL、固定提取与 Mock 验证示例。上列运行记录分别标明真实请求、固定提取与受控异常。

### 2026-11-09 验证记录

- `POST /extract-jd` 使用 TestClient 和固定提取结果验证了正常列表、空 JD、合法空列表和提取失败。四组 HTTP 状态依次为 200、400、200、502，提取函数调用三次。测试将规则匹配和数据库依赖设为触发即失败，四组请求均按预期返回。
- 空白技能项校验用本地解析函数复测了空列表、空白项、正常与空白的混合列表及带首尾空格的有效技能。另用 TestClient 和 SDK、数据库替身验证了 `POST /analyze-jd` 收到空白技能项时返回 502，数据库替身的 `add` 和 `commit` 均未调用。
- 用户在页面编辑提取后的岗位要求，再手动重新匹配。`GET /history` 查回对应 `manual` 记录，岗位要求为修改后的技能。

### 2026-12-07 验证与贡献

- 维护者写改双岗位请求模型、路由、输入校验和逐岗结果汇总，并用 Swagger 实测正常 200、岗位要求为空 400。AI 助手解释 `positions` 的列表结构，静态核对字段、循环缩进和岗位名随结果返回的方式。
- 浏览器联调由维护者操作。Network 显示正常 `POST /compare` 200，正常响应和页面的 100.0%、50.0% / 缺 `redis` 一致。B 岗位要求留空由 React 拦截，提示「请填写岗位要求」并清空旧结果，Network 新增请求数为零。

### 2026-12-13 验证与贡献

- 维护者修改一键 JD 的三组提取接线和空必需项拦截，并让匹配器返回实际参评清单。AI 助手核对实现并直接提供固定响应验收代码，维护者亲自执行并提供回执。
- `check_analyze_jd_empty.py` 四组回执通过：提取失败为 502／新增 0 条；只有加分项为 400／新增 0 条；有 Python 必需项但本人只有 Go 为 200／0%／新增 1 条；重复 Python 必需项与 Redis 加分项为 200／100%／参评清单为 `["python"]`／新增 1 条。以上使用模拟提取和内存库。
- 本地运行固定响应回归的命令为 `.\.venv\Scripts\python.exe check_analyze_jd_empty.py`。数据库增改删练习 `test_db.py` 已静态核对为内存 SQLite，运行回执待补。

### 2026-12-14 至 2026-12-15 验证与贡献

- **比较契约。** 维护者为共享匹配器增加任选项及实际候选记录，将 `matched_options` 随比较接口返回，并在浏览器和 Network 验证。真实双岗样例 A 为 16.7%，B 为 20.0%。临时回归中两个候选同时命中，B 仍只计一条，接口返回两个实际候选并支持页面回查证据。AI 助手提供局部提示和静态核对。
- **真实请求。** 手动分析用例返回 HTTP 200、匹配率 50.0%，命中 Python、缺 Redis。一键分析用例返回 HTTP 200、匹配率 100.0%，实际参评项只有 Python。单组提取和三组预览均返回 HTTP 200；在这份输入里，三组预览把 Redis 放入加分组，单组提取把 Redis 放进待人工确认的技能清单。
- **本地连接与 CORS。** `/compare` 的空岗位名返回 HTTP 400，修正后可重试成功；浏览器完成连接拒绝和约 35 秒的受控等待超时验证。以隔离的 8001 后端对照来源，`http://localhost:4173` 的真实浏览器预检返回 400，`http://localhost:5173` 的预检返回 200，带对应的允许来源响应头。

### 2026-12-17 前后端联调记录

- 维护者在浏览器用同一份真实档案对照两份真实 JD，页面显示 A 为 16.7%、B 为 20.0%。确认一项 A 岗缺失后保存快照，同一浏览器刷新后能回查原 ID、两份原文与来源、参评要求、档案版本及该缺口。此实测覆盖前端本地读取链路，比较和分析历史接口沿用上述契约。AI 助手核对截图、前端保存逻辑与后端路由。

### 2026-12-18 验证与贡献

- 维护者修改任选项的分隔和候选清理，并在浏览器实测 `Python或Go`。请求技能仅为 Python，测试岗 A 返回 100%，实际命中候选为 `python`。AI 助手提供正则示例、分步讲解和静态核对。
- AI 助手使用 FastAPI `TestClient` 复验比较接口，覆盖单空格、多空格、无空格、单侧空格、中文整项、零匹配和两候选命中仍按单项计分。固定模型响应验证 `/extract-jd` 的必需项输出、合法空列表、空白 JD 的 400 和提取失败的 502，三组预览仍返回三组。现有一键分析脚本用 SQLite 内存库复验 4 组，均通过。

### 存储升级验证与贡献

- 维护者新增岗位卡、比较快照和个人档案版本的建表脚本、ORM 模型与读写接口，并在前端接入保存和回查。在浏览器复查岗位卡回填，验证一条旧快照两次刷新后的服务端数量为 1，并在无旧快照缓存的窗口回开该记录。档案保存连点时发出一条 POST，返回 HTTP 200。
- AI 助手核对三张新增表的本机 MySQL 结构，使用隔离 SQLite 验证三个接口保存和回查，再使用本机接口只读核对原岗位卡和比较快照以及档案版本顺序。档案实测保存后，当前版为测试档案3，上一版为测试档案2。

### 2026-12-21 验证与贡献

- 本轮助手核对了比较快照的新可选字段及既有 `POST /compare-snapshot`、`GET /compare-snapshot` 封装。前端对来源、证据和部分覆盖说明的保存、回查步骤见 [前端 README](https://github.com/PurL0ve/ai_analyzer_frontend/blob/master/README.md#保存并回开岗位卡与比较快照)。
- 助手运行 SQLite 内存库 CRUD 和四组现有 JD 分析用例，均通过。另用模拟 SDK 验证生产提取和离线评估两个入口，确认缺失或空白的 DeepSeek 密钥在创建客户端前被拦截，有显式配置时使用该配置。没有发起真实模型请求。当前工作区密钥校验代码的具体编写分工待核实。

### 2026-12-23 PDF 导入验证与贡献

- 维护者编写并联调了 PDF 导入接口和提取函数，亲自上传 ABB AN511 Rev A 中文手册。接口读取 1,206,982 字节，返回 24 页及 168 个片段。浏览器内核对片段 53、91 的出处，分别对应 PDF 第 4、9 页。
- 维护者先提交不可解析样本，得到 HTTP 400 及中文提示，随后重新上传 ABB 手册，得到 HTTP 200、24 页和 168 个片段。
- AI 助手讲解请求体、按页切片和异常处理，提供局部代码提示、验证命令并核对源码。上述接口请求和浏览器操作由维护者执行。

### 2026-12-24 至 2026-12-25 BM25 检索验证与贡献

- 维护者编写中文字符二元组和英数段分词、词频与文档频次统计、IDF 和平均文档长度计算、BM25 评分及候选排序逻辑，实现 `/rag/search` 接口，并运行分词与评分练习、联调知识库搜索。AI 助手讲解正则表达式与评分公式，提供局部提示和截取前五条结果的写法，核对源码并在隔离环境验证接口。
- 维护者在 ABB AN511 Rev A 中文手册（24 页、168 片段）上完成五道有答案题、两道缺资料题及三个边界样本的浏览器实测。前五条候选出处命中 4/5（80%），片段 53 的原页核对为第 4 页。两道缺资料题的候选未提供所问的具体测量值或安装尺寸。
- AI 助手以同一份原件和项目计算函数复跑七题，候选名次、页码、编号和分数均与浏览器截图一致。对 `/rag/search` 的隔离 TestClient 验证覆盖正常查询、空查询、无片段、无匹配及七条命中取前五。Python 语法检查通过。
- 未命中的第 4 道有答案题在第 24 页。信号名 `Error` 横跨 180 字符切分边界的片段 165、166，而 165 未进入前五。该样例作为后续检索对照的已知限制。

### 2026-12-26 至 2026-12-29 RAG 与模块化验证

- 维护者编写并修订带引用回答、JSON 和引用校验、语义判定、重叠分块及 PDF 预处理逻辑，运行固定题检索和真实模型问答。维护者还将 PDF 解析、BM25 检索和回答逻辑拆为三个服务模块，集中管理请求模型，将 15 个接口迁移到五组路由。AI 助手讲解实现机制，提供局部或完整参考代码，核对源码、编写隔离验证脚本并协助排错。
- 固定 ABB AN511 Rev A 中文手册仍为 24 页。旧版 168 片段的五道有答案题 Top-5 出处命中 4/5，中间分块版 120 片段为 5/5，预处理后 77 片段为 5/5；第 4 题的完整 `Error` 在片段 76、第 24 页，维护者确认浏览器打开该页。2026-12-28 五道正向真实模型回答共八个要点的引用经人工核对，语义判定为 supported；这是固定样本回归结果。迁移后维护者重新生成第 4 题，引用与语义状态仍正常。
- 2026-12-29 维护者在最终后端入口执行路由回归：15 路由、55 组隔离 HTTP、原 36 组对照、阶段一完整回归及原 JD 四组用例均通过。验证使用 SQLite 和模型模拟，并核对 OpenAPI、路由顺序与兼容对象身份。维护者另外运行 `python -B test_db.py`，SQLite 内存库 CRUD 通过；两项回归均未使用生产数据库或真实模型。
- 本次保留根 `rag_answer.py` 及 `main.py` 的既有兼容导入，因为当前 JD 回归和模块迁移验证工具仍复用这些入口。RAG 的实际服务和五组路由已拆分，API 契约经原基线对照验证。

### 2026-12-30 资料不足拒答验证与贡献

- 维护者编写并修订缺失证据生成与校验逻辑，增加结构化生成入口，保留返回列表的兼容入口，联调可选的 `refusal` 响应字段。首次实测只返回通用拒答文案，维护者调整提示词、拦截笼统回复，改由后端拼接具体缺失信息并复验。AI 助手讲解流程、提供局部代码、核对源码并编写隔离测试脚本，另经授权直接移动过一处提示词。
- 维护者亲自执行 17 项隔离 FastAPI HTTP 专项测试，覆盖支持回答、资料不足反馈、无候选零模型请求、全部及部分语义过滤、无效缺失字段、无效引用、生成及语义服务失败、空问题/文档和原搜索接口，全部通过。测试使用模拟模型及隔离应用。
- 同一份 24 页、77 片段 ABB 中文手册的两道缺资料题真实拒答 2/2、一例无关查询 1/1，通过正向第 4 题回归：`Error`、片段 76/第 24 页、`supported`，且维护者确认原页跳转。两道拒答均明确缺少的实测数据或安装距离证据，未猜测数值。该验收限于上述固定语料和样例。

### 2026-12-31 人岗缺口与知识库联调

- 维护者回查两张既有真实岗位卡及同一历史比较快照，确认惠州 A 岗 1/6（16.7%）、深圳 B 岗 1/5（20.0%），从 A 岗已确认缺失的「运动控制卡」进入知识库，再验证未保存快照的实时比较入口。关联信息与查询预填正确，实时入口无历史快照 ID，旧拒答与检索结果被清理。实时比较使用手填技能，不能据此推定真实个人档案的证据质量。
- 固定 ABB AN511 Rev A 中文手册 24 页、77 片段，维护者点击真实生成回答。Q03 无可用原点传感器或探针时可考虑扭矩回零，精度可能较低，三个要点的语义判定均为 supported，引用第 14 页片段 52 可打开原页。N02 询问原点开关至负向机械行程端点的距离，因缺少具体工程参数或运动配置资料而明确拒答，未猜测毫米数。拒答后原历史快照关联保留。
- 维护者另由顶部知识库手动搜索 Home to Torque，得到五条候选；前端新增只读档案/技能证据预览及缺失技能排版，生产构建和 15 项技能纯函数测试通过。上述为本次浏览器联调和前端回归；后端接口及存储结构沿用已有版本，本轮未另行重跑 12 月 30 日的 17 项后端隔离 HTTP 测试。AI 助手提供教学、局部提示、静态核对及证据归档，维护者编写前端源码并亲自实测。

### 2027-01-02 纯向量检索与 BM25 对照

**网页仍使用 BM25。** `POST /rag/search` 和 `POST /rag/answer` 都调用 `bm25_search`。本次用独立脚本评测纯向量检索，比较同一问题的证据在两组候选中的位置。脚本不调用生成模型，也不执行回答校验或拒答流程。

#### 在本地复跑

1. 按「环境与依赖」安装后端依赖。评测使用 `sentence-transformers==6.3.0` 和 `BAAI/bge-small-zh-v1.5`。首次加载需能下载模型文件，编码在本机 CPU 上执行。
2. 在 `evaluate_vector_search.py` 中将 `file_path` 改为本机 PDF 路径，将 `query` 设为下表中一道题的完整文本。脚本每次只处理一题，换题后需重新运行。
3. 在后端根目录运行以下命令，无需启动网页或数据库。

```powershell
.\.venv\Scripts\python.exe -B .\evaluate_vector_search.py
```

脚本通过 `read_pdf` 复用原分块流程，按片段顺序提取文本，用同一个模型编码问题和片段。实测问题向量形状为 `(512,)`，片段矩阵形状为 `(77, 512)`。`vector_search` 逐条计算余弦相似度，按得分降序取前 5 条。返回对象保留 `docId`、`page`、`chunkNo`、`score`、`text`。终端先打印候选数量，再按排名打印页码、片段编号、得分和原文。

#### 固定样本结果

使用同一份 `ABB_AN511_RevA_CN.pdf`（24 页、77 个片段），SHA-256 为 `D313750D9042EF4298CFC52CAD9D7E78D23700B3E1964835652DEAE3FB98D52B`。BM25 采用 2026-12-28 预处理后的基线。两列均记录首个能支持题目所需要点的候选名次和片段编号，不直接比较两种算法的分值。

| 编号 | 固定问题 | BM25 | 纯向量 |
| --- | --- | --- | --- |
| Q01 | 基于 PLC 的回零和基于驱动器的回零，分别由谁规划回零过程？ | 第 1 名，片段 6 | 第 1 名，片段 6 |
| Q02 | 手册列了两种让 PLC 通过 EtherCAT 连接到轴的方式。若希望使用板载 EtherCAT，应该选哪种 PLC？ | 第 2 名，片段 27 | 第 1 名，片段 27 |
| Q03 | 没有可用的原点传感器或探针传感器时，手册提出可以考虑哪种回零方法？它如何描述这种方法的精度？ | 第 1 名，片段 52 | 第 3 名，片段 52 |
| Q04 | 在更完整的回零程序里，应检查功能块的哪个输出信号来检测回零失败？ | 第 1 名，片段 76 | 第 2 名，片段 76 |
| Q05 | 手册的虚拟原点传感器示例中，回零完成后，轴状态机进入什么状态，「回零完成」框变成什么颜色？ | 第 1 名，片段 74 | 第 1 名，片段 75 |
| N01 | ABB 示例中的 E530 轴如果连续回零 100 次，原点位置的最大偏差是多少毫米？ | 前五缺实测偏差 | 前五缺实测偏差 |
| N02 | ABB 示例中，E530_EC_0 轴的原点开关距离负向机械行程端点多少毫米？ | 前五缺安装距离 | 前五缺安装距离 |

- 五道有答案题中，BM25 首条命中 4/5，纯向量首条命中 3/5，两者 Top-5 出处命中均为 5/5。Q05 的两个片段都写明状态机静止、完成框变绿，各计一次命中。结果仅适用于本手册和这组问题。
- Q02 的板载 EtherCAT 型号在纯向量结果中提前一位。Q03 的纯向量首条要求连接传感器，与题设不符。Q04 的首条说明 `DONE`，第二条才给出检测失败所需的 `Error`。
- 两道缺资料题单独观察。即使没有所求数值，当前实现仍会从 77 个片段中返回得分最高的 5 条。锁存延迟、输入通道和回零方式编号都不能证明所问的毫米数。
- 维护者编写余弦相似度、输入校验、候选排序和评测脚本，运行小样本及固定七题，并在浏览器回归原有 BM25 搜索。AI 助手讲解向量编码和余弦计算，提供局部提示与测试命令，核对源码、输出和基线，整理对照结果。

## 已知限制与待完善

- JD 与手动分析共用历史表，旧记录保留未知来源。历史记录保存每次匹配使用的技能及来源。页面维护原始提取清单与增删对照，并在手动匹配结果卡中显示本次提交的岗位要求。历史表保存实际用于匹配的技能及分析来源。历史查询目前一次返回全部记录，顺序未指定。
- 当前版本已有一次“浏览器→真实模型提取→数据库保存→历史展示”成功样例；该样例不替代完整回归、独立实现或全部异常路径验收。来源字段另用手动分析与固定提取JD样例验证，未为来源标记再次调用真实模型。
- 本地实际 SDK 超时转换与业务捕获已有验证。12 月 15 日有真实 JD 成功请求及浏览器受控超时记录；外部 DeepSeek 超时、实际 SDK 超时到 HTTP 502 的同次链路、上游异常下的失败历史增量仍待验证。30 秒／零重试是 SDK 配置，接口总耗时另行评估。
- 提取内容是否忠于 JD 原文仍需用标注样本核对。2026-12-29 浏览器中，一组自然语言 JD 被提取为带修饰词技能并混入学历，精确匹配为 0%；改用逐行列出技能的对照样例后为 100%。当前提取路径对限流、上游 5xx 和空 `choices` 缺少专项处理与回归验收。
- 离线评估保留小样本。维护者运行差集对照与 JSON 保存、读回；AI 助手讲解集合转换及差集并提供函数接口提示。提示词改进、整体效果、调用成本和准确率仍待更多证据。
- 尚未完成全新环境安装、初始化和运行的完整复现，以及公开部署或多用户认证/数据隔离验收。
- 独立保存的技能清单与逐项技能证据保留在各自浏览器。确认入档时保存当时的技能与证据副本。RAG 已接通 PDF 导入、文本分块、BM25 关键词检索、带引用回答、语义校验及资料不足拒答。当前检索与回答都使用客户端提交的本次导入片段。固定缺资料与无关查询已通过本轮专项验收；其他文档和问题的拒答效果、真实模型语义判定稳定性、文档与问答结果持久化、向量检索接入业务接口、混合检索与重排及工具执行型 Agent 待完善。岗位缺口关联当前由前端状态维护，旧快照的数据库回查已验证；问答关联的保存及刷新回查没有数据库实测证据。
