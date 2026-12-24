# 崩坏：星穹铁道 AI 抽卡规划师（StarRail Pull Planner）

面向《崩坏：星穹铁道》玩家的 **强度与厨力兼顾** AI 抽卡规划师 Web 应用，内置 **4.8 正式服 + 5.0 测试服前瞻** 混合数据底座。

## 核心功能

- **米游社长截图一键解析 + 本地光锥视觉匹配**：
  - 自动切片放大米游社 3 列角色长图，由 **Google Gemini 视觉模型** 识别全部角色、星魂、叠影与头像右上角 **奇缘星魂** 角标。
  - 内置零额外 Token 的本地 Pillow 光锥图标匹配器（`data/assets/light_cones/` 179 张官方图标），自动还原限定专武、黑塔光锥、4★ 常用光锥乃至跨命途高白值借用光锥（如盾丹借黄泉专武），并自动联动隐藏的开拓者多命途形态。
- **4 人满编体系诊断 & 跨队智能排重**：
  - 结合当前 4.8 → 5.0 环境，按 **核心位完整度 + 队伍限定有效金数 + 奇缘星魂翻身条件** 严审现役体系与淘汰体系。
  - 支持 **混沌回忆 / 末日幻影 / 异相仲裁（三路骑士 + 王棋）/ 5.0「我见奇旅」** 多路作战视角；跨队自动优先分配不重复队友，共用角色时给出柔和的灵活换人方案。
  - 点击任意体系卡片可展开 **4 人详细队伍弹窗**，支持弹窗内 **一键点亮奇缘星魂**、**快捷更换光锥与叠影**，实时重算星魂分布与金数。
- **确定性抽卡资源模拟器**：
  - 纯 Python 蒙特卡洛模拟器（角色池 74 软保底 / 90 硬保底，光锥池 66 软保底 / 80 硬保底），严格与 LLM 解耦，杜绝大模型心算抽数出错。
- **强度 ↔ 厨力专属 AI 规划师**：
  - 接入 **DeepSeek** 与 **Google Gemini**（亦内置离线 Mock 模式），结合 nanoka.cc 技能/星魂/奇缘原文、4.8~5.2 卡池排期与前瞻爆料，输出「期望路线 + 非酋保底路线」及多轮深度追问。

## 快速启动

### 1. 环境准备

- Python 3.11+（推荐在 `backend/.venv` 创建虚拟环境并安装 `backend/requirements.txt`）
- Node.js 20+ 与 `pnpm`（在 `frontend/` 下执行 `pnpm install`）

### 2. 配置环境变量（可选，也可在网页右上角「API 设置」填写）

复制 `.env.example` 为 `.env`，按需填入 Key 与代理（国内访问 Google Gemini 需配置本地代理）：

```env
GEMINI_API_KEY=你的_Google_AI_API_Key
GEMINI_MODEL=gemini-3.5-flash-lite
DEEPSEEK_API_KEY=你的_DeepSeek_API_Key
HTTP_PROXY=http://127.0.0.1:7897
```

### 3. 启动后端（FastAPI）

```powershell
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

### 4. 启动前端（Vite + React）

```powershell
pnpm --dir frontend run dev
```

浏览器打开 `http://localhost:5173` 即可使用。

## 更新星铁版本数据

- **主数据源（`hsr.nanoka.cc`，同步正式服 + 测试服名录、技能星魂奇缘原文与角色/光锥图标）**：
  ```powershell
  backend\.venv\Scripts\python.exe backend\scripts\sync_nanoka.py
  ```
- **仅增量刷新技能/奇缘/官方配队缓存**：
  ```powershell
  backend\.venv\Scripts\python.exe backend\scripts\sync_nanoka.py --kits-only
  ```
- **更新当期卡池、体系门槛与角色评价**：直接编辑 `data/meta/banners.json`、`data/meta/archetypes.json` 与 `data/meta/character_meta.json`，随后重启后端即可生效。

## 协作与交接文档

- AI 编程助手规范：[AGENTS.md](./AGENTS.md)
- 完整架构交接、维护手册与后续路线图：[HANDOFF.md](./HANDOFF.md)
