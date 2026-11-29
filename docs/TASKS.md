---
status: active
last-verified: 2026-11-30
verified-by: 2026-11-30 ODR-075 D4 落账（只起草 ①：新增 `adr-042` = `Proposed`，`ADR.md` 与 `docs/README.md` 计数同步为 42 条 / ODR 001–075；② 标「等 P2a 后」、③ 标「不触发不立」，三条不合并）；DOC-14 上游状态仍沿用 2026-11-12 复核，本轮未重查
---

# TASKS — 知识库维护

> 本页只放未完成的知识库维护事项：导航、坏链、过时声明和索引。跨仓施工任务只在 core 台账，不在此双写。

## 开放事项

### DOC-14 · NautilusTrader v2.0.0 正式版文档升级（挂起）

- **目标**：正式版发布后，复核 [NT 侧车运维指南](guides/nt-sidecar-operations.md) 的版本、启动、配置和数据契约。
- **重开条件**：NautilusTrader v2.0.0 正式版发布，或 core `QT-02` 确认切换 `FillTiming`。
- **验收**：指南可按新正式版执行；`FillTiming` 对齐进入升级验收门，NT 侧支持 core 所需的 `next_open` 语义；不一致时 K15 报错路径有用例或明确说明。
- **边界**：不提前按 RC 改文档，不改 ADR 正文；适配代码归属在重开时另立 owner 仓工单。
- **最近上游复核**：2026-11-12 最新为 `v2.0.0rc9`，仍无正式版；本轮只整理台账，未重新查询上游。

### DOC-V2-ADR-BACKLOG · v2.0 三条前置 ADR 的立项与起草 [P1] 🔶 已裁：只起草 ①（ADR-042 `Proposed`）

- **目标**：把 `docs/design/v2-0-target-architecture.md` §9 的三条前置 ADR 从「待裁决 / Proposed（无文件）」落成可审的提案，或在裁决为「暂不立」时如实登记。
- **上下文**：目标 §9 明写这三条**只是待裁决主题**、状态全部 `Proposed`，且 12 仓 grep 只在目标文档自身命中——**没有任何 ADR 文件**。三条主题：① **只读研究快照与粗筛边界**（触发：只读快照 / 粗筛确有实证需求时）；② **动态选包、隐私、校准与回退**（触发：启动动态路由前）；③ **V3 蒸馏准入**（触发：仅 P3 触发时）。缺 ADR ⇒ data 的只读快照导出、agent 的粗筛、analytics 的 Block Bootstrap、core 的 V2 选包全部没有合法依据。
- **裁决（2026-11-30，ODR-075 D4）**：**只起草 ①**，且只到 `Proposed`（不自判 `Accepted`）；② 标「等 P2a 后起草」；③ 标「不触发不立」；三条**不合并**。
- **已交付**：① → [`ADR-042`](adr/adr-042-readonly-snapshot-and-coarse-screening-boundary.md)（`Proposed`，含 D1~D5 草案与 6 条待答问题）；`ADR.md` 索引已加行；`docs/README.md` 计数已同步（42 条 / ODR 001–075）。
- **维持未起草（不得据此施工）**：② 动态选包、隐私、校准与回退——等 P2a 通过且有校准证据后再起草；③ V3 蒸馏准入——仅 P3 触发，不触发不立。
- **约束与非目标**：不提前写 Accepted 决策；不改既有 ADR 正文（只增不删、取代流程不变）；不把目标文档改写为现状。
- **验收**：三条主题各有一个明确状态，且与目标 §9、`ADR.md`、各仓台账一致；① 的批准（→`Accepted`）另需主任裁决。
- **边界**：ADR 载体在本仓；技术内容归对应 owner 仓评审。
- **剩余待定**：`ADR-042` 的 `Proposed → Accepted` 时机，以及 §3 的 6 条待答问题（快照存储与保留期、版本口径、淘汰标准与护栏、侧车授权模型、导出与 PIT 关系、触发度量）。

除 DOC-14 与 `DOC-V2-ADR-BACKLOG`（①②③ 状态跟踪）外，本仓当前无其他开放维护事项。

## 历史与跨仓入口

- 已完成文档任务原文、施工记录和验收证据见 [任务归档](archive/tasks-archive-2026-11.md)；更早历史见 [归档索引](archive/README.md)。
- 系统施工顺序与跨仓工单见 [core TASKS.md](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md)。
- 契约形状与版本纪律见 [contracts TASKS.md](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/docs/TASKS.md)。
- 工具层任务见 [kit TASKS.md](https://github.com/ruoxizhnya/tellurion-kit/blob/main/docs/TASKS.md)。

完成事项直接从本页移除并移入既有归档；需要历史检索时按任务 ID 查询，不在本页保留施工编年史。
