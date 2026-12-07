---
status: draft
type: design
last-verified: 2026-12-06
verified-by: "以 2026-12-06 代码只读核对与 V3 白皮书 §4~§6 为依据；owner 边界按 ADR-053（Accepted，非亲签）登记；M0 施工范围见 M0 实现设计"
---

# Tellurion V3.0 目标架构：完整策略、组合与证据的领域边界

> **本文是目标架构，不是施工设计，也不是现状清单。** 它只回答「V3 的对象由谁拥有、身份如何串起来、哪些既有权威不能碰」。
> **不新建仓、不新建通用框架、不建第二本账。** 新对象优先挂到现有 12 仓的既有职责上。
> **不修改 Accepted ADR。** 触及 ADR-044~049 的变化必须另立 ADR；本文只声明边界。

## 1. 架构总原则

1. **12 仓拓扑不变**：不因 V3 新增仓库；`kit`/`broker`/`docs` 继续不承担策略/组合业务状态。
2. **一个事实只有一个权威**：数据真相在 data，决策/执行真相在 core，资产身份在 strategy，证据账本在 orchestration，运行时指标在 core，研究分析在 analytics。
3. **新对象引用旧身份，不复制旧身份**：`StrategyDefinition` 引用既有 artifact/version；`EvidenceBundle` 引用既有证据账本；`PortfolioPolicy` 引用既有风险规则。
4. **组合构建与风险裁决分层**：组合构建回答「应该持有什么、各多少、如何从当前组合迁移」；风控回答「是否允许、是否收紧」。两者不能互相替代。
5. **差异必须归因**：Batch/Event/Paper 的差异只能来自显式声明的成本、时点、约束或近似；策略逻辑不得有隐式环境分支。
6. **AI 只产生提案**：Agent、模型、LLM 不能直接下单、改风控、改生产参数或给自己的实现签批准。

## 2. 领域对象与 owner

### 2.1 研究授权域（orchestration）

| 对象 | 定义 | 拥有 | 引用 | 不拥有 |
|---|---|---|---|---|
| `ResearchSpec` | 一次研究授权：问题、经济假设/反例、资产/账户/基准、预测与持有期、容量/风险预算、数据权利、决策权、审批 | orchestration | data 快照/Universe、analytics Label | 订单、资金、策略资产内容 |
| `ResearchProtocol` | 冻结的实验设计：数据/股票池/标签引用、基线、切分、purge/embargo、参数空间、试验预算、主指标、成本、停止规则、三态判据 | orchestration | `ResearchSpec`、`UniverseSpec`、`LabelSpec`、WFA 锁 | 重算指标、解释结果 |
| 试验与修订坐标 | `trial_id`、`protocol_id/version`、`revision`、失败/重试计数 | orchestration | agent 试验计数、`ai.ai_costs` | 策略资产版本 |

**纪律**：协议修订生成新版本，旧版本与结果永久保留；失败、人工重试、Agent 自动重试、参数扰动都进试验计数。**旧探索不得回填成预注册协议。**

### 2.2 数据与快照域（data）

| 对象 | 定义 | 拥有 | 引用 | 不拥有 |
|---|---|---|---|---|
| `DatasetSnapshot` | 不可变数据快照 + provenance + `visible_at` + 质量/成本 | data | 原始数据源、schema | 策略收益结论 |
| `UniverseSpec` | 历史时点可投资集合：成员规则、生效区间、上市/停牌/ST/流动性/退市/公司行动、进出原因、`content_hash` | data | 快照、listing windows、行业历史 | 标签、组合权重 |
| PIT 执行 | 所有行情/财务/治理数据的可见性过滤 | data | `visible_at` 规则 | core 的第二套 PIT |

**纪律**：data 是 PIT 的唯一执行点；core 只保留 `InfoSet` 类型约束与 fail-closed 断言（ADR-049）。不得用今天的成分股/存活名单回测历史。

### 2.3 研究语义域（analytics）

| 对象 | 定义 | 拥有 | 引用 | 不拥有 |
|---|---|---|---|---|
| `LabelSpec` | 预测目标契约：收益定义、基准、预测/持有期、信号/执行时点、停牌/退市/可交易性、成本、重叠标签策略 | analytics | data 快照、`UniverseSpec` | 运行时指标权威 |
| 评估研究语义 | 5+1 之外的统计/经济/稳健/偏差/冗余/因果研究语义与只读分析 | analytics | core 指标、证据账本 | 生产指标写回 |

**纪律**：analytics 继续只读；不得接管 core 的运行时指标（ADR-039/048）。标签可以用未来收益作训练目标，但未来信息不得反向进入特征。

### 2.4 策略资产域（strategy）

| 对象 | 定义 | 拥有 | 引用 | 不拥有 |
|---|---|---|---|---|
| `asset.Definition` | 既有制品路由定义：carrier、scope、capability、entry、active hash | strategy | 不改义 | 完整策略语义 |
| `Version` / `Artifact` | 源码版本、字节码制品、状态机 | strategy | 编译服务、blobs | 回测执行 |
| **`StrategyDefinition`（新聚合）** | 完整策略版本身份：研究/股票池/信号/组合/调仓/执行/成本/风险/评估/退出引用 + `code_artifact_hash` + `config_hash` + `definition_hash` | strategy | 既有 artifact/version；各 policy ref | 因子生命周期（归 core mining） |

**纪律**：
- `asset.Definition` **不是**完整策略，不能改名/改义。
- `StrategyDefinition` 是新聚合对象；`definition_hash` 独立，不改变旧 `version_hash`/`artifact_hash` 的含义。
- 股票池、标签、信号合成、调仓、成本、风险预算、主指标变化 → 默认产生新策略版本。

### 2.5 组合与执行域（core）

| 对象 | 定义 | 拥有 | 引用 | 不拥有 |
|---|---|---|---|---|
| `PortfolioPolicy` | 从信号到目标组合：预期收益视图、风险模型、当前组合、目标权重规则、现金、集中度/暴露/相关性、波动目标、换手/容量、成本、调仓/缓冲带、确定性兜底 | core | `StrategyDefinition`、`RiskPolicy`、`UniverseSpec` | 最终风控豁免 |
| `TargetPortfolio` | 目标权重集合（`domain.TargetHolding`） | core | `PortfolioPolicy` | 订单指令 |
| `RebalanceDecision` | 从当前组合到目标组合的调仓决策（差异、原因、成本/换手） | core | 当前持仓、目标组合 | 风控裁决 |
| `OrderIntent` | 待裁决订单意图（`risk.OrderIntent`） | core | `RebalanceDecision` | 直接成交 |
| 执行账本 | 订单/成交/持仓/现金/对账 | core | broker 通道 | 策略研究 |

**纪律**：组合构建不是风控网关的附属裁剪；风控保留最终否决/收紧权。`pkg/decision` 的 `DecisionRecord`/`IntentEnvelope` 继续是控制面到执行面的类型边界；新增对象必须复用，不另造平行决策账。

### 2.6 风险域（risk）

| 对象 | 定义 | 拥有 | 引用 | 不拥有 |
|---|---|---|---|---|
| `RiskPolicy` 规则真相 | 组合风险预算、执行前约束、确定性最终裁决的规则与参数边界 | risk | `contracts/risk` | 目标组合生成 |
| 最终否决/收紧 | 权限、PIT、输入新鲜度、熔断、订单检查、fail-safe | core 进程内 | risk 规则 | 研究假设生成 |

**纪律**：风控不能反推「最优」目标组合；上层优化不能绕过后层。规则契约扩族必须走 ADR-046 的边界。

### 2.7 证据与晋级域（orchestration + strategy + core）

| 对象 | 定义 | 拥有 | 引用 | 不拥有 |
|---|---|---|---|---|
| 证据账本 | `run.run_evidence` 的追加账本；kind + 主体 + 三态 | orchestration | core worker、agent、analytics | 第二本证据账 |
| `EvidenceBundle`（新聚合读模型） | 策略级证据聚合：protocol/strategy/快照/制品/Batch-Event 差异/投资与技术验证/试验计数/结论/未决项 | orchestration | 既有证据账本、core provenance、strategy 资产、analytics 报告 | 写入原始证据、重算指标 |
| `ForwardPaper` 控制面 | 冻结制品、预注册停止条件、同窗口/成本/风险/基线比较、中断回退 | orchestration | shadow job、core 执行 | 自动晋级/放量 |
| 晋级状态机 | Draft→ResearchReady→EventValidated→IndependentlyChallenged→Shadow→ForwardPaper→ChampionCandidate→FrozenChampion | orchestration + strategy | EvidenceBundle、人类批准 | 自动替换 champion |

**纪律**：`EvidenceBundle` 是**读模型**，不是第二本账；三态 `present/absent/unavailable` 不得互借。`PaperSession` 是确定性回放，不是前瞻 paper；`ForwardPaper` 必须单独建控制面。

### 2.8 观测与 UI（ui）

| 对象 | 定义 | 拥有 | 引用 | 不拥有 |
|---|---|---|---|---|
| 只读运营面 | 研究协议、组合、双重复核、ForwardPaper、退役的只读呈现 | ui | owner 仓 API | 写操作、实时交易操作台 |
| 监控视图 | 实际 vs 预期、归因、漂移、再验证、退役 | ui + core/analytics | monitor/TCA | 改写原始结果 |

**纪律**：UI 不得把 Mock 页面当生产运营证据；只读面不得成为第二权威。

## 3. 12 仓 owner 矩阵

| 仓 | V3 拥有 | 明确不拥有 |
|---|---|---|
| `contracts` | 跨仓纯形状、版本、校验、hash 规则 | 业务状态、DB、配置、策略逻辑 |
| `data` | PIT、快照、`UniverseSpec`、质量/成本 | 标签语义、组合权重、策略收益结论 |
| `analytics` | `LabelSpec`、评估研究语义、只读分析/TCA/归因 | 运行时指标权威、生产写回 |
| `strategy` | `StrategyDefinition` 聚合、资产版本/制品/冻结/回滚 | 因子账本、组合构建、回测执行 |
| `core` | `PortfolioPolicy`、`TargetPortfolio`→`RebalanceDecision`→`OrderIntent`、事件精验、执行账、运行时指标 | 研究授权、标签语义、第二套 PIT |
| `risk` | 风险规则真相、最终否决/收紧 | 目标组合优化 |
| `orchestration` | `ResearchSpec`/`ResearchProtocol`、试验坐标、`EvidenceBundle` 读模型、`ForwardPaper` 控制、晋级调度 | 数据快照、标签、策略资产内容、订单 |
| `agent` | 假设/实现/诊断/复核提案、MCP/Skill、记忆 provenance | 自批、直接下单、改生产风控 |
| `ui` | 只读展示 | 写操作、实时交易操作台 |
| `kit` | 工具库/统计/压缩/沙箱能力 | 业务状态、策略对象 |
| `broker` | 执行通道适配、Mock/真实边界 | 策略语义、组合构建 |
| `docs` | 目标、边界、ADR、索引 | 施工台账、服务契约正文 |

## 4. 身份链

```mermaid
flowchart LR
    RS["ResearchSpec<br/>research_id/version"] --> RP["ResearchProtocol<br/>protocol_id/version/revision"]
    RP --> DS["DatasetSnapshot<br/>dataset_snapshot_hash"]
    RP --> US["UniverseSpec<br/>universe_id/version/content_hash"]
    RP --> LS["LabelSpec<br/>label_id/version"]
    US --> SM["SignalModel / Factor refs<br/>model/factor identity"]
    LS --> SM
    DS --> SM
    SM --> SD["StrategyDefinition<br/>strategy_id/version/definition_hash"]
    SD --> PP["PortfolioPolicy<br/>policy_id/version"]
    PP --> TP["TargetPortfolio"]
    TP --> RD["RebalanceDecision<br/>decision_id"]
    RD --> OI["OrderIntent<br/>intent hash"]
    OI --> RV["Risk Verdict<br/>verdict"]
    RV --> EL["Execution Ledger<br/>order/fill/position"]
    EL --> EB["EvidenceBundle<br/>evidence_id"]
    SD --> EB
    RP --> EB
```

### 4.1 身份字段语义

| 字段 | 现有/新增 | 含义 | 不得声称 |
|---|---|---|---|
| `dataset_snapshot_hash` | 现有 | 数据快照身份 | 不等于所有业务语义正确 |
| `run_spec_hash` | 现有 | 运行规格身份（含协议/参数/成本/时点） | 不等于策略版本 |
| `params_hash` | 现有 | 生效参数身份 | 不等于完整策略定义 |
| `version_hash` / `artifact_hash` | 现有 | strategy 资产版本/字节码身份 | 内置策略当前为空，不能假装有值 |
| `definition_hash` | **新增** | 完整 `StrategyDefinition` 聚合身份 | 不替代旧 hash，不改变旧 hash 语义 |
| `decision_id` | 现有 | 决策记录身份 | 不等于订单号 |
| `intent hash` | 现有 | 控制面意图内容身份 | 不等于订单 |
| `evidence_id` | **新增（读模型）** | `EvidenceBundle` 聚合身份 | 不是第二本账的写主键 |
| `shadow_spec_hash` | 现有 | 影子对照口径锁 | 不等于策略定义 |

### 4.2 身份链不变量

1. 任何订单必须能回溯到 `decision_id` → `StrategyDefinition` → `ResearchProtocol` → 快照/Universe/Label。
2. 任何冠军候选必须有 `EvidenceBundle`，且 bundle 引用的原证据可读。
3. 任何身份缺失即 fail-closed：不得用空串、默认值或「最新版本」补齐。
4. 旧 run/artifact/evidence 永久可读；只能标 `legacy`/`unfrozen`，不能回填成预注册合规。

## 5. 读面设计

| 读面 | 回答 | owner | 纪律 |
|---|---|---|---|
| 研究协议读面 | 这个课题的授权、协议版本、试验计数、修订 | orchestration | 只读；旧探索显式 `legacy/unfrozen` |
| 策略定义读面 | 这个策略由哪些 artifact/policy/protocol 组成 | strategy | 引用而非复制；`definition_hash` 可复算 |
| 组合与决策读面 | 目标组合、调仓决策、订单意图、风控裁决 | core | 每步有身份与失败原因 |
| 证据聚合读面 | 投资/技术验证、Batch-Event 差异、结论/未决 | orchestration | 三态；不建第二本账；缺证据不能晋级 |
| ForwardPaper 读面 | 前瞻对照、停止条件、回退 | orchestration | 与 Shadow 分开；不自动替换 champion |
| 监控/归因读面 | 实际 vs 预期、TCA、漂移、再验证、退役 | core + analytics | 只读；不改写历史口径 |
| UI 只读面 | 以上内容的展示 | ui | 只读；Mock 不冒充生产 |

## 6. ADR 边界

| ADR | 边界 | V3 如何遵守 |
|---|---|---|
| [ADR-044](../../adr/adr-044-event-kernel-replaces-daily-bar-authority.md) | 事件内核替换日频 bar 权威；K1~K4；不并行两套权威 | V3 的 Batch/Event 共享策略；Event 仍是权威精验；不新建第二事件权威 |
| [ADR-045](../../adr/adr-045-factor-ledger-single-authority.md) | 因子账本唯一权威 = core `pkg/mining`；strategy 不承载因子生命周期 | `StrategyDefinition` 只引用因子/信号，不升级 mining 为策略账本 |
| [ADR-046](../../adr/adr-046-risk-rule-contract-extension-and-clipper-host.md) | 风控规则契约扩三族；裁剪器宿主 = core 进程内 | `PortfolioPolicy` 不绕过裁剪器；风控最终否决不变 |
| [ADR-047](../../adr/adr-047-storage-topology-timescaledb-v1-gate.md) | hypertable 为 V1 唯一宽表形态；扩展缺失 fail-closed | V3 不新建存储权威；快照/证据沿用现有存储 |
| [ADR-048](../../adr/adr-048-metric-authority-and-tca-writeback-boundary.md) | core 运行时指标权威；TCA 回写边界 | analytics 只读；EvidenceBundle 不重算指标 |
| [ADR-049](../../adr/adr-049-pit-single-implementation-and-infoset-guard.md) | data 唯一 PIT 执行；core `InfoSet` 断言 | `UniverseSpec` 引用 data PIT；不在 core 建第二套过滤器 |
| [ADR-052](../../adr/adr-052-platform-acceptance-vs-strategy-promotion.md) | 平台验收与策略晋级分离；champion 仍需预注册 OOS | 平台可用负结论验收；晋级看 N-08~N-10 |
| [ADR-053](../../adr/adr-053-v3-domain-ownership-and-identity.md) | V3 对象 owner 与身份边界（**Accepted**，非亲签） | 本文的 owner 矩阵以它为准；M0 按 [M0 实现设计](../../design/v3-0-m0-implementation-design.md)执行，M1–M4 另需授权 |

### 6.1 需要另立 ADR 的变化

以下变化**不能**靠本文或 ADR-053 直接实施，必须另立 ADR：

- 把组合构建移入 risk，或让 risk 生成目标组合；
- 让 analytics 接管运行时指标/写回；
- 在 core 建第二套 PIT 或第二事件权威；
- 新增策略/证据数据库或第二本证据账；
- 改变 ADR-044 K1~K4、ADR-046 风控顺序、ADR-047 存储形态、ADR-048 指标权威、ADR-049 PIT 执行点；
- 解冻真钱/XTP/路由/蒸馏。

## 7. 本文不授权什么

- **不授权**M1–M4 施工；M0 的字段级契约、存储/API 与验收见 [v3-0-m0-implementation-design.md](../../design/v3-0-m0-implementation-design.md)，阶段进入/出口见 [v3-0-migration-plan.md](../../design/v3-0-migration-plan.md)。
- **不授权**新建仓、新建数据库、新建通用框架。
- **不授权**合并六个 V2 分支、发布 kit v0.8.0、升级下游 pin。
- **不授权**把 V3 草案写成 `I-`/`E-` 台账或 core 工单。
- **不授权**把 `asset.Definition` 改名成 `StrategyDefinition`，或把 `pkg/mining` 升级成策略账本。

## 8. 已裁与仍开放

**已裁（ADR-053 Accepted，非亲签）**：

1. **ADR-053 状态**：`Accepted`（2026-12-06）；owner 矩阵生效，M0 按 [M0 实现设计](../../design/v3-0-m0-implementation-design.md)执行。
2. **`ResearchSpec` 归 orchestration**：研究授权、协议与证据坐标由 orchestration 持有；若未来出现独立审批面，另立 ADR 调整。
3. **M0 四类研究契约进 `contracts/research`**：`ResearchSpec`/`ResearchProtocol`（orchestration 生产、agent/后续 UI 读取）、`UniverseSpec`/`LabelSpec`（data/analytics 生产、orchestration/agent 读取）；每个对象 ≥2 使用方，canonical/hash 单实现，算法与状态仍归 owner。
4. **`definition_hash` 编码归 strategy**：contracts 只放跨仓共享纯形状，不复制算法。

**仍开放（不阻塞 M0）**：

1. **`EvidenceBundle` 是否物化**：优先实时聚合；若性能需要可物化，但必须可重建，不能成为第二写账。
2. **M1 `StrategyDefinition` 字段级契约**：随 M1 设计另立，不在本轮。
3. **M2 双重复核/ForwardPaper 的审批面**：随 M2 设计另立。
