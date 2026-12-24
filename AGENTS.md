# AGENTS.md — 崩坏：星穹铁道 AI 抽卡规划师协作指南

本文件专门为 AI 编程助手（Claude / Antigravity 等）编写，用于快速理解项目结构、数据契约、改动规范与验证命令。更完整的架构现状、版本维护手册与后续待办请同步查阅 [HANDOFF.md](./HANDOFF.md)。

## 1. 项目定位

这是一个面向《崩坏：星穹铁道》玩家的 **AI 抽卡规划师 Web 应用**（当前内置 4.8 正式服 + 5.0 测试服前瞻数据底座）：
- 支持通过 **米游社长截图（Gemini 视觉切片识图 + 本地 Pillow 光锥图标视觉匹配 + 奇缘星魂角标检测）** 或 **可视化卡片墙** 维护账号 Box（角色、星魂、光锥、叠影、奇缘星魂解锁状态）。
- **确定性逻辑与大模型严格解耦**：
  - 抽卡概率、星琼预算、大小保底蒙特卡洛模拟 → 纯 Python 引擎 `backend/app/core/gacha.py`（禁止让 LLM 心算抽数）。
  - 4 人满编位体系诊断、限定有效金数核算、跨命途借白值光锥识别、奇缘星魂翻身规则、跨队智能排重与灵活换人提示、5.0「我见奇旅」角色池厚度评估 → 纯 Python 规则引擎 `backend/app/core/diagnosis.py`。
  - 开拓者多命途隐式解锁与双队互斥预警 → `backend/app/core/trailblazer.py`。
  - 强度与厨力综合权衡、双路线规划（期望 / 保底）、精准卡池排期与多轮追问 → LLM 路由器 `backend/app/llm/`（支持 DeepSeek、Google Gemini 及离线 Mock）。

## 2. 目录结构

```text
starrail/
├── AGENTS.md                        # 本文件：AI 快速上手规范
├── HANDOFF.md                       # 完整交接文档：现状、运维注意点、版本更新 Runbook 与路线图
├── README.md                        # 用户启动与使用说明
├── .env.example                     # API Key、模型与代理配置模板（真实 .env 绝不提交）
├── data/                            # 混合分层数据底座（全为易读 JSON + 离线静态资源）
│   ├── catalog/
│   │   ├── characters.json          # 客观基础档案：99 名正式服+测试服角色（含 has_ex_rank / is_beta）
│   │   ├── light_cones.json         # 客观基础档案：179 张光锥档案
│   │   ├── kits.json                # nanoka.cc 清洗缓存：技能/星魂/奇缘/官方推荐配队与光锥
│   │   └── source_meta.json         # 同步版本号与时间戳记录
│   ├── assets/
│   │   ├── characters/*.webp        # 99/99 角色圆形头像（供前端展示，离线可用）
│   │   └── light_cones/*.webp       # 179/179 光锥图标（供前端展示 + 本地光锥视觉匹配模板）
│   └── meta/
│       ├── character_meta.json      # 策略层：别名/定位/专武 ID/协同队友/关键投入简评
│       ├── archetypes.json          # 4 人满编配队体系、金数门槛、奇缘星魂要求与淘汰规则
│       └── banners.json             # 4.8~5.2 排期、爆料前瞻、深渊模式（含异相仲裁与我见奇旅）
├── backend/                         # Python 3.11 + FastAPI + Pydantic v2 + SQLite
│   ├── requirements.txt
│   ├── scripts/
│   │   ├── sync_nanoka.py           # 主同步脚本：从 hsr.nanoka.cc 拉取名录、技能、头像与光锥图标
│   │   └── sync_starrailres.py      # 备用基础名录同步脚本
│   ├── app/
│   │   ├── main.py                  # FastAPI 入口与路由挂载
│   │   ├── config.py                # 环境变量配置（支持 HTTP_PROXY / GEMINI_MODEL 等）
│   │   ├── schemas.py               # 唯一真源：所有请求/响应 Pydantic 模型
│   │   ├── core/
│   │   │   ├── catalog.py           # 加载 data/catalog 与 data/meta + 精确/别名查找
│   │   │   ├── gacha.py             # 星铁抽卡概率与蒙特卡洛模拟器
│   │   │   ├── trailblazer.py       # 开拓者多命途隐式扩展与互斥规则
│   │   │   └── diagnosis.py         # 4人位体系评估、金数严审、跨队智能排重与奇旅评估
│   │   ├── llm/
│   │   │   ├── prompts.py           # 规划与追问 Prompt 组装（注入真实技能、排期与跨队不撞人原则）
│   │   │   ├── deepseek.py          # DeepSeek (OpenAI 兼容 HTTP)
│   │   │   ├── gemini.py            # Google Gemini (REST HTTP，默认 gemini-3.5-flash-lite)
│   │   │   ├── mock.py              # 离线规则版规划师（无 Key 可测全流程）
│   │   │   └── router.py            # 统一模型路由
│   │   ├── vision/
│   │   │   ├── parser.py            # 米游社长截图自动切片、Gemini 识别、去重与奇缘检测
│   │   │   └── lc_matcher.py        # 本地 Pillow 3 列网格切块 + 光锥图标视觉匹配（零额外 Token）
│   │   ├── storage/
│   │   │   └── db.py                # SQLite 账号档案持久化
│   │   └── api/
│   │       └── routes.py            # 全部 REST API + /api/assets/{characters,light_cones} 路由
│   └── tests/                       # pytest 单元测试与 API 测试（14/14）
└── frontend/                        # React 18 + Vite 6 + TypeScript + Tailwind CSS v4
    ├── pnpm-workspace.yaml          # 允许 esbuild postinstall 构建脚本
    ├── src/
    │   ├── types/planner.ts         # 与 backend/app/schemas.py 严格对齐的 TS 类型
    │   ├── api/client.ts            # 强类型 REST 客户端
    │   ├── components/
    │   │   ├── ApiSettingsModal.tsx # API Key 与模型设置弹窗（存浏览器 localStorage）
    │   │   ├── CharacterAvatar.tsx  # 角色圆头像组件（离线资产 + 渐变回退）
    │   │   ├── BoxEditor.tsx        # 米游社截图导入 + 卡片墙（星魂/光锥/奇缘星魂维护）
    │   │   ├── ResourcesAndTargets.tsx # 资源预算、目标池、强度/厨力滑杆与深渊目标
    │   │   ├── DiagnosisPanel.tsx   # 现役/淘汰体系卡片墙、一键点亮奇缘与我见奇旅面板
    │   │   ├── TeamDetailModal.tsx  # 4 人详细队伍弹窗（弹窗内一键点亮奇缘 + 快捷换光锥 + 跨队排重说明）
    │   │   └── PlannerStudio.tsx    # AI 规划师工作台与多轮对话追问
    │   └── App.tsx                  # 主工作台布局与全局账号状态同步
```

## 3. 核心开发约定（改动前必读）

1. **契约同步原则**：修改任何接口字段时，必须同步更新 `backend/app/schemas.py` 和 `frontend/src/types/planner.ts`。
2. **禁止在前端硬编码游戏数值**：角色/光锥/卡池/体系列表均从 `GET /api/catalog` 读取，抽卡概率由 `POST /api/gacha/simulate` 计算，体系诊断由 `POST /api/diagnose` 返回。
3. **LLM 调用统一走 `httpx`**：不引入重量级或易碎的第三方 Agent 框架；所有模型 Key 均支持 `.env` 默认值或请求级临时覆盖（`X-Gemini-Api-Key` / `X-DeepSeek-Api-Key` 等头信息，**严禁写入日志或提交到仓库**）。
4. **Windows 静态图片路由约定**：禁止在 Windows 下对 `data/assets/` 直接挂载 Starlette `StaticFiles`（会触发 `mimetypes.read_windows_registry()` 的 `WinError 5` 权限错误），统一走 `routes.py` 中带正则校验的显式 FastAPI 端点 `/api/assets/characters/{id}.webp` 与 `/api/assets/light_cones/{id}.webp`。
5. **限定有效金数与跨命途光锥口径**：
   - 常驻 5★ 角色、4★ 角色、开拓者、免费白送限定本体（如 4.8 `1515 耀嘉音` 0 魂）、常驻/黑塔 5★ 光锥以及**跨命途借白值 5★ 光锥**（如 `丹恒•腾荒` 借黄泉专武吃攻击白值）均计 0 专武金，避免虚高队伍评定。
6. **跨队智能排重与柔和提示**：`diagnosis.py` 在评估多支现役主力队时优先分配未占用队友（满足混沌/末日双队及异相仲裁三路不撞人）；若角色池较浅确实需要共用拐/生存位，保留队伍可用性并在 `overlap_notes` 与 `swap_alternatives` 中给出灵活替换建议，不生硬判死。
7. **开拓者多命途与互斥约定**：`backend/app/core/trailblazer.py` 统一处理隐式拥有已实装全部开拓者命途以及深渊双队互斥预警，禁止在前端写死开拓者 ID 列表。
8. **热重载注意**：修改 `.py` 后 `uvicorn --reload` 会自动重载；但修改 `data/meta/*.json`、`data/catalog/*.json` 或 `.env` 后必须重启后端进程以刷新 `lru_cache` 与环境变量。

## 4. 验证命令（每次改动后必须执行）

在项目根目录 `D:\git_hub\starrail` 下：

- **后端测试**：
  ```powershell
  backend\.venv\Scripts\python.exe -m pytest backend\tests -v
  ```
- **前端类型检查与构建**：
  ```powershell
  pnpm --dir frontend run build
  ```
- **本地开发启动**：
  - 后端：`backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000`
  - 前端：`pnpm --dir frontend run dev`（默认 `http://localhost:5173`，自动代理 `/api` 到 `8000`）
- **版本数据同步（含测试服技能与全部头像/光锥图标）**：
  ```powershell
  backend\.venv\Scripts\python.exe backend\scripts\sync_nanoka.py
  ```
