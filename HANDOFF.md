# 项目交接文档（HANDOFF.md）

> 面向项目维护者及后续接入的 AI 编程助手（Claude / Antigravity / Codex 等）。
> 本文记录当前 v1.0 的已实现能力、核心设计决策、实测验证状态、每版本维护 Runbook 与下一阶段路线图。

---

## 1. 当前版本状态总览（截至 HSR 4.8 正式服 / 5.0 测试服）

| 模块 | 当前状态 | 关键文件 |
| --- | --- | --- |
| **前端工作台** | React 18 + Vite 6 + TS + Tailwind v4，生产构建零报错 | `frontend/src/App.tsx`、`components/*` |
| **后端 REST API** | FastAPI + Pydantic v2 + SQLite，14/14 单元测试通过 | `backend/app/api/routes.py`、`schemas.py` |
| **数据目录与图标资产** | 已同步 99 名角色（含 4.8 耀嘉音/艾莲、5.0 测试服流萤•末光/失乡客/开拓者•终末）+ 179 张光锥 + 46 份技能/星魂/奇缘摘要；离线图标 99/99 角色头像 + 179/179 光锥图标 | `data/catalog/*`、`data/assets/*` |
| **米游社长图识别** | 自动切片放大 + Gemini 3.5 Flash Lite 识别（实测 64 角色长图 64/64 命中 + 自动展开 4 个隐藏开拓者命途）+ 奇缘角标检测 | `backend/app/vision/parser.py` |
| **本地光锥图标匹配** | 纯 Pillow 3 列网格切块 + 5 点微移余弦匹配（约 2 秒完成全图 64 卡），覆盖限定专武、黑塔光锥、4★/3★ 常用光锥及跨命途借白值光锥（实测 36 名主力角色 35/36 精准命中） | `backend/app/vision/lc_matcher.py` |
| **体系诊断引擎** | 4 人满编位评估 + 限定有效金数核算 + 跨命途光锥不虚增专武金 + 奇缘星魂翻身规则 + **跨队智能排重与柔和换人提示** + 5.0「我见奇旅」角色池厚度评估 | `backend/app/core/diagnosis.py`、`data/meta/archetypes.json` |
| **队伍详情交互弹窗** | 点击体系卡片查看 4 人详细配置与金数构成，支持弹窗内 **一键点亮奇缘星魂**、**快捷更换光锥/叠影** 并实时重算 | `frontend/src/components/TeamDetailModal.tsx`、`DiagnosisPanel.tsx` |
| **抽卡模拟与 AI 规划** | 纯 Python 蒙特卡洛模拟器（角色/光锥精确软硬保底）+ DeepSeek / Gemini / Mock 路由器 + 4.8~5.2 精准卡池与爆料排期 Prompt | `backend/app/core/gacha.py`、`backend/app/llm/*` |

---

## 2. 关键架构与设计决策（后续改动请勿破坏）

1. **数值确定性与大模型严格解耦**：
   - 任何涉及抽数预算、大小保底概率、队伍限定金数、跨队排重的计算都在 Python 侧完成，LLM 只负责基于确定性诊断结果做策略权衡、厨力协调与可读性解释。
2. **前后端类型双写同步**：
   - 改动接口字段时必须同步修改 `backend/app/schemas.py` 与 `frontend/src/types/planner.ts`。
3. **限定有效金数口径（`diagnosis.py`）**：
   - 常驻 5★ 角色、4★ 角色、开拓者、免费白送限定本体（`FREE_E0_LIMITED_CHAR_IDS` 如 4.8 `1515 耀嘉音`）、常驻/黑塔 5★ 光锥、以及 **跨命途借白值光锥**（`lc.path != char.path`，如 0+0 丹恒•腾荒借黄泉专武吃 635 高攻击白值）均计 `0` 专武金，防止虚高评定。
4. **跨队智能排重策略（`diagnosis.py`）**：
   - 现役体系按专属性顺序评估，核心强绑队（如欢愉战舰、红A联动队）先锁定专属拐，灵活多核队（如奇缘龙丹队）自动优先选用未被占用的顶级队友（如星期日 + 知更鸟 + 藿藿），从而为混沌/末日/异相仲裁三路输出零冲突主力阵容。
   - 若账号角色池较浅导致确实存在队友共用，**不生硬报错**，而是在槽位与卡片上温和标注 `shared_with_teams`、`swap_alternatives` 与 `overlap_notes`。
5. **Windows 平台踩坑记录**：
   - **图片路由**：Windows 上 Starlette `StaticFiles` 会因访问注册表 MIME 触发 `WinError 5`，因此必须使用 `routes.py` 中的显式 `/api/assets/characters/{id}.webp` 与 `/api/assets/light_cones/{id}.webp` 端点。
   - **`pnpm` 与 `esbuild`**：`frontend/pnpm-workspace.yaml` 中已配置 `allowBuilds: { esbuild: true }`，避免 pnpm v12 拦截 esbuild 安装。
   - **国内访问 Gemini**：需在 `.env` 配置 `HTTP_PROXY`（如 `http://127.0.0.1:7897`），默认模型已切换为 `gemini-3.5-flash-lite`（旧 `gemini-2.5-flash` 已对新 Key 下线返回 404）。
   - **热重载盲区**：修改 `data/catalog/*.json`、`data/meta/*.json` 或 `.env` 后，`uvicorn --reload` 不会自动刷新缓存，需要手动重启后端。

---

## 3. 版本更新 Runbook（每次星铁大版本 / 测试服更新执行）

1. **同步最新角色、光锥、技能、星魂、奇缘与官方图标**：
   ```powershell
   backend\.venv\Scripts\python.exe backend\scripts\sync_nanoka.py
   ```
   > 说明：`download_light_cone_icon` 会优先拉取 `itemfigures/{id}.webp`，遇到 4.x/5.0 新光锥 404 时自动回退到 `lightconemediumicon/{id}.webp` 并缩放到 160px 以内。
2. **更新卡池排期与前瞻爆料**：
   - 编辑 `data/meta/banners.json`：更新 `current_version`、`upcoming_banners`（时间窗口与池子角色）、`endgame_modes` 及 `environment_summary`。
3. **更新角色元信息与专武 ID**：
   - 编辑 `data/meta/character_meta.json`：为新角色补充常用社区别名（`aliases`）、定位（`roles`）、专武 ID（`sig_light_cone_id`）及简评；若有新免费赠送 0 魂限定角色，同步加入 `diagnosis.py` 的 `FREE_E0_LIMITED_CHAR_IDS`。
4. **更新配队体系与门槛**：
   - 编辑 `data/meta/archetypes.json`：调整新版本 4 人满编规则、金数门槛（`min_viable_gold` / `min_dominant_gold`）及新增奇缘星魂翻身队伍（`require_ex_rank: true`）。
5. **运行回归验证**：
   ```powershell
   backend\.venv\Scripts\python.exe -m pytest backend\tests -v
   pnpm --dir frontend run build
   ```
6. **重启后端进程**使新 JSON 数据生效。

---

## 4. 已知边界与下一步迭代建议（Backlog）

按优先级排列，方便后续开新对话直接推进：

1. **4.x/5.0 少数光锥视觉匹配精调**：
   - 目前 3.x 及更早光锥走 `itemfigures`（与米游社裁剪一致，命中率 ~99%），4.x/5.0 新光锥回退自 `lightconemediumicon`（全图立绘比例略高，偶发如 `银狼LV.999` 紫蓝色光锥被近似色干扰，目前已在队伍弹窗和 Box 卡片墙支持 1 键改光锥兜底）。后续若 `nanoka.cc` 或米游社公开新光锥方形图，重新执行 `sync_nanoka.py` 即可无缝提升。
2. **UID 展柜直连导入（Enka / Mihomo API）**：
   - 在现有米游社截图识图之外，新增输入 UID 一键拉取展柜 8 名角色的精确星魂、光锥、叠影与遗器面板，作为截图录入的高精度补充。
3. **自定义「我的实战编队」拖拽槽位**：
   - 允许用户在诊断页手动固定自己的 2~3 支常用实战队（覆盖默认推荐排布），并直接把自定义队伍喂给 AI 规划师分析替补收益（例如对比「0+0 耀嘉音带知更鸟专武」vs「2+1 知更鸟」）。
4. **5.0 正式上线切换**：
   - 5.0 正式服上线后移除 `流萤•末光`、`失乡客`、`开拓者•终末` 的 `[测试服]` 标签，补充正式版数值与「我见奇旅」首期天气规则及「星夜长廊」免费 5★ 兑换建议。
5. **多账号档案切换与导入/导出 JSON**：
   - 后端 SQLite 已支持多 `profile_id`，前端目前固定读写 `default`，后续只需加一个顶部账号下拉切换器与 JSON 备份导出按钮。

---

## 5. 安全提醒

- `.env`、`backend/planner.db`、`backend/.venv/`、`frontend/node_modules/`、`frontend/dist/` 均已加入 `.gitignore`，**切勿将任何 API Key 或本地数据库提交至 Git**。
- 前端弹窗中输入的临时 API Key 仅存在用户本机 `localStorage` 并通过请求头透传，后端严禁将其写入任何日志或响应体。
