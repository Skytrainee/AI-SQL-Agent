# 基于 LLM 的 SQL 生成系统（Streamlit Demo）

## 环境要求

- Python 3.10+
- 项目根目录下存在 `ecommerce.db`（见下方「初始化数据库」）
- 可访问的大语言模型 API（可选；无 Key 时为离线演示模式）

## 初始化数据库

仓库不包含 `.db` 文件（见 `.gitignore`）。克隆后在本项目根目录执行其一即可：

```bash
sqlite3 ecommerce.db < ecommerce.sqlite.sql
```

Windows PowerShell 若无 `sqlite3` 命令，可用 Python：

```powershell
python -c "import sqlite3; open('ecommerce.db','wb').close(); c=sqlite3.connect('ecommerce.db'); c.executescript(open('ecommerce.sqlite.sql',encoding='utf-8').read()); c.close()"
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 无 API Key 也能演示（默认）

未设置 `OPENAI_API_KEY` 时，应用自动进入 **离线演示模式**：从本地 `ecommerce.db` 读取真实 Schema，并用内置规则匹配三个示例问题（及兜底查询），**不调用任何大模型接口**，完整展示「自然语言 → SQL → 执行 → 表格」。

- 强制离线（即使已配置 Key）：`AI_SQL_DEMO_MODE=1`
- 接入真实 LLM：配置 `OPENAI_API_KEY` 后重启应用即可自动切换

## 配置 API（可选）

在运行前设置环境变量（PowerShell 示例）：

```powershell
$env:OPENAI_API_KEY = "你的密钥"
# 可选：自建兼容网关或 Azure 等
# $env:OPENAI_BASE_URL = "https://api.openai.com/v1"
# 可选：指定模型
# $env:LLM_MODEL = "gpt-4o-mini"
```

自行注册可用的低门槛服务（需本人申请 Key，本仓库不提供密钥）：如 [Groq](https://console.groq.com/) 免费额度、本地 [Ollama](https://ollama.com/) + OpenAI 兼容地址等。

## 启动应用

在项目根目录执行：

```bash
streamlit run app.py
```

浏览器会自动打开交互页面。主区域为双栏布局：左侧输入与示例问题，右侧为数据库 Schema；下方依次为生成 SQL、解释说明与查询结果。侧边栏可配置模型名称。

### 访问地址说明

- **本机**：启动后默认 **[http://localhost:8501](http://localhost:8501)**（或终端里打印的 Local URL）。
- **局域网其他设备**：可启动时加 `streamlit run app.py --server.address 0.0.0.0`，再用本机 IP 访问（如 `http://192.168.x.x:8501`）。
- **公网临时隧道**：可自行安装 [ngrok](https://ngrok.com/) 等工具把本机 8501 端口映射为 HTTPS 链接（演示面试常用）。
- **长期公网托管**：将代码推送到 GitHub，使用 [Streamlit Community Cloud](https://streamlit.io/cloud) 部署（需账号与仓库，数据库需改为可挂载文件或远程库）。

## 文件说明

| 文件 | 说明 |
|------|------|
| `app.py` | 入口：编排「读 schema → 调模型 → 执行 SQL → 渲染页面」 |
| `ui_sections.py` | 页面样式与各区块渲染函数 |
| `schema_service.py` | 读取 Schema 快照（供 LLM 与 UI） |
| `prompts.py` | 构造 system/user 消息（便于后续多轮追问扩展） |
| `llm_client.py` | 调用模型、解析 JSON、规范化结果 |
| `sql_runner.py` | 安全校验并执行 SELECT |
| `hooks.py` | 预留：SQL 风险检测、多轮上下文、结果总结 |
| `runtime_config.py` | 判断离线演示 / API 模式 |
| `offline_demo.py` | 无 Key 时的预设 SQL 与说明文案 |
| `db_utils.py` | 底层 SQLite 连接、PRAGMA 自省、`validate_select_only` |
| `ecommerce.sqlite.sql` | 建库与演示数据脚本；用于生成 `ecommerce.db` |

## 推送到 GitHub（开源）

1. 在 GitHub 新建空仓库（不要勾选自动添加 README，避免首次推送冲突）。
2. 在本项目根目录执行（将 URL 换成你的仓库地址）：

```bash
git init
git add .
git commit -m "Initial commit: AI SQL Agent Streamlit demo"
git branch -M main
git remote add origin https://github.com/你的用户名/你的仓库名.git
git push -u origin main
```

3. **切勿**将 `.env`、`OPENAI_API_KEY`、个人 `secrets.toml` 提交进仓库；密钥只用环境变量或 Streamlit Secrets 配置。

若远程仓库已有 README/LICENSE，可先 `git pull origin main --allow-unrelated-histories` 再推送，或按 GitHub 页面提示操作。

## 安全说明

本 Demo 仅允许单条 `SELECT` / `WITH ... SELECT`，并对常见 DML/DDL 关键字做拒绝。生产环境请配合权限、审计与参数化策略进一步加固。
