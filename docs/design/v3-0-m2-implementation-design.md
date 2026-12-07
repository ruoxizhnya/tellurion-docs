---
status: draft
type: design
last-verified: 2026-12-07
verified-by: "M2 施工设计；代码事实为 2026-12-07 本机只读核对；M1 已于同日收口（v3-m1-result.md）"
---

# Tellurion V3.0 M2 实现设计：证据聚合、独立晋级与前瞻 Paper

> **本文是设计，不是施工台账。** 施工单在各仓 `docs/TASKS.md`；本文只定义字段、身份、canonical、fail-closed 与验收。
> **M2 已授权**（2026-12-07 用户明确授权施工）。`status: draft` 只表示「未经独立评审」，不表示「未授权」。
> **不新建仓、不新建库、不建第二本账、不复制服务仓契约正文**；跨仓引用一律完整 URL。
> **继承 M1 边界**：`event_kernel = absent`；`risk.risk_events` 写入面归 risk 仓，M2 不写；M1 出口 #2 只到装配层。

## 0 状态与授权

| 项 | 状态（2026-12-07） |
|---|---|
| 用户授权 | **已授权 M2 施工**（本会话指令；看板 §5 同日登记） |
| M1 入口 | **已完成**（`docs/reviews/2026-12-07/v3-m1-result.md`：出口 4 done + #2 partial，阶段门 7 条通过） |
| 本文状态 | `draft` + 已授权执行；字段契约一经实现即在 contracts `v0.27.0`（T1a）/ `v0.28.0`（T1b）冻结 |
| M2 出口 | 以 [`01` §6.3](../V3-HANDOFF/01-V2-V3-全盘计划.md) 五条为准，不以「代码写完」为准 |
| M3 / M4 | **未授权**：不得写双跑切换、退役、模型路由/蒸馏/GBDT |
| 真钱 / XTP | **未授权** |

**授权不改变的事实**：任何一条验收未跑，就按 [`05` §7](../V3-HANDOFF/05-约束验收与验证口径.md) 写「未跑」，不得写「通过」。

## 1 范围（五类，与 `01` §6.2 一一对应）

1. **双重复核**：投资验证与技术验证分链；复核是「声明 + 证据坐标」，不是 RBAC 扩角色。
2. **`EvidenceBundle`**：策略级实时聚合读模型；先扩现有 `evidence` 类目；不物化、不重算。
3. **晋级阶梯**：8 级状态机 + append-only 迁移账本；缺证据不得晋级。
4. **`ForwardPaper`**：预注册 spec + 日循环 + 停止条件 + 与 Shadow 分开的读面 + 中断回退。
5. **冠军冻结**：冻结节（策略版本、制品 hash、协议/证据引用）+ 解冻审计。

**不做**：自动放量、自动替换 champion、真钱、事件内核、`risk.*` 写入、学习型组合、UI 写面。

## 2 六个裁决（M2 的 C-1~C-6）

| # | 裁决 | 理由 | 代价 / 约束 |
|---|---|---|---|
| **C-1** | **策略晋级账本归 orchestration**：新 `run.strategy_promotions`（append-only），主键 `(definition_hash, ladder_version)`；core 三级 `champion.StageGate` 退为 **V2 因子面投影**，不再回答 V3 策略阶段 | ADR-053 D2 已把「晋级调度」给 orchestration；因子六态（ADR-045）不能承载策略生命周期 | 需在读面显式标 `legacy_factor_stage`；不删 core 既有端点 |
| **C-2** | **`EvidenceBundle` 只覆盖「经研究协议提交的 run」**；非协议 run 返回 `unavailable + reason=not_protocol_run`；**不给 `run_provenance` 加 `definition_hash`** | `run_provenance` 列清单冻结于 QT-63；`research_trials.definition_hash`（M1 T6）已给出策略→run 的唯一正规索引 | 普通回测不参与 bundle；要参与必须先走协议 |
| **C-3** | **`EventValidated` 只表示「装配层同版本 + 进程内双入口一致」**；bundle 与迁移账本固定写 `event_kernel=absent` | M1 出口 #2 只到装配层；不能把「进程内一致」写成「事件权威已验证」 | 真栈 Event 权威留 M3 / ADR-044 K2–K4 |
| **C-4** | **复核用 attestation，不扩 RBAC**：角色 = `investment_reviewer` / `technical_reviewer` / `approver`；同人分离，破例必须有限期；agent 只能 `proposed`/`challenged`，不得 `approved` | `pkg/auth` 只有 viewer/trader/admin/service；AGENTS §1 明确多租户/RBAC 是负担；`domain.SignOff` 已有可复用的分离规则 | 单人场景的「独立」= 不同证据链 + 不同 actor 身份（人 vs agent 会话） |
| **C-5** | **M2 建最小日循环 runner**（core 新 `cmd/paperday`），单账户/单策略/mock broker/日频/按日幂等/确定性 seed；**不接真钱、不接 XTP** | 没有 runner，「FP 与 Shadow 分开、比较可复核」无可复核对象；`PaperSession` 是历史回放，不能冒充 | 工程量大（L）；若执行失败，允许阶段停在「控制面就绪」，**不得**宣称 FP 已验证 |
| **C-6** | **`batch_event_diff` 必须先持久化**：analytics 产出内容寻址报告（`report_ref + report_hash`）并开只读端点；bundle 只引用 | bundle 不得重算指标（ADR-048/053 D10）；纯内存读模型喂不动门禁 | 新增一条 analytics 小单（T6a），不建第二本账 |

## 3 对象契约（字段级）

### 3.1 `EvidenceBundle`（contracts `evidence`，T1a）

**类目扩展（只加不改）**：

| 类目 | 含义 | 生产者 |
|---|---|---|
| `batch_event_diff` | Batch/Event 差异归因结论（四类闭集） | analytics（T6a） |
| `investment_validation` | 投资验证报告 | analytics（T6b） |
| `technical_validation` | 技术验证报告 | analytics（T6b） |
| `trial_counts` | 试验/修订计数快照 | orchestration（T2） |

**形状**：

```text
Bundle {
  evidence_id, content_hash, strategy_ref, definition_hash, protocol_ref,
  items[7], counts, coverage, unresolved[]
}
TrialCounts {
  source_ref, attempts, failed, inconclusive, environment_failed, uncovered, amendments
}
```

规则：

1. `items` **必须恰好覆盖 7 类**（`strategy_identity`、`shadow_comparison`、`oos_conclusion`、`batch_event_diff`、`investment_validation`、`technical_validation`、`trial_counts`），每类一条；缺类 = `absent` 条目，不得省略。
2. 每条沿用 `evidence.PackItem` 三态与 `ref/hash` 互斥；`present` 必须 `ref`（`scheme://`）+ `hash`。
3. `evidence_id` = `canonical.Hash("tellurion.evidence.bundle_id/v1", {definition_hash, protocol_ref})` 前 32 位小写 hex（**稳定**，用于迁移账本引用）。
4. `content_hash` = 对 `{definition_hash, protocol_ref, counts, items(按类名升序)}` 的 canonical hash（64 hex）；**不含 `evidence_id` / `content_hash` 自身**，避免自引用。字段序以此为准（T1a 已按此实现并冻结）。
5. `coverage` 三值：`complete`（7 类全 present）/ `incomplete`（有 absent）/ `unavailable`（有 unavailable，优先级最高）。
6. `unresolved[]` 是阻断项名字（与迁移门禁的 `Missing` 同名），空数组合法。
7. 非协议 run：整个 bundle 返回 `unavailable + reason=not_protocol_run`，**不得**造一个空 bundle。

### 3.2 晋级阶梯（contracts `promotion`，T1a）

**8 级与边**：

```text
draft → research_ready → event_validated → independently_challenged
      → shadow → forward_paper → champion_candidate → frozen_champion
```

- 只允许**相邻**前进一步/回退一步；跳级、倒退多级、从终态再出发一律拒。
- `frozen_champion` 只能由 `champion_candidate` 进入，且必须带人类批准 + 冻结节 hash。

**各阶段准入行**（缺一即拒，逐项点名）：

| 进入 | 必需证据 |
|---|---|
| `research_ready` | `definition_hash` 非空 + 冻结协议可读（`protocol_ref` 解析成功）+ 快照/Universe/Label 引用齐全 |
| `event_validated` | `batch_event_diff` = `consistent` 或 `inconsistent_attributed`（**不得** `inconclusive`）+ 两侧 run 的 `definition_hash` 逐字相等 + `event_kernel=absent` 已登记 |
| `independently_challenged` | `investment_validation` 与 `technical_validation` 均 `approved` + reviewer 不同人 + 无 open challenge |
| `shadow` | `shadow_comparison` present、`basis=out_of_sample`、`completed=true`、`metrics_failed=0` |
| `forward_paper` | 已注册 FP spec（含停止条件）+ `shadow` 准入仍成立 |
| `champion_candidate` | FP 完成或按预注册条件停止 + `oos_conclusion` passed + 无 unresolved + 人类批准（approver 与两名 reviewer 不同人） |
| `frozen_champion` | 冻结节字段齐全（见 3.5）+ 人类批准 |

**迁移账本行**：`(definition_hash, ladder_version, from, to, actor, reason, evidence_id, evidence_hash, decided_at)`，append-only；`ladder_version` 固定 `promotion-ladder/v1`。

### 3.3 复核声明（contracts `review`，T1b）

```text
Attestation {
  review_id, chain(investment|technical), definition_hash, evidence_id,
  reviewer, role(reviewer|approver), decision(approved|rejected|challenged|incomplete),
  reason, report_ref, report_hash, challenge_refs[], decided_at
}
```

- `approved` / `rejected` 必须带 `report_ref + report_hash`；`challenged` 必须带 `challenge_refs`（≥1）。
- 同一 `(definition_hash, chain, role)` 的最新声明是当前结论；旧行保留。
- 分离规则：`investment_reviewer`、`technical_reviewer`、`approver` 三者不得同人；破例必须写原因 + 到期时刻（沿用 `domain.SignOff` 口径），且**不得**由 agent 身份批准。

### 3.4 `ForwardPaper`（contracts `forwardpaper`，T1b）

```text
Spec {
  paper_id, definition_hash, protocol_ref, account_id, universe_ref,
  start_date, end_date, calendar_ref, cost_model_ref, risk_policy_ref,
  baseline_ref, stop_conditions[], registered_by, registered_at, spec_hash
}
StopCondition { kind, threshold, note }
State = registered | running | stopped | completed | aborted
RunRecord { paper_id, trading_day, state, run_id, decision_id, filled, error_code, error_message }
```

- 停止条件闭集：`max_drawdown`、`tracking_error`、`data_gap_days`、`cost_drift`、`max_calendar_days`、`manual`。
- 未注册 spec（`spec_hash` 空 / 停止条件为空）不得启动。
- 同一 `(paper_id, trading_day)` 只能有一行；重复触发幂等返回既有行。
- 停止后只能 `stopped → completed`（人类确认）或 `stopped → aborted`（带原因）；**不得**自动回 `running`。
- 中断/越界 ⇒ 回退到 `shadow`，迁移账本必须有原因与证据坐标。

### 3.5 冻结节（contracts `frozen`，T1b）

```text
Champion {
  freeze_id, definition_hash, artifact_hash, version_hash, protocol_ref,
  evidence_id, evidence_hash, review_refs[], approved_by, approved_at, set_hash
}
```

- 字段齐全才出 `set_hash`；`set_hash` = canonical hash of 上述字段（不含自身）。
- 冻结期对该 `definition_hash` 的写入（改配置/换制品/换协议）一律拒；解冻必须带 actor/reason/ref 审计。
- 冻结节只追加；旧冻结节永久可读。

## 4 身份与 canonical

| 对象 | 域标签 | 归属 |
|---|---|---|
| `evidence_id` | `tellurion.evidence.bundle_id/v1` | orchestration |
| bundle `content_hash` | `tellurion.evidence.bundle_content/v1` | orchestration |
| 迁移行 hash | `tellurion.promotion.transition/v1` | orchestration |
| `spec_hash` | `tellurion.forwardpaper.spec/v1` | orchestration |
| `set_hash` | `tellurion.champion.frozen_set/v1` | strategy |
| `review_id` | `tellurion.review.attestation_id/v1` | strategy/orchestration |

统一口径：`lower_hex(sha256(domain_tag + "\n" + canonical_bytes))`；6 位小数、UTC 秒、集合升序；排除自引用字段。**不新造第二套 canonical**。

## 5 三态与 fail-closed

- `present` / `absent` / `unavailable` 严格互斥；`unavailable` 不得降级为 `absent`，也不得写成 `blocked` 以外的结论。
- 任何身份缺失（`definition_hash`、`protocol_ref`、`evidence_id`、`spec_hash`、`set_hash`）⇒ 拒绝，不得用空串/默认值/最新版本补。
- 缺证据 = 拒绝晋级，并逐项列出缺什么；不存在「默认允许」。
- agent 只能写 `proposed` / `challenged`，不得写 `approved` / `frozen`。

## 6 存储与 owner

| 对象 | 存储 | owner | 备注 |
|---|---|---|---|
| `run.strategy_promotions` | orchestration PG | orchestration | append-only；`definition_hash` 索引 |
| `run.promotion_reviews` | orchestration PG | orchestration | 复核声明；最新一条生效 |
| `run.forward_paper_specs` | orchestration PG | orchestration | `paper_id` 主键；`spec_json` + `spec_hash` |
| `run.forward_paper_runs` | orchestration PG | orchestration | `(paper_id, trading_day)` 主键 |
| `frozen_champions` | strategy PG | strategy | 只追加 + 解冻审计 |
| bundle | **不落表** | orchestration | 实时聚合；物化须另立设计 |
| diff / 双链报告 | analytics report 存储 | analytics | 内容寻址 + 只读端点 |

DDL 走各仓既有迁移机制（orchestration `internal/queue/ddl.go`、strategy pgstore）；**不新建库、不跨 schema 写**。

## 7 任务分解（T0–T10，执行顺序）

依赖：`T0 → T1a → (T2 ∥ T3 ∥ T4 ∥ T6a) → T1b → (T6b ∥ T7) → T8 → T9`；T5 取消（C-2 甲，零代码）；T10 可选。

| 单 | 仓 | 产出 | 验收 | 破坏验证 |
|---|---|---|---|---|
| T0 | docs | 本文 | 与 `target-architecture` §2.7 owner 对齐 | — |
| T1a | contracts | `v0.27.0`：bundle 4 类 + `Bundle`/`TrialCounts`/`Coverage`；`promotion` 8 级 + `Transition` | build/vet/test 0；golden；未知类/阶段拒 | 4 条 |
| T2 | orchestration | bundle 实时聚合 + `GET /api/evidence-bundles/{definition_hash}`（协议参数必填） | 7 类齐全；非协议 run `unavailable`；`content_hash` 可复算 | 3 条 |
| T3 | orchestration | 迁移账本 + 边表 + 准入 + 读面 + 回退审计 | 跳级/缺证据/回退无审计均拒 | 3 条 |
| T4 | strategy | `GET /api/strategy-definitions/{id}?definition_hash=` + 冻结节/解冻审计 | 读面逐字复算；冻结期写入拒 | 2 条 |
| T6a | analytics | diff 持久化（report_ref/hash）+ 只读端点 | 同输入两次 hash 相等；无归因 `inconclusive` 落报告 | 2 条 |
| T6b | analytics | 投资/技术双链报告 | 缺项 `incomplete`；两链可分别签 | 2 条 |
| T1b | contracts | `v0.28.0`：`review` / `forwardpaper` / `frozen` 形状 | build/vet/test 0；形状互斥 | 3 条 |
| T7 | orchestration | FP 控制面：spec/state/按日调度/停止条件/回 Shadow | 未注册不启动；停止只触发一次；不自动晋级 | 3 条 |
| T8 | core | `cmd/paperday` 最小日循环 | 同日幂等；确定性；风控拒绝可审计 | 3 条 |
| T9 | core e2e + docs | 端到端 + 负结论路径 + 收口报告 | 缺证据拒绝；unavailable 不可判；回退可读旧证据 | 3 条 |
| T10（可选） | ui | 只读面 | Mock 不冒充生产 | 1 条 |

## 8 出口证据 → 可复核映射

| 出口（`01` §6.3） | 落点 | 可复核物 |
|---|---|---|
| 缺证据 / `unavailable` / `absent` 不能晋级 | T2+T3 | `TestPromotionRejectsAbsentEvidence` / `TestBundleUnavailableIsNotAbsent` |
| 失败可回退；回退后仍能读旧证据 | T3+T4 | `TestRollbackKeepsOldEvidenceReadable` / `TestUnfreezeRequiresAudit` |
| FP 与 Shadow 分开，比较口径可复核 | T7+T8 | `TestForwardPaperSeparateFromShadow` / `TestStopConditionTriggersOnce` |
| champion 冻结节含策略版本、制品 hash、协议/证据引用 | T4 | `TestFrozenChampionSetComplete` |
| 平台验收可在负结论下通过；未达判据不得晋级 | T9 | `TestNegativeConclusionStillValidPlatform` / `TestChampionNotPromotedOnFailedOOS` |

## 9 验收纪律

- 每条新验收 = 正常用例绿 + 破坏验证真红 + 逐字节还原（SHA256）+ 复绿；记录格式照 `reports/v2/E-V*/mutation.log`。
- 最小命令集：`git fetch` → `go build ./...` → `go vet ./...` → `go test ./... -count=1 -p 1` → `gofmt -l .`（必须空）。
- 不带 DSN 的红是 fail-loud，不是缺陷；SKIP 不计入通过。
- 只升真 tag，禁 `replace` / `go.work` / 伪版本；先 `make contracts-pin-check`（core）。

## 10 明确不做

- 不自动放量、不自动替换 champion、不进真钱、不接 XTP。
- 不注册 `event_kernel`、不实现事件侧绩效、不断言 Batch == Event。
- 不写 `risk.risk_events`（owner 是 risk 仓）。
- 不扩 RBAC 角色、不做多租户、不做 UI 写面。
- 不把 `PaperSession` 当前瞻 paper，不把 `EvidenceBundle` 物化成第二写账。
