"""
Lightweight i18n for PETP webapp.
Locale priority: session > ?lang= query param > Accept-Language header.
Supported locales: 'en', 'zh' (default).
"""
from flask import request, session

TRANSLATIONS: dict[str, dict[str, str]] = {
    # ── Navigation ───────────────────────────────────────────────
    "nav_home":        {"en": "Home",        "zh": "首页"},
    "nav_docs":        {"en": "Docs",        "zh": "文档"},
    "nav_fileviewer":  {"en": "File Viewer 🔒", "zh": "文件管理 🔒"},
    "nav_github":      {"en": "GitHub",      "zh": "GitHub"},
    "nav_signout":     {"en": "Sign Out",    "zh": "退出"},

    # ── Index — hero ─────────────────────────────────────────────
    "index_overline":  {
        "en": "MCP Tool Server · Task Orchestration · LLM-Native · Portable Headless Runtime",
        "zh": "MCP 工具服务器 · 任务编排 · LLM 原生 · 便携无头运行时",
    },
    "index_title": {
        "en": "Turn any workflow into an MCP tool — callable by any Agent.",
        "zh": "将任意工作流变成 MCP 工具 — 可被任何 Agent 调用。",
    },
    "index_hero_text": {
        "en": "PETP is a pipeline execution runtime that exposes every automation as a typed MCP tool. AI agents can discover, invoke, and chain your real business operations — while processors inside each task can call LLMs themselves for intelligent decision-making. Author and test flows visually in the desktop GUI, then run them anywhere with the split-out <strong>portable</strong> runtime — a self-contained, lightweight engine that executes a single flow headless (including browser automation), making it a natural fit for RPA. V1.5.2 runs on Python 3.15.3 and supports image input for vision-capable LLMs and conditional flow control.",
        "zh": "PETP 是一个流水线执行运行时，将每个自动化任务暴露为带类型的 MCP 工具。AI Agent 可以发现、调用并编排你的真实业务操作——同时任务内部的处理器也可以自主调用 LLM 进行智能决策。流程在桌面 GUI 中可视化编辑与测试，再借助分离出的 <strong>便携（portable）</strong>运行时随处运行——一个自包含的轻量引擎，可 headless 执行单个流程（含浏览器自动化），作为 RPA 任务极为合适。V1.5.2 使用 Python 3.15.3，支持向视觉大模型传入图像以及条件流程控制。",
    },
    "index_cta_primary":   {"en": "Explore Architecture", "zh": "了解架构"},
    "index_cta_secondary": {"en": "Browse Shared Files",  "zh": "浏览共享文件"},

    # ── Index — metrics ──────────────────────────────────────────
    "metric_llm_inside":   {"en": "LLM Inside",   "zh": "内置 LLM"},
    "metric_llm_desc":     {"en": "processors can call LLMs", "zh": "处理器可调用 LLM"},
    "metric_scenario":     {"en": "Any Scenario",  "zh": "任意场景"},
    "metric_scenario_desc":{"en": "personal & enterprise toolsets", "zh": "个人与企业工具集"},

    # ── Index — MCP banner ───────────────────────────────────────
    "mcp_banner_title": {
        "en": "Every Execution becomes an MCP Tool",
        "zh": "每个执行任务都自动成为 MCP 工具",
    },
    "mcp_banner_text": {
        "en": "PETP starts an MCP server that advertises all configured executions as named tools with typed input/output schemas. Any MCP-compatible LLM client — Claude, Cursor, VS Code Copilot, or your own agent — can <strong>discover and invoke</strong> your real business workflows without any extra glue code.",
        "zh": "PETP 启动 MCP 服务器，将所有已配置的执行任务注册为带有类型化输入/输出 Schema 的命名工具。任何支持 MCP 的 LLM 客户端——Claude、Cursor、VS Code Copilot 或自定义 Agent——均可<strong>发现并调用</strong>你的真实业务流程，无需任何额外代码。",
    },
    "mcp_server_label": {"en": "MCP Server",             "zh": "MCP 服务器"},
    "mcp_server_desc":  {"en": "expose executions as tools", "zh": "将执行任务暴露为工具"},

    # ── Index — arch flow ────────────────────────────────────────
    "arch_title":       {"en": "Request-to-Result flow", "zh": "请求到结果的完整流程"},
    "arch_mcp_client":  {"en": "MCP Client",             "zh": "MCP 客户端"},
    "arch_mcp_client_desc": {
        "en": "Claude · Claude Code · Copilot<br>PETP self-call · any HTTP Streaming MCP client",
        "zh": "Claude · Claude Code · Copilot<br>PETP 自调用 · 任意 HTTP Streaming MCP 客户端",
    },
    "arch_mcp_server":      {"en": "MCP Server",      "zh": "MCP 服务器"},
    "arch_mcp_server_desc": {"en": "tools/list · tools/call<br>", "zh": "tools/list · tools/call<br>"},
    "arch_petp_runtime":    {"en": "PETP Runtime",    "zh": "PETP 运行时"},
    "arch_petp_desc":       {"en": "Pipeline → Execution → Tasks", "zh": "流水线 → 执行 → 任务"},
    "arch_processors":      {"en": "Processors",      "zh": "处理器"},
    "arch_processors_desc": {"en": "Selenium · HTTP · SSH · LLM · Email…", "zh": "Selenium · HTTP · SSH · LLM · 邮件…"},
    "arch_result":          {"en": "JSON Result",     "zh": "JSON 结果"},
    "arch_result_desc":     {"en": "Typed output returned to LLM", "zh": "结构化输出返回给 LLM"},

    # ── Index — feature cards ────────────────────────────────────
    "feat_divider":          {"en": "Core Capabilities",      "zh": "核心能力"},
    "feat_orch_title":       {"en": "Flexible Orchestration", "zh": "灵活编排"},
    "feat_orch_desc":        {"en": "Chain any mix of processors in a single execution. Conditional jump with <code>GO_TO_TASK</code>, loop with programmatic break / continue via <code>loop_condition</code>, or branch on LLM output — all in YAML, no code required.", "zh": "在单次执行中自由组合任意处理器。通过 <code>GO_TO_TASK</code> 条件跳转、<code>loop_condition</code> 编程式 break / continue，或基于 LLM 输出分支——全部用 YAML 配置，无需编写代码。"},
    "feat_llm_title":        {"en": "LLM Inside Tasks",       "zh": "任务内置 LLM"},
    "feat_llm_desc":         {"en": "Any task step can invoke an LLM processor: summarise, classify, generate, or decide. Results flow as variables into downstream steps.", "zh": "任意任务步骤均可调用 LLM 处理器：摘要、分类、生成或决策。结果作为变量流入下游步骤。"},
    "feat_toolset_title":    {"en": "Tool-Set per Scenario",  "zh": "场景化工具集"},
    "feat_toolset_desc":     {"en": "Package a curated set of executions for a specific domain — procurement, finance, DevOps, HR — and expose them as a focused MCP tool-set.", "zh": "为特定领域（采购、财务、DevOps、HR）打包精选执行任务，作为聚焦的 MCP 工具集对外暴露。"},
    "feat_pe_title":         {"en": "Personal & Enterprise", "zh": "个人与企业"},
    "feat_pe_desc":          {"en": "Run a personal assistant on your laptop, or deploy enterprise tool-sets on Docker. Same engine, same YAML, different scale.", "zh": "在笔记本上运行个人助手，或将企业工具集部署到 Docker。同一引擎，同一 YAML，不同规模。"},
    "feat_editor_title":     {"en": "Visual Editor with Undo / Redo", "zh": "可视化编辑器（撤销 / 重做）"},
    "feat_editor_desc":      {"en": "GUI editor with full undo / redo and snapshot history. 5 color themes including System (auto-follows OS dark / light mode). Status bar shows execution events in real time — start, done with duration, errors, and manual stops. Search &amp; highlight logs (Ctrl+F). Right-click the task grid for processor usage and reference lookup.", "zh": "图形编辑器支持完整撤销 / 重做与快照历史。5 套配色主题，含 System（自动跟随系统深浅色模式）。状态栏实时展示执行事件——启动、完成耗时、错误和手动停止。日志搜索高亮（Ctrl+F）。任务网格右键可查看处理器用法与引用查找。"},
    "feat_ai_gen_title":     {"en": "AI Execution Generator", "zh": "AI Execution生成器"},
    "feat_ai_gen_desc":      {"en": "Generate and modify task flows through natural language. Multi-turn chat with LLM, expandable Processor browser with search, selective context to save tokens. One-click MCP tool description generation with smart merge. AI-powered error analysis with fix suggestions. Vision model support for image understanding via Ollama. Supports 11 LLM providers — only <code>ai_provider</code> config needed.", "zh": "通过自然语言生成和修改任务流程。多轮 LLM 对话、可展开的 Processor 浏览器（支持搜索）、选择性上下文节省 Token。一键生成 MCP 工具描述并智能合并。AI 驱动的错误分析与修复建议。通过 Ollama 支持视觉模型图像理解。支持 11 家 LLM 供应商——只需配置 <code>ai_provider</code>。"},
    "feat_portable_title":   {"en": "Portable Runtime", "zh": "便携运行时（Portable）"},
    "feat_portable_desc":    {"en": "A self-contained, lightweight task-processing engine split out of PETP — runs a single Execution headless (including Selenium browser automation), decoupled from the GUI and HTTP layers. Ideal for RPA: author and test the flow visually in the PETP desktop GUI, then run it lightweight in <code>portable/</code>. <code>cp -r</code> it into any Python project (<code>from portable.petp_run import run</code>) or <code>cf push</code> it to Cloud Foundry. The engine and YAML format are shared, so a GUI-authored Execution runs unchanged — no conversion.", "zh": "从 PETP 中分离出来的自包含轻量任务处理引擎——可脱离 GUI 与 HTTP 层、headless 地运行单个 Execution（含 Selenium 浏览器自动化），作为 RPA 任务极为合适：流程在 PETP 桌面 GUI 中可视化编辑、测试，再在 <code>portable/</code> 中轻量化运行。可 <code>cp -r</code> 到任意 Python 项目（<code>from portable.petp_run import run</code>）或 <code>cf push</code> 到 Cloud Foundry。两边共用同一套引擎与 YAML 格式，GUI 编辑的 Execution 零转换直接运行。"},

    # ── Index — AI workflow ──────────────────────────────────────
    "ai_flow_divider":       {"en": "AI-Powered Workflow",     "zh": "AI 驱动工作流"},
    "ai_flow_step1_title":   {"en": "Describe",               "zh": "描述"},
    "ai_flow_step1_desc":    {"en": "Tell AI what you want in natural language — create new or modify existing Execution flows through multi-turn chat.", "zh": "用自然语言告诉 AI 你想要什么——通过多轮对话创建新 Execution 或修改已有流程。"},
    "ai_flow_step2_title":   {"en": "Generate",               "zh": "生成"},
    "ai_flow_step2_desc":    {"en": "AI builds task flows from 80+ processor types. Browse, search, and selectively include processor context to save tokens.", "zh": "AI 从 80+ 处理器类型中构建任务流程。支持浏览、搜索并选择性包含处理器上下文以节省 Token。"},
    "ai_flow_step3_title":   {"en": "Publish",                "zh": "发布"},
    "ai_flow_step3_desc":    {"en": "One-click MCP tool description generation. Auto-extracts input/output schema and generates agent-friendly descriptions. Smart merge preserves existing config.", "zh": "一键生成 MCP 工具描述。自动提取输入/输出 Schema，生成 Agent 可理解的描述。智能合并不覆盖已有配置。"},
    "ai_flow_step4_title":   {"en": "Auto-Fix",               "zh": "自动修复"},
    "ai_flow_step4_desc":    {"en": "When execution fails, AI analyzes the error in context — pinpoints root cause, suggests fixes, and opens AI Assist pre-filled with the diagnosis.", "zh": "执行失败时，AI 自动分析上下文错误——定位根因、建议修复方案，并预填诊断结果打开 AI 助手。"},
    "ai_flow_footer":        {"en": "All AI features activate with a single config: <code>ai_provider</code>. Supports 11 LLM providers including DeepSeek, Claude, Gemini, and OpenAI-compatible.", "zh": "所有 AI 功能只需一项配置：<code>ai_provider</code>。支持 11 家 LLM 供应商，包括 DeepSeek、Claude、Gemini 及 OpenAI 兼容接口。"},

    # ── Index — scenarios ────────────────────────────────────────
    "scenario_divider":    {"en": "Scenario Examples",        "zh": "场景示例"},
    "scenario_proc_name":  {"en": "Procurement Automation",   "zh": "采购自动化"},
    "scenario_proc_desc":  {"en": "Download sourcing request documents, merge contracts by creation date, classify by type using LLM, then send a summary email — all triggered by a single Claude message.", "zh": "下载采购申请文件、按创建日期合并合同、通过 LLM 分类，最后发送摘要邮件——全部由一条 Claude 消息触发。"},
    "scenario_fin_name":   {"en": "Finance Report Builder",   "zh": "财务报表生成"},
    "scenario_fin_desc":   {"en": "Pull data from multiple spreadsheets via SSH/SFTP, merge and pivot, call an LLM to write the executive summary section, and export as a final Excel report.", "zh": "通过 SSH/SFTP 从多个表格拉取数据，合并透视，调用 LLM 撰写执行摘要，最终导出 Excel 报表。"},
    "scenario_devops_name":{"en": "DevOps Task Toolkit",      "zh": "DevOps 工具集"},
    "scenario_devops_desc":{"en": "Expose CI pipeline triggers, deployment scripts, log fetchers, and health-checks as MCP tools. Let Copilot or a chat agent coordinate complex release workflows.", "zh": "将 CI 触发、部署脚本、日志拉取和健康检查暴露为 MCP 工具，让 Copilot 或对话 Agent 协调复杂发布流程。"},
    "scenario_pa_name":    {"en": "Personal Productivity",    "zh": "个人生产力"},
    "scenario_pa_desc":    {"en": "A lightweight personal MCP tool-set on your MacBook: web scraping, local file management, calendar data extraction, and LLM-powered daily brief generation.", "zh": "MacBook 上的轻量个人 MCP 工具集：网页抓取、本地文件管理、日历数据提取与 LLM 驱动的每日简报生成。"},
    "scenario_mcp_name":   {"en": "On-Device AI + MCP Tools", "zh": "端侧 AI + MCP 工具"},
    "scenario_mcp_desc":   {"en": "Deploy PETP as a Docker-based MCP Tool Server on your NAS. Connect from on-device AI apps (e.g. LSnote with Gemma 4 on-device model) to call tools on demand — web scraping, document processing, email sending — all without cloud round-trips.", "zh": "将 PETP 打包为 Docker 镜像部署到 NAS 作为标准 MCP Tool Server。端侧 AI 应用（如内嵌 Gemma 4 模型的 LSnote）按需调用工具——网页抓取、文档处理、邮件发送——无需云端中转。"},

    # ── Index — stats ────────────────────────────────────────────
    "stat_processors": {"en": "Built-in processor types", "zh": "内置处理器类型"},
    "stat_ai":         {"en": "AI/LLM providers",         "zh": "AI/LLM 供应商"},
    "stat_modes":      {"en": "Running modes",            "zh": "运行模式"},
    "stat_cron":       {"en": "Cron scheduling",          "zh": "定时调度"},

    # ── Index — How It Works ─────────────────────────────────────
    "howto_divider":     {"en": "How It Works",                       "zh": "工作原理"},
    "howto_step1_title": {"en": "Define",                             "zh": "定义"},
    "howto_step1_desc":  {"en": "Configure tasks visually in GUI or write YAML directly", "zh": "在 GUI 中可视化配置任务，或直接编写 YAML"},
    "howto_step2_title": {"en": "Run",                                "zh": "运行"},
    "howto_step2_desc":  {"en": "Desktop, headless service, or Docker container", "zh": "桌面应用、后台服务或 Docker 容器"},
    "howto_step3_title": {"en": "Integrate",                          "zh": "集成"},
    "howto_step3_desc":  {"en": "Expose as MCP tools for AI agents to discover and invoke", "zh": "暴露为 MCP 工具，供 AI Agent 发现与调用"},

    # ── Index — YAML example ─────────────────────────────────────
    "yaml_section_title": {"en": "Simple Configuration",              "zh": "简洁配置"},
    "yaml_section_desc":  {"en": "Define a complete automation in YAML — no code, no SDK, just declare what to do.", "zh": "用 YAML 定义完整自动化——无需代码，无需 SDK，只需声明要做什么。"},

    # ── Index — bottom CTA ───────────────────────────────────────
    "cta_home_title": {
        "en": "Build your own MCP tool-set with PETP",
        "zh": "用 PETP 构建你的专属 MCP 工具集",
    },
    "cta_home_text": {
        "en": "Define executions in YAML, start the MCP server, and any LLM agent can immediately discover and orchestrate your real-world workflows. No SDK. No boilerplate.",
        "zh": "用 YAML 定义执行任务，启动 MCP 服务器，任何 LLM Agent 即可立刻发现并编排你的真实工作流。无需 SDK，无需样板代码。",
    },
    "cta_learn_more": {"en": "Learn how it works", "zh": "了解工作原理"},

    # ── About — header ───────────────────────────────────────────
    "about_overline": {"en": "Technical Reference",                     "zh": "技术参考文档"},
    "about_title":    {"en": "PETP — Pipeline · Execution · Task · Processor", "zh": "PETP — 流水线 · 执行 · 任务 · 处理器"},
    "about_hero_text":{
        "en": "A Python-based configurable task runner, execution engine, and MCP Tool Server. <strong>PET</strong> = <strong>P</strong>ipeline-<strong>E</strong>xecution-<strong>T</strong>ask, the hierarchical model. The trailing <strong>P</strong> = <strong>P</strong>rocessor, handling each task one-to-one.",
        "zh": "基于 Python 的可配置任务运行器、执行引擎和 MCP 工具服务器。<strong>PET</strong> = <strong>P</strong>ipeline-<strong>E</strong>xecution-<strong>T</strong>ask，层级模型。末尾的 <strong>P</strong> = <strong>P</strong>rocessor，与每个任务一一对应。",
    },

    # ── About — sections ─────────────────────────────────────────
    "about_processor_lib":    {"en": "Processor Library",         "zh": "处理器库"},
    "about_running_modes":    {"en": "Running Modes",             "zh": "运行模式"},
    "about_quickstart_title": {"en": "Quick Start",               "zh": "快速开始"},
    "about_first_run_title":  {"en": "Run Your First Execution in 4 Steps", "zh": "4 步运行你的第一个执行任务"},
    "about_mcp_screenshots_title": {"en": "AI Agent Integration in Action", "zh": "AI Agent 集成实战"},
    "about_http_mcp":         {"en": "HTTP Service & MCP Endpoints", "zh": "HTTP 服务与 MCP 端点"},
    "about_http_server_label":{"en": "Built-in HTTP server — port 8866", "zh": "内置 HTTP 服务器 — 端口 8866"},
    "about_dep_groups":       {"en": "Dependency Groups",         "zh": "依赖分组"},
    "about_project_struct":   {"en": "Project Structure",         "zh": "项目结构"},
    "about_changelog":        {"en": "Changelog",                 "zh": "更新日志"},
    "about_changelog_show_earlier": {"en": "Show earlier updates", "zh": "显示更早的更新"},

    # ── About — table headers ────────────────────────────────────
    "th_category":    {"en": "Category",    "zh": "分类"},
    "th_capability":  {"en": "Capabilities","zh": "能力"},
    "th_method":      {"en": "Method",      "zh": "方法"},
    "th_endpoint":    {"en": "Endpoint",    "zh": "端点"},
    "th_description": {"en": "Description", "zh": "说明"},
    "th_dir":         {"en": "Directory / File", "zh": "目录 / 文件"},
    "th_date":        {"en": "Date",        "zh": "日期"},
    "th_whatsnew":    {"en": "What's New",  "zh": "更新内容"},

    # ── About — running mode cards ───────────────────────────────
    "mode_desktop_title": {"en": "Desktop GUI",          "zh": "桌面 GUI"},
    "mode_desktop_desc":  {"en": "Full visual runtime with wxPython UI. Interactive RPA, local development, manual execution trigger.", "zh": "基于 wxPython 的完整可视化运行时。支持交互式 RPA、本地开发和手动触发执行。"},
    "mode_bg_title":      {"en": "Background / Headless","zh": "后台 / JOB模式"},
    "mode_bg_desc":       {"en": "No GUI. Auto-detect headless Chrome. Ideal for scheduled tasks, CLI pipelines, and server automation.", "zh": "无 GUI，自动检测后台 Chrome，适用于定时任务、CLI 流水线和服务器自动化。"},
    "mode_docker_title":  {"en": "Docker",               "zh": "Docker"},
    "mode_docker_desc":   {"en": "Multi-arch image (arm64 build → amd64 run). Headless, no browser automation. Supports CI/CD and NAS deployment.", "zh": "多架构镜像（arm64 构建 → amd64 运行），无头模式，支持 CI/CD 和 NAS 部署。"},
    "mode_mcp_title":     {"en": "MCP Tool Server",      "zh": "MCP 工具服务器"},
    "mode_mcp_desc":      {"en": "Exposes executions as typed MCP tools over <strong>Streamable-HTTP</strong> transport (JSON-RPC 2.0).", "zh": "将执行任务暴露为带类型的 MCP 工具，采用 <strong>Streamable-HTTP</strong> 传输方式（JSON-RPC 2.0）。"},
    "mode_portable_title": {"en": "Portable Runtime", "zh": "便携运行时（Portable）"},
    "mode_portable_desc":  {"en": "A self-contained, copy-able runtime built on headless Chrome — runs a single Execution as pure RPA with no GUI or HTTP layer. <code>cf push</code> straight to Cloud Foundry, or <code>cp -r</code> into any Python project (<code>from portable.petp_run import run</code>).", "zh": "基于无头 Chrome 的自包含可复制运行时——脱离 GUI 与 HTTP 层，将单个 Execution 作为纯 RPA 任务运行。一条 <code>cf push</code> 直接发布到 Cloud Foundry，或 <code>cp -r</code> 进任意 Python 项目（<code>from portable.petp_run import run</code>）。"},

    # ── About — MCP inspector ────────────────────────────────────
    "mcp_inspector_title": {"en": "MCP Inspector setup",  "zh": "MCP Inspector 配置"},
    "mcp_inspector_desc":  {"en": "Connect any MCP Inspector or MCP-compatible client directly to PETP's HTTP server.", "zh": "将任何 MCP Inspector 或兼容 MCP 的客户端直接连接到 PETP 的 HTTP 服务器。"},
    "mcp_cap_transport":   {"en": "Transport Type: <strong>Streamable HTTP</strong>", "zh": "传输类型：<strong>Streamable HTTP</strong>"},
    "mcp_cap_url":         {"en": "URL: <strong>http://localhost:8866/mcp</strong>",   "zh": "URL：<strong>http://localhost:8866/mcp</strong>"},
    "mcp_cap_auth":        {"en": "No auth by default for local dev — optional token or OAuth2 JWT", "zh": "本地开发默认无需认证——可选 token 或 OAuth2 JWT"},
    "mcp_cap_clients":     {"en": "Claude Code, Cursor, VS Code Copilot — add as MCP server in settings", "zh": "Claude Code、Cursor、VS Code Copilot——在设置中添加为 MCP 服务器"},

    # ── About — install ──────────────────────────────────────────
    "install_options_title": {"en": "Install options", "zh": "安装选项"},
    "install_full":    {"en": "Full (GUI desktop):",  "zh": "完整版（桌面 GUI）："},
    "install_bg":      {"en": "Background service:",  "zh": "后台服务："},
    "install_docker":  {"en": "Docker / headless:",   "zh": "Docker / 无头："},
    "install_custom":  {"en": "Custom: combine any group files with", "zh": "自定义：任意组合分组文件，使用"},

    # ── About — changelog entries (2027) ────────────────────────────
    "cl_2027_01_dependencies": {
        "en": "<strong>Dependency refresh</strong>: updated 13 direct dependencies, including wxPython 4.4.0, MCP 2.4.1, croniter 8.0.1 and the OpenAI, Anthropic and Google Gen AI clients. All five dependency locks were regenerated for Python 3.15.3; Webapp package versions remain unchanged.",
        "zh": "<strong>依赖更新</strong>：升级 13 个直接依赖，包括 wxPython 4.4.0、MCP 2.4.1、croniter 8.0.1 及 OpenAI、Anthropic、Google Gen AI 客户端。按 Python 3.15.3 重新生成五套依赖锁文件；Webapp 的依赖版本保持不变。",
    },

    # ── About — changelog entries (2026) ────────────────────────────
    "cl_2026_12_headless_cancel": {
        "en": "<strong>Headless MCP service: a timed-out or abandoned call stops its execution</strong>: a <code>tools/call</code> that exceeds <code>http_request_timeout</code>, or whose streaming client disconnects, no longer runs to the end in the background — the execution stops before its next task and closes the browsers it opened, freeing its pool worker. Nothing new goes to the client: it already has the timeout error (<code>isError: true</code>) or is gone. A task that is already running (a Selenium wait, an LLM call) still finishes first.",
        "zh": "<strong>无头 MCP 服务：超时或被放弃的调用会停下它的执行</strong>：<code>tools/call</code> 超过 <code>http_request_timeout</code>，或者流式响应的客户端断开时，执行不再在后台一直跑完，而是在下一个任务前停下并关闭它打开的浏览器，释放占用的线程。客户端不会收到新的内容：它已经拿到超时错误（<code>isError: true</code>），或者已经离开。正在执行中的任务（比如一次 Selenium 等待、一次 LLM 调用）仍会先跑完。",
    },
    "cl_2026_12_headless_capacity": {
        "en": "<strong>Headless MCP service: run isolation + capacity under load</strong>: concurrent calls of the same tool no longer write into each other — each run now works on its own copy of the cached execution (run A's output used to turn up in run B's result). The listen backlog grows from 5 to 128, so a burst of 32 calls arriving at once no longer leaves the slowest ones waiting about half a second (p95 540 ms before, 40–50 ms after, measured on Windows); idle keep-alive connections are released after 120 s; SSE frames leave in a single socket write. Async <code>/petp/exec</code> requests share the bounded pool of <code>tools/call</code> (<code>PETP_MCP_MAX_WORKERS</code>) and queue instead of spawning a thread each. Logging got lighter: the full <code>tools/list</code> catalogue is DEBUG-only, and a tool result is logged as a 2 000-character head at INFO and in full at DEBUG.",
        "zh": "<strong>无头 MCP 服务：运行隔离 + 负载容量</strong>：同一工具的并发调用不再互相写入——每次运行都使用缓存 Execution 的自有副本（此前 A 运行的输出会出现在 B 的结果里）。监听队列从 5 调到 128，32 个请求同时到达时最慢的请求不再等待约半秒（p95 从 540 ms 降到 40–50 ms，Windows 上实测）；空闲的 keep-alive 连接 120 秒后释放；SSE 帧合并为一次 socket 写入。异步 <code>/petp/exec</code> 请求与 <code>tools/call</code> 共用同一个有界线程池（<code>PETP_MCP_MAX_WORKERS</code>），池满时排队而不再每次起一个线程。日志更轻：<code>tools/list</code> 的完整清单只在 DEBUG 记录，工具结果在 INFO 只记前 2000 个字符，完整内容在 DEBUG。",
    },
    "cl_2026_12_pytube_po_token": {
        "en": "<strong>YouTube PO Token support (<code>PYTUBE</code>)</strong>: two new params, <code>po_token</code> and <code>visitor_data</code>, pass pytubefix the (visitorData, PO Token) pair copied from a logged-out browser's player request — for networks where YouTube's bot check asks for one. The pair is handed over through <code>po_token_verifier</code> (pytubefix's own default would block on a console <code>input()</code>) and cached in a throw-away file, so a token the library cached earlier never overrides it. Give both params together; behaviour is unchanged when they are left empty. A <code>{po_token}</code> expression that <code>data_chain</code> cannot resolve counts as not given and is logged as a warning — it is never sent as the token. Verified against a real browser-issued token on a video YouTube allows. It does not lift a block that YouTube also puts on a logged-out browser — such a video then asks you to sign in.",
        "zh": "<strong>YouTube PO Token 支持（<code>PYTUBE</code>）</strong>：新增 <code>po_token</code> 与 <code>visitor_data</code> 两个参数，把从未登录浏览器的播放器请求里复制的（visitorData、PO Token）对传给 pytubefix——用于 YouTube 的 bot 检查要求提供 token 的网络。token 对经 <code>po_token_verifier</code> 传入（pytubefix 自身的默认实现会阻塞在控制台 <code>input()</code>），并缓存在一次性文件中，库此前缓存的旧 token 不会覆盖它。两个参数须成对提供；留空时行为不变。<code>{po_token}</code> 这样的表达式在 <code>data_chain</code> 中解析不到时视为未提供，并记录一条警告，不会被当作 token 发出去。已用浏览器签发的真实 token 在 YouTube 放行的视频上验证通过。对未登录的浏览器同样生效的拦截，它无法解除——这类视频会转而要求登录。",
    },
    "cl_2026_12_pytube_fix": {
        "en": "<strong>YouTube download fix (<code>PYTUBE</code>)</strong>: every video download failed as soon as a task carried the template defaults — <code>max_retries</code> and <code>timeout</code> reached pytubefix as text, which aborted the transfer and left a 0-byte file while the execution still reported success. Both are now passed as integers, and the download no longer relies on pytubefix's default client, which offers no pre-merged video+audio stream (the fallback silently saved a video-only track). Videos now download with sound at 360p; higher resolutions still need a separate muxing step. An error like <em>Sign in to confirm you're not a bot</em> is YouTube rejecting the network's exit IP (common on VPN / datacenter networks), not a PETP fault — switch network or set <code>proxy_url</code>.",
        "zh": "<strong>YouTube 下载修复（<code>PYTUBE</code>）</strong>：此前只要任务带有模板默认参数，所有视频下载都会失败——<code>max_retries</code> 与 <code>timeout</code> 以文本传给 pytubefix，传输在开始前即中断，留下 0 字节文件而执行仍显示成功。现两者均以整数传入，且不再依赖 pytubefix 的默认 client（该 client 不提供音画合一的流，回退逻辑会静默保存纯画面文件）。视频现可带声音下载，清晰度为 360p；更高分辨率仍需额外的合流步骤。若出现 <em>Sign in to confirm you're not a bot</em>，那是 YouTube 拒绝了当前网络的出口 IP（VPN / 机房网络常见），并非 PETP 故障——请更换网络或设置 <code>proxy_url</code>。",
    },
    "cl_2026_12_release_152": {
        "en": "<strong>V1.5.2 — Python 3.15.3 and dependency upgrades</strong>: pinned direct dependencies and five complete dependency locks, Docker installation from locks, and MCP 2.x client compatibility. Local OCR/CAPTCHA processors have been removed; migrate affected executions through the GUI to vision-capable LLMs. Authenticated MCP clients can now list and read static files published under <code>mcp_resources/</code>.",
        "zh": "<strong>V1.5.2 — Python 3.15.3 与依赖升级</strong>：固定直接依赖与五套完整依赖锁文件，Docker 使用锁文件安装，适配 MCP 2.x 客户端。本地 OCR/CAPTCHA 处理器已移除，请通过 GUI 将相关 Execution 迁移至支持图像输入的大模型。已认证 MCP 客户端可列出并读取 <code>mcp_resources/</code> 中发布的静态文件。",
    },
    "cl_2026_11_mcp_oauth_discovery": {
        "en": "<strong>MCP OAuth2 discovery (RFC 9728)</strong>: PETP now completes the MCP authorization handshake as a resource server — a <code>401</code> carries a <code>WWW-Authenticate: Bearer resource_metadata=\"…\"</code> header and a new public <code>GET /.well-known/oauth-protected-resource</code> endpoint advertises the authorization server, so spec-compliant MCP clients (Claude, MCP Inspector) auto-discover your IdP and run the OAuth flow. Reuses the existing <code>oauth2_issuer</code> / <code>oauth2_audience</code> config (no new fields) and honors reverse-proxy headers (Tailscale Funnel); static-token mode advertises bare <code>Bearer</code> and the endpoint returns 404. Both GUI and headless servers.",
        "zh": "<strong>MCP OAuth2 发现（RFC 9728）</strong>：PETP 作为资源服务器完成 MCP 授权握手——<code>401</code> 响应携带 <code>WWW-Authenticate: Bearer resource_metadata=\"…\"</code> 头，新增公开端点 <code>GET /.well-known/oauth-protected-resource</code> 对外声明授权服务器，符合规范的 MCP 客户端（Claude、MCP Inspector）据此自动发现 IdP 并执行 OAuth 流程。复用现有 <code>oauth2_issuer</code> / <code>oauth2_audience</code> 配置（无新增字段），并识别反向代理头（Tailscale Funnel）；静态令牌模式对外为裸 <code>Bearer</code>，端点返回 404。GUI 与无头服务均覆盖。",
    },
    "cl_2026_11_mcp_tools": {
        "en": "<strong>MCP Tools completeness (protocol 2025-11-25)</strong>: <code>tools/list</code> now emits a human-readable <code>title</code> and <code>annotations</code> (<code>readOnlyHint</code> / <code>destructiveHint</code> / <code>idempotentHint</code> / <code>openWorldHint</code>) when declared in <code>mcp_desc</code>; <code>tools/call</code> gained multi-modal <code>content</code> — a tool can return image / audio / resource blocks via a <code>data._mcp_content</code> payload (text stays the default). A pagination <code>cursor</code> is accepted without error and a new <code>ping</code> method answers liveness checks.",
        "zh": "<strong>MCP Tools 完整性（协议 2025-11-25）</strong>：当 <code>mcp_desc</code> 中声明时，<code>tools/list</code> 输出人类可读的 <code>title</code> 与 <code>annotations</code>（<code>readOnlyHint</code> / <code>destructiveHint</code> / <code>idempotentHint</code> / <code>openWorldHint</code>）；<code>tools/call</code> 支持多模态 <code>content</code>——工具可通过 <code>data._mcp_content</code> 返回图片 / 音频 / 资源块（默认仍为文本）。分页 <code>cursor</code> 参数被接受而不报错，新增 <code>ping</code> 方法响应存活检测。",
    },
    "cl_2026_09_oauth2_jwt": {
        "en": "<strong>OAuth2 / JWT authentication for the HTTP &amp; MCP API</strong>: a new <code>auth_mode: oauth2</code> turns PETP into an OAuth2 resource server — bearer JWTs (RS256) are validated locally against your IdP's JWKS endpoint (<code>oauth2_jwks_url</code>, <code>oauth2_audience</code>, <code>oauth2_issuer</code>) with no IdP SDK, so the token is checked before any execution fires and invalid / expired / wrong-audience tokens return 401. 14 automated tests exercise the valid, expired, tampered and wrong-audience/issuer paths against a real in-process JWKS server.",
        "zh": "<strong>HTTP 与 MCP API 的 OAuth2 / JWT 认证</strong>：新增 <code>auth_mode: oauth2</code> 让 PETP 成为 OAuth2 资源服务器——Bearer JWT（RS256）直接在你 IdP 的 JWKS 端点（<code>oauth2_jwks_url</code>、<code>oauth2_audience</code>、<code>oauth2_issuer</code>）上本地校验，无需 IdP SDK；执行触发前先验 token，无效 / 过期 / audience 不符一律返回 401。14 个自动化测试在真实进程内 JWKS 服务器上覆盖有效、过期、篡改与 audience/issuer 不符等路径。",
    },
    "cl_2026_09_env_token": {
        "en": "<strong>Environment-variable secret injection</strong>: <code>http_request_token</code> and the AI <code>api_key</code> now resolve <code>${ENV_VAR}</code> placeholders, so secrets never sit in plaintext inside <code>petpconfig.yaml</code> — keep the value in the environment (or a container secret) and reference it by name. New <code>tools/gen_token.py</code> generates a strong URL-safe token, and config round-trips through <code>ruamel.yaml</code> so hand-written EN/CN comments survive saves.",
        "zh": "<strong>环境变量密钥注入</strong>：<code>http_request_token</code> 与 AI <code>api_key</code> 现解析 <code>${ENV_VAR}</code> 占位符，密钥不再以明文写在 <code>petpconfig.yaml</code>——把真实值放进环境变量（或容器 secret）按名引用。新增 <code>tools/gen_token.py</code> 生成强随机 URL-safe token；配置经 <code>ruamel.yaml</code> 往返读写，手写的中英文注释保存后依然保留。",
    },
    "cl_2026_09_window_rect": {
        "en": "<strong>Remember main window size and position</strong>: PETP reopens at the exact rect you left it — saved on close as a single <code>window_rect</code> config item (w,h,x,y). Safe fallbacks everywhere: 80% of screen when missing or malformed, minimum 1200×700, re-centres if the saved position no longer fits the monitor, and closing while maximized skips the save. On Windows the restore rides the DPI-stable show path, so there is no resize jump.",
        "zh": "<strong>记住主窗口大小与位置</strong>：PETP 现在会在你上次离开的位置与尺寸重新打开 —— 关闭时保存为单个 <code>window_rect</code> 配置项（w,h,x,y）。处处有安全兜底：缺失或格式错误时回退为屏幕 80%，下限 1200×700，保存位置不再适配显示器时自动居中，最大化状态下关闭则跳过保存。Windows 上恢复走 DPI 稳定的显示路径，不会出现尺寸跳动。",
    },
    "cl_2026_09_win_polish": {
        "en": "<strong>Windows desktop polish</strong>: startup window-size jump fixed — on RDP the display DPI arrives seconds after process start, so the frame stays hidden until its DPI settles (validated against the registry <code>AppliedDPI</code>), is sized in physical pixels, then shown once. Unified <code>Segoe UI</code> 10pt typography across every child window (wx never propagates font changes), bold grid headers, and a 14pt monospace log console with theme colours preserved. Toolbar &amp; custom controls restyled: native 3D buttons flattened via a central <code>PETPTheme</code> palette with hover states and hairline separators at uniform 28-DIP heights; <code>PopupMenuButton</code> switchers match sibling buttons; <code>ToggleSwitch</code> redrawn Win11-Fluent; <code>RunButton</code> / <code>ThemedButton</code> / <code>ToggleSwitch</code> gained <code>wx.BORDER_NONE</code>. Grid fixes: 34-DIP task / execution rows so two-line renderer text never clips, a new <code>ProcessorNameRenderer</code> that ellipsizes column 0 with a ⊖ skipped marker, and <code>McpDescEditor</code> grids with font-aware row heights plus a rewritten column fit — a narrow-panel shrink no longer sticks and headers never truncate.",
        "zh": "<strong>Windows 桌面观感打磨</strong>：修复启动时窗口尺寸跳动 —— RDP 下显示器 DPI 在进程启动数秒后才就绪，现在窗口保持隐藏直至 DPI 稳定（对照注册表 <code>AppliedDPI</code> 校验），按物理像素设定尺寸后一次性显示。统一 <code>Segoe UI</code> 10pt 排版（wx 不会向已创建的子窗口传播字体变更），加粗表格表头，14pt 等宽日志控制台且保留主题配色。工具栏与自定义控件重塑：原生 3D 按钮经由中央 <code>PETPTheme</code> 调色板扁平化，带悬停态与发丝级分隔线，统一 28-DIP 高度；<code>PopupMenuButton</code> 切换器与相邻按钮对齐；<code>ToggleSwitch</code> 重绘为 Win11-Fluent 风格；<code>RunButton</code> / <code>ThemedButton</code> / <code>ToggleSwitch</code> 加上 <code>wx.BORDER_NONE</code> 去掉默认系统边框。表格修复：任务 / 执行表格行高 34 DIP，两行文本不再裁剪；新增 <code>ProcessorNameRenderer</code> 省略号截断并带 ⊖ 跳过标记；<code>McpDescEditor</code> 表格按字体自适应行高并重写列宽拟合 —— 窄面板缩回不再卡死，表头任何宽度下都不截断。",
    },
    "cl_2026_09_v150": {
        "en": "<strong>Windows GUI overhaul + safe YAML + file-IO fixes (V1.5.0)</strong>: refreshed Windows look &amp; feel — theme-aware widgets, tighter layout, and native rendering polish across the task editor. Security: execution/pipeline YAML is loaded via <code>PETPSafeLoader</code> (built on <code>SafeLoader</code>) which registers constructors for <strong>only</strong> the four project classes (<code>Execution</code>, <code>Task</code>, <code>Pipeline</code>, <code>Loop</code>) — <code>yaml.Loader</code>/<code>UnsafeLoader</code>/<code>FullLoader</code> are never used, so <code>!!python/object/apply:...</code> tags cannot execute arbitrary code at load time; any unregistered tag raises <code>ConstructorError</code>. Fixes: <code>READ_EXCEL</code> resolves <code>file_path</code> expressions correctly, and <code>WRITE_TO_FILE</code> gains an append <code>mode</code>.",
        "zh": "<strong>Windows GUI 全面增强 + 安全 YAML + 文件 IO 修复（V1.5.0）</strong>：重做 Windows 观感——主题感知控件、更紧凑的布局与任务编辑器的原生渲染优化。安全：执行/流水线 YAML 经由 <code>PETPSafeLoader</code>（基于 <code>SafeLoader</code>）加载，<strong>仅</strong>为四个项目类（<code>Execution</code>、<code>Task</code>、<code>Pipeline</code>、<code>Loop</code>）注册构造器——从不使用 <code>yaml.Loader</code>/<code>UnsafeLoader</code>/<code>FullLoader</code>，因此 <code>!!python/object/apply:...</code> 标签无法在加载时执行任意代码；任何未注册标签都会抛出 <code>ConstructorError</code>。修复：<code>READ_EXCEL</code> 正确解析 <code>file_path</code> 表达式，<code>WRITE_TO_FILE</code> 新增追加 <code>mode</code>。",
    },
    "cl_2026_07_ariba_forms": {
        "en": "<strong>SAP Ariba Angular form automation + headless resilience</strong>: new Selenium processors that drive SAP Ariba's Angular Material forms end-to-end — <code>SELECT_YESNO</code> (是/否 radio by visible text), <code>SELECT_TREE_DROPDOWN</code> (cascading tree picker), <code>SELECT_MULTI_DROPDOWN</code> (atomic <code>execute_script</code> to defeat the virtual-scroller), <code>SELECT_SINGLE_DROPDOWN</code> (type-ahead), and <code>DATE_PICKER</code> (Angular Material calendar matched by locale-independent English <code>aria-label</code>), plus bank / contact form feeders and a file-upload processor. Diagnostics: <code>timeout_msg</code> appends a business message (with <code>{supplier_name}</code> / <code>{timeout}</code> expressions) to locator-timeout exceptions, and <code>[NOOP]</code> logging makes silent \"green but did nothing\" soft-skips greppable. <code>GO_TO_PAGE</code> gains a per-Execution <code>browser_lang</code> so headless Chrome renders locale-sensitive sites in the right language. Shared <code>click_with_fallback</code> (native→move→JS) and <code>xpath_literal</code> helpers replace copy-pasted code.",
        "zh": "<strong>SAP Ariba Angular 表单自动化 + 无头稳健性</strong>:新增一批 Selenium 处理器,端到端驱动 SAP Ariba 的 Angular Material 表单 —— <code>SELECT_YESNO</code>(按可见文本选 是/否 单选)、<code>SELECT_TREE_DROPDOWN</code>(级联树形选择)、<code>SELECT_MULTI_DROPDOWN</code>(单次原子 <code>execute_script</code> 攻克虚拟滚动)、<code>SELECT_SINGLE_DROPDOWN</code>(联想输入)、<code>DATE_PICKER</code>(Angular Material 日历,按与语言无关的英文 <code>aria-label</code> 定位),外加银行/联系人表单填充器与文件上传处理器。诊断能力:<code>timeout_msg</code> 在定位超时抛异常时附带业务信息(支持 <code>{supplier_name}</code> / <code>{timeout}</code> 表达式),<code>[NOOP]</code> 日志让\"看着绿但啥也没干\"的软跳过可被 grep。<code>GO_TO_PAGE</code> 新增按 Execution 传入的 <code>browser_lang</code>,让无头 Chrome 以正确语言渲染 locale 敏感站点。共享的 <code>click_with_fallback</code>(native→move→JS)与 <code>xpath_literal</code> 助手取代各处复制粘贴的代码。",
    },
    "cl_2026_07_portable_runtime": {
        "en": "<strong>Portable Runtime + Cloud Foundry</strong>: new self-contained <code>portable/</code> unit runs a single Execution headlessly, decoupled from the GUI and HTTP layers — <code>cp -r</code> it into any Python project (<code>from portable.petp_run import run</code>) or <code>cf push</code> it to Cloud Foundry. GUI-authored Execution YAML runs unchanged (shared engine + format). Chrome for Testing <code>chrome-headless-shell</code> is bundled per-OS; on CF the apt-buildpack (<code>apt.yml</code>) supplies chrome's system <code>.so</code> libraries. A <code>sync_portable.py</code> script re-copies the engine from the main repo to avoid stale copies.",
        "zh": "<strong>便携运行时 + Cloud Foundry</strong>:新增自包含的 <code>portable/</code> 单元,可脱离 GUI 与 HTTP 层、headless 地运行单个 Execution —— <code>cp -r</code> 到任意 Python 项目(<code>from portable.petp_run import run</code>)或 <code>cf push</code> 到 Cloud Foundry。GUI 编辑的 Execution YAML 零转换直接运行(共用引擎与格式)。按操作系统内置 Chrome for Testing 的 <code>chrome-headless-shell</code>;CF 上由 apt-buildpack(<code>apt.yml</code>)提供 chrome 所需的系统 <code>.so</code> 库。<code>sync_portable.py</code> 脚本从主 repo 重拷引擎,避免副本 stale。",
    },
    "cl_2026_07_docker_selenium": {
        "en": "<strong>Docker headless Selenium + click robustness + log noise reduction</strong>: the Docker image now ships Selenium deps so browser-automation executions run inside the container; headless click gains a <strong>JavaScript-click</strong> fallback that fixes <code>ElementClickInterceptedException</code> on off-viewport / covered elements; routine HTTP client-disconnect noise dropped from INFO to DEBUG.",
        "zh": "<strong>Docker 无头 Selenium + 点击稳健性 + 日志降噪</strong>:Docker 镜像现已内置 Selenium 依赖,浏览器自动化类 Execution 可在容器内运行;无头点击新增 <strong>JavaScript 点击</strong>兜底,修复视口外/被遮挡元素的 <code>ElementClickInterceptedException</code>;HTTP 客户端断连噪音从 INFO 降为 DEBUG。",
    },
    "cl_2026_05_http_metrics": {
        "en": "<strong>Observability</strong>: new <code>GET /petp/metrics</code> endpoint (token-protected) returns a JSON snapshot for both BG/Docker and GUI modes — per-endpoint counters (total / success / failed / in_flight / last_called_at / avg_ms / p50_ms / p95_ms / p99_ms), executor introspection (max_workers / active_workers / queue_depth), and the most recent slow requests. Same JSON written to log every <code>metrics_log_interval_seconds</code> with the <code>METRICS </code> prefix. Stdlib-only; configurable via 4 keys; set <code>metrics_enabled: false</code> to short-circuit at zero overhead.",
        "zh": "<strong>可观测性</strong>:新增 <code>GET /petp/metrics</code> 接口(走 token 鉴权),BG/Docker 与 GUI 模式同时支持 — 每个 endpoint 的计数(total / success / failed / in_flight / last_called_at / avg_ms / p50_ms / p95_ms / p99_ms)、executor 内省(max_workers / active_workers / queue_depth)以及最近的慢请求列表。同样的 JSON 每 <code>metrics_log_interval_seconds</code> 秒写一次日志,行首前缀 <code>METRICS </code>,可 grep。纯 stdlib 实现,4 个配置项可调;设 <code>metrics_enabled: false</code> 即可零开销关闭。",
    },
    "cl_2026_05_clean_code_refactor": {
        "en": "<strong>Refactor (clean code)</strong>: <code>PETPPresenter</code> shrunk by 128 lines — Snapshot/Undo/Redo state and 10 methods extracted into <code>mvp/presenter/sub/SnapshotManager.py</code>; thin wrappers preserved on the Presenter so existing call sites are unchanged. New <code>httpservice/HttpServerBaseMixin.py</code> shares 4 stateless handlers (<code>_require_token</code>, <code>_handle_health</code>, <code>_handle_mcp_get</code>, <code>_status_code_for_result</code>) between <code>HttpServer</code> and <code>BackgroundHttpServer</code>, eliminating the GUI/BG twin duplication. Behavior-preserving — all tests green.",
        "zh": "<strong>代码重构(clean code)</strong>:<code>PETPPresenter</code> 减少 128 行 — Snapshot/Undo/Redo 状态与 10 个方法抽到 <code>mvp/presenter/sub/SnapshotManager.py</code>;Presenter 端保留 thin wrapper,现有调用点零变化。新增 <code>httpservice/HttpServerBaseMixin.py</code>,把 <code>_require_token</code>、<code>_handle_health</code>、<code>_handle_mcp_get</code>、<code>_status_code_for_result</code> 4 个无状态 handler 在 <code>HttpServer</code> 和 <code>BackgroundHttpServer</code> 之间共享,消除 GUI/BG 双胞胎重复。行为完全保留,全部测试通过。",
    },
    "cl_2026_05_security_phase2": {
        "en": "<strong>Security hardening (Phase 2)</strong>: <code>CMD</code> defaults to <code>shlex.split</code> (no shell); <code>_fn</code>/<code>lambda_*</code> sandbox drops <code>__import__</code>/<code>open</code>/<code>eval</code>/<code>exec</code>/<code>compile</code>/<code>getattr</code>/<code>hasattr</code>; encrypted-password salt externalized via <code>PETP_SALT</code> or <code>~/.petp/secret</code>; opt-in path traversal guard (<code>PETP_PATH_ALLOW_ROOTS</code>) for all file IO processors; HTTP body capped at 4 MiB &amp; JSON-RPC batch capped at 64 items; sensitive log values (<code>api_key</code>, <code>password</code>, <code>token</code>, <code>authorization</code>) redacted by default.",
        "zh": "<strong>安全加固（Phase 2）</strong>：<code>CMD</code> 默认走 <code>shlex.split</code>（不进 shell）；<code>_fn</code>/<code>lambda_*</code> 沙箱移除 <code>__import__</code>/<code>open</code>/<code>eval</code>/<code>exec</code>/<code>compile</code>/<code>getattr</code>/<code>hasattr</code>；加密密码 salt 通过 <code>PETP_SALT</code> 或 <code>~/.petp/secret</code> 外置；可选路径遍历守卫（<code>PETP_PATH_ALLOW_ROOTS</code>）覆盖所有文件 IO 处理器；HTTP body 限制 4 MiB，JSON-RPC 批量限制 64 项；日志中敏感字段（<code>api_key</code>、<code>password</code>、<code>token</code>、<code>authorization</code>）默认脱敏。",
    },
    "cl_2026_05_mcp_perf": {
        "en": "<strong>MCP Server Performance</strong>: shared ThreadPoolExecutor (eliminates per-request pool creation); static-mode execution cache (BG/Docker skips filesystem stat/scan entirely); outputSchema parse cache; <code>_public_data</code> lazy serialization via <code>json.dumps</code> replacing recursive checks; Processor class warm-up on server start; real-time task-level SSE progress notifications during <code>tools/call</code>.",
        "zh": "<strong>MCP 服务端性能优化</strong>：共享 ThreadPoolExecutor（消除每次请求创建线程池）；静态模式 Execution 缓存（BG/Docker 完全跳过文件系统 stat/扫描）；outputSchema 解析缓存；<code>_public_data</code> 惰性序列化（<code>json.dumps</code> 替代递归检查）；服务启动时 Processor 类预热；<code>tools/call</code> 执行期间实时任务级 SSE 进度通知。",
    },
    "cl_2026_05_global_cache": {
        "en": "<strong>Global Cache</strong>: <code>CHECK_GLOBAL_CACHE</code> / <code>POPULATE_GLOBAL_CACHE</code> processors — in-memory cross-execution cache with TTL expiry; new <code>__end_execution</code> engine signal for early termination; thread-safe storage with write-time eviction.",
        "zh": "<strong>全局缓存</strong>：<code>CHECK_GLOBAL_CACHE</code> / <code>POPULATE_GLOBAL_CACHE</code> 处理器——内存级跨 Execution 缓存，支持 TTL 过期；新增 <code>__end_execution</code> 引擎信号用于提前终止；线程安全存储，写入时自动淘汰。",
    },
    "cl_2026_05_macos_externalize": {
        "en": "<strong>macOS .app data externalization</strong>: user-mutable data (executions, pipelines, config) stored in <code>~/.petp/</code>; incremental sync on upgrade (new files copied, conflicts get timestamped variant); config key merge for new settings; execution version diff dialog.",
        "zh": "<strong>macOS .app 数据外置</strong>：用户可变数据（执行、流水线、配置）存储于 <code>~/.petp/</code>；升级时增量同步（新文件复制，冲突保留时间戳副本）；配置项合并新设置；Execution 版本对比对话框。",
    },
    "cl_2026_05_mcp_live_tools": {
        "en": "<strong>Built-in MCP Tools</strong>: <code>T_WEATHER_QUERY</code> — real-time weather via wttr.in (city input); <code>T_DAILY_ALMANAC</code> — Chinese almanac + holiday info via cnlunar &amp; holiday-cn. Both exposed as MCP tools callable by any AI agent.",
        "zh": "<strong>内置 MCP 工具</strong>：<code>T_WEATHER_QUERY</code>——实时天气查询（wttr.in，输入城市）；<code>T_DAILY_ALMANAC</code>——中国黄历 + 节假日信息（cnlunar &amp; holiday-cn）。均已作为 MCP 工具开放，可被任意 AI Agent 调用。",
    },
    "cl_2026_05_dynamic_fn_p": {
        "en": "<strong>Dynamic function <code>p</code> parameter</strong>: all <code>_fn</code> function bodies and expressions now receive the Processor instance as <code>p</code> — unified access to <code>p.get_data()</code>, <code>p.populate_data()</code>, <code>p.get_now_str()</code>, <code>p.str_to_date()</code> and more. Edit Complex Value editor includes a Handy Tool button with context-aware snippets.",
        "zh": "<strong>动态函数 <code>p</code> 参数</strong>：所有 <code>_fn</code> 函数体和表达式现统一通过 <code>p</code> 访问 Processor 实例——可调用 <code>p.get_data()</code>、<code>p.populate_data()</code>、<code>p.get_now_str()</code>、<code>p.str_to_date()</code> 等。复杂值编辑器新增 Handy Tool 按钮，提供上下文感知的代码片段。",
    },
    "cl_2026_05_cnlunar_processor": {
        "en": "New <code>CNLunar</code> processor: local Chinese almanac computation (lunar date, Ganzhi, zodiac, solar term, Yi/Ji) via cnlunar — no network required.",
        "zh": "新增 <code>CNLunar</code> 处理器：本地中国黄历计算（农历日期、干支、生肖、节气、宜忌），基于 cnlunar，无需网络。",
    },
    "cl_2026_05_ai_workflow": {
        "en": "<strong>AI-Powered Workflow</strong>: AI generates &amp; modifies Executions via multi-turn chat; one-click MCP tool publishing with auto-extracted input/output schemas and smart merge; AI error analysis — on failure, automatically diagnoses root cause, suggests fixes, and pre-fills AI Assist for one-click repair.",
        "zh": "<strong>AI 驱动工作流</strong>：AI 通过多轮对话生成和修改 Execution；一键发布 MCP 工具，自动提取输入/输出 Schema 并智能合并；AI 错误分析——执行失败时自动诊断根因、建议修复方案，并预填 AI 助手实现一键修复。",
    },
    "cl_2026_05_vision_model": {
        "en": "<strong>Vision model support</strong>: <code>AI_LLM_QANDA</code> new <code>image_path</code> parameter for multimodal prompts. Works with Ollama vision models (gemma4, llava, moondream). Image path supports expressions — dynamically reference files from prior tasks in <code>data_chain</code>.",
        "zh": "<strong>视觉模型支持</strong>：<code>AI_LLM_QANDA</code> 新增 <code>image_path</code> 参数，支持多模态提问。适配 Ollama 视觉模型（gemma4、llava、moondream）。图片路径支持表达式——可动态引用 <code>data_chain</code> 中前序任务产出的文件。",
    },
    "cl_2026_05_create_execution": {
        "en": "New <strong>Create Execution</strong> button (+): create blank execution or from template via dialog; chooser and all grids properly cleared on delete.",
        "zh": "新增<strong>新建 Execution</strong>按钮（+）：通过对话框空白新建或从模板创建；删除后正确清空选择器与所有编辑区域。",
    },
    "cl_2026_05_mcp_sync_input": {
        "en": "McpDescEditor <strong>⇣ Sync</strong> button: reads first task's input JSON and lets user selectively sync parameters into MCP inputSchema via checkbox dialog.",
        "zh": "McpDescEditor <strong>⇣ 同步</strong>按钮：读取首个任务的输入 JSON，通过复选框对话框选择性同步参数到 MCP inputSchema。",
    },
    "cl_2026_05_email_mcp_tools": {
        "en": "Email MCP tools: <code>T_SEND_EMAIL</code> (SMTP with attachments) and <code>T_RECEIVE_EMAIL</code> (IMAP with filters) exposed as MCP tools with full inputSchema/outputSchema.",
        "zh": "邮件 MCP 工具：<code>T_SEND_EMAIL</code>（SMTP 发送含附件）和 <code>T_RECEIVE_EMAIL</code>（IMAP 接收含过滤）已作为 MCP 工具开放，配有完整 inputSchema/outputSchema。",
    },
    "cl_2026_05_pytube_fix": {
        "en": "YouTube downloader migrated from <code>pytube</code> (abandoned) to <code>pytubefix</code> (actively maintained); <code>file_download_path_key</code> now stores file path string directly.",
        "zh": "YouTube 下载器从 <code>pytube</code>（已废弃）迁移至 <code>pytubefix</code>（活跃维护）；<code>file_download_path_key</code> 现直接存储文件路径字符串。",
    },
    "cl_2026_05_ai_llm_unify": {
        "en": "Unified AI LLM processors: 11 providers (DeepSeek, Zhipu, Qianfan, MiniMax, Anthropic, Hyperspace, Doubao, Moonshot, Gemini, Ollama, OpenAI-compatible) with MCP tool-calling support.",
        "zh": "统一 AI LLM 处理器：支持 11 个供应商（DeepSeek、智谱、千帆、MiniMax、Anthropic、Hyperspace、豆包、月之暗面、Gemini、Ollama、OpenAI 兼容），含 MCP 工具调用能力。",
    },
    "cl_2026_05_palette_chooser": {
        "en": "<code>ExecutionChooser</code> / <code>PipelineChooser</code> migrated to palette mode: replaced <code>SearchableComboBox</code> with <code>TextCtrl</code> + <code>ProcessorPalette</code> popup; supports tag-based filtering. Snapshot &amp; save button now correctly triggered for all execution edits: processor selection, cell change, property move, and property key rename.",
        "zh": "<code>ExecutionChooser</code> / <code>PipelineChooser</code> 迁移为 Palette 模式：用 <code>TextCtrl</code> + <code>ProcessorPalette</code> 弹出窗口替换 <code>SearchableComboBox</code>，支持 tag 筛选。快照与保存按钮现可在所有编辑操作中正确触发：处理器选择、单元格更改、属性移动和属性键重命名。",
    },
    "cl_2026_05_command_palette": {
        "en": "<code>ProcessorPalette</code>: new command-palette processor selector replacing the ComboBox editor in taskGrid col 0 — case-insensitive filter on name &amp; category, name-first ordering, keyboard navigation (Up/Down/Enter/Esc), auto-dismiss on focus loss. <code>TaskInfoRenderer</code>: taskGrid col 1 now shows localized description, category badge, skip indicator, and param count instead of raw JSON.",
        "zh": "<code>ProcessorPalette</code>：新的命令面板处理器选择器，替换 taskGrid 第 0 列的 ComboBox 编辑器——名称与分类大小写不敏感过滤，名称优先排序，键盘导航（上/下/Enter/Esc），失焦自动关闭。<code>TaskInfoRenderer</code>：taskGrid 第 1 列现显示本地化描述、分类标签、跳过指示符和参数数量，替代原始 JSON。",
    },
    "cl_2026_05_i18n_split": {
        "en": "I18N refactor: processor descriptions split into <code>i18n/desc_translations.py</code>; GUI look &amp; feel polish — <code>PopupMenuButton</code> enhanced with configurable width, icons, and hover style.",
        "zh": "I18N 重构：处理器描述迁移至独立的 <code>i18n/desc_translations.py</code>；GUI 视觉优化 —— <code>PopupMenuButton</code> 新增可配置宽度、图标与悬停样式。",
    },
    "cl_2026_05_ui_streamline": {
        "en": "UI streamlining: removed DC viewer; log-level and clean-log controls moved into <code>LogSearchBar</code>; new reusable <code>PopupMenuButton</code> for theme / lang / log-level choosers; 5 new themes (Nord, Dracula, Sakura, Cyberpunk — 9 total); DEBUG-level <code>data_chain</code> JSON dump after each task.",
        "zh": "界面精简：删除 DC 查看器；日志级别与清除控件并入 <code>LogSearchBar</code>；新增可复用 <code>PopupMenuButton</code> 组件（主题 / 语言 / 日志级别选择器）；新增 5 套主题（Nord、Dracula、Sakura、Cyberpunk，共 9 套）；每个任务执行后以 DEBUG 级别输出 <code>data_chain</code> JSON。",
    },
    "cl_2026_05_if_else": {
        "en": "New <code>IF_ELSE</code> processor: declarative conditional branching — skip \"then\" or \"else\" task blocks based on a Python condition evaluated against <code>data_chain</code>; works correctly inside loops.",
        "zh": "新增 <code>IF_ELSE</code> 处理器：声明式条件分支——根据对 <code>data_chain</code> 求值的 Python 条件跳过 then 或 else 任务块；循环内可正确运行。",
    },
    "cl_2026_05_cron_history": {
        "en": "Cron execution history dialog (History button in Pipeline tab): browse last 50 runs with status, duration, and error details; filter by pipeline name.",
        "zh": "Cron 执行历史对话框（Pipeline 标签页 History 按钮）：浏览最近 50 次运行记录，含状态、耗时与错误详情；支持按 Pipeline 名称过滤。",
    },
    "cl_2026_05_input_dialog_bg": {
        "en": "<code>INPUT_DIALOG</code> BG mode: respects existing <code>data_chain</code> value instead of overwriting with <code>default_value</code>; GUI mode pre-fills dialog with existing value.",
        "zh": "<code>INPUT_DIALOG</code> BG 模式：优先保留 <code>data_chain</code> 已有值，不再覆盖为 <code>default_value</code>；GUI 模式预填已有值。",
    },
    "cl_2026_05_task_progress": {
        "en": "Task progress display in status bar; LRU execution cache; persistent log file descriptor; fix exit SEGFAULT caused by <code>wx.Timer</code> firing after window destruction.",
        "zh": "状态栏显示任务进度；LRU 执行缓存；持久化日志文件描述符；修复 <code>wx.Timer</code> 在窗口销毁后触发导致的退出 SEGFAULT。",
    },
    "cl_2026_04_highlight_info": {
        "en": "Status bar (<code>highlightInfo</code>): displays key execution events — <code>[START]</code>, <code>[DONE]</code> with duration, <code>[ERROR]</code> with message, <code>[STOP]</code>; color follows theme accent. <code>Executor</code> DONE event now carries error info.",
        "zh": "状态栏（<code>highlightInfo</code>）：展示关键执行事件 — <code>[START]</code>、<code>[DONE]</code>（含耗时）、<code>[ERROR]</code>（含错误信息）、<code>[STOP]</code>；颜色跟随主题 accent 色。<code>Executor</code> DONE 事件现携带错误信息。",
    },
    "cl_2026_04_system_theme": {
        "en": "\"System\" auto theme: follows OS dark / light mode (Monokai for dark, Ocean for light); responds to real-time system appearance changes via <code>wx.EVT_SYS_COLOUR_CHANGED</code>.",
        "zh": "\"System\" 自动主题：跟随系统深浅色模式（深色→Monokai，浅色→Ocean），通过 <code>wx.EVT_SYS_COLOUR_CHANGED</code> 实时响应系统外观切换。",
    },
    "cl_2026_04_theme": {
        "en": "Theme system: 9 built-in color themes (System, Forest, Ocean, Monokai, Solarized, Nord, Dracula, Sakura, Cyberpunk) with real-time switching via <code>PopupMenuButton</code>; selection persisted in <code>petpconfig.yaml</code>. Covers grid selection, property grid, log panel, search highlights, Run button gradient, and MCP tool toggle accent.",
        "zh": "主题系统：9 套配色主题（System、Forest、Ocean、Monokai、Solarized、Nord、Dracula、Sakura、Cyberpunk），通过 <code>PopupMenuButton</code> 实时切换，选择持久化到 <code>petpconfig.yaml</code>。覆盖表格选中色、属性编辑器、日志面板、搜索高亮、运行按钮渐变色、MCP 工具开关强调色。",
    },
    "cl_2026_04_goto_loopond": {
        "en": "<code>GO_TO_TASK</code> processor: conditional jump to any task within an execution; <code>loop_condition</code> attribute for programmatic break / continue based on data state; dynamic function caching in <code>CodeExplainerUtil</code>.",
        "zh": "<code>GO_TO_TASK</code> 处理器：条件跳转到执行内任意 task；<code>loop_condition</code> 属性支持编程式 break / continue；<code>CodeExplainerUtil</code> 动态函数缓存优化。",
    },
    "cl_2026_04_ocr_captcha": {
        "en": "<code>OCR</code> image preprocessing (binarize, denoise, sharpen, upscale, adaptive, auto); <code>CAPTCHA</code> processor (ddddocr: ocr / slide / det modes).",
        "zh": "<code>OCR</code> 图像预处理（二值化、去噪、锐化、放大、自适应、自动）；新增 <code>CAPTCHA</code> 处理器（ddddocr：ocr / slide / det 模式）。",
    },
    "cl_2026_04_log_search": {
        "en": "Log panel: search &amp; highlight with prev / next navigation (Ctrl+F / Cmd+F); property hint popup via right-click; <code>FIND_THEN_CLICK</code> <code>by_condition</code> parameter.",
        "zh": "日志面板：搜索高亮 + 上/下一个导航（Ctrl+F / Cmd+F）；属性介绍右键弹窗；<code>FIND_THEN_CLICK</code> 新增 <code>by_condition</code> 参数。",
    },
    "cl_2026_04_mcp_unify": {
        "en": "Unified MCP handling between GUI and BG modes via <code>McpMixin</code>; fixed <code>structuredContent</code> format; <code>outputSchema</code> supports <code>mapKey</code> field mapping.",
        "zh": "GUI 与 BG 模式 MCP 处理逻辑统一，提取 <code>McpMixin</code>；修复 <code>structuredContent</code> 格式；<code>outputSchema</code> 支持 <code>mapKey</code> 字段映射。",
    },
    "cl_2026_04_mcp_schema": {
        "en": "MCP tool schema supports <code>default</code> values for inputs and <code>mapKey</code> output field mapping; <code>McpDescEditor</code> enhancements.",
        "zh": "MCP 工具 schema 支持输入 <code>default</code> 默认值与输出 <code>mapKey</code> 字段映射；<code>McpDescEditor</code> 编辑器增强。",
    },
    "cl_2026_04_taskgrid_menu": {
        "en": "Task grid right-click menu: <em>View Processor Usage</em> and <em>Find Referencing Executions</em> options.",
        "zh": "任务网格右键菜单新增「查看处理器用法」与「查找引用执行」选项。",
    },
    "cl_2026_04_mcp_toggle": {
        "en": "MCP tool toggle replaced with custom <code>ToggleSwitch</code>; added state labels and response-key warning.",
        "zh": "MCP 工具开关改为自定义 <code>ToggleSwitch</code> 组件；新增状态标签与响应键警告提示。",
    },
    "cl_2026_04_mcp_desc_editor": {
        "en": "Execution description editor replaced with structured <code>McpDescEditor</code> for visual MCP tool schema editing.",
        "zh": "Execution 描述编辑器改为结构化 <code>McpDescEditor</code>，支持 MCP 工具 schema 可视化编辑。",
    },
    "cl_2026_04_http_auth": {
        "en": "<code>HTTP_REQUEST</code> processor: built-in Basic Auth, OAuth2, and XSRF / CSRF token support.",
        "zh": "<code>HTTP_REQUEST</code> 处理器新增内置 Basic Auth、OAuth2 与 XSRF / CSRF token 支持。",
    },
    "cl_2026_04_js": {
        "en": "New <code>RUN_JAVASCRIPT</code> processor (PythonMonkey) for executing JS functions.",
        "zh": "新增 <code>RUN_JAVASCRIPT</code> 处理器（基于 PythonMonkey），支持执行 JS 函数。",
    },
    "cl_2026_04_snapshot_combo": {
        "en": "Execution snapshots button; <code>SearchableComboBox</code> real-time filter and keyboard navigation with tool / nav icon prefixes.",
        "zh": "新增执行快照按钮；<code>SearchableComboBox</code> 支持实时过滤与键盘导航，工具 / 导航图标前缀。",
    },
    "cl_2026_04_loop": {
        "en": "Loop Editor: right-click or ⚙️ button to edit loop attributes via key-value dialog; snapshot &amp; undo / redo support for loop changes. Save button dirty-state fix for skip toggle, paste, add / delete row, and loop edits.",
        "zh": "循环编辑器：右键或 ⚙️ 按钮打开键值表单编辑循环属性；循环变更支持快照与撤销 / 重做。修复跳过任务、粘贴、增删行、循环编辑后保存按钮未启用的问题。",
    },
    "cl_2026_04_undo": {
        "en": "GUI Undo &amp; Redo &amp; snapshot history. Enhanced handy tools menu.",
        "zh": "图形界面支持撤销、重做和快照历史。增强实用工具菜单。",
    },
    "cl_2026_04_i18n": {
        "en": "Internationalization support: Chinese &amp; English.",
        "zh": "国际化支持：中文与英文。",
    },
    "cl_2026_04_deps": {
        "en": "Modular dependency management with <code>requirements/</code> groups; <code>uv</code> support.",
        "zh": "模块化依赖管理（<code>requirements/</code> 分组）；<code>uv</code> 支持。",
    },
    "cl_2026_04_nogui": {
        "en": "NO_GUI mode, <code>PETP_background.py</code>, Docker support.",
        "zh": "无 GUI 模式、<code>PETP_background.py</code>、Docker 支持。",
    },
    "cl_2026_04_toolbar": {
        "en": "Toolbar: append <code>date_str</code>, <code>os.sep</code>; Skip Task checkbox.",
        "zh": "工具栏：追加 <code>date_str</code>、<code>os.sep</code>；跳过任务复选框。",
    },
    "cl_2026_03_wxpython": {
        "en": "OOTB: <code>OOTB_DOWNLOAD_LATEST_WXPYTHON</code> for macOS &amp; Windows.",
        "zh": "开箱即用：<code>OOTB_DOWNLOAD_LATEST_WXPYTHON</code>（macOS 和 Windows）。",
    },
    "cl_2026_03_findmulti": {
        "en": "<code>FIND_MULTI_XXXProcessor</code> skip function.",
        "zh": "<code>FIND_MULTI_XXXProcessor</code> 跳过功能。",
    },
    "cl_2026_03_timeout": {
        "en": "Page load timeout in Selenium.",
        "zh": "Selenium 页面加载超时支持。",
    },
    "cl_2026_02_mcp": {
        "en": "MCP Tool Server (Streamable-HTTP).",
        "zh": "MCP 工具服务器（Streamable-HTTP）。",
    },
    "cl_2026_01_zhipu": {
        "en": "Zhipu Z.AI: Setup / Q&amp;A / MCP processors.",
        "zh": "智谱 Z.AI：初始化 / 问答 / MCP 处理器。",
    },

    # ── About — bottom CTA ───────────────────────────────────────
    "about_cta_title": {"en": "Python 3.15.3 · MIT License", "zh": "Python 3.15.3 · MIT 许可证"},
    "about_cta_text":  {
        "en": "Cross-platform — macOS (Apple Silicon &amp; Intel) and Windows. ChromeDriver in <code>webdriver/darwin/</code> or <code>webdriver/win32/</code>. Port 8866 configurable in <code>petpconfig.yaml</code>.",
        "zh": "跨平台——macOS（Apple Silicon 和 Intel）及 Windows。ChromeDriver 放在 <code>webdriver/darwin/</code> 或 <code>webdriver/win32/</code>。端口 8866 可在 <code>petpconfig.yaml</code> 中配置。",
    },
    "view_on_github":  {"en": "View on GitHub", "zh": "在 GitHub 上查看"},
    "back_to_home":    {"en": "Back to Home",   "zh": "返回首页"},

    # ── File Viewer ──────────────────────────────────────────────
    "fv_overline":     {"en": "Shared Workspace",    "zh": "共享工作区"},
    "fv_title":        {"en": "File Viewer",          "zh": "文件管理"},
    "fv_hero_text":    {"en": "Search files and open any result directly from the shared PETP workspace.", "zh": "搜索文件并直接从 PETP 共享工作区打开任意结果。"},
    "fv_placeholder":  {"en": "Search file name...",  "zh": "搜索文件名..."},

    # ── Login ────────────────────────────────────────────────────
    "login_subtitle":  {"en": "Sign in to access the shared workspace", "zh": "登录以访问共享工作区"},
    "login_username":  {"en": "Username",          "zh": "用户名"},
    "login_password":  {"en": "Password",          "zh": "密码"},
    "login_username_ph":{"en": "Enter username",   "zh": "请输入用户名"},
    "login_password_ph":{"en": "Enter password",   "zh": "请输入密码"},
    "login_submit":    {"en": "Sign In",            "zh": "登录"},
    "login_error":     {"en": "Invalid username or password.", "zh": "用户名或密码错误。"},
    "login_back":      {"en": "← Back to Home",    "zh": "← 返回首页"},

    # ── Page titles ──────────────────────────────────────────────
    "title_home":      {"en": "PETP - Home",        "zh": "PETP - 首页"},
    "title_about":     {"en": "About PETP",          "zh": "关于 PETP"},
    "title_fileviewer":{"en": "PETP File Viewer",    "zh": "PETP 文件管理"},
    "title_login":     {"en": "PETP — Sign In",      "zh": "PETP — 登录"},
}


def get_locale() -> str:
    """
    Locale priority:
    1. session['lang']  — set by a previous ?lang= switch
    2. ?lang= query param — saves to session for subsequent requests
    3. Accept-Language header
    4. Default: 'zh'
    """
    # 1. explicit switch via query param → persist to session
    param = request.args.get("lang", "").strip().lower()
    if param in ("zh", "en"):
        session["lang"] = param
        return param

    # 2. remembered in session
    if session.get("lang") in ("zh", "en"):
        return session["lang"]

    # 3. browser preference
    accept = request.headers.get("Accept-Language", "")
    for part in accept.replace(",", ";").split(";"):
        lang = part.strip().split("-")[0].lower()
        if lang in ("zh", "en"):
            return lang

    return "zh"


def make_translator(locale: str):
    """Return a t(key) function bound to the given locale."""
    def t(key: str) -> str:
        entry = TRANSLATIONS.get(key)
        if entry is None:
            return key
        return entry.get(locale) or entry.get("en") or key
    return t
