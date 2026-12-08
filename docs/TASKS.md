---
status: active
last-verified: 2026-12-08
verified-by: 2026-12-08 新增 `DOC-V3-M4-DESIGN`（M4 设计稿 + 闸门评估 + 拆单，未授权）；`DOC-V3-M3-WRITEBACK` ✅ 关闭（M3 三段报告 + 出口/阶段门判定 + 设计偏差登记，原文移入 `docs/archive/tasks-archive-2026-12.md`）；此前记录：2026-12-06 ADR-052 维持 Accepted、ADR-053 由 Proposed 转 Accepted（均非亲签），新增 M0 实现设计，并把 `DOC-V3-DECISION-REVIEW` 改为 `DOC-V3-M0-WRITEBACK`（等待实现回写）；此前 2026-11-30 `DOC-V2-ADR-BACKLOG` ✅ 收口（验收=三条各有明确状态且与目标 §9/`ADR.md`/各仓台账一致；② 判定「不起草」：触发链 `CORE-V2-P2A-MONITOR-WIRING` ⏸→`CORE-V2-P1D-FREEZE-V1` ⏸→P1b→`CORE-S1-EXIT-EVIDENCE` ⏸ 全部未达成且无可复核校准证据，原文、理由与证据链移入归档）；同日 DOC-14 重查上游（仍为 `v2.0.0rc9`，2026-11-10 发布，无正式版，维持 ⏸）；此前：ODR-075 D4 落账后按主任授权代裁六条（新增 `adr-042` 并推进 **Accepted**，注明「经主任授权本轮代裁、非亲签」；`ADR.md` 与 `docs/README.md` 计数同步 42 条 / ODR 001–075）
---

# TASKS — 知识库维护

> 本页只放未完成的知识库维护事项：导航、坏链、过时声明和索引。跨仓施工任务只在 core 台账，不在此双写。

## 开放事项

### DOC-V3-M0-WRITEBACK · V3.0 M0 实现结果的文档回写（等待实现）

- **目标**：把 V3.0 M0 的实现结果回写到文档：契约版本、存储/API、真实重放结论、破坏验证与剩余边界。
- **当前事实（2026-12-06）**：ADR-052/053 均 `Accepted`（非亲签）；审查、Vision 承接、目标架构、迁移计划与 [M0 实现设计](design/v3-0-m0-implementation-design.md)已落；业务仓实现与真栈重放尚未执行，M0 未完成。
- **验收**：① 逐仓记录实际提交/tag 与测试结果；② 记录一次真实重放的三态结论（通过/失败/不可判/环境失败各自如实）；③ 四类破坏验证均红；④ 未完成项保留，不用旧 `E-V44-2` 冒充本次输出。
- **边界**：只做文档回写与状态同步；不改业务仓代码、不合并六分支、不打 kit tag、不派生 M1–M4。
- **关闭条件**：M0 实现设计与跨仓 e2e 的完成定义全部满足，或明确判定阻断并保留未完成项；关闭时移入归档。
- **重开条件**：contracts 发版/数据仓/编排仓实现状态变化时，按本行回写；若 V2 主阻断链状态变化，先复核再更新 V3 文档。

### DOC-V3-M4-DESIGN · V3.0 M4 实现设计与进入闸门 ✅ 2026-12-08（已批准；主干实现回写见下条）

- **目标**：在 M4 未授权前提下，产出 [M4 实现设计](design/v3-0-m4-implementation-design.md)（D-1~D-8 裁决、`contracts/model` 五形状、canonical、三态 fail-closed、存储 owner、复用 M3 八态、T0–T6 主干 + Tier 2 族内、出口映射）并把 M3 收口缺口列为 M4 前置（设计 §0.2）。
- **当前事实（2026-12-08）**：M3 为「实现完成、验收部分未跑」（出口 #3 partial / 四仓未 push / CI 与 `-race` 未跑 / analytics `analysis_type` CHECK 未扩）；M4 首切片采用「进入闸门评估先于族类选型」，族类未定；**2026-12-08 用户授权逐项批准 D-1~D-8（细化见设计 §4.0），先 Phase 0 再实现 M4；M3 #5 漂移 owner 裁为 core 计算 / analytics 报告**。
- **验收**：① 设计稿 14 节齐全，D-1~D-8 各有裁决/理由/代价/备选/状态；② §3 评估表四维 + 三件齐决策规则 + 族类映射；③ §10 T 表每单有仓/产出/验收/破坏验证；④ §11 四条出口逐条映射；⑤ 文档工具链 6 脚本 EXIT=0。
- **边界**：只做设计与拆单；不写业务代码、不发版、不升下游 pin、不写各仓 `docs/TASKS.md`、不 push。
- **关闭条件**：设计稿已获批准（2026-12-08）；Phase 0（M3 前置 #1–#4 收口 + #5 漂移落地）完成即转 M4 施工。
- **重开条件**：M4 授权、族类经 §3 闸门选定、或 M3 前置缺口状态变化时，按本行回写。

### DOC-V3-M4-WRITEBACK · V3.0 M4 主干实现结果回写 ✅ 2026-12-08

- **目标**：把 M4 主干 T1–T6 的实现结果回写到文档：契约版本、各仓提交、出口逐条映射、破坏验证、未跑项与偏差。
- **收口事实（2026-12-08）**：T1–T6 落五仓 —— contracts `d63dadd`/`v0.32.0`（`model` 五形状，导出面 963→1008）、strategy `ee53aea`、orchestration `99c9add`、core `229d939`+`8c1efc3`+`2390f98`、analytics `2678147`；四仓 pin `v0.32.0` 并 push；16 条破坏验证全还原。出口 4 条均 in-process 可复核（[报告](reviews/2026-12-08/v3-m4-result.md) §2）。
- **按「未跑即未完成」**：真栈 e2e / 跨仓 HTTP 联调 / `-race` / CI 未跑 ⇒ 状态写「实现完成、验收部分未跑」，**不写「M4 完成」**；Tier 2（GBDT/DL / 生成式 / 路由 / 蒸馏）未启动（§3 闸门评估未产实测痛点、族类未选）。
- **偏差登记**：strategy `ee53aea` commit 标题带 BOM（已推送，未改写历史）；analytics 既有迁移重放缺陷 `ANA-MIGRATION-REPLAY-ORDER` ⏸（非本阶段引入）；core 三条既有红未修（P0-C 登记）。
- **同日全面收口轮补记（2026-12-08 晚）**：五仓全量 `-race` 实测全绿（core 带隔离库 DSN，全 80+ 包 `EXIT=0`）；core **首次真跑真库腿**（`-tags=integration ./pkg/storage/... ./pkg/backtest/...`，隔离库 `tellurion_core_m4_test`）全绿；core 三条既有红**全修**（`E-V44-3` 维持 absent 但理由重登记 + 新增 `mutation.log` 与 `COVERAGE.d` 登记、§八 census 补 0）；`cmd/analysis` 16 个测试文件的 `gin.SetMode` 数据竞争按 AUD-12 规则清除（生产代码零改动）；analytics `ANA-MIGRATION-REPLAY-ORDER` **已修**（`NOT VALID` + 链尾 `VALIDATE`，非空库重放转绿 + 新增 `TestPGAnalysisTypeCheckIsValidated`）。破坏验证合计 18 条（新增第 17/18 条）全还原。**真栈 e2e 仍 `environment_failed` + `not_wired`**（M4 生产装配按裁决延后），CI 未跑 —— 详见[报告](reviews/2026-12-08/v3-m4-result.md) §8。
- **关闭条件**：报告 + 看板 + 设计 §15 已回写，文档工具链 6 脚本 EXIT=0。关闭后移入归档（待 M4 全部验收跑完后）。
- **重开条件**：真栈 / CI 跑出结果、Tier 2 选族开工、或上述偏差状态变化时，按本行回写。

### DOC-V3-M3-WRITEBACK · V3.0 M3 设计与三段收口回写 ✅ 2026-12-08（已移入[归档](archive/tasks-archive-2026-12.md#DOC-V3-M3-WRITEBACK)）

- **收口**：M3a / M3b / M3c 三段报告齐全（[M3a](reviews/2026-12-08/v3-m3a-result.md) / [M3b](reviews/2026-12-08/v3-m3b-result.md) / [M3 收口](reviews/2026-12-08/v3-m3-result.md)）；出口 4 条逐条映射真实测试名与 commit（#1 / #2 / #4 可复核、**#3 partial：漂移面无实现**）；阶段门（`05` §8）7 条全过（#1 带边界）；[M3 设计](design/v3-0-m3-implementation-design.md) 新增「M3c 施工偏差登记」6 条；[看板](V3-HANDOFF/07-阶段进度看板.md) M3 行与 contracts 版本行回写；文档工具链 5 条 EXIT=0。
- **按「未跑即未完成」关闭**：真栈 e2e / 跨仓 HTTP 联调 / `-race` / CI 未跑，四仓提交未 push ⇒ 状态写「实现完成、验收部分未跑」，**不写「M3 完成」**。原文与关闭说明见归档。

### DOC-14 · NautilusTrader v2.0.0 正式版文档升级（挂起）

- **目标**：正式版发布后，复核 [NT 侧车运维指南](guides/nt-sidecar-operations.md) 的版本、启动、配置和数据契约。
- **重开条件**：NautilusTrader v2.0.0 正式版发布，或 core `QT-02` 确认切换 `FillTiming`。
- **验收**：指南可按新正式版执行；`FillTiming` 对齐进入升级验收门；NT 侧支持 core 所需的 `next_open` 语义；不一致时 K15 报错路径有用例或明确说明。
- **边界**：不提前按 RC 改文档，不改 ADR 正文；适配代码归属在重开时另立 owner 仓工单。
- **最近上游复核**：**2026-11-30 复核 —— 仍无正式版**。官方开源页与首页均标 `Latest release v2.0.0rc9`，`RELEASES.md` 记 `2.0.0rc9` 发布于 **2026-11-10**（rc8 2026-10-28、rc7 2026-10-15）；PyPI 上最后稳定版仍是 1.231.0。⇒ 重开条件（正式版发布）**今天不成立**，维持 ⏸；下轮复核按同一来源再查（rc 序列若有 rc10+ 只更新本行，不改文档正文）。
- **2026-12-01 事实更正（不改变挂起状态）**：core `8523ce3` 已把侧车 pin 由 rc6 提到 rc9。据此只更正指南里三处与代码不符的过期事实（§1.1 当前 pin、§1.2 测试条数 63→108、§6 第 5 条 Python 区间），**未**按 RC 重写指南语义、未动 ADR 正文；`DOC-14` 的验收范围仍是正式版发布后的全流程复核。

除 DOC-14 与 `DOC-V3-M0-WRITEBACK` 外，本仓当前无其他开放维护事项。`DOC-V2-ADR-BACKLOG` 已于 2026-11-30 ✅ 收口（① Accepted 授权代裁；**② 判定「不起草」**——触发点 `CORE-V2-P2A-MONITOR-WIRING` 仍未开工且无校准证据，先把「离散默认 / 防抖 / 外部 `StatePayload` 禁令」写成 ADR 只会变成预设答案；③ 不触发不立）。②③ 的状态唯一真相在 [目标 §9](design/v2-0-target-architecture.md) 表；**② 的立项条件 = `CORE-V2-P2A-MONITOR-WIRING` ✅ 且有可复核校准证据**，满足时按 ODR 新立起草单。原文、判定理由与证据链见[归档](archive/tasks-archive-2026-11.md#DOC-V2-ADR-BACKLOG)。`DOC-V3-M3-WRITEBACK` 已于 2026-12-08 ✅ 关闭，原文见[2026-12 归档](archive/tasks-archive-2026-12.md)。

## 历史与跨仓入口

- 已完成文档任务原文、施工记录和验收证据见 [任务归档](archive/tasks-archive-2026-11.md)；更早历史见 [归档索引](archive/README.md)。
- 系统施工顺序与跨仓工单见 [core TASKS.md](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md)。
- 契约形状与版本纪律见 [contracts TASKS.md](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/docs/TASKS.md)。
- 工具层任务见 [kit TASKS.md](https://github.com/ruoxizhnya/tellurion-kit/blob/main/docs/TASKS.md)。

完成事项直接从本页移除并移入既有归档；需要历史检索时按任务 ID 查询，不在本页保留施工编年史。
