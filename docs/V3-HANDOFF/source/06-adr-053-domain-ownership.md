# ADR-053 · V3 领域对象 owner 与身份边界：聚合对象引用既有权威，不建第二账本

- **Status**: **Accepted**（2026-12-06；主任批准 V3 M0 前置，确认 owner/身份边界。按 ADR-042/050 同口径注明「授权代裁、非亲签」）
- **Date**: 2026-12-06
- **Deciders**: 主任（批准 M0 前置与 owner/身份边界）；执行侧研究（提案与证据）
- **Related**: V3 白皮书 §4~§6；[V3 目标架构](../../design/v3-0-target-architecture.md)、[V3 迁移计划](../../design/v3-0-migration-plan.md)、[V3 M0 实现设计](../../design/v3-0-m0-implementation-design.md)、[V3 Vision 承接](../../design/v3-0-vision-register.md)、[V2 进度审查](../../reviews/2026-12-06/v2-progress-v3-alignment.md)；ADR-044~049、ADR-052
- **Supersedes**: n/a。不改变任何 Accepted ADR 的权威；新增对象只引用既有身份。

---

## 1. 背景与问题

V3 白皮书新增 `ResearchSpec`、`UniverseSpec`、`LabelSpec`、`ResearchProtocol`、`StrategyDefinition`、`PortfolioPolicy`、`EvidenceBundle`、`ForwardPaper` 等承重对象。当前代码里已有相近能力，但**相近不等于同名**：

| 现有能力 | 真实边界 | 不能冒充 |
|---|---|---|
| `strategy/internal/asset.Definition` | 制品路由：carrier/scope/capability/entry/active hash | 完整 `StrategyDefinition` |
| `tellurion/pkg/mining` | 因子候选/生命周期账本（ADR-045） | 策略账本 |
| `tellurion/pkg/trading.PaperSession` | 整段确定性回放，一次性 | `ForwardPaper` 前瞻运行 |
| `tellurion-orchestration/internal/queue/evidence_pack` | 两类证据的三态读模型 | 完整 `EvidenceBundle` |
| `tellurion/pkg/decision` | 决策记录/意图边界/目标组合形状 | `PortfolioPolicy` 或调仓决策 |
| `tellurion-data` `ResolveUniverse` | 解析票池 + `as_of` + `universe_hash` | 完整 `UniverseSpec` |

如果没有 owner/身份裁决，最容易发生的错误是：把现有类型改名、把第二本账建起来、让两个仓各算一套 hash。本条明确「谁拥有、引用谁、什么不能改义」。

## 2. 事实与取证（2026-12-06 只读）

| 事实 | 证据 |
|---|---|
| `asset.Definition` 只描述 artifact 路由，不算信号、不做运行时 | `tellurion-strategy:internal/asset/model.go` 包注释与 `Definition` 字段 |
| `pkg/mining` 是因子候选账本，有 `Candidate`/`CatalogEntry`/`Provenance` | `tellurion:pkg/mining/*.go`；ADR-045 |
| `PaperSession` 明写「整段确定性回放恰好一次」 | `tellurion:pkg/trading/paper_session.go` |
| `evidence.Pack` 只覆盖 `shadow_comparison` / `oos` 两类 | `tellurion-orchestration:internal/queue/evidence_pack.go` |
| `IntentEnvelope` 只允许目标权重/假设/证据，禁止订单字段 | `tellurion-contracts:domain/intent.go`；`tellurion:pkg/decision/intent.go` |
| data 是 PIT 唯一执行点 | ADR-049；`tellurion-data:internal/schema/visible_at.go` |
| core 是运行时指标权威 | ADR-039/048 |
| strategy 资产已有 Version/Artifact/active hash | `tellurion-strategy:internal/asset/model.go` |

## 3. 决策

### D1 · `contracts` 只放跨仓纯形状

`contracts` 不持业务状态、不持数据库、不持策略逻辑。V3 新对象只有在**至少两个仓确实需要共享**时才进 contracts；否则留 owner 仓。`definition_hash` 的 canonical 编码由 strategy 定义，contracts 不复制算法。

### D2 · `orchestration` 持研究授权、协议、证据聚合与 ForwardPaper 控制

- 拥有 `ResearchSpec`、`ResearchProtocol`、试验/修订坐标、`EvidenceBundle` 聚合读模型、`ForwardPaper` 控制面。
- 引用 data 快照/Universe、analytics Label、strategy StrategyDefinition、core 执行账。
- **不拥有**：数据快照、标签语义、策略资产内容、订单/成交。

### D3 · `data` 持 `UniverseSpec` 与 PIT

- 拥有历史成员、时点规则、进出原因、数据质量/成本、`content_hash`。
- 继续是 PIT 的唯一执行点。
- **不拥有**：标签、组合权重、策略收益结论。

### D4 · `analytics` 持 `LabelSpec` 与研究评估语义

- 拥有预测目标定义、评估研究语义、只读分析/TCA/归因。
- **不拥有**：运行时指标权威、生产指标写回。

### D5 · `strategy` 持聚合 `StrategyDefinition`

- 新聚合对象：引用既有 `Version`/`Artifact` 与各 policy，独立 `definition_hash`。
- `asset.Definition` **不改义**：它仍是制品路由，不是完整策略。
- **不拥有**：因子生命周期（归 core mining）、组合构建（归 core）、回测执行。

### D6 · `core` 持确定性组合与订单意图链

- 拥有 `PortfolioPolicy`、`TargetPortfolio` → `RebalanceDecision` → `OrderIntent`、事件精验、执行账、运行时指标。
- 复用 `pkg/decision` 的 `DecisionRecord`/`IntentEnvelope`；不建平行决策账。
- **不拥有**：研究授权、标签语义、第二套 PIT。

### D7 · `risk` 持最终否决/收紧

- 风险规则真相、预算/约束/最终裁决语义归 risk；执行点仍在 core 进程内（ADR-046）。
- **不拥有**：目标组合生成；风控不能反推「最优」组合。

### D8 · `agent` 消费 `protocol_ref/version`，不自批

- Agent 可以提出假设、生成实现、提交回测、解释差异、维护记忆。
- 必须消费 `protocol_ref/version`；旧自由文本请求只能经显式 `legacy/unfrozen` 适配。
- **不拥有**：自批、直接下单、改生产风控/参数。

### D9 · `ui` 只读

- 展示研究协议、组合、双重复核、ForwardPaper、监控/退役。
- **不拥有**：写操作、实时交易操作台。

### D10 · `EvidenceBundle` 是读模型，不是第二本账

- 证据写入仍归 orchestration 既有账本；`EvidenceBundle` 只聚合现有证据 + core provenance + strategy 资产 + analytics 报告。
- 三态 `present/absent/unavailable` 不得互借；缺证据不能晋级。
- 若物化缓存，必须可重建，不能成为第二写账。

### D11 · 身份字段不混用

- `dataset_snapshot_hash`、`run_spec_hash`、`params_hash`、`version_hash`/`artifact_hash`、`shadow_spec_hash` 的含义不变。
- `definition_hash` 是新增聚合身份，不替代旧 hash；`evidence_id` 是读模型身份，不是第二本账主键。
- 任何身份缺失 fail-closed：不得用空串/默认值/最新版本补齐。

### D12 · 不新建仓、不新建数据库

V3 对象挂现有 12 仓；不因新增对象建第 13 个仓，不建第二套证据/指标/PIT/事件库。

### D13 · 既有 Accepted ADR 不变

ADR-044（事件权威 K1~K4）、ADR-045（因子账本）、ADR-046（风控边界）、ADR-047（存储门禁）、ADR-048（指标权威）、ADR-049（PIT 唯一执行）全部保留。触及变化另立 ADR。

### D14 · 本条只定边界，施工范围另看阶段设计

本 ADR 只定 owner/身份边界；M0–M4 的进入/出口见 [V3 迁移计划](../../design/v3-0-migration-plan.md)。M0 的字段级契约、存储/API 与验收见 [V3 M0 实现设计](../../design/v3-0-m0-implementation-design.md)。**本条不自动派生 M1–M4 工单**；超出 M0 实现设计授权的改动仍需单独授权。

## 4. 被否决的方案

### 4.1 否决「新建议第 13 个仓」

- 12 仓拓扑是 Accepted（ADR-034/035/036）；V3 没有需要新仓的独立生命周期。
- 新仓会制造新的部署/契约/身份边界，超出本轮范围。

### 4.2 否决「把 `asset.Definition` 改义成 `StrategyDefinition`」

- 现有 `Definition` 是制品路由，被 build/resolve/promote 链路依赖；改义会破坏既有资产状态机与 hash 含义。
- 需要新的聚合对象与独立 `definition_hash`。

### 4.3 否决「把 `pkg/mining` 升级成策略账本」

- ADR-045 明确 mining 是因子账本唯一权威；策略生命周期是不同对象。
- 混用会让因子审批与策略晋级互相污染。

### 4.4 否决「EvidenceBundle 建第二本账」

- 现有 `run.run_evidence` 已是账本；第二个写账会导致「哪本算数」不可判定。
- 读模型可以物化/缓存，但必须可重建。

### 4.5 否决「PortfolioPolicy 放 risk」

- 风控是约束/否决/收紧，不是目标权重生成；放 risk 会让风控反推组合，违反职责分层。
- 组合构建放 core，风控在 core 进程内做最终裁决，顺序清楚。

### 4.6 否决「ResearchSpec 放 strategy」

- strategy 是资产/制品域，不持研究授权与审批；orchestration 已有工作流与证据坐标。
- 若未来出现独立审批面，另立 ADR 调整，不在本条预埋。

## 5. 后果

1. V3 目标架构按此 owner 矩阵写；M0 实现设计按本 ADR 的 owner/身份边界展开。
2. 实施时必须先建契约/对象，再接现有账本；不得先改 `asset.Definition`/`pkg/mining` 语义。
3. 任何跨 owner 的写入都必须走 owner API/契约；不得直写他仓表。
4. 现有 12 仓的构建、测试、文档边界不变；本条不产生代码工单。

## 6. 已裁与仍开放的口径

**已裁（随本条 Accepted）**：

1. `ResearchSpec` / `ResearchProtocol` 归 orchestration；`UniverseSpec` 归 data；`LabelSpec` 归 analytics；`StrategyDefinition` 归 strategy；`PortfolioPolicy` 归 core；风控最终裁决归 risk 规则 + core 执行点。
2. **M0 四类研究契约进 contracts 的纯形状**：`ResearchSpec` / `ResearchProtocol`（orchestration 生产，agent 与后续 UI 读取授权/预算/协议）、`UniverseSpec`（data 生产，orchestration/agent 读取）、`LabelSpec`（analytics 生产，orchestration/agent 读取）。每个对象均有 ≥2 个使用方；canonical/hash 必须单实现，不能各仓手抄。算法与状态仍归 owner 仓。
3. `EvidenceBundle` 先做实时聚合读模型；不物化为第二写账。
4. `definition_hash` canonical 编码归 strategy；contracts 只放共享纯形状，不复制算法。

**仍开放（不阻塞 M0）**：

1. `EvidenceBundle` 若性能需要物化，其失效/重建规则另立设计。
2. M1 `StrategyDefinition` 的字段级契约（本轮不做）。
3. 真钱/XTP/路由/蒸馏的解冻条件仍按各自 ADR 与挂起条件。

## 7. 参考

- [V3 目标架构](../../design/v3-0-target-architecture.md)
- [V3 迁移计划](../../design/v3-0-migration-plan.md)
- [V3 Vision 承接](../../design/v3-0-vision-register.md)
- [V2 进度与 V3 对齐审查](../../reviews/2026-12-06/v2-progress-v3-alignment.md)
- ADR-044~049、ADR-052
