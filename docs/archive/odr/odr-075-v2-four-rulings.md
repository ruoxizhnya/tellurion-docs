# ODR-075: v2.0 四个裁决点（C-1 接线 / C-2 入 hash / P1c 归属 / 前置 ADR 起草顺序）

> **Status**: Accepted
> **Date**: 2026-11-30
> **Category**: Process
> **Related ADRs**: [ADR-042](../adr/adr-042-readonly-snapshot-and-coarse-screening-boundary.md)（本记录 D4 授权起草；**同日已按主任授权代裁六条并推进至 `Accepted`**，非主任亲签）、[ADR-039](../adr/adr-039-metric-authority-and-dual-implementation.md)（指标权威：core 运行时权威 / analytics 只读参考）、[ADR-040](../adr/adr-040-risk-snapshot-single-source.md)（风控快照形状唯一真相）、[ADR-041](../adr/adr-041-ai-factor-tools-no-phantom-endpoints.md)（能力未提供就显式「未提供」）
> **Supersedes**: n/a（承 `docs/design/v2-0-target-architecture.md` §6 门禁与 §9 前置 ADR；本记录只裁决，不含施工）

---

## Context

- **范围**：v2.0 目标是"目标非现状"，实现前提是先把三处**目标与代码的冲突**裁决掉。2026-11-30 的差距分析（`.trae/documents/v2-gap-analysis-2026-11-30.md`）与四点决策材料（`.trae/documents/v2-decision-analysis-2026-11-30.md`）列出 C-1 / C-2 / P1c owner / 前置 ADR 四题，主任按建议拍板。
- **判断依据**：一律贴 v2 目标自身的条款（§1 原则、§2 稳定内核、§3 链路、§4 仓级增量、§5 修法、§6 门禁、§7 验收、§9 前置 ADR）与各仓**已冻结的契约文本**；不按通用最佳实践选型。
- **纪律**：本记录只裁决"做不做 / 归谁 / 先做什么"，不含施工；代码与各仓台账由对应施工会话落账。
- **材料**：`.trae/documents/v2-decision-analysis-2026-11-30.md`（每题按「v2 依据 → 选项 → 各自破坏什么 → 推荐 → 落地要点」）。

## Decision

### 裁决速览

| # | 议题 | 裁决 | 一句话理由 | 落点 |
|---|---|---|---|---|
| D1 | C-1 · `CheckOrder` 接线 or 改目标 | **接线（最小裁决集）** | v2 §2/§3/§5.4 与两份冻结契约 + 一条护栏四者同向；改目标要同时推翻四处，且"别处"没有落点 | core `CORE-V2-P1A-CHECKORDER-ZERO-BROKER` ⛔→⬜ |
| D2 | C-2 · 数据版本是否入 `dataset_snapshot_hash` | **入（补填空格）** | 契约早已把 `DataVersion` 定为六项之一并参与编码；data 已填、core 空着 ⇒ 两侧 hash 必然不一致（已发生的双值 bug） | core `CORE-V2-P1A-REPLAY-BITWISE` ⛔→⬜；data 新立 `DATA-V2-DATA-VERSION-SEMANTICS` |
| D3 | P1c · 滚动相关性 owner | **analytics** | v2 §2/§4：analytics 只读参考、orchestration 不解释结果；判定放调度侧会违反其边界条款 | analytics `ANALYTICS-V2-P1C-ROLLING-CORRELATION` ⛔→⬜；orchestration 只调用并存证 |
| D4 | 三条前置 ADR 是否起草 | **只起草 ①（`Proposed`）**；② 等 P2a 后；③ 不触发不立；**三条不合并** | v2 §9 的触发时机 + §1"V1 是默认安全状态，动态路由可以永远不做" | docs 新立 `ADR-042`；`DOC-V2-ADR-BACKLOG` 收口本条 |

### D1 · C-1：`CheckOrder` 接线（最小裁决集）

- **裁决**：**接线**。在 core 进程内实现最终裁决，并在两个消费点前置：手工下单（`cmd/analysis/handlers_execution.go:178-233`）与 `ExecEngine.Submit`（今日为 stub）。
- **范围（做）**：① 数量合法（复用 `pkg/risk/lot.go:136 ValidateOrderQuantity`，实测今天零生产调用）；② 单票权重上限（`risk.Policy.Config.MaxPositionWeight`，`PolicyFromSnapshot` 已有）；③ 停牌 / 不可交易（若 `pkg/marketdata/riskwarning.go` 在场上则接，不新增数据面）。
- **fail-closed**：零值 `Verdict{}` 一律拒绝（`pkg/risk/interfaces.go:42-51` 已冻结该语义）。
- **明确不做（留 K1+）**：T+1、自成交、涨跌停制度等实盘级合规规则（`pkg/risk/interfaces.go:64-66` 明写留 K1+）；不借本单引入实盘通道。
- **理由**：v2 §2 把"最终订单由 core 进程内 `CheckOrder` 裁决"列为演进中不改变什么；§3 规定控制面"不能直接发出不受约束的订单"；§5.4 写"无论谁选包，最终订单仍过 core CheckOrder"；且 `pkg/trading/interfaces.go:89-91`、`pkg/risk/interfaces.go:59-66` 两份冻结契约与 `exec_submit_risk_check_test.go` 护栏已按同一结论固化。反向（改目标）需同时改四处，且 broker 只有整手形状校验（`tellurion-broker:internal/gateway/mock.go:670`）、orchestration 不解释结果、risk 不出订单——"别处"没有承担者。
- **代价**：执行面行为变化（手写下单开始会被拒）；需要持仓读取依赖，但**不改** `OrderIntent` 冻结形状，按装配期注入。
- **验收**：拒绝裁决下 `trader.SubmitOrder` 调用次数 = 0；破坏验证摘闸门 ⇒ 计数 1、用例红。

### D2 · C-2：数据版本入 `dataset_snapshot_hash`（附硬前提）

- **裁决**：**入**。这是"补填空格"，不是改语义：`contracts/engine/provenance.go:145-178` 早已把 `DataVersion` 定为 `DatasetSnapshotInput` 六项之一并参与编码；data 侧已填（`tellurion-data:internal/serving/aggregator.go:144`），core 侧一直空着（`pkg/backtest/provenance.go:284-288`）——两侧 hash 今天必然不一致。
- **硬前提**：`data_version` 必须**由数据内容 / 批次派生、可复算、稳定**（同一数据两次查询同值；改一行则变）。由 data 新单 `DATA-V2-DATA-VERSION-SEMANTICS` 先行交付；若取"日切 / 查询时刻"，A 方案失效。
- **core 侧四件事**：① 从 `/datasets/resolve` 的 `metadata.data_version` 填入；② 缺失时保留空串并显式标「未登记」（不编造版本号）；③ 旧 run **不改写、不重算、不迁移**，读面加「早于水位登记」派生标记；④ 两条护栏：「改一行行情 ⇒ version 变 ⇒ dataset hash 变」与「同请求下 core hash == data hash」。
- **P1a② 判据（定稿）**：同一 `dataset_snapshot_hash` + 同一 `run_spec_hash` + 同一 seed ⇒ 两次 run 结果逐位一致；`dataset_snapshot_hash` 相同即代表数据版本相同。
- **兼容性结论**：**历史 run 的 hash 不失效**（hash 是落库值，不重算）；**不需要 hash 算法版本化**（编码与字段未变）；代价只有以 hash 为键的物化各 miss 一次（正确行为）。
- **理由**：v2 §5.1"复用现有 `dataset_snapshot_hash`…hash 能标识输入"；§6 P1a② 的"冻结输入"必须可判定；且"同一事实两个值"违反单一真相源。

### D3 · P1c：滚动相关性归 analytics

- **裁决**：**归 `tellurion-analytics`**。扩既有 `POST /api/analysis/correlation`（`internal/httpapi/api.go:69`、`internal/analysis/correlation.go:15-36`）：请求加 `baseline_run_ids` / `candidate_run_id` / `window` / `threshold`；响应加 `rolling[]` / `max_corr` / `pass` / `method_version`。
- **分工（三层，缺一不可）**：① **算与阈值结论**归 analytics（只读）；② **调度与证据坐标**归 orchestration——只调用该端点并把请求/响应写 `run.run_artifacts`，**不解释 `pass` 的业务含义**；③ **采用 / 拒绝**归门禁记录（core 台账 + ODR），服务不拥有人工决策权。
- **`baseline_run_ids` 由调用方显式传入**（取自 strategy 资产面已 promoted 的 V1 与在册策略），analytics 不跨仓查资产库或 run 表。
- **不立项**：Block Bootstrap 与规则 / HMM 基线——仅在启动动态路由时增加，需 ADR-042 之外的"动态选包"ADR（现未起草）。
- **理由**：v2 §2/§4 的职责边界（analytics 只读对照；orchestration 不解释结果）+ §7.1"人工口头认可不能补齐机器证据"。

### D4 · 三条前置 ADR：只起草 ①，顺序 ① → ② → ③，不合并

- **裁决**：现在**只起草 ①**（`ADR-042`，状态 `Proposed`，**不自行判 Accepted**）；② 标"等 P2a 后起草"；③ 标"不触发不立"。三条**不合并**。
- **顺序与理由**：① 是唯一在 P1d 之前可能被真实痛点触发的一条（data 只读快照导出、agent 粗筛），且产物**只读**、不涉资金决策权；② 涉决策权与资金路径，必须在 P2a 通过、有校准证据后再起草（v2 §1 明写"V1 是默认安全状态，动态路由可以永远不做"）；③ 仅 P3 触发，且以"V2 长期有效"为前提，不触发不立。
- **不合并的理由**：①② 合并会让人把"读快照"误读为"可影响选包"（只读 vs 决策权）；②③ 合并会让未触发能力搭车获批（违反"未触发不建设"）。
- **落地**：docs 仓新建 `ADR-042`（`Proposed`）；`ADR.md` 索引加行；`DOC-V2-ADR-BACKLOG` 按本条收口（只保留"② 等 P2a / ③ 不立"的状态记录）。

### D5 · 施工顺序（排序结论）

**先做 C-2 的填空**（成本最低、修已发生的双值 bug，且同时解锁 P1a② 与 orchestration 的重放证据）→ **C-1 接线次之** → P1a③ / P1c 退市证据并行 → P1d / P2a 等前置。C-2 的 data 侧语义单 `DATA-V2-DATA-VERSION-SEMANTICS` 是 core 填空的硬前置。

## Consequences

- **该解锁的**：P1a② 与 P1a④ 不再是"等裁决"，转为可开工（各有前置）；analytics P1c 入口可开工；orchestration 重放与 P1c 存证可开工。
- **未解锁的（仍待定）**：P1b（`hypothesis_source`，等 P0a/S1 出口）；P1d / P2a / P2b（等 P1b/P1c 与前置 ADR）；data 只读快照导出与 agent 粗筛（等 `ADR-042` `Proposed` → `Accepted`）；② 动态选包 ADR（等 P2a 后）；③ V3 蒸馏（不触发）。
- **风险**：C-1 接线会改变手工下单行为（会被拒），需在施工单里明确错误码与启动日志；C-2 的成败完全取决于 `data_version` 语义是否内容派生。

## References

- `docs/design/v2-0-target-architecture.md` §1/§2/§3/§5/§6/§7/§9
- `.trae/documents/v2-gap-analysis-2026-11-30.md`、`.trae/documents/v2-decision-analysis-2026-11-30.md`
- core：`pkg/risk/interfaces.go:42-97`、`pkg/trading/interfaces.go:86-99`、`pkg/backtest/provenance.go:284-288`、`cmd/analysis/handlers_execution.go:178-233`
- contracts：`engine/provenance.go:145-178`
- data：`internal/serving/aggregator.go:138-149`、`internal/serving/dataset.go:112-117`
- analytics：`internal/httpapi/api.go:69`、`internal/analysis/correlation.go:15-36`
- orchestration：`internal/plan/plan.go:3-12`、`internal/httpapi/artifacts.go:3-27`
- broker：`internal/gateway/mock.go:670`
