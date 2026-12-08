---
status: approved
type: design
last-verified: 2026-12-08
verified-by: "2026-12-08 用户授权逐项裁决并批准 D-1~D-8（细化见 §4.0），先 Phase 0 再实现 M4；据 M3 收口报告与各仓实测落点撰写；M3 前置缺口见 §0.2，族类见 §3 闸门评估后确定；**T1–T6 主干已实现，收口见 ../reviews/2026-12-08/v3-m4-result.md**"
---

# Tellurion V3.0 M4 实现设计：可选模型与 challenger

> **本文是设计，不是施工台账。** 施工单在本文 §10 冻结文本，**授权后**才分别落到各仓 `docs/TASKS.md`；本文只定义进入闸门、字段、身份、canonical、fail-closed 与验收。
> **M4 已授权**（2026-12-08 用户：逐项裁决并批准 D-1~D-8，先 Phase 0 收口 M3 前置，再实现 M4）。本文 `status: approved`，D-1~D-8 已批准（细化见 §4.0）。
> **不新建仓、不新建库、不建第二本账、不复制服务仓契约正文**；跨仓代码引用一律完整 URL，同仓文档用相对链接。
> **继承 M1/M2/M3 边界**：`event_kernel = absent`；`risk.risk_events` 写入面归 risk 仓；无真钱 / 无 XTP；EvidenceBundle v1 的 7 类与 hash 逐字节不变。

## 0 状态与授权

| 项 | 状态（2026-12-08） |
|---|---|
| 用户授权 | **已授权（2026-12-08）**：逐项裁决并批准 D-1~D-8；先 Phase 0，再实现 M4 |
| M3 入口 | **实现完成、验收部分未跑**（见 §0.2）；不是「全绿收口」 |
| 本文状态 | `approved`（2026-12-08）；D-1~D-8 已批准（细化见 §4.0）；族类见 §3 闸门评估后确定 |
| M4 出口 | 以 [`01` §8.3](../V3-HANDOFF/01-V2-V3-全盘计划.md) 四条为准，不以「代码写完」为准 |
| 首切片 | **进入闸门评估先于族类选型**（GBDT/DL / 生成式特征 / 离散路由-challenger / 蒸馏之一） |
| 真钱 / XTP | **未授权** |

**授权不改变的事实**：任何一条验收未跑，就按 [`05` §7](../V3-HANDOFF/05-约束验收与验证口径.md) 写「未跑」，不得写「通过」；SKIP 不计入通过；`-race` / CI / 真栈未跑就写未跑。

### 0.1 进入条件（`source/01` §8.1）

- **M3 出口**（四条，见 §0.2 的缺口处置后）；
- **有实测痛点**（成本 / 延迟 / 稳定性 / 研究瓶颈，见 §3 评估）；
- **简单基线已证**（确定性基线可复现、指标可读）；
- **预注册对照方案已定**（对照口径、主指标、成本、停止规则先于结果冻结）。

缺任一条 ⇒ 停在设计，不写代码（D-1）。

### 0.2 前置：M3 收口缺口（M4 开工前必须收口或显式登记）

来源：[`docs/reviews/2026-12-08/v3-m3-result.md`](../reviews/2026-12-08/v3-m3-result.md) §7 / §9。

| # | 缺口 | 处置（M4 前置） | 记录位置 |
|---|---|---|---|
| 1 | 四仓未 push（strategy `ahead 3` / core `ahead 9` / orchestration `ahead 6` / analytics `ahead 7`） | 逐仓 `git fetch` → 只推 M3 提交 → 核对 `origin/main` 含对应 sha | 看板 §4 版本表 |
| 2 | CI / `-race` 未跑 | 按 [`05` §6](../V3-HANDOFF/05-约束验收与验证口径.md) 导出 gcc PATH + `CGO_ENABLED=1`，四仓各跑 `go test ./... -race -count=1 -p 1` | 各仓 `race-coverage.log` |
| 3 | 真栈 e2e / 跨仓 HTTP 联调未跑 | 无隔离栈 ⇒ 如实记 `environment_failed`；不得写通过 | M3 报告追加 |
| 4 | analytics `analysis_type` CHECK 未扩三枚举（`dual_run_diff` / `actual_vs_expected` / `revalidation_trigger`） | 独立 DDL 单：`internal/analysis/ddl.go` 的 `reports_analysis_type_check`（现 7 值）扩到含三新值；真库落行 + 破坏验证 | analytics 报告 |
| 5 | 漂移检测未实现（M3 出口 #3 partial） | **已裁决 owner**：core 计算漂移信号（扩展 M3 T8 五维 stability；ADR-048 运行时指标权威），analytics 只渲染内容寻址漂移报告；**不建第二套指标**。Phase 0 补 core 计算 + analytics 报告 | 本设计 §0.2 / §9 |
| 6 | orchestration 后台调度缺失 / 并发首写无唯一索引 | 按 M3 边界登记；若 M4 需要再并入首切片 | 看板 M3 行 |
| 7 | orchestration 本地 main non-fast-forward | 本地 `c2b6127` 重落或丢弃，与 `origin/main` 对齐 | 看板备注 |

> 上述 #1–#4 是「进入 M4」的硬前置；#5–#7 至少要有明确登记与 owner。全部未处理前，本设计只能停在 §3 评估，不得进入 §10 的 T1+ 施工。

**Phase 0 收口记录（2026-12-08）**：#1 四仓已 push（strategy `b0b7544` / core `62847cc` / orchestration `a4b9825` / analytics `9027244`）；#2 改动包 `-race` 绿（core `pkg/backtest` / analytics `internal/analysis`），全仓 CI 待跑；#3 真栈 e2e 仍 `environment_failed`（无隔离栈）；#4 analytics `analysis_type` CHECK 补到 13 值（`9027244`）；#5 漂移 owner 落 core 计算 + 证据坐标（core `b72d851`，analytics 渲染归 T5）；#6 orchestration 后台调度 / 首写唯一索引仍按 M3 边界登记；#7 orchestration 本地 `main` 已与 origin 对齐。core 全量测试剩三条既有红（E-V44-3 未登记 ×2、§八 census ×1，非本阶段引入，见 core `docs/TASKS.md` P0-C 条目）。据此进入 §10 的 T1+。

## 1 范围

### 1.1 四类工作（与 `01` §8.2 逐条对应）

1. **GBDT/DL**：按研究需求逐项进入；标签 / 训练 / 校准 / 制品 / 再训练 / 回退完整。
2. **生成式特征**：原文 / 来源 / 披露 / 可见时点 / 抽取版本 / 知识截止隔离。
3. **离散路由 / challenger**：校准、可组合性、延迟、隐私、确定性回退。
4. **蒸馏（可选）**：目标优先成本 / 隐私 / 延迟 / 稳定性，不以提高 alpha 为前提。

> 「逐项」是硬约束：一次只进一个族类，由 §3 闸门评估选定；**不铺满模型谱系**（§8.4）。

### 1.2 明确不做（M4 红线）

- 不一次性铺满模型谱系；不因「机构都在用」引入。
- Hawkes（V-07）/ TSFM（V-15）/ 蒸馏在触发条件未满足前**继续挂起**。
- 不新建事件内核（`event_kernel=absent` 不改变）；不做真钱 / XTP；不写 `risk.risk_events`。
- 不扩 EvidenceBundle v1 的 7 类；不建第二本证据账 / 第二套 PIT / 第二套指标 / 第二份 canonical。
- 不做 `plugin.Open`（Windows 不支持 `-buildmode=plugin`，不可验证的加载路径不配当主链路）；推理只走纯 Go / 可静态校验的路径。
- 不改义 `asset.Definition`、`pkg/mining`、`PaperSession`。

## 2 继承边界与复用落点（不重建）

### 2.1 从 M0–M3 继承（不得重建）

| 能力 | 既有落点（真实路径） | M4 如何用 |
|---|---|---|
| 研究协议 / 预注册 / 试验计数 | contracts [`research/protocol.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/research/protocol.go)；orchestration `run.research_specs` / `run.research_protocols` / `run.research_trials`（`internal/queue/ddl.go`，PK `(protocol_hash, trial_id, attempt)`） | 模型对照的「预注册 + 计数 + 停止规则」**复用**协议主账，不新建第二本 |
| 策略身份 | M1 `StrategyDefinition` / `definition_hash`（strategy `internal/registry`、`internal/definition`） | 模型制品绑定到 `definition_hash`；不改义 |
| 晋级阶梯 | contracts [`promotion/stage.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/promotion/stage.go)；orchestration `run.strategy_promotions` / `run.promotion_reviews` | 模型对标的「晋级/回退」复用阶梯，不自造阶梯 |
| 冻结节 | contracts [`frozen/champion.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/frozen/champion.go)；strategy 冻结节存储（M2 T4） | 模型 challenger 的权威锚复用 `freeze_id` |
| 证据聚合 | contracts [`evidence/bundle.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/evidence/bundle.go)（7 类） | 不扩 v1；M4 证据走 `run_evidence` 新 kind（D-7） |
| 双跑 / 五维监控 | contracts [`dualrun/`](https://github.com/ruoxizhnya/tellurion-contracts/tree/main/dualrun) / [`monitor/monitor.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/monitor/monitor.go) | 模型 vs 基线对照复用双跑口径与五维；不另造对比词表 |
| 生命周期八态 | contracts [`lifecycle/lifecycle.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/lifecycle/lifecycle.go) / [`transition.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/lifecycle/transition.go)；strategy `internal/lifecycle`、`strategy.lifecycle_transitions`（`internal/asset/ddl.go`） | 模型再训练 / 回退 / 退役**复用**八态，不建第二套状态机（D-4） |
| 内容寻址报告 | analytics `internal/analysis/batch_event_diff_report.go` 等 `report_ref + report_hash` | 扣费后增量 / 漂移 / 归因报告沿用同一模式 |
| 确定性基线执行 | core [`pkg/backtest`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest) / [`cmd/paperday`](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/paperday) | 模型不可用时回基线（D-5） |
| 指标权威 / PIT / owner | ADR-048（core 运行时指标权威）/ ADR-049（PIT 唯一执行点）/ ADR-053（owner 边界） | M4 不越界 |

### 2.2 既有资产（复用，不重写）

- **canonical**：contracts [`canonical/canonical.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/canonical/canonical.go)；`hash = lower_hex(sha256(domain_tag + "\n" + canonical_bytes))`（`05` §2）。
- **严格解码**：各纯形状包的 `wire.go`（如 `lifecycle/wire.go` / `monitor/wire.go` / `dualrun/wire.go`）——`DisallowUnknownFields` + 尾部检查 + `Validate`。
- **证据 kind 词表**：orchestration `internal/queue/evidence.go` 的 `EvidenceKind`（已含 `replay`/`correlation`/`reuse`/`shadow`/`shadow_comparison`/`shadow_spec`/`oos`/`batch_event_diff`/`investment_validation`/`technical_validation`/`skill`/`actual_vs_expected`/`revalidation_trigger`）。
- **状态机模式**：core [`pkg/state/transition.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/state/transition.go)（纯函数 + 显式迁移矩阵 + 缺边拒绝），但退役状态机落点在 strategy。
- **决策账 / 订单意图**：core `pkg/decision`、`risk.OrderIntent`；`POST /api/execution/orders` 强制 `decision_id`（M1 边界）。

### 2.3 硬边界

- `event_kernel = absent`（core `e2e/v3m1` 守卫钉住）；模型对照一致不得写「事件权威已验证」。
- 无真钱 / 无 XTP：只能 paper/mock 通道；实际成交缺失时如实 `unavailable`。
- `run_provenance` 列清单冻结（QT-63）；M4 不擅自增列。
- 模型制品 / 权重 / 校准**不落 vault、不落独立库**，按 §7 owner 表存放。

## 3 进入闸门评估（M4 的前置门，先于族类选型）

> 本节是 M4 区别于 M1–M3 的特殊章节：**先证明痛点，再决定做什么**。评估本身不写代码，只产出证据表与族类建议。

### 3.1 评估表（四维 × 实测）

| 维度 | 指标示例 | 数据源（既有，不新建） | 观测值 | 阈值 | 结论 |
|---|---|---|---|---|---|
| 成本 | 单次 run 成本 / 扣费后净收益 | analytics `internal/analysis/tca.go`；core `run_provenance` | 实测填真值 | 闸门评审冻结 | 有痛点 / 无痛点 |
| 延迟 | 推理/日循环 p95 耗时 | core `pkg/backtest/monitor_report.go`；`cmd/paperday` 执行账 | 同上 | 同上 | 同上 |
| 稳定性 | 回撤 / 漂移频率 / 失败率 | M3 `contracts/monitor`、`run.run_evidence(kind=actual_vs_expected)`；strategy `strategy.lifecycle_transitions` | 同上 | 同上 | 同上 |
| 研究瓶颈 | 试验轮次 / 收敛速度 | orchestration `run.research_trials`；agent 试验计数 | 同上 | 同上 | 同上 |

### 3.2 决策规则

1. **三件齐才立项**：痛点证据非空 + 简单基线已证 + 预注册对照方案已定；缺一 ⇒ 停在设计，不写代码。
2. **阈值不在本设计预造**：在闸门评审时冻结（阈值可校准，符合 `05` §3 口径）；冻结前不得声称「已达痛点」。
3. **族类映射**：按痛点主维度映射——
   - 成本 / 延迟为主 → 蒸馏或离散路由 / challenger；
   - 研究瓶颈（信号表达力不足）为主 → GBDT / DL；
   - 信息宽度（现有特征不足）为主 → 生成式特征。
   无证据不得选族。
4. **诚实**：评估未跑写「未跑」；不得用「机构都在用」替代证据；不得把「存在基线」当「基线已证」。

### 3.3 输出

- 一张填满实测值的评估表（§3.1）+ 族类选择建议 + 证据坐标。
- 写入本文 §3 的「评估结论」小节（施工时回填），并同步看板 M4 行。
- 族类确定后，§10 的 Tier 2 任务才展开；未定则只保留 Tier 0/Tier 1 主干。

## 4 裁决 D-1 ~ D-8（已批准 2026-12-08）

> 每条给「裁决 / 理由 / 代价与约束 / 备选 / 状态」。**已批准，可据此施工。** 批准时的细化见 §4.0。

### 4.0 批准记录（2026-12-08）

用户授权逐项裁决并按 V3.0 设计理念取最优解批准 D-1~D-8。批准时的细化（不改变裁决方向）：

1. **D-2 / D-4 的键**：模型生命周期复用 `strategy.lifecycle_transitions`，主体键沿用 `definition_hash`（与策略同源）；`artifact_hash` / `calibration_hash` 写入迁移行的 `evidence_refs` 坐标，**不新增主键列、不建第二张状态表**。
2. **D-3 的增量计算**：扣费后净增量的**计算**归 analytics（内容寻址报告），core 只提供确定性与实际指标，orchestration 只做预注册 / 计数 / 落证据；`analysis_type` CHECK 的 `model_evaluation` 取值在 T5 的迁移里扩，**不在 Phase 0 混入 M3 三值**。
3. **D-7 的 kind 名**：采用 `model_evaluation`；同批改 orchestration `internal/queue/evidence.go`（`EvidenceKind`）与 `internal/queue/ddl.go` / `ddl_test.go`。
4. **D-8**：蒸馏仍以「成本 / 隐私 / 延迟 / 稳定性收益」为唯一立项理由；Hawkes（V-07）/ TSFM（V-15）继续挂起。
5. **M3 #5 漂移 owner**：core 计算、analytics 报告（见 §0.2 #5）；不建第二套指标实现。

### D-1 闸门前置：无三件齐不立项

- **裁决**：任何模型族实现前，必须完成 §3 评估，且「痛点证据 + 简单基线已证 + 预注册对照」三件齐；阈值在闸门评审冻结。缺一 ⇒ 停在设计。
- **理由**：`source/01` §8.1 进入条件；`08.4` 明确不做「一次性铺满谱系」「因机构都在用引入」。
- **代价与约束**：评估本身要花研究时间；「感觉需要模型」不构成立项理由。
- **备选**：直接按主流路线铺 GBDT/DL —— 否决（把机构实践当证据）。
- **状态**：已批准（2026-12-08）。

### D-2 模型 / challenger 身份归 contracts 纯形状 + strategy 存储

- **裁决**：新增纯形状包 `contracts/model`（`ModelArtifactRef` / `CalibrationRecord` / `ServingConfig` / `ModelEvaluation` / `FallbackPolicy`）；制品、权重、校准、版本与生命周期的**存储**归 `strategy`（新 `internal/model` + 复用 `strategy.lifecycle_transitions`）。**不改义** `asset.Definition`。
- **理由**：ADR-053——contracts 只放纯形状；strategy 是策略/资产聚合 owner。M3 的 `lifecycle` 已在 strategy 落地，复用同一 owner。
- **代价与约束**：制品字节与权重放 strategy 存储（不进 vault / 不建独立库）；`definition_hash` 与 `artifact_hash` 语义分离，不许混同。
- **备选**：放 core —— 否决（把资产生命周期塞进热路径，违反 ADR-053）。
- **状态**：已批准（2026-12-08）。

### D-3 预注册对照与 OOS 增量判据归 orchestration

- **裁决**：模型对照的**预注册**（对照口径 / 主指标 / 成本 / 停止规则）复用 `run.research_protocols`；试验计数复用 `run.research_trials`；扣费后增量的**计算**由 analytics 出具内容寻址报告，core 只提供确定性基线与实际指标；orchestration 不重算指标（ADR-048）。
- **理由**：M0 已建研究协议主账；M2 晋级读 `research_trials.definition_hash`；重算指标会造第二套真相。
- **代价与约束**：新模型族必须先立协议再跑，不能先跑后补预注册；计数只增不减。
- **备选**：orchestration 自算增量 —— 否决（违反 ADR-048 + 第二套指标）。
- **状态**：已批准（2026-12-08）。

### D-4 训练 / 校准 / 再训练 / 回退 / 退役复用 M3 八态

- **裁决**：模型的再训练、回退、退役**复用** `contracts/lifecycle` 的 8 态与 `strategy.lifecycle_transitions`（append-only）；不新建第二套状态机；「再训练」表现为新 artifact 版本 + 合法迁移边，「回退」表现为 `rollback_to` 指向历史非终态。
- **理由**：M3 已冻结 8 态 + 18 条边 + 严格 `Parse`；策略与模型同属 strategy 资产，生命周期应同源。
- **代价与约束**：模型特有的「训练失败」「校准漂移」必须映射为既有边 + `reason`/证据，不得新增状态；agent 身份不得批准。
- **备选**：新建模型专属状态机 —— 否决（第二套真相，M3 刚收口）。
- **状态**：已批准（2026-12-08）。

### D-5 确定性回退：失败回基线，不静默降级

- **裁决**：模型不可用 / 超差 / 校准失败 ⇒ 回**确定性基线**（core `pkg/backtest` + `cmd/paperday` 的确定性执行）；不得静默降级、不得用 0 / 上次值 / 默认模型顶替；回退事件必须留痕（`run_evidence` 或 lifecycle 迁移）。
- **理由**：`08.3`「失败时回确定性基线，不叠加复杂度」；项目一贯「判不了即 fail-closed」。
- **代价与约束**：core 必须始终保有可执行基线；模型推理失败不得让日循环整体伪造成功。
- **备选**：失败时保持上次模型输出 —— 否决（等于编造）。
- **状态**：已批准（2026-12-08）。

### D-6 生成式特征 PIT 隔离复用既有 PIT

- **裁决**：若闸门选「生成式特征」，其「原文 / 来源 / 披露 / 可见时点 / 抽取版本 / 知识截止」复用既有 PIT（ADR-049 / `contracts` PIT 路径）；**不建第二套 PIT**；抽取器版本与知识截止进入版本身份（hash）。
- **理由**：ADR-049 PIT 唯一执行点；V-23/V-30 未来函数禁令。
- **代价与约束**：生成式特征的「可见时点」必须可机械校验；知识截止不得事后补。
- **备选**：特征层自建时间闸 —— 否决（第二套 PIT）。
- **状态**：已批准（2026-12-08）。

### D-7 不扩 EvidenceBundle v1；M4 证据走新 kind + 内容寻址报告

- **裁决**：M4 新增证据先作为 `run.run_evidence` 的**新 kind**（建议 `model_evaluation`；最终名以 T3 实现为准）+ analytics 内容寻址报告；**不修改** EvidenceBundle v1 的 7 类与 `bundle_content/v1`。
- **理由**：`contracts/evidence/bundle.go` 固定 7 类且 M2 golden 已冻结；在 v1 上加类会破坏 hash 兼容（与 M3 D-7 同口径）。
- **代价与约束**：新 kind 必须同批改 orchestration `internal/queue/evidence.go`（`EvidenceKind`）与 `internal/queue/ddl.go` / `ddl_test.go` 的 CHECK 白名单；不建第二张证据表。
- **备选**：v1 加第 8 类 —— 否决（破坏 M2 golden）。
- **状态**：已批准（2026-12-08）。

### D-8 蒸馏可选，不以提高 alpha 为前提

- **裁决**：蒸馏只在「成本 / 隐私 / 延迟 / 稳定性」有实测收益时立项；不以「提高 alpha」为立项理由；Hawkes（V-07）/ TSFM（V-15）继续挂起。
- **理由**：`source/01` §8.2 第 4 条；V-06/V-07/V-15 处置。
- **代价与约束**：蒸馏产物必须能回退到原模型或基线；不叠加复杂度。
- **备选**：把蒸馏当默认压缩 —— 否决（收益未证）。
- **状态**：已批准（2026-12-08）。

## 5 字段级契约（family-agnostic 主干 + 扩展槽）

> 包位置：`contracts/model`（文件名建议 `model.go` / `canonical.go` / `validate.go` / `wire.go` + 测试，对齐 `lifecycle` 包布局）。只放纯形状 + `Validate` + canonical，不引业务依赖、不持状态。字段一经实现即冻结；确需新字段 ⇒ 升 `v2` 并作废对应版本。
> **不预造族内字段**：GBDT 的树/权重、生成式的抽取器、路由的隐私参数等，一律留在 `extension`，由 `model_family` 判别、严格解码。

### 5.1 `ModelArtifactRef`

| 字段（JSON 名） | 类型 | 必填 | 语义 |
|---|---|---|---|
| `artifact_id` | string | 是 | 32 位小写 hex |
| `definition_hash` | string | 是 | 绑定的策略 `definition_hash`（64 位小写 hex） |
| `artifact_hash` | string | 是 | 制品字节 hash（64 位小写 hex） |
| `model_family` | string | 是 | `gbdt` / `dl` / `generative_feature` / `router` / `distilled`（闭集，未知即拒） |
| `code_ref` | string | 是 | 训练/推理代码坐标（`scheme://`） |
| `weights_ref` | string | 是 | 权重/参数坐标（`scheme://`） |
| `format` | string | 是 | 如 `onnx` / `purego`；**不得** `plugin` |
| `train_data_ref` | string | 是 | 训练数据快照坐标（引用 data PIT 快照） |
| `trained_at` | string | 是 | UTC 秒、`Z` 结尾 |
| `extension` | object | 否 | 族内扩展（严格解码；不参与主干形状演进） |

### 5.2 `CalibrationRecord`

```text
CalibrationRecord { calibration_id, artifact_hash, method, params, calibration_hash }
```

规则：`method` 闭集（如 `platt` / `isotonic` / `none`）；`params` 为确定性序列化；`calibration_hash` 不含自身。

### 5.3 `ServingConfig`

```text
ServingConfig { serving_id, artifact_hash, calibration_id, fallback_policy_ref, determinism_seed }
```

规则：`determinism_seed` 必填（无 seed 不得上线）；`fallback_policy_ref` 必须指向 `FallbackPolicy` 的 `policy_id + hash`。

### 5.4 `ModelEvaluation`

```text
ModelEvaluation {
  eval_id, artifact_hash, baseline_ref, protocol_ref,
  oos_metrics, net_of_cost_increment,
  verdict (passed|failed|inconclusive|unavailable),
  reason, content_hash
}
```

规则：
1. `baseline_ref` / `protocol_ref` 必填且可寻址；没有预注册协议 ⇒ 不得评估。
2. `verdict=passed` 必须 `net_of_cost_increment` 有值且为相对基线的**扣费后**增量；`unavailable` 不得带数值。
3. `verdict=failed` 与 `passed` 分离（失败是合法结论，不是缺证据）。
4. `inconclusive` 必须 `reason` 非空；不得折成 `failed` 或 `absent`。

### 5.5 `FallbackPolicy`

```text
FallbackPolicy { policy_id, on_unavailable, on_drift, on_retrain_fail, content_hash }
```

规则：三个 `on_*` 均默认指向**确定性基线**（闭集 `baseline` / `last_known_good` / `reject`；`last_known_good` 必须带版本锚）；不得静默「保持当前输出」。

## 6 身份与 canonical

| 对象 | 域标签 | owner |
|---|---|---|
| `ModelArtifactRef.artifact_hash` | `tellurion.model.artifact/v1` | strategy |
| `CalibrationRecord.calibration_hash` | `tellurion.model.calibration/v1` | strategy |
| `ServingConfig.serving_id` | `tellurion.model.serving/v1` | strategy |
| `ModelEvaluation.content_hash` | `tellurion.model.evaluation/v1` | orchestration（读 core/analytics 产物） |
| `FallbackPolicy.content_hash` | `tellurion.model.fallback/v1` | strategy |

统一口径（与 `05` §2 相同，不新造第二套）：

```text
hash = lower_hex(sha256(domain_tag + "\n" + canonical_bytes))
```

- 固定字段序、无空白 JSON、`DisallowUnknownFields` + 尾部检查 + `Validate`；
- 数字 ≤6 位小数；时间 UTC 秒、`Z` 结尾；集合升序去重；
- 排除自引用字段（`content_hash` / `artifact_hash` 等派生字段）；
- 任何字段改动必换 hash；「改了字节却没换 hash」必须能被破坏验证检出。

## 7 存储与 owner

| 对象 | 存储 | owner | 备注 |
|---|---|---|---|
| `model` 纯形状 | contracts | contracts | 只放形状 + canonical；不引业务依赖 |
| 模型制品 / 权重 / 校准 | strategy PG（新 `strategy.model_artifacts` / `strategy.model_calibrations`，DDL 走 `internal/asset/ddl.go` 同批追加） | strategy | append-only；关联 `definition_hash` |
| 再训练 / 回退 / 退役 | strategy PG（复用 `strategy.lifecycle_transitions`） | strategy | 8 态；不新建状态机 |
| 预注册对照 / 试验计数 | orchestration PG（复用 `run.research_protocols` / `run.research_trials`） | orchestration | 不新建第二本账 |
| 评估结论证据 | orchestration PG（复用 `run.run_evidence`，新 kind `model_evaluation`） | orchestration | 不建第二张证据表 |
| 扣费后增量 / 漂移 / 归因报告 | analytics 内容寻址存储 | analytics | `report_ref + report_hash`；只读端点；零 DDL（但需先补 M3 前置 #4 的 CHECK 扩枚举） |
| 确定性基线 / 推理宿主 | core（`pkg/backtest` + 新 `pkg/model`） | core | 纯 Go 推理，禁 `plugin.Open` |

DDL 走各仓既有迁移机制（strategy `internal/asset/ddl.go`、orchestration `internal/queue/ddl.go`、analytics `internal/analysis/ddl.go`）；**不新建库、不跨 schema 写、不新建第二本账**。

## 8 状态机

### 8.1 模型制品生命周期（复用 8 态，不新增状态）

```
active → watch → reduced → suspended → revalidating → reactivated → active
                                              ↘ retired / superseded
```

- **再训练**：不新增状态，表现为「新 `artifact_hash` 版本 + 对旧版本发合法迁移边（`superseded`）+ 新版本从 `active` 起」。
- **回退**：`rollback_to` 指向该 `definition_hash` 历史上出现过的非终态；回退本身也走合法边（不得 `suspended → active` 跳级）。
- **边界**：每条边都要 `reason` / 证据 / 人类 `approver`；agent 身份不得批准（沿用 M3 §8.3）。

### 8.2 评估结论（记录，不是状态机）

- 前置：预注册 `protocol_ref` + `baseline_ref` 均在；`verdict` 四值互斥。
- `passed` 必须带扣费后增量；`failed` 是合法结论；`inconclusive` / `unavailable` 不得进入晋级或权威切换。
- **禁止**：把「评估跑了」当「评估通过」；把 `unavailable` 折成 `failed`。

### 8.3 回退

- 触发：模型不可用 / 校准漂移 / 推理失败 / 增量转负且超容差。
- 行为：回确定性基线（D-5），留痕（`run_evidence` 或 lifecycle 迁移），不得静默保持。

## 9 与 M3 监控/双跑的衔接

- 模型 vs 基线对照**复用** M3 双跑口径（同窗口 / 同成本 / 同风险 / 同基线 / `shadow_spec_hash` 口径锁）。
- 五维监控（`contracts/monitor`）直接观察模型的「实际 vs 预期」；缺输入 = `unavailable`，不折算 0。
- 再验证触发（`contracts/lifecycle.Trigger`）可新增「模型漂移」观测，但**不自动**迁移状态（沿用 M3 D-5）。
- 漂移计算归 core（ADR-048 运行时指标权威），analytics 只渲染内容寻址报告（§0.2 #5 裁决）；**不建第二套指标实现**。

## 10 任务分解（T0 ~ T6 主干 + Tier 2 族内）

> 依赖：`T0 → T1 → (T2 ∥ T3 ∥ T4 ∥ T5) → T6`；Tier 2 在 §3 闸门选定族类后展开。
> 每单必须做破坏验证（独立 worktree，改坏 → 红 → 逐字节还原 → 复绿），记录 SHA256。

### 10.1 Tier 0 · 设计与闸门

| 单 | 仓 | 产出 | 验收 | 破坏验证 |
|---|---|---|---|---|
| **T0** | docs | 本文 + §3 评估表 + 看板 M4 行 + 施工单冻结文本 | 文档工具链 6 脚本 EXIT=0；D-1~D-8 有裁决/理由/备选/状态；§0.2 缺口表与 M3 报告一致 | — |

### 10.2 Tier 1 · 主干（族类无关）

| 单 | 仓 | 产出 | 验收 | 破坏验证 |
|---|---|---|---|---|
| **T1** | contracts | `model` 包：五形状 + canonical + 严格解码 | build/vet/test 0；golden；未知枚举/字段拒；五个 hash 可复算；导出面与 API 文档同步；发新 tag | 3 条（改字节不换 hash / 未知 `model_family` 放行 / `unavailable` 带数值） |
| **T2** | strategy | `internal/model`：制品 / 校准 / 版本存储；复用 `lifecycle` 八态做再训练/回退/退役；DDL 追加 | 制品 append-only；`definition_hash` 绑定；回退走合法边；真库腿 | 3 条（覆盖旧制品 / 删迁移行 / 回退跳级） |
| **T3** | orchestration | 预注册对照（复用 `run.research_protocols`）+ 评估调度 + `run_evidence(kind=model_evaluation)` | 无协议不得评估；计数只增；新 kind CHECK 同批扩；真库腿 | 3 条（无协议放行 / 计数归零 / 第二张证据表） |
| **T4** | core | `pkg/model` 推理宿主（纯 Go）+ 确定性基线 + 回退；`pkg/backtest` / `cmd/paperday` 接入 | 模型不可用回基线；同输入两次逐字相等；无 `plugin.Open` | 3 条（静默保持 / 失败伪造成功 / 引入 plugin 加载） |
| **T5** | analytics | 扣费后增量 / 漂移 / 归因报告（内容寻址 + 只读）；复用 `tca.go` / `attribution.go` | 同输入 hash 相等；无归因 `inconclusive`；报告可被 T3/T2 引用 | 2 条（无归因标 passed / 报告 hash 不稳） |
| **T6** | core + docs | M4 e2e：基线 vs 模型同口径；回退演练；出口 4 条逐条映射测试名/commit；设计偏差回写；看板更新 | `go test ./e2e/v3m4/... -count=1` 绿；同输入确定性；负结论路径 | 2 条（把存在当通过 / 未跑写通过） |

### 10.3 Tier 2 · 族内（闸门选族后展开，二选一）

| 单 | 仓 | 产出 | 触发条件 |
|---|---|---|---|
| **T7-GBDT/DL** | core + strategy | 标签 / 训练 / 校准 / 制品 / 再训练全链 | 闸门判定「研究瓶颈」为主 |
| **T7-GEN** | core + data | 生成式特征抽取 + 知识截止 PIT 隔离 | 闸门判定「信息宽度」为主 |
| **T7-ROUTE** | core | 离散路由 / challenger：校准 / 组合性 / 延迟 / 隐私 / 确定性回退 | 闸门判定「成本/延迟」为主 |
| **T7-DISTILL** | core | 蒸馏（可选，仅成本/隐私/延迟/稳定性收益） | 闸门判定蒸馏有实测收益 |

> Tier 2 一次只开一个；**不并行铺谱系**。

## 11 出口证据 → 可复核映射（`01` §8.3）

| 出口 | 落点 | 设计目标测试名（实现时以 `go test -list` 真实函数名为准） |
|---|---|---|
| 相对简单基线有预注册 OOS + 扣费后增量 | T1+T3+T5 | `TestModelEvaluationRequiresPreregisteredProtocol` / `TestNetOfCostIncrementReport` |
| 模型制品 / 权重 / 代码 / 校准 / 版本可查 | T1+T2 | `TestModelArtifactAppendOnly` / `TestCalibrationHashReproducible` |
| 漂移 / 再训练 / 回退 / 退役规则可查 | T2+T5 | `TestRetrainAndRollbackUseLifecycleEdges` / `TestDriftReportRecomputable` |
| 失败回确定性基线，不叠加复杂度 | T4+T6 | `TestModelUnavailableFallsBackToBaseline` / `TestNoSilentKeepLastOutput` |

> 测试名是设计目标，不是已有用例；施工时先 `go test -list` 核实真实函数名再写入台账文档，禁用零匹配 `-run` 当通过。

## 12 验收纪律

- 每条新验收 = 正常用例绿 + 破坏验证真红 + 逐字节还原（SHA256）+ 复绿；记录格式照 `tellurion:reports/v2/E-V*/mutation.log`。
- 最小命令集：`git fetch` → `go build ./...` → `go vet ./...` → `go test ./... -count=1 -p 1` → `gofmt -l .`（必须空）。
- 不带 DSN 的红是 fail-loud，不是缺陷；SKIP 不计入通过；`-race` 未跑就写未跑。
- 只升真 tag，禁 `replace` / `go.work` / 伪版本；core 先 `make contracts-pin-check`。
- 每段收口按 `05` §8 七条阶段门逐条判；未过门不得进入下一段。
- 报告按 `05` §7 模板，必须含「未做 / 未验证」节。

## 13 施工单冻结文本（授权后落各仓 `docs/TASKS.md`）

> 本轮**不写**其他仓 `docs/TASKS.md`（避免与其他会话并发冲突）；以下文本授权后原样落地，ID 以各仓既有命名习惯为准，不硬套。

| 仓 | 建议任务 ID | 一句话 |
|---|---|---|
| contracts | `CT-V3-M4-MODEL-SHAPES` | `model` 包五形状 + canonical + 拒未知枚举 |
| strategy | `STRAT-V3-M4-MODEL-LIFECYCLE` | 制品/校准存储 + 复用八态做再训练/回退/退役 |
| orchestration | `ORCH-V3-M4-MODEL-EVAL` | 预注册对照 + 评估调度 + `run_evidence(kind=model_evaluation)` |
| core | `CORE-V3-M4-BASELINE-FALLBACK` | 纯 Go 推理宿主 + 确定性基线 + 失败回退 |
| analytics | `ANA-V3-M4-INCREMENT-REPORT` | 扣费后增量 / 漂移 / 归因内容寻址报告 |
| core + docs | `CORE-V3-M4-E2E` / `DOCS-V3-M4-RESULT` | e2e + 出口映射 + 收口回写 |
| docs | `DOCS-V3-M4-DESIGN` | 本文 + 闸门评估 + 看板 |

## 14 与其它文档

- 阶段与出口：[V3.0 分阶段迁移计划](v3-0-migration-plan.md) §8；[V2→V3 全盘计划](../V3-HANDOFF/01-V2-V3-全盘计划.md) §8
- owner / 身份：[V3.0 目标架构](v3-0-target-architecture.md) §2.7 / §4 / §5；ADR-053
- 愿景承接：V-06 / V-07 / V-08 / V-15 / V-42（[V3 Vision 承接清单](v3-0-vision-register.md)）
- 验收口径：[约束、验收与验证口径](../V3-HANDOFF/05-约束验收与验证口径.md)
- 前序设计：[M1 实现设计](v3-0-m1-implementation-design.md) / [M2 实现设计](v3-0-m2-implementation-design.md) / [M3 实现设计](v3-0-m3-implementation-design.md)
- M3 收口现状：[M3 收口报告](../reviews/2026-12-08/v3-m3-result.md)

## 15 收口索引（2026-12-08，T1–T6 主干）

> 状态：**实现完成、验收部分未跑**（真栈 e2e / 跨仓 HTTP / `-race` / CI 未跑）。详见 [M4 收口报告](../reviews/2026-12-08/v3-m4-result.md)。

| 单 | 仓 | commit / 版本 | 落地要点 |
|---|---|---|---|
| T1 | contracts | `d63dadd` / `v0.32.0` | `model/` 五形状 + `Validate` / `Compute*` / 严格 `Parse*`；导出面 963 → 1008 |
| T2 | strategy | `ee53aea` | `internal/model` 4 张 append-only 表 + 复用 `lifecycle` 八态（键 `definition_hash`，hash 进 `evidence_refs`） |
| T3 | orchestration | `99c9add` | 预注册协议闸 + 试验计数 + `run_evidence(kind=model_evaluation)`；kind 词表 15 → 16 |
| T4 | core | `229d939`（+ `8c1efc3`） | `pkg/model` 纯 Go 推理宿主 + 确定性基线 + 失败回退（D-5） |
| T5 | analytics | `2678147` | 扣费后增量 / 漂移 / 归因内容寻址报告；`analysis_type` CHECK 13 → 14 |
| T6 | core | `2390f98` | `e2e/v3m4` 回退演练 + 同输入确定性 + 负结论路径 |

**实施选择（设计未逐字指定、本阶段落笔）**：`model` 派生字段一律不进自身 canonical（§6 排除自引用）；`extension` / `params` 用 `map[string]string`（键 `[a-z0-9_]`）；`last_known_good` 版本锚以 `last_known_good:<64hex>` 前缀携带（不新增列）；`passed` 额外要求非空 `oos_metrics` 与非空 `reason`；`ServingConfig.fallback_policy_ref` 固定形状 `model-fallback://<32hex>/<64hex>`。以上与 §5/§6 不冲突且更严，若后续设计升版以新版为准。

**未启动**：Tier 2（T7-GBDT/DL / T7-GEN / T7-ROUTE / T7-DISTILL）——§3 进入闸门评估未产出实测痛点表、族类未选，按 D-1 停在设计。
