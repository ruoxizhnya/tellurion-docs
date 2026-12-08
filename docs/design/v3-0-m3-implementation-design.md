---
status: approved
type: design
last-verified: 2026-12-08
verified-by: "2026-12-08 用户授权 M3 施工（『M2 已收口，按规划开始实现 M3』）；M2 出口四项产物已核实落地（strategy 1826d75 / orchestration 2b2f933 / core 3a9678b / orchestration aa4157f）；D-1~D-7 按本文落笔；2026-12-08 M3 三段收口，M3b / M3c 施工偏差已登记在 §4.4 之后（仅登记，不改裁决）"
---

# Tellurion V3.0 M3 实现设计：双跑、监控与退役

> **本文是设计，不是施工台账。** 施工单在本文 §9 冻结文本，授权后分别落到各仓 `docs/TASKS.md`；本文只定义字段、身份、canonical、状态机、fail-closed 与验收。
> **M3 已获施工授权**（2026-12-08 用户：「M2 已收口，按规划开始实现 M3」）。D-1~D-7 按本文落笔，不再逐条等批；施工单一单一 commit、一段一收口。
> **M2 硬前置已满足**：ForwardPaper 控制面（T7 `2b2f933`）、冻结节（T4 `1826d75`）、`cmd/paperday`（T8 `3a9678b`）、M2 e2e（T9 `aa4157f`）均已落地，M2 收口报告 `docs/reviews/2026-12-07/v3-m2-result.md`。
> **不新建仓、不新建库、不建第二本账、不复制服务仓契约正文**；跨仓代码引用一律完整 URL，同仓文档用相对链接。
> **继承 M1/M2 边界**：`event_kernel = absent`；`risk.risk_events` 写入面归 risk 仓；无真钱 / 无 XTP；EvidenceBundle v1 的 7 类与 hash 逐字节不变。

## 0 状态与授权

| 项 | 状态（2026-12-08） |
|---|---|
| 用户授权 | **已授权 M3 施工**（2026-12-08）；M3a 先行，段门不过不进 M3b / M3c |
| M2 入口 | **已收口（2026-12-07）**：T0–T9 十腿全落；出口 4 done + #3 partial；本设计依赖的四项产物（T4 / T7 / T8 / T9）均已核实 |
| 本文状态 | `approved`（2026-12-08 随授权定稿）；D-1~D-7 按本文落笔；施工偏差回写 §3 与收口报告 |
| M3 出口 | 以 [`01` §7.3](../V3-HANDOFF/01-V2-V3-全盘计划.md) 四条为准，不以「代码写完」为准 |
| 内部三段 | M3a 双跑与单一权威 → M3b 五维实际 vs 预期 → M3c 再验证与退役（不改变 M3 的阶段定义，只是收口顺序） |
| 真钱 / XTP | **未授权** |

**授权不改变的事实**：任何一条验收未跑，就按 [`05` §7](../V3-HANDOFF/05-约束验收与验证口径.md) 写「未跑」，不得写「通过」；SKIP 不计入通过。

## 1 范围

### 1.1 五类工作（与 `01` §7.2 逐条对应）

1. **双跑**：候选链与旧链同窗口、同成本、同风险、同基线比较；差异按四类归因，超差未归因 = `inconclusive`。
2. **单一权威**：切换前旧链唯一权威；候选链失败不影响旧链；切换是单独裁决，不是双跑自动结果。
3. **实际 vs 预期**：收益 / 暴露 / 成交 / 风险 / 稳定性五维成对监控；缺输入 = `unavailable`，不折算 0。
4. **再验证触发**：八类触发（数据/标签/模型/策略/执行语义/漂移/成本容量/依赖升级/休眠重启）只产生事件与证据坐标，不自动改状态。
5. **正式退役**：`active → watch → reduced → suspended → revalidating → reactivated / retired / superseded`；每次迁移有原因 / 证据 / 批准人 / 回退。

### 1.2 明确不做

- 不自动切换权威、不自动休眠 / 降权 / 退役、不让 Agent 自批。
- 不长期双权威；不把双跑差异当晋级结论；不把历史切片学成永久开关。
- 不新建事件内核、不做真钱 / XTP、不写 `risk.risk_events`。
- 不扩 EvidenceBundle v1 的 7 类；不建第二本证据账 / 第二套 PIT / 第二套指标 / 第二份 canonical。
- 不把引擎对齐实验 `cmd/dualrun`（Go vs NT 侧车）当作策略双跑证据。
- 不做学习型组合、模型路由 / 蒸馏 / GBDT（M4）。

## 2 继承边界与复用落点

### 2.1 从 M2 继承（不得重建）

| 能力 | 落点 | M3 如何用 |
|---|---|---|
| 晋级阶梯 8 级 + 迁移账 | contracts `promotion`；orchestration `internal/promotion`、`run.strategy_promotions` | 权威切换先要求候选到达 `champion_candidate`；切换本身是独立记录（见 D-2） |
| EvidenceBundle 7 类 | contracts `evidence/bundle.go`；orchestration `internal/evidencebundle` | 候选证据仍由 M2 bundle 提供；M3 证据不塞进 v1（见 D-7） |
| 复核 attestation | contracts `review`；orchestration `run.promotion_reviews` | 切换批准人复用同一身份分离规则（agent 不得 approved） |
| ForwardPaper 控制面 | orchestration（M2 T7） | 双跑的「旧链」= 当前权威 ForwardPaper / `frozen_champion`；「候选链」= 新 ForwardPaper |
| 最小日循环 | core `cmd/paperday`（M2 T8） | 双跑两链复用同一 runner，不新建执行器 |
| 冻结节 | strategy（M2 T4） | 切换前旧链的权威锚；退役迁移必须引用 `freeze_id` |

### 2.2 既有资产（复用，不重写）

| 能力 | 既有落点 | M3 怎么用 |
|---|---|---|
| 影子口径锁 | core [`pkg/backtest/shadow_caliber.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/shadow_caliber.go)；contracts `shadow` | 双跑先比口径（`shadow_spec_hash` / 成本 / 风险 / 基线），再比数字 |
| 影子对照结论 | contracts `evidence.ShadowComparisonPayload`；orchestration `run.run_evidence` kind `shadow_comparison` | 复用 `basis/complete/metrics_failed` 语义；不另造结论词表 |
| run 收尾监控 | core [`pkg/backtest/monitor_report.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/monitor_report.go) | 五维监控的 core 计算基座；`Unavailable` 不降级为 ok |
| 滚动绩效与告警 | core [`pkg/strategy/monitor/monitor.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/strategy/monitor/monitor.go) | 复用阈值/告警；**不复用其三态做退役状态机** |
| TCA / 归因 | analytics `internal/analysis/tca.go`、`attribution.go`、`tca_report.go` | 五维报告只调用既有实现（ADR-048） |
| 内容寻址报告 | analytics `internal/analysis/batch_event_diff_report.go`（M2 T6a） | 双跑 / 五维 / 再验证报告沿用同一 `report_ref + report_hash` 模式 |
| 纯转移状态机模式 | core [`pkg/state/transition.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/state/transition.go) | 退役状态机按「纯函数 + 显式迁移矩阵 + 缺边拒绝」实现，但落点在 strategy |
| 引擎对齐实验 | core `cmd/dualrun` | **只复用 diff/容差工程模式**，不得作为策略切换证据 |

### 2.3 硬边界

- `event_kernel = absent`（core `e2e/v3m1` 的 `TestV3M1EventKernelAbsentIsDeclared` 钉住）；双跑一致不得写「事件权威已验证」。
- `POST /api/execution/orders` 强制 `decision_id`（M1 边界）；双跑 / 监控调用方必须带决策身份。
- 无真钱 / 无 XTP：两条链只能是 paper/mock 通道；实际成交缺失时如实 `unavailable`。
- 05 §6：真栈不可用记 `environment_failed`；`-race` 本机可跑（需显式 `CGO_ENABLED=1 CC=gcc`）。

## 3 七个裁决（D-1 ~ D-7）

> 每条给「裁决 / 理由 / 代价与约束 / 备选 / 状态」。**未批准前不得据此写代码。**

### D-1 双跑控制面归 orchestration

- **裁决**：双跑的 spec、日账、停止/回退状态由 orchestration 持有（新增 append-only `run.dual_run_specs` / `run.dual_run_days`）；core 只负责执行与计算（跑两链、逐日对比、产出证据），不新建第二运行账、不新建第二事件权威。
- **理由**：ADR-053 把运行编排与晋级调度给 orchestration；M2 ForwardPaper 控制面（T7）同仓，双跑是其下一阶段。
- **代价与约束**：core 候选链输出必须带 `authority=candidate`；orchestration 不重算指标；日账只追加。
- **备选**：放 core —— 否决（违反 ADR-053，把研究调度塞进热路径）。
- **状态**：已批准（2026-12-08 随 M3 施工授权）。

### D-2 单一权威 + 独立切换记录

- **裁决**：切换前旧链（当前权威 `frozen_champion` / ForwardPaper）是唯一权威；候选链只产对照证据。**权威切换**新增 orchestration append-only `run.authority_switches`，一条记录含 `from_definition_hash / to_definition_hash / from_freeze_id / dual_run_id / diff_ref+hash / bundle evidence_id / approver / decided_at / rollback_to / reason`。切换必须人类批准，**不得**由「差异在容差内」自动触发。
- **理由**：迁移计划 §7.2/§7.4 与目标架构 §2.7；V-25 明确影子/对照不自动替换 champion。晋级阶梯是 per-definition 的，跨定义的权威切换需要独立记录，不能硬塞进阶梯。
- **代价与约束**：候选链独立账户/独立状态/独立调度；候选失败不得影响旧链；切换前旧链始终可读。
- **备选**：按差异阈值自动切换 —— 否决（把晋级权交给统计噪声）。
- **状态**：已批准（2026-12-08 随 M3 施工授权）。

### D-3 容差表版本化 + 四类归因 + `inconclusive`

- **裁决**：容差以版本化对象 `dual_run_tolerance/v1` 冻结（五维、逐指标、绝对/相对容差、最小样本），`content_hash` 入 spec；差异归因闭集沿用 M1 四类（成本 / 约束 / 时点 / 近似）。超差且无法归因 ⇒ `inconclusive`；未归因不得宣称「一致」。
- **理由**：迁移计划 §7.3「差异在声明容差内，或差异有归因且被接受」；M1 已建立四类词表。
- **代价与约束**：口径不一致（`shadow_spec_hash` / 成本 / 风险 / 基线）先拒绝比较；容差表改动必换 hash。
- **备选**：每轮临时定容差 —— 否决（不可复核、不可跨轮比较）。
- **状态**：已批准（2026-12-08 随 M3 施工授权）。

### D-4 实际 vs 预期五维：core 算，analytics 报，缺数据 `unavailable`

- **裁决**：五维由 core 在日循环收尾成对计算（actual = paper 执行账，expected = ForwardPaper spec / 基线），analytics 只做内容寻址报告与归因（复用 TCA / drift）。任一维缺输入 ⇒ 该维 `unavailable`，不折算 0；顶层状态按 `05 §3` 三态。
- **理由**：ADR-048（core 运行时指标权威，analytics 只读）；N-11 owner = core + analytics。
- **代价与约束**：不新建第二套指标；不把「没有实际成交」写成「实际=预期」；报告不物化成第二写账。
- **备选**：analytics 自算五维 —— 否决（违反 ADR-048）。
- **状态**：已批准（2026-12-08 随 M3 施工授权）。

### D-5 再验证触发：闭集 + 只产事件，不自动改状态

- **裁决**：触发类型闭集 8 类（数据快照 / 标签 / 策略定义 / 执行语义 / 漂移 / 成本或容量 / 依赖升级 / 休眠后重启），每类绑定可观测源与判据；触发只产生 `revalidation_trigger` 事件与证据坐标，**不自动**降权 / 暂停 / 退役。
- **理由**：N-12「不把历史切片学成永久开关」；迁移计划 §7.4「不自动休眠/降权」；V-38 重定义要求以再验证替代自动休眠。
- **代价与约束**：触发源读不到 ⇒ `unavailable`，不得当「未触发」；判据必须能真红。
- **备选**：自动进入 `suspended` —— 否决（把监控信号当退役裁决）。
- **状态**：已批准（2026-12-08 随 M3 施工授权）。

### D-6 退役状态机归 strategy（八态 + append-only 迁移账）

- **裁决**：退役生命周期由 strategy 持有，新增 append-only `strategy.lifecycle_transitions`；状态集合 **8 个**：`active / watch / reduced / suspended / revalidating / reactivated / retired / superseded`（`reactivated` 是显式确认态，必须显式迁回 `active`，不得隐式跳过）。每次迁移必带 `reason / evidence_refs / actor / approver / rollback_to`；orchestration 只做触发与调度，core 只提供运行时证据。
- **理由**：策略资产生命周期 owner 是 strategy（ADR-053）；N-12 建议 owner = strategy + core；`pkg/strategy/monitor` 的 active/warning/stopped 是运行时告警三态，粒度与语义都不够，不能复用为退役状态。
- **代价与约束**：`frozen_champion` 与退役状态互引（`freeze_id`）；`retired` / `superseded` 后旧证据仍可读；迁移行不可删；agent 身份不得批准。
- **备选**：放 orchestration（与晋级账同仓）—— 若主任选此备选，D-1 的边界与 §7 存储表同步调整；代价是 strategy 身份与生命周期分居两仓。
- **状态**：已批准——按 strategy 落笔（2026-12-08 随 M3 施工授权）；若日后改判 orchestration，§4.3 / §7 / §9 T12 同批改。

### D-7 不扩 EvidenceBundle v1；M3 证据走新 kind + 内容寻址报告

- **裁决**：M3 新增证据先作为 `run.run_evidence` 的新 kind（`dual_run_diff` / `actual_vs_expected` / `revalidation_trigger`，最终名字以 T1 实现为准）+ analytics 内容寻址报告；**不修改** EvidenceBundle v1 的 7 类与 `bundle_content/v1`。权威切换记录（D-2）直接引用 `diff_ref + diff_hash` 与 M2 bundle 的 `evidence_id`。**退役迁移不写 `run_evidence`**：其唯一权威是 strategy 的 `strategy.lifecycle_transitions`（迁移行自带 hash），避免第二本账。若未来冻结节必须携带双跑证据，再另立 `bundle_content/v2` 设计（v1 逐字节不变）。
- **理由**：`contracts/evidence/bundle.go` 固定 7 类且 M2 golden 已冻结；在 v1 上做加法会破坏既有 hash 兼容。M3 出口也不要求 bundle 扩类。
- **代价与约束**：新 kind 必须同批改 orchestration `run_evidence` 的 CHECK 白名单与 `ddl_test.go`；旧读面继续可读；不建第二本账。
- **备选**：v1 直接加第 8 类 —— 否决（破坏 M2 7 类硬判据与 golden）。
- **状态**：已批准（2026-12-08 随 M3 施工授权）。

## 4 字段级契约

> 包位置：`contracts/dualrun`、`contracts/monitor`、`contracts/lifecycle`；只放纯形状 + `Validate` + canonical，不引业务依赖、不持状态。字段一经实现即冻结；确需新字段 ⇒ 升 `v2` 并作废对应表。

### 4.1 `contracts/dualrun`

**Spec**

| 字段（JSON 名） | 类型 | 必填 | 语义 |
|---|---|---|---|
| `dual_run_id` | string | 是 | 32 位小写 hex，orchestration 生成 |
| `candidate_definition_hash` | string | 是 | 候选策略 `definition_hash`（64 位小写 hex） |
| `candidate_paper_id` | string | 是 | 候选 ForwardPaper `paper_id` |
| `authority_definition_hash` | string | 是 | 当前权威策略 `definition_hash` |
| `authority_freeze_id` | string | 是 | 当前权威冻结节 `freeze_id`；没有冻结节 ⇒ 不得双跑 |
| `window_start` / `window_end` | string | 是 | `YYYY-MM-DD`，闭区间 |
| `calendar_ref` | string | 是 | 交易日历引用 |
| `universe_ref` | string | 是 | 股票池引用（两链必须同一 universe） |
| `cost_model_ref` | string | 是 | 成本口径（两链同一） |
| `risk_policy_ref` | string | 是 | 风险策略（两链同一） |
| `baseline_ref` | string | 是 | 基线引用（两链同一） |
| `tolerance_ref` | string | 是 | `dual_run_tolerance/v1` 的 id + hash |
| `shadow_spec_hash` | string | 是 | 口径锁（core 实际生效值；两链必须同一） |
| `registered_by` | string | 是 | 注册人（人或 `agent:` 前缀；agent 不得注册带切换意图的 spec） |
| `registered_at` | string | 是 | UTC 秒 |
| `spec_hash` | string | 是（派生） | 不入自身 canonical |

**Tolerance**

```text
Tolerance { tolerance_id, version("v1"), items[], content_hash }
ToleranceItem {
  dimension (returns|exposure|fills|risk|stability),
  metric, abs_tolerance, rel_tolerance, min_samples
}
```

规则：
1. 五维**每维至少一条** item；缺维即拒（M3a 与 M3b 共用同一张表）。
2. `abs_tolerance` / `rel_tolerance` 均 `≥0` 且不能同时为 0；`min_samples ≥1`。
3. 同一 `(dimension, metric)` 不得重复；`items` 按 `(dimension, metric)` 升序入 canonical。
4. 域标签 `tellurion.dualrun.tolerance/v1`。

**DailyRecord**

```text
DailyRecord {
  dual_run_id, trading_day,
  candidate ChainDay, authority ChainDay,
  diff DiffConclusion
}
ChainDay {
  chain_id, run_id, decision_ids[], equity, fill_count,
  status (ok|failed|unavailable), reason
}
DiffConclusion {
  conclusion (consistent|inconsistent_attributed|inconclusive|unavailable),
  exceed_items[] {dimension, metric, actual, expected, delta},
  attributed_to[] (cost|timing|constraint|approximation),
  reason
}
```

规则：
1. `(dual_run_id, trading_day)` 唯一；重复触发幂等返回既有行。
2. 任一链 `status != ok` ⇒ `diff.conclusion = unavailable`，不得判一致。
3. `inconsistent_attributed` 必须 `attributed_to` 非空（四类闭集，去重升序）。
4. `inconclusive` 必须 `reason` 非空；`consistent` 不得带 `exceed_items`。

**AuthoritySwitch**

```text
AuthoritySwitch {
  switch_id, from_definition_hash, to_definition_hash,
  from_freeze_id, dual_run_id, diff_ref, diff_hash,
  candidate_evidence_id, approver, decided_at, rollback_to, reason, switch_hash
}
```

规则：`from` 必须是当前权威；`to` 必须是 `champion_candidate` 或 `frozen_champion`；`dual_run_id` 必须是 completed 且结论为 `consistent` 或 `inconsistent_attributed`；`approver` 不得是 agent 身份；`rollback_to` 必须是 `from_freeze_id`；append-only。

### 4.2 `contracts/monitor`

```text
ActualVsExpected {
  snapshot_id, definition_hash, dual_run_id (可空),
  period_start, period_end, dimensions[5], coverage, unresolved[], content_hash
}
Dimension {
  name (returns|exposure|fills|risk|stability),
  status (present|absent|unavailable),
  actual_ref, actual_hash, expected_ref, expected_hash,
  metrics[] {name, actual, expected, delta, tolerance_status},
  reason
}
```

规则：
1. `dimensions` **必须恰好 5 条**，按名称升序；缺维 = 组装腿 bug，直接拒（不是 `absent`）。
2. 每维 `present` 必须 `actual_ref` + `expected_ref` 都带 `scheme://` 与 hash；`unavailable` 不得带任何数值。
3. `coverage` 三值：`complete` / `incomplete` / `unavailable`，优先级同 M2 bundle。
4. `snapshot_id` = `canonical.Hash("tellurion.monitor.actual_expected/v1", …)` 前 32 位；`content_hash` 不含自身与 `snapshot_id`。

### 4.3 `contracts/lifecycle`

```text
State = active | watch | reduced | suspended | revalidating | reactivated | retired | superseded

Transition {
  transition_id, definition_hash, from, to,
  reason, evidence_refs[], actor, approver,
  rollback_to, freeze_id (退役/取代时必填), decided_at, transition_hash
}

Trigger {
  trigger_id, definition_hash,
  kind (snapshot_changed|label_changed|definition_changed|execution_semantics_changed|
        drift_detected|cost_capacity_invalid|dependency_upgraded|dormant_restart),
  state (fired|not_fired|unavailable),
  source_ref, observed_at, reason, trigger_hash
}
```

规则：
1. 只允许 §8.3 的边；缺边即拒。
2. `from` 必须等于该定义当前态（由最新迁移行派生，不物化）。
3. `reason` / `actor` / `approver` 必填；`agent:` 身份不得作 `approver`。
4. `evidence_refs` ≥1，均为 `scheme://` 可寻址；退役/取代必须带 `freeze_id`。
5. `rollback_to` 必须是该定义历史上出现过的状态，且不得是 `retired` / `superseded`。
6. `Trigger` 只写事件，**不得**携带 `to`，从形状上排除「触发即迁移」。
7. 域标签：`tellurion.lifecycle.transition/v1`、`tellurion.lifecycle.trigger/v1`。

### 4.4 `run_evidence` 新 kind（D-7）

| kind | 载荷 | 生产者 |
|---|---|---|
| `dual_run_diff` | `dualrun.DiffConclusion` + `diff_ref/hash` | core worker 上报，orchestration 落账 |
| `actual_vs_expected` | `monitor.ActualVsExpected` 摘要 + `report_ref/hash` | core 上报 / orchestration 落账 |
| `revalidation_trigger` | `lifecycle.Trigger` | orchestration 评估器 |

约束：新 kind 必须同批改 orchestration `internal/queue/ddl.go` 的 CHECK 白名单与 `internal/queue/ddl_test.go`；**不新增第二张证据表**。退役迁移（`lifecycle.Transition`）只存 strategy `strategy.lifecycle_transitions`，不复制进 `run_evidence`。

### M3b 施工偏差登记（2026-12-08，收口时回写；详细证据见 `docs/reviews/2026-12-08/v3-m3b-result.md` §6）

> 以下是施工中发现的设计留白 / 必要收紧，**不改变 D-1~D-7 的裁决**；后续若与设计正文冲突，以本条登记为准直到设计升版。

1. **§4.2 与 §5 的 `snapshot_id` 域标签措辞冲突**：按 §5 表执行 —— `snapshot_id` 用 `tellurion.monitor.actual_expected_id/v1`（64 位 hash 前 32 位），`content_hash` 用 `tellurion.monitor.actual_expected/v1`，两者同源（`body` 排除两个派生字段）。
2. **§4.2 未定义的 `MetricPair.tolerance_status`**：`monitor/` 包冻结三值 `within / exceeded / unavailable`；不是 `dualrun.Conclusion` 四值的复用（粒度为单指标对 vs 日级结论）。
3. **§4.2 三态在 core v1 的实际取值**：core 只产 `present` / `unavailable`，**不产 `absent`**（core 没有「确认该维不该有」的判据；`fill_count=0` 在 buy-and-hold 下是 `present 0` 的事实，不是缺成交折 0）。
4. **expected 侧窗口**：core 用基线 run **自己的窗口**，不与监控周期强行对齐（前瞻 Paper 从基线期末往后跑，对齐等于伪造）；actual 侧 `last_day` 不在 `[period_start, period_end]` 内 ⇒ 实际侧 `unavailable`。
5. **core 两个自有域标签**（§5 表只列快照两个）：`tellurion.monitor.paper_equity_state/v1`（actual 侧状态指纹）、`tellurion.monitor.baseline_result/v1`(+`…_payload/v1`，expected 侧结果指纹）；均由 core 产出、analytics 只复算校验。
6. **orchestration 证据主体新增 `subject_kind='definition'`**（`run.run_evidence` 的 CHECK 加宽，非新表）：五维快照的主体是策略定义而不是某条 backtest run；按既有幂等约束替换块加宽，`revalidation_trigger` 仍未入词表（留 M3c）。
7. **容差表 v1 无存储**：orchestration 的监控调度与 HTTP 入口**内联**契约 `dualrun.Tolerance`（启动期 `Validate` 复算），不建第二本容差账；后续若立容差存储单，再改为 `tolerance_ref` 取回。
8. **analytics 漂移面**：本仓无漂移检测实现，报告只收 `drift_evidence`（`report_ref` + 64 hex hash），缺省如实 `unavailable`；TCA 走既有 `BuildTCAReport`，窗口结论复用 `dualrun.Conclusion` 四值。

### M3c 施工偏差登记（2026-12-08，收口时回写；详细证据见 `docs/reviews/2026-12-08/v3-m3-result.md` §6 / §7 / §8）

> 同 M3b 口径：以下不改变 D-1~D-7 的裁决；后续若与设计正文冲突，**以本条登记为准直到设计升版**。

1. **`lifecycle.Trigger.source_ref` 与 core wire 的空串冲突**：§4.3 规则 4 要求 `evidence_refs` / 坐标可寻址，而 core 的八类源对 `state=unavailable` 返回 `SourceRef = ""`（如实「没查到东西」）。orchestration 因此合成**被查询源**坐标 `revalidation://core/paper-sources/<definition_hash>/<kind>`——它是「查询了哪个源」，**不是**观测值坐标，不得据此推断观测结果。
2. **core 四类结构性 `unavailable` 在 v1 未被 orchestration 覆盖**：`definition_changed` / `execution_semantics_changed` / `drift_detected` / `cost_capacity_invalid` 由 core 如实回 `unavailable`，orchestration 一律**透传**并保留 reason。core 台账曾写「前两类由 orchestration 用自己的源覆盖」，实际 T13b 未实现（本仓无「最新定义版本 / 成本 registry」读面）⇒ 这是**设计留白**，不是已修复缺口；要覆盖需先给 orchestration 补两个只读面。
3. **orchestration 只有显式触发、无后台调度**：唯一入口是 `POST /api/revalidation/triggers`（按日 / 按窗口自动评估未接）。幂等键 `(definition_hash, kind, source_ref, observed_at)` 只在**应用层**查重，未加唯一索引 ⇒ 并发首写理论上可各写一行。八条触发**全量入账**（`not_fired` 也是记录，便于复核「评估过但没触发」）。
4. **analytics 的 `analysis_type` CHECK 未扩新枚举**：`analysis.reports` 的 `reports_analysis_type_check`（`internal/analysis/ddl.go` 107–109 行）仍只含 7 个旧值，**不含** `dual_run_diff` / `actual_vs_expected` / `revalidation_trigger` ⇒ 三个族的真库落行未验证（按任务单「零 DDL」执行，需独立 DDL 单扩 CHECK）。另：别族 `report_ref` 查询返回 **404**（兄弟端点多为 400）。
5. **core T15 e2e 走纯函数链路**：`cmd/paperday` 是 `package main` 不可 import，HTTP 面走不通；只读端点侧行为由 `cmd/paperday` 既有单测覆盖，e2e 改用「入参类型无 interface / func / chan / unsafe」+「同输入两次逐字节相等」两道机械判据替代 store 计数。
6. **推送状态**：除 contracts（`v0.31.0` 已推 main + tag）外，strategy / core / orchestration / analytics 的 M3c 提交**仅本地**（`git status -sb` 分别 ahead 3 / 9 / 6 / 7）。按 `origin/main` 引用的下游看不见 M3c，CI 门禁也未触发。

> 另（已在 contracts 台账登记、与本设计 §4.3 规则 5 相关）：`rollback_to` 的**历史性**校验不在契约层（契约零状态，只判「合法且非终态」），历史性归 strategy T12 落账时校验；`superseded` 的后继定义引用 v1 走 `evidence_refs` 的 `strategy-definition://` 坐标，不加结构化字段。与 §4.3 规则 5 的措辞冲突以上述登记为准。


## 5 身份与 canonical

| 对象 | 域标签 | owner |
|---|---|---|
| `dual_run.spec_hash` | `tellurion.dualrun.spec/v1` | orchestration |
| `tolerance.content_hash` | `tellurion.dualrun.tolerance/v1` | orchestration |
| `daily` 行 hash | `tellurion.dualrun.daily/v1` | orchestration |
| `diff_ref`（报告） | analytics 既有报告域 | analytics |
| `authority_switch.switch_hash` | `tellurion.dualrun.authority_switch/v1` | orchestration |
| `actual_vs_expected.snapshot_id` | `tellurion.monitor.actual_expected_id/v1` | core |
| `actual_vs_expected.content_hash` | `tellurion.monitor.actual_expected/v1` | core |
| `lifecycle.transition_hash` | `tellurion.lifecycle.transition/v1` | strategy |
| `lifecycle.trigger_hash` | `tellurion.lifecycle.trigger/v1` | orchestration |

统一口径（与 `05` §2 相同，不新造第二套）：

```text
hash = lower_hex(sha256(domain_tag + "\n" + canonical_bytes))
```

- 固定字段序、无空白 JSON、`DisallowUnknownFields` + 尾部检查 + `Validate`；
- 数字 ≤6 位小数；时间 UTC 秒、`Z` 结尾；集合升序去重；
- 排除自引用字段（`spec_hash` / `content_hash` / `switch_hash` / `transition_hash` / `trigger_hash` / `snapshot_id`）；
- 任何字段改动必换 hash；「改了字节却没换 hash」必须能被破坏验证检出。

## 6 三态与 fail-closed

- 证据三态沿用 `present / absent / unavailable`，严格互斥；`unavailable` 不得降级为 `absent`，也不得写成 ok。
- 双跑结论四值：`consistent / inconsistent_attributed / inconclusive / unavailable`；只有前三者中的前两者可进入切换候选，`inconclusive` / `unavailable` 不得切换。
- 五维监控：任一维 `unavailable` ⇒ 顶层 `coverage=unavailable`；不得用 0 / 上次值 / 基线值顶替。
- 再验证触发：`unavailable` 不得当 `not_fired`；触发不产生状态迁移。
- 身份缺失（`definition_hash` / `freeze_id` / `dual_run_id` / `spec_hash` / `evidence_id` / `transition_hash`）⇒ 拒绝，不得用空串 / 默认值 / 最新版本补。
- Agent 只能提出 / 挑战；不得 `approved` / `frozen` / 退役批准。

## 7 存储与 owner

| 对象 | 存储 | owner | 备注 |
|---|---|---|---|
| `run.dual_run_specs` | orchestration PG | orchestration | `dual_run_id` 主键；`spec_json + spec_hash`；append-only |
| `run.dual_run_days` | orchestration PG | orchestration | `(dual_run_id, trading_day)` 主键；append-only；幂等 |
| `run.authority_switches` | orchestration PG | orchestration | append-only；`from/to` 定义 hash + `from_freeze_id` |
| `strategy.lifecycle_transitions` | strategy PG | strategy | append-only；`definition_hash` 索引；当前态由最新行派生 |
| `run.run_evidence` 新 kind | orchestration PG（既有表） | orchestration | 不建第二张证据表 |
| 双跑 / 五维 / 再验证报告 | analytics 内容寻址存储 | analytics | `report_ref + report_hash`；只读端点 |
| `frozen_champions` | strategy PG（M2 T4） | strategy | 只追加；切换/退役只引用，不改写 |

DDL 走各仓既有迁移机制（orchestration `internal/queue/ddl.go`、strategy `internal/asset/ddl.go`）；**不新建库、不跨 schema 写、不新建第二本账**。

## 8 状态机

### 8.1 双跑 spec

```
registered → running → completed
                     ↘ stopped（candidate_failed / authority_lost / manual）
                     ↘ aborted（环境不可用 / 数据缺口）
```

- `registered` 必须已有 `tolerance_ref` + `authority_freeze_id` + 两链引用；缺一不得启动。
- 候选链失败 ⇒ `stopped(candidate_failed)`，旧链继续；不得把旧链一起停。
- 旧链不可用 ⇒ `aborted` 并如实写原因，不得继续产出对照。
- 窗口结束且每日记录齐全 ⇒ `completed`；缺日 ⇒ 不得 `completed`。

### 8.2 权威切换（记录，不是状态机）

- 前置：候选 `champion_candidate`；双跑 `completed`；结论 `consistent` 或 `inconsistent_attributed`；M2 bundle 覆盖非 `unavailable`；无 `unresolved`。
- 批准：`approver` 与 M2 两名 reviewer 不同人；agent 不得批准。
- 结果：写入 `run.authority_switches`；旧定义由 strategy 生命周期迁 `superseded`（带 `freeze_id` 与新定义引用）；新定义按其阶梯冻结。
- 拒绝：写一条 reject 的 `review.Attestation`（复用 M2），不写 switch 行。
- **禁止**：双跑完成事件直接写 switch；容差内不等于批准。

### 8.3 退役生命周期（8 态）

| From | To | 准入（缺一即拒） |
|---|---|---|
| `active` | `watch` | reason + 监控/漂移证据（`actual_vs_expected` 或 drift 报告） |
| `watch` | `active` | reason + 恢复证据 |
| `watch` | `reduced` | reason + 风险/暴露证据 |
| `reduced` | `active` | reason + 恢复证据 |
| `reduced` | `suspended` | reason + 越界/熔断证据 |
| `suspended` | `revalidating` | reason + `revalidation_trigger(state=fired)` |
| `revalidating` | `reactivated` | reason + 再验证通过证据 |
| `reactivated` | `active` | reason（显式确认；不得隐式跳过） |
| `revalidating` | `retired` | reason + 证据 + approver + `freeze_id` |
| `revalidating` | `superseded` | reason + 新定义/新 `freeze_id` + approver |
| `active` / `watch` / `reduced` / `suspended` | `retired` | 仅人工裁决：reason + 证据 + approver + `freeze_id` |
| `active` / `watch` / `reduced` / `suspended` | `superseded` | 仅人工裁决：reason + 新定义/新 `freeze_id` + approver |
| `retired` / `superseded` | — | 终态，无出边 |

纪律：
- **没有自动边**；任何边都必须有人类 `approver`（可同时是 `actor`，但 agent 不行）。
- `retired` / `superseded` 后旧证据、旧冻结节、旧迁移行永久可读。
- `rollback_to` 只能指回该定义历史上出现过的非终态；回退本身也要走合法边（例如 `suspended → revalidating → active`，不能 `suspended → active`）。

### 8.4 再验证触发

- 八类触发见 §4.3；`state=fired` 只表示「判据命中」，不表示状态迁移。
- `unavailable` 必须带 `reason`；不得当 `not_fired`。
- 每次触发写 `run_evidence(kind=revalidation_trigger)` + 可复核 `source_ref`；同 `(definition_hash, kind, source_ref, observed_at)` 幂等。

## 9 任务分解（T0 ~ T15）

> 依赖：`T0 → T1 → (T2 ∥ T3) → T4 → T5 → T6`（M3a 收口）→ `T7 → (T8 ∥ T9) → T10`（M3b 收口）→ `T11 → (T12 ∥ T13) → T14 → T15`（M3c + 全量收口）。
> 每段独立收口、可停；未过段门不得进入下一段。每单必须做破坏验证（独立 worktree，改坏 → 红 → 逐字节还原 → 复绿）。

### 9.1 M3a · 双跑与单一权威

| 单 | 仓 | 产出 | 验收 | 破坏验证 |
|---|---|---|---|---|
| **T0** | docs | 本文 + 看板 M3 行 + 施工单冻结文本 | 文档工具链 4 条 EXIT=0；D-1~D-7 各有裁决/理由/备选/状态 | — |
| **T1** | contracts | `dualrun` 包：`Spec` / `Tolerance` / `DailyRecord` / `DiffConclusion` / `AuthoritySwitch`；新 tag | build/vet/test 0；golden；未知枚举/字段拒；`spec_hash` / `tolerance_hash` 可复算；导出面与 API 文档同步 | 3 条（容差改值不换 hash / 未知结论放行 / `unavailable` 折 `absent`） |
| **T2** | orchestration | 双跑控制面：`run.dual_run_specs` / `run.dual_run_days` / `run.authority_switches` + 路由；候选/权威读面隔离；切换只写记录不自动执行 | 同日幂等；未注册不启动；候选失败不影响旧链；switch 需人类批准 | 3 条（候选混入权威读面 / 双跑完成自动切换 / 同日写两行） |
| **T3** | core | 双跑执行与对比：复用 `cmd/paperday` 跑两链；按 `Tolerance` 判结论；`run_evidence` 新 kind 上报；口径不一致先拒 | 同输入两次结论逐字相等；口径不一致拒比；候选失败旧链不变 | 3 条（跳过口径校验 / 超差标 consistent / 候选失败污染旧链） |
| **T4** | analytics | 双跑差异报告（内容寻址 + 只读端点）；四类归因；未归因落 `inconclusive`；零 DDL / 零写回 | 同输入两次 hash 相等；无归因 `inconclusive`；报告可被 orchestration 引用 | 2 条（无归因标 consistent / 报告 hash 不稳） |
| **T5** | core | M3a e2e：两链同窗口/成本/风险/基线；候选失败隔离；切换前旧链可读；`event_kernel=absent` 声明不丢 | `go test ./e2e/v3m3/... -count=1` 绿；同输入确定性；候选中断可复现 | 2 条（候选失败影响旧链 / 切换自动发生） |
| **T6** | docs | M3a 收口回写 + 看板 + 设计偏差登记 | 05 §7 报告模板齐全（含未做/未验证）；文档工具链 EXIT=0 | — |

### 9.2 M3b · 实际 vs 预期五维

| 单 | 仓 | 产出 | 验收 | 破坏验证 |
|---|---|---|---|---|
| **T7** | contracts | `monitor` 包：`ActualVsExpected` / `Dimension` / `MetricPair` | build/vet/test 0；恰好 5 维；`unavailable` 不带数值 | 2 条（缺维补 0 / `unavailable` 降 absent） |
| **T8** | core | 成对监控：扩展 `pkg/backtest/monitor_report.go` 收尾汇总；actual=执行账、expected=FP spec/基线；只读端点；缺输入 `Unavailable` | 五维逐项有值或 `unavailable`；顶层按 05 §3；不重算 TCA | 3 条（缺成交当 0 / 缺基线当一致 / 失败静默 ok） |
| **T9** | analytics | 五维 TCA / 漂移 / 归因报告（内容寻址 + 只读）；复用 `tca.go` / `attribution.go` | 同输入 hash 相等；报告可被 bundle/读面消费；无归因 `inconclusive` | 2 条（重复实现指标 / 报告不可复算） |
| **T10** | orchestration | 监控调度接线：按日/按窗口触发，复用既有调度；证据写 `run.run_evidence`；读不到 `unavailable` | 调度失败可见；重复触发幂等；无第二本账 | 2 条（调度失败吞掉 / 写第二账） |

### 9.3 M3c · 再验证与退役

| 单 | 仓 | 产出 | 验收 | 破坏验证 |
|---|---|---|---|---|
| **T11** | contracts | `lifecycle` 包：8 态 + 边表 + `Transition` + `Trigger` + 八类触发 | build/vet/test 0；跳级/越界/缺批准人拒；hash 可复算 | 3 条（跳级放行 / 缺 reason 放行 / 触发带 `to` 放行） |
| **T12** | strategy | 生命周期账 + 读面 + 与 `frozen_champions` 互引；解冻/退役审计；无自动迁移 | 正常迁移全绿；终态旧证据可读；迁移行不可删 | 3 条（自动休眠 / 删除旧行 / 退役删证据） |
| **T13** | orchestration + core | 再验证评估器 + 八类可观测源；只产事件；core 供数 | 每类正例 + 反例；读不到 `unavailable`；不自动迁移 | 3 条（未触发当触发 / 触发直接 suspended / 读不到当未触发） |
| **T14** | analytics | 再验证证据报告（内容寻址 + 只读） | 同输入 hash 相等；可被 lifecycle 引用 | 2 条（报告不可复算 / 结论被改写） |
| **T15** | core + docs | M3b/M3c e2e + 全量收口：出口 4 条逐条映射测试名/commit；负结论路径；设计偏差回写；看板更新 | 05 §7 报告齐全；出口 4 条均可复核；文档工具链 EXIT=0 | 2 条（把存在当通过 / 未跑写通过） |

## 10 出口证据 → 可复核映射

| 出口（`01` §7.3） | 落点 | 设计目标测试名（实现时以真实函数名为准） |
|---|---|---|
| 双跑差异在声明容差内，或有归因且被接受 | T1+T3+T4 | `TestDualRunDiffWithinToleranceOrAttributed` / `TestDualRunUnattributedIsInconclusive` |
| 切换是单独裁决，不是双跑自动结果 | T2+T5 | `TestAuthoritySwitchRequiresHumanApproval` / `TestDualRunCompletionDoesNotSwitch` |
| 实际 vs 预期、TCA、漂移、再验证、退役记录可查 | T8+T9+T12+T14 | `TestActualVsExpectedFiveDimensions` / `TestRevalidationTriggerDoesNotChangeState` / `TestLifecycleTransitionsAppendOnly` |
| 旧链在切换前始终可用 | T2+T5+T12 | `TestCandidateFailureDoesNotAffectAuthority` / `TestRetiredKeepsOldEvidenceReadable` |

> 测试名是设计目标，不是已有用例；施工时先 `go test -list` 核实真实函数名再写入台账文档。

## 11 验收纪律

- 每条新验收 = 正常用例绿 + 破坏验证真红 + 逐字节还原（SHA256）+ 复绿；记录格式照 `reports/v2/E-V*/mutation.log`。
- 最小命令集：`git fetch` → `go build ./...` → `go vet ./...` → `go test ./... -count=1 -p 1` → `gofmt -l .`（必须空）。
- 不带 DSN 的红是 fail-loud，不是缺陷；SKIP 不计入通过；`-race` 未跑就写未跑。
- 只升真 tag，禁 `replace` / `go.work` / 伪版本；core 先 `make contracts-pin-check`。
- 每段收口按 `05` §8 七条阶段门逐条判；未过门不得进入下一段。

## 12 施工单冻结文本（授权后落各仓 `docs/TASKS.md`）

> 本轮不写其他仓 `docs/TASKS.md`（避免与 M2 会话并发冲突）；以下文本在授权后原样落地，ID 以各仓既有命名习惯为准，不硬套。

| 仓 | 建议任务 ID | 一句话 |
|---|---|---|
| contracts | `CT-V3-M3-DUALRUN-SHAPES` / `CT-V3-M3-MONITOR-SHAPES` / `CT-V3-M3-LIFECYCLE-SHAPES` | 三组纯形状 + canonical + 拒未知枚举 |
| orchestration | `ORCH-V3-M3A-DUAL-RUN-CONTROL` / `ORCH-V3-M3B-MONITOR-SCHEDULE` / `ORCH-V3-M3C-REVALIDATION` | 双跑控制面 + 监控调度 + 再验证评估 |
| core | `CORE-V3-M3A-DUAL-RUN-EXEC` / `CORE-V3-M3B-ACTUAL-EXPECTED` / `CORE-V3-M3C-REVALIDATION-SOURCES` | 执行对比 + 五维计算 + 触发源 |
| strategy | `STRAT-V3-M3C-LIFECYCLE` | 八态生命周期账 + 读面 + 冻结节互引 |
| analytics | `ANA-V3-M3A-DIFF-REPORT` / `ANA-V3-M3B-FIVE-DIM-REPORT` / `ANA-V3-M3C-REVALIDATION-REPORT` | 内容寻址报告，零 DDL 零写回 |
| docs | `DOCS-V3-M3-DESIGN` / `DOCS-V3-M3-RESULT` | 本文 + 三段收口回写 |

## 13 与其它文档

- 阶段与出口：[V3.0 分阶段迁移计划](v3-0-migration-plan.md) §7；[V2→V3 全盘计划](../V3-HANDOFF/01-V2-V3-全盘计划.md) §7
- owner / 身份：[V3.0 目标架构](v3-0-target-architecture.md) §2.7 / §4 / §5
- 愿景承接：`N-11` / `N-12` / `V-25` / `V-38`（[V3 Vision 承接清单](v3-0-vision-register.md)）
- 验收口径：[约束、验收与验证口径](../V3-HANDOFF/05-约束验收与验证口径.md)
- 前序设计：[M2 实现设计](v3-0-m2-implementation-design.md)（EvidenceBundle / 晋级阶梯 / ForwardPaper / 冻结节）
