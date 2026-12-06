---
status: active
last-verified: 2026-12-06
verified-by: 2026-12-06 新增 `DOC-V3-DECISION-REVIEW`（V3 设计承接已落，ADR-053 仍 Proposed，待主任确认）；此前 2026-11-30 `DOC-V2-ADR-BACKLOG` ✅ 收口（验收=三条各有明确状态且与目标 §9/`ADR.md`/各仓台账一致；② 判定「不起草」：触发链 `CORE-V2-P2A-MONITOR-WIRING` ⏸→`CORE-V2-P1D-FREEZE-V1` ⏸→P1b→`CORE-S1-EXIT-EVIDENCE` ⏸ 全部未达成且无可复核校准证据，原文、理由与证据链移入归档）；同日 DOC-14 重查上游（仍为 `v2.0.0rc9`，2026-11-10 发布，无正式版，维持 ⏸）；此前：ODR-075 D4 落账后按主任授权代裁六条（新增 `adr-042` 并推进 **Accepted**，注明「经主任授权本轮代裁、非亲签」；`ADR.md` 与 `docs/README.md` 计数同步 42 条 / ODR 001–075）
---

# TASKS — 知识库维护

> 本页只放未完成的知识库维护事项：导航、坏链、过时声明和索引。跨仓施工任务只在 core 台账，不在此双写。

## 开放事项

### DOC-V3-DECISION-REVIEW · V3.0 承接设计的决策收口（等待确认）

- **目标**：确认 V3.0 承接设计的三项边界：① ADR-052 平台验收/策略晋级分离；② ADR-053 领域 owner 与身份边界；③ V3 迁移计划 P0/M0–M4 是否进入单独评审。
- **当前事实（2026-12-06）**：审查、Vision 承接、目标架构、迁移计划已落；ADR-052 为 `Accepted`（非亲签）；ADR-053 为 `Proposed`；V3 白皮书与承接设计均为 `draft`，**不授权施工**。
- **验收**：① ADR-053 状态明确（转 `Accepted` 或退回修改）；② 若确认 V3 方向，入口页/ADR 索引状态同步；③ 若否决，相关 V3 文档标 `archived` 或退回，不留下「已批准」的误读。
- **边界**：只做决策与文档状态同步；不派生 M0 代码工单、不合并六分支、不打 kit tag、不改业务仓。
- **关闭条件**：主任明确确认/否决 ADR-053 与迁移阶段授权；关闭时把结论写回本行并移入归档。
- **重开条件**：若 V2 主阻断链（S1 / P1b / strategy 两单 / V1 冻结）状态变化，先复核本行再决定是否更新 V3 文档。

### DOC-14 · NautilusTrader v2.0.0 正式版文档升级（挂起）

- **目标**：正式版发布后，复核 [NT 侧车运维指南](guides/nt-sidecar-operations.md) 的版本、启动、配置和数据契约。
- **重开条件**：NautilusTrader v2.0.0 正式版发布，或 core `QT-02` 确认切换 `FillTiming`。
- **验收**：指南可按新正式版执行；`FillTiming` 对齐进入升级验收门；NT 侧支持 core 所需的 `next_open` 语义；不一致时 K15 报错路径有用例或明确说明。
- **边界**：不提前按 RC 改文档，不改 ADR 正文；适配代码归属在重开时另立 owner 仓工单。
- **最近上游复核**：**2026-11-30 复核 —— 仍无正式版**。官方开源页与首页均标 `Latest release v2.0.0rc9`，`RELEASES.md` 记 `2.0.0rc9` 发布于 **2026-11-10**（rc8 2026-10-28、rc7 2026-10-15）；PyPI 上最后稳定版仍是 1.231.0。⇒ 重开条件（正式版发布）**今天不成立**，维持 ⏸；下轮复核按同一来源再查（rc 序列若有 rc10+ 只更新本行，不改文档正文）。
- **2026-12-01 事实更正（不改变挂起状态）**：core `8523ce3` 已把侧车 pin 由 rc6 提到 rc9。据此只更正指南里三处与代码不符的过期事实（§1.1 当前 pin、§1.2 测试条数 63→108、§6 第 5 条 Python 区间），**未**按 RC 重写指南语义、未动 ADR 正文；`DOC-14` 的验收范围仍是正式版发布后的全流程复核。

除 DOC-14 外，本仓当前无其他开放维护事项。`DOC-V2-ADR-BACKLOG` 已于 2026-11-30 ✅ 收口（① Accepted 授权代裁；**② 判定「不起草」**——触发点 `CORE-V2-P2A-MONITOR-WIRING` 仍未开工且无校准证据，先把「离散默认 / 防抖 / 外部 `StatePayload` 禁令」写成 ADR 只会变成预设答案；③ 不触发不立）。②③ 的状态唯一真相在 [目标 §9](design/v2-0-target-architecture.md) 表；**② 的立项条件 = `CORE-V2-P2A-MONITOR-WIRING` ✅ 且有可复核校准证据**，满足时按 ODR 新立起草单。原文、判定理由与证据链见[归档](archive/tasks-archive-2026-11.md#DOC-V2-ADR-BACKLOG)。

## 历史与跨仓入口

- 已完成文档任务原文、施工记录和验收证据见 [任务归档](archive/tasks-archive-2026-11.md)；更早历史见 [归档索引](archive/README.md)。
- 系统施工顺序与跨仓工单见 [core TASKS.md](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md)。
- 契约形状与版本纪律见 [contracts TASKS.md](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/docs/TASKS.md)。
- 工具层任务见 [kit TASKS.md](https://github.com/ruoxizhnya/tellurion-kit/blob/main/docs/TASKS.md)。

完成事项直接从本页移除并移入既有归档；需要历史检索时按任务 ID 查询，不在本页保留施工编年史。
