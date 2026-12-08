# V3.0 实现 vs 白皮书设计/初衷：静态代码审查报告

> 日期：2026-12-08。审查对象：12 个代码仓的当前 `main`。
> 审查基准：**V3.0 白皮书**（`docs/design/v3-0-target-design-whitepaper.md`）为第一真相，
> Vision 承接 / 目标架构 / 迁移计划为第二层，官方收口报告只作「自称状态」对照。
> 审查方式：**静态代码审计**（读文件、查 import、查调用点），**不跑测试、不启真栈、不打端点**。
> 每条判定附 `repo:path:line` 证据；「有测试」不算「已实现」，「有契约形状」不算「已接线」。

---

## 1. 审查口径

### 1.1 基准文档与优先级

| 优先级 | 文档 | 用途 |
|---|---|---|
| 1 | [V3.0 白皮书](file:///c:/Users/ruoxi/Workspace/tellurion-docs/docs/design/v3-0-target-design-whitepaper.md) | 设计承诺的唯一比对基准 |
| 2 | [Vision 承接](file:///c:/Users/ruoxi/Workspace/tellurion-docs/docs/design/v3-0-vision-register.md) / [目标架构](file:///c:/Users/ruoxi/Workspace/tellurion-docs/docs/design/v3-0-target-architecture.md) / [迁移计划](file:///c:/Users/ruoxi/Workspace/tellurion-docs/docs/design/v3-0-migration-plan.md) | 展开与 owner 归属 |
| 3 | [V3.0 收口结论](file:///c:/Users/ruoxi/Workspace/tellurion-docs/docs/reviews/2026-12-08/v3-0-closure.md) | 只作「官方自称状态」对照，不作事实来源 |

### 1.2 判定词表

| 判定 | 含义 |
|---|---|
| **对齐** | 设计承诺有生产接线、有判据，未发现语义偏移 |
| **部分对齐** | 有实现，但只覆盖部分维度，或只在装配层 / 契约层成立 |
| **偏离** | 实现存在，但与白皮书原意冲突（绕过、状态互借、真相缺失） |
| **未实现** | 代码中找不到落点，且设计未声明挂起 |
| **未触发** | 设计明确挂起（Tier 2、路由、蒸馏等），当前不做 |
| **设计缺口** | 白皮书或承接设计原文自相矛盾、不可判定 |

### 1.3 证据等级

| 等级 | 定义 | 判定门槛 |
|---|---|---|
| **E1 生产接线** | 非测试文件 import + 启动 / 请求路径可达 | 必须能指出装配点或请求入口 |
| **E2 装配层** | 有装配代码，但真实执行链未通（端口未注入、实现为 nil） | 必须指出「未通电」的位置 |
| **E3 仅契约** | 只有纯形状 / 校验，无业务消费方 | 指出 import 者 |
| **E4 仅测试** | 只有测试或 e2e 夹具在调用 | 指出测试路径 |
| **E5 未覆盖** | 无落点 | 说明搜索范围 |

### 1.4 非目标

- 不修复任何偏差（本报告只登记）；
- 不跑 `go test`、不启 `docker compose`、不打 HTTP 端点；
- 不评价策略收益或模型效果；
- 不改白皮书、承接设计、收口报告或任何 `TASKS.md`。

---

## 2. 总览结论

### 2.1 白皮书章节 → 对齐状态

| 章节 | 设计承诺 | 判定 | 证据等级 | 关键偏差 |
|---|---|---|---|---|
| §1 产品定位 / 成功分离 | 平台成功 ≠ 策略成功；负结论可验收 | 部分对齐 | E1 | 无独立「负结论」验收判据（§1.2） |
| §2.1 完整策略中心化 | `StrategyDefinition` 聚合全部经济行为 | 部分对齐 | E1（strategy 仓）/ E5（core） | core 不消费该契约 |
| §2.2 协议先于结果 | 协议冻结先行、试验计数 | 部分对齐 | E1 | 冻结策略未被 agent 消费 |
| §2.3 控制 / 执行隔离 | 研究侧只能提案，执行侧确定性裁决 | 对齐 | E1 | — |
| §2.4 语义一致 + 差异归因 | Batch / Event / Paper 共享策略 | **偏离** | E2 | Event 权威缺失，差异只到装配层 |
| §2.5 确定性基线优先 | 增强失败回基线 | 对齐 | E2 | 模型宿主恒回退（诚实） |
| §2.6 范围经济 | 不设固定 80/20 收益权重 | 对齐 | E5 | 未发现硬编码收益权重 |
| §3 端到端主链 | 四个不可省略转换 | 部分对齐 | E1/E2 | 「信号→组合」「组合→订单」生产未通 |
| §4 领域契约 | 8 个对象字段完备 + 三态 | 部分对齐 | E1/E3 | 研究三类不进 core 回测 |
| §5 逻辑架构 | 组合承重域 + 三条真相链 | **偏离** | E4 | 组合链只在 e2e；决策真相缺 `definition_hash` |
| §6 验证与晋级 | §6.1 双重复核 / §6.3 八级阶梯 | 部分对齐 | E1 | `event_validated` 不证权威 |
| §7 AI 三路径 | 监督 / 生成式 / Agent 红线 | 部分对齐 | E2/E5 | 知识截止零落点 |
| §8 执行 / Paper / 真钱 | TargetPortfolio→Order→Ledger 贯通 | 部分对齐 | E1 | 真钱未启动（符合设计） |
| §9 监控 / 归因 / 再验证 / 退役 | 五维成对、八态退役 | 部分对齐 | E1 | 真栈跨仓未联调 |
| §10 路线与门禁 | M0–M4 出口 + 三态口径 | 对齐 | E1 | 阶段命名与白皮书错位（见 §5.2） |
| §11 V2→V3 实质变化 | 保留 / 升级 / 降级 / 纠正 | 部分对齐 | E1 | 升级项部分只到形状 |
| §12 追溯 | Review 十二环节可指 | 部分对齐 | — | 多处只能指到契约，指不到执行 |

### 2.2 12 仓 V3 落点

| 仓 | V3 是否有专属落点 | 证据 | 备注 |
|---|---|---|---|
| `tellurion`（core） | 有（组合策略、六门、模型宿主、五维计算、paperday） | `pkg/portfolio/*`、`pkg/risk/order_chain.go`、`pkg/model`、`cmd/paperday` | 组合链**未进生产主链** |
| `tellurion-contracts` | 有（`research`/`strategy`/`portfolio`/`evidence`/`promotion`/`review`/`forwardpaper`/`monitor`/`lifecycle`/`model`/`frozen`/`dualrun`/`shadow`） | 22 个包目录 | 形状最完整 |
| `tellurion-strategy` | 有（`StrategyDefinition` 聚合 + `definition_hash` + 八态） | `internal/definition/definition.go:107,262,267`；`internal/lifecycle` | 生产 |
| `tellurion-orchestration` | 有（研究主账、证据聚合、晋级、FP、再验证、监控） | `internal/{research,evidencebundle,promotion,forwardpaper,revalidation,monitor}` | `event_kernel=absent` |
| `tellurion-analytics` | 有（`LabelSpec` 评估标签、归因 / 增量报告） | `internal/analysis/labelspec.go:1-45` | 只读参考 |
| `tellurion-data` | 有（`UniverseSpec` 存储与解析） | `internal/universe/spec.go`、`internal/store/universe_specs.go` | 生产 |
| `tellurion-risk` | 有（规则真相源 + `/api/risk/resolve`） | core `cmd/analysis/wiring/risk_rules.go:47` | 生产 |
| `tellurion-agent` | 有（研究坐标消费、5+1 验证器、探索） | `pkg/ai/research/consume.go`、`pkg/ai/validation` | 生产 |
| `tellurion-ui` | 部分（纸面手工单 + 风控链展示） | `web/src/api/execution.ts`、`web/src/components/paper/ManualOrderPanel.vue` | 无晋级 / 证据面 |
| `tellurion-broker` | 无 V3 专属落点 | 仅通道适配 | 不适用 |
| `tellurion-kit` | 无 V3 专属落点 | 横切工具 | 不适用 |
| `tellurion-docs` | 有（设计 / 收口 / 本报告） | 本目录 | 文档 |

---

## 3. 逐章比对

### §1 产品定位与成功定义

**设计原意**（白皮书 §1.2）：平台成功 = 能冻结复现、能产出「通过 / 失败 / 不可判」三类结论、能识别偏差与越界、
能在增强失败时回基线；**平台可以在没有找到正期望策略的情况下验收成功**。

**实现证据**

- 三态结论口径在契约与晋级服务里有真实落点：`tellurion-contracts/promotion/stage.go:1-58` 定义八级阶梯与相邻迁移；
  `tellurion-orchestration/internal/promotion/service.go:341-343` 在准入缺证据时逐项点名并拒绝。
- 不可判不折成通过：`tellurion-orchestration/internal/evidencebundle/bundle.go:13-17` 明确 `unavailable` 不得降级成
  `absent`，也不得用空串补出 `present`。
- 平台成功与策略成功的分离有 ADR 支撑（收口 §2 P0：ADR-052 / ADR-053 Accepted）。

**判定：部分对齐（E1）**

缺口在于「负结论可验收」没有独立判据：搜索「负结论 / 不可判」的实现，
只有证据三态与晋级拒绝，没有「一个研究课题以负结论收口」的流水线判据。
收口报告 §2 M0 自述「`passed` 无真实触发（仅单测）」，与 §1.2 的「稳定产出三类结论」尚有距离。

---

### §2 六项核心设计哲学

#### §2.1 完整策略中心化 — 部分对齐

`StrategyDefinition` 纯形状在 `tellurion-contracts/strategy/strategy.go`（被 `research` 引用），
真正产出聚合身份的是 strategy 仓：`tellurion-strategy/internal/definition/definition.go:107` `Build`、
`:262` `Seal`、`:267` `DefinitionHash = canonical.Hash(DomainStrategyDefinition, bytes)`。

**但 core 完全不 import 该契约**：在 `tellurion` 全仓搜索 `tellurion-contracts/strategy` 无命中。
core 的 `run_provenance` 也没有 `definition_hash` 列（`pkg/persistence/types.go:25-40`）。
同一条「完整策略」在 strategy 仓有身份、在 core run 侧没有身份，是**两层对象未打通**（详见 §5 与偏差 V3A-03）。

#### §2.2 研究协议先于结果 — 部分对齐

`tellurion-orchestration/internal/research` 是研究协议主账：`spec.go:80-81` 强制 `definition_hash`，
`store.go:51` 把它写成 trial 行的绑定值，`report_definition.go:36` 校验。
试验计数与重放有真实服务层。agent 侧有研究坐标消费三态
（`tellurion-agent/pkg/ai/research/consume.go:10-50`），`Promotable()` 只接受 `present`。

缺口：收口报告 §2 M0 边界「冻结策略未被 agent 消费（实跑 `expression_template`）」，
即「协议冻结」与「实际搜索」之间还有一条未接的线段。

#### §2.3 控制面与执行面隔离 — 对齐

风控六门执行的唯一入口在 core：`pkg/risk/order_chain.go:1-26`（顺序由 `GateOrderSteps()` 单点给出）。
生产装配点在 `cmd/analysis/main.go:686` `risk.NewOrderChain(chainCfg)`，且启动期会还原持久化冷静期
（`:654-662`）与接管态（`:690-706`）。agent 侧无下单能力，UI 手工单要求 `trader/admin`
（`tellurion-ui/web/src/api/execution.ts:10`、`ManualOrderPanel.vue:73`）。

#### §2.4 语义一致，差异必须归因 — 偏离

白皮书 §2.4 / §5.3 要求 Batch 与 Event 共享同一策略版本，Event 是**权威模拟**。
实际：

- core **没有事件内核**：`tellurion/docs/TASKS.md:1618` 登记 `CORE-V3-M1-EVENT-KERNEL-ABSENT`，
  `:1623` 写「请求 `kernel:"event_kernel"` → 400，错误文本 `registered kernels: [go]`；`pkg/event` 目前只有 K1 骨架，不产绩效指标」。
  `cmd/analysis/champion_evidence.go:330` 也把这条写成「真栈不可达」。
- orchestration 的晋级服务在写 `event_validated` 时强制追加
  `event_kernel=absent（C-3：装配层一致性结论，不宣称事件权威）`（`internal/promotion/service.go:344-348`），
  `internal/research/binding.go:5-14` 同样自述「本仓没有事件引擎」。

差异归因的**契约**是齐的：`tellurion-contracts/dualrun` 五维容差
（`dualrun/tolerance_test.go:23-27`：returns / stability / risk / exposure / fills）。
但「Event 权威模拟」这一层没有实现，因此 §2.4 的「同构」只到装配层。

#### §2.5 确定性基线优先 — 对齐

`tellurion/pkg/model/host.go:31` 与 `pkg/bootstrap/model.go:30` 消费 `contracts/model`；
`Predictor` 恒 `nil` ⇒ 每次推理如实记 `model_unavailable` 并回确定性基线（收口 §3 原话）。
这是「未通过门禁就保持原状」的正确实现，不是缺陷。

#### §2.6 范围经济 — 对齐

在 core / analytics / strategy 三仓搜索未发现把「20% 数据带来 80% 超额」写成收益权重或评分的实现。
Tier 2 能力（GBDT/DL / 生成式 / 路由 / 蒸馏）按设计 §10 明确「未触发不建设」，收口 §5.2 如实登记未触发。

---

### §3 端到端投资研究工作流

白皮书 §3.1 主链与四个不可省略转换。

| 转换 | 实现落点 | 判定 |
|---|---|---|
| 信息 → 信号（PIT / 质量 / 语义） | core `pkg/marketdata`（只读、显式 `market.` 限定）；data 仓 `internal/universe` | 对齐 |
| 信号 → 组合 | `pkg/portfolio/policy`（确定性权重） | **只到测试链** |
| 组合 → 订单意图 | `pkg/portfolio/rebalance`（TargetPortfolio→RebalanceDecision→OrderIntent） | **只到测试链** |
| 订单 → 投资结果 | `pkg/backtest` 撮合 / 结算 / 归因 | 对齐（旧链） |

关键证据：`pkg/portfolio/rebalance` 的生产导入者为 **零**——全仓搜索 `tellurion/pkg/portfolio/rebalance`
只有 `e2e/v3m1/chain_test.go:34`、`pkg/portfolio/rebalance/rebalance_test.go:20`、`golden_test.go:17`。
`pkg/portfolio/policy` 的生产导入者也只有 `rebalance.go:34` 自己。
而回测主链的持仓仍走旧包：`pkg/backtest/tracker/tracker.go:16` import `tellurion/pkg/portfolio`。

护栏自己承认了这个洞：`internal/repoguard/package_wiring_test.go:150-152` 写
「它的外部测试包（`package rebalance_test`）已经 import 它，按本护栏的口径『有导入者』；
生产装配点（e2e 三跳链）落地时它会被真正接线」。
即护栏把**测试包 import** 当成了「有生产导入者」，这与本仓 §8「假护栏比没护栏更糟」的纪律冲突。

**判定：部分对齐（E1 + E4）**。§3 的四个转换中，第 2、3 个只在 e2e 夹具里成立。

---

### §4 核心领域契约

| 契约 | 形状 | 生产消费方 | 判定 |
|---|---|---|---|
| `ResearchSpec` / `ResearchProtocol` | `contracts/research/spec.go`、`protocol.go` | orchestration `internal/research` | 对齐 |
| `UniverseSpec` | `contracts/research/universe.go` | data `internal/universe/spec.go` | 对齐 |
| `LabelSpec` | `contracts/research/label.go` | analytics `internal/analysis/labelspec.go:34` | 对齐 |
| `StrategyDefinition` | `contracts/strategy/strategy.go` | strategy `internal/definition` | 部分（core 不消费） |
| `PortfolioPolicy` | `contracts/portfolio/policy.go` | core `pkg/portfolio/policy` | 只到测试链 |
| `RiskPolicy` 三层 | core `pkg/risk/order_chain.go` + `RiskManager` | 手工单生产；回测用 `RiskManager` | 部分 |
| `EvidenceBundle` | `contracts/evidence/bundle.go` + orchestration `internal/evidencebundle` | orchestration HTTP 读面 | 对齐 |

`EvidenceBundle` 的「不是第二本账」在代码里是硬纪律：
`internal/evidencebundle/bundle.go:11-12` 明确「不物化、不重算，不落表、不写 `run_evidence`」，
只把既有账本实时折成读模型。这一点与白皮书 §4.8 完全一致。

**判定：部分对齐（E1/E3）**。领域对象形状最完整，但「研究输入」与「回测执行」在 core 侧没有交集
（core 全仓无 `contracts/research` 引用），见偏差 V3A-05。

---

### §5 逻辑架构

#### §5.1 / §5.2 组合承重域

白皮书要求在现有骨架上明确增加「策略与组合」承重域，组合构建拥有目标权重、调仓、暴露、风险预算。

现实：`pkg/portfolio/{policy,rebalance}` 存在且实现完整（`policy.go` 29KB、`rebalance.go` 26KB），
但如 §3 所述**没有任何生产导入者**。owner 归属上，ADR-053 D4 已判给 core；
接线却停在 e2e。这意味着 **M1 的「组合承重域」在生产回测里不存在**。

#### §5.3 Batch 与 Event 共享完整策略

- Batch：`pkg/backtest/batch/batch.go:180` `Run` 真实存在，可跑批量任务。
- Event：不存在权威事件内核（见 §2.4）。
- 同版本绑定：orchestration `internal/research/binding.go:5-14` 自述只到「装配层绑定 + 进程内双入口」。

**判定：偏离（E2）**。

#### §5.4 三条真相链

| 真相链 | 实现 | 判定 |
|---|---|---|
| 数据真相 | 快照 / PIT / `content_hash`；core 只读 `market.*` | 对齐 |
| 决策真相 | 运行规格 + `version_hash`（代码身份）+ `risk_rules_hash`；**无 `definition_hash`** | 部分 |
| 执行真相 | 订单 / 成交 / 持仓 / 对账（`pkg/trading`、`pkg/settlement`） | 对齐 |

决策真相的缺口是具体的：`pkg/persistence/types.go:25-40` 的 `RunProvenanceRecord` 有
`DatasetSnapshotHash` / `ArtifactHash` / `VersionHash` / `RiskRulesHash`，**没有 `DefinitionHash`**。
而白皮书 §5.4 写「`StrategyDefinition.definition_hash` 是决策真相的强制输入……任何订单都必须能回溯到
策略版本」。当前 core 的订单只能回溯到**代码版本**（`strategy_source_identity.go:1-28`：`git:<commit>` 或
`exe-sha256:<sha>`），回溯不到策略定义版本。

**判定：偏离（E1）**。

---

### §6 验证、晋级与变更治理

#### §6.1 双重复核 — 对齐

`tellurion-orchestration/internal/promotion/service.go` 的准入把投资 / 技术两条复核链分开，
且 agent 不得自批（`tellurion-contracts/lifecycle/lifecycle.go:34` `agentIdentityPrefix`，
以及 promotion 的 actor 校验）。这与 §6.1「Agent 不能给自己的实现签发独立批准」一致。

#### §6.2 与 5+1 验证的关系 — 对齐

5+1 验证器没有被重建：它们仍在 `tellurion-agent/pkg/ai/validation`（探索 handler 调用
`validation.ValidateCausal`，`cmd/ai/handlers_explore.go:809`）。V3 增加的是「以完整策略为对象」与
「两条证据链」，不是第二套同名框架。

#### §6.3 八级晋级阶梯 — 部分对齐

阶梯契约完整且**只能相邻迁移**：`contracts/promotion/stage.go:82-101` `Next` / `Prev`；
`Rank()` 返回序号，跳级无法表达。

但两级含义与白皮书不符：

- `StageEventValidated` 的注释写「装配层同版本 + 进程内双入口一致」（`stage.go:34`），
  而白皮书 §6.3 写「EventValidated（权威精验完成）」。同一级在两处定义不同。
- `StageForwardPaper` 的准入在 FP spec 控制面未接时 **fail-closed**：
  `internal/promotion/service.go:337-340` 返回 `ErrForwardPaperSpecMissing`，注释写「T7 未施工」。
  **2026-12-08 复核更正**：该错误文本只覆盖「探针为 nil 或查不到相符 spec」；控制面本身已接线
  （`cmd/orchestrationservice/main.go:329-339` 装配 `FPStore`、`:632-635` `WithForwardPaper`）。
  真实缺口是「无生产 FP spec 与比较报告」，见 V3A-09 的更正行。

#### §6.4 变更控制 — 部分对齐

策略 / 模型 / 参数包有身份（strategy `Seal`、core `ParamsHash`、`RiskRulesHash`）；
「未授权变更默认拒绝」在 promotion 与 risk 侧成立。
但「指标口径 / 门序版本」的身份在 core 有（`GateOrderHash`，`cmd/analysis/main.go:711`），
analytics 侧口径版本没有统一入口，属部分。

**判定：部分对齐（E1）**。

---

### §7 AI 的三条路径与共同红线

#### §7.1 预测建模 — 未触发（正确）

契约 `contracts/model` 五形状齐；core `pkg/model` + `pkg/bootstrap/model.go` 已装配；
但 `Predictor` 恒 `nil`，模型分数**不进选股 / 下单热路径**（收口 §3）。
这是 §2.5「增强未通过门禁保持原状」的正确落地。Tier 2（GBDT/DL）按设计 §3 闸门未产出痛点表，未启动。

#### §7.2 生成式信息处理 — 未实现

白皮书 §7.2 要求保存原文、来源、披露与可见时点、抽取版本、置信与 unresolved 项，
并把**知识截止泄漏**单列：无法证明知识截止与评估窗口隔离时，结果只能标为研究参考。

在 12 仓全部 Go 代码中搜索 `knowledge cutoff` / `KnowledgeCutoff` / `知识截止` **零命中**；
搜索「原文 / 披露时点 / 抽取版本」也没有对应的特征制品契约。
即：**这条设计承诺在代码里没有任何落点**。

#### §7.3 Agent 研究自动化 — 对齐

- 「研究协议与试验预算先于搜索」：orchestration research 主账 + trial 计数；
- 「工具权限 / 沙箱 / 审计由宿主执行」：agent AGENTS §2.1 三态鉴权；MCP 不作信任边界；
- 「Agent 不得自批」：`lifecycle.go:34` + promotion actor 校验；
- 「辩论不投票决定交易」：agent 无下单路径。

#### §7.4 动态路由与蒸馏 — 未触发（正确）

设计明确「默认优先离散选包、保持、防抖与确定性回退」「未触发不建设」。代码未实现，符合设计。

**判定：部分对齐（E1/E2/E5）**。

---

### §8 执行、Paper 与真实运营边界

#### §8.1 从目标组合到执行结果

| 步骤 | 实现 | 判定 |
|---|---|---|
| SignalModel → StrategyDefinition | strategy 仓 `Build` / `Seal` | 对齐 |
| StrategyDefinition → TargetPortfolio | core `pkg/portfolio/policy` | 只到测试链 |
| TargetPortfolio → RebalanceDecision → OrderIntent | core `pkg/portfolio/rebalance` | 只到测试链 |
| OrderIntent → 确定性风险裁决 | core `pkg/risk/order_chain.go`（手工单）/ `RiskManager`（回测） | 部分 |
| Order → Fill / Reject | `pkg/trading`、`pkg/execution` | 对齐 |
| Position & Cash Ledger | `pkg/portfolio`（旧包）、`pkg/settlement` | 对齐 |
| Reconciliation / TCA / Attribution | core 指标 + analytics 只读 | 对齐 |

另有一条需要点名的实现细节：`pkg/risk/firewall.go:65` 的 `Firewall` 会构造 `OrderChain`，
但全仓搜索 `risk.NewFirewall` 只有 `e2e/v2/firewall_test.go` 在调用——**生产零调用者**。
真正进生产的只有 `cmd/analysis/main.go:686` 的手工单链。

#### §8.2 Shadow 与 Paper

- 纸面按日循环：`cmd/paperday`（`handlers_paper.go:60` 消费 `contracts/forwardpaper`），
  收口 §9.4 有真栈 200/409 记录（本轮静态审查不重复采信，但代码路径存在）。
- 同日幂等、乱序 409、缺口三态在 `cmd/paperday` 的 handler 与 monitor 中；
- UI 手工单只走 `trader/admin`，`POST /api/execution/orders`

#### §8.3 真钱运营 — 未启动（符合设计）

代码中没有任何自动真钱下单主链；broker 默认 mock，接真实柜台需显式 `BROKER_CHANNEL=live`。
这与 §8.3「真钱是独立阶段」一致，**不是缺陷**。

**判定：部分对齐（E1）**。

---

### §9 监控、归因、再验证与退役

#### §9.1 五维成对 — 部分对齐

契约 `contracts/monitor/monitor.go:1-66`：五维 `returns / exposure / fills / risk / stability`，
每维三态 `present / absent / unavailable`，覆盖率 `complete / incomplete / unavailable`，
且「任一维 `unavailable` 不得写成 complete」。
core 计算侧：`pkg/backtest/actual_vs_expected.go:43`；
渲染侧：analytics。五维是真成对的（不是只展示净值）。

#### §9.2 归因闭环 — 部分对齐

core 指标权威 + analytics 只读参考的边界在代码里成立（`pkg/backtest/metric_authority.go`、
analytics `internal/analysis`）。但「实际 vs 预期成交与 TCA」在真栈只跑过 data_gap 场景
（收口 §9.4：`data_gap_days=2`），跨仓完整归因未联调。

#### §9.3 再验证触发 — 部分对齐

core `pkg/revalidation` + `cmd/paperday` 端点 + `e2e/v3m3/revalidation_e2e_test.go`；
orchestration `internal/revalidation`。触发 kind 八类的三态在 `contracts/lifecycle/trigger.go`。
真栈 `POST /api/paper/revalidation-sources` 有记录（收口 §9.4），但跨仓 HTTP 未验。

#### §9.4 退役是正式状态 — 对齐

`contracts/lifecycle/lifecycle.go:46-63` 八态闭集：`active / watch / reduced / suspended /
revalidating / reactivated / retired / superseded`，`IsTerminal` 区分两个终态；
`transition.go` 定义 18 条合法边；strategy 仓 `internal/lifecycle` 从最新迁移行派生当前态。
与白皮书 §9.4 的状态表逐字一致。

**判定：部分对齐（E1）**。

---

### §10 V3 演进路线与门禁

收口报告 §2 的逐阶段状态与白皮书 §10.1 的阶段表对照：

| 阶段 | 白皮书 §10.1 定义 | 实际交付 | 判定 |
|---|---|---|---|
| M0 协议化研究 | ResearchSpec/Universe/Label/Protocol 与快照接通 | contracts `v0.25.1`；orchestration 主账 + replay + 计数 | done（带边界） |
| M1 完整策略与组合 | StrategyDefinition + 确定性 PortfolioPolicy + Batch/Event 同语义 | contracts `v0.26.x`；core T3–T5 + `e2e/v3m1`；**组合链未进生产** | done（带边界，边界比报告写的更宽） |
| M2 独立晋级与 Paper | 双重复核 + EvidenceBundle + Shadow/Paper | contracts `v0.27.0/v0.28.0`；orchestration 五仓十腿 | 完成（带边界） |
| M3 **模型扩展**（白皮书） | GBDT/DL 或生成式特征 | 实际做的是**双跑 / 监控 / 退役** | **阶段命名错位** |
| M4 **可选 challenger**（白皮书） | 路由 / 校准 / 离散回退 / 蒸馏 | 实际做的是**可选模型宿主 + 基线回退** | **阶段命名错位** |

即：白皮书 §10.1 的 M3 / M4 与实际施工的 M3 / M4 内容对不上。实际 M3 = 双跑/监控/退役，
M4 = 可选模型与 challenger 主干；白皮书却把「模型扩展」放在 M3、「可选 challenger」放在 M4。
这不影响交付质量，但**阶段号与设计文本不可互引**，属于文档层缺口（见 §5.2）。

**判定：对齐（E1）**，但阶段映射需在文档层校正。

---

### §11 从 V2 到 V3 的实质变化

#### §11.1 保留项 — 对齐

决策账本、控制/执行隔离、确定性风控、PIT、快照、provenance、因子 DSL、事件精验（缺权威内核，见 §2.4）、
共享策略内核、制品身份、指标单点权威、证据三态、MCP 只作接口——这些在代码里都能指到。

#### §11.2 升级为一级设计对象 — 部分对齐

ResearchSpec / UniverseSpec / LabelSpec / ResearchProtocol / StrategyDefinition / PortfolioPolicy /
双重复核 / 再验证与退役——**形状全部到位**，但 `StrategyDefinition` 与 `PortfolioPolicy` 在 core 执行侧
没有成为生产输入（V3A-01 / V3A-03）。

#### §11.3 降为候选 — 对齐

未发现把「具体存储 / 语言 / 厂商」写成普遍真理的实现，也未发现 TSFM / Hawkes / System One /
概率融合 / 可微组合优化 / 强化学习执行 / 轨迹蒸馏的落点。这些能力确实「降为候选且未触发」。

#### §11.4 纠正的成功观 — 部分对齐

白皮书 §11.4：平台门禁（可信、复现、安全、可回退）与策略晋级（预注册 OOS、风险约束、独立挑战、人类批准）
两层分开；「策略可以失败，平台必须诚实地证明它失败」。
代码里三态与 fail-closed 都在，但「诚实证明失败」的可验收判据仍缺（同 §1.2）。

**判定：部分对齐（E1）**。

---

### §12 追溯与后续承接

白皮书 §12.1 的 Review 十二环节，逐项可指到章节与仓；但「可指到章节」不等于「可指到实现」。
按本报告证据等级：

| 环节 | 承接章节 | 实现证据等级 |
|---|---|---|
| 投资授权与问题定义 | §1、§3.2、§4.1 | E1（orchestration research） |
| 数据与研究快照 | §3.3、§5.4 | E1 |
| 股票池、标签与期限 | §3.4、§4.2～4.3 | E1（data / analytics） |
| 研究协议 | §2.2、§4.4 | E1 |
| 因子、模型与信号 | §3.5、§7.1～7.2 | E2（模型未通电）/ E5（生成式） |
| 完整策略规格 | §4.5 | E1（strategy）/ E5（core） |
| 组合构建与风险预算 | §4.6～4.7、§5.2 | E4（组合）/ E1（风险） |
| Batch 与 Event | §5.3 | E2（Event 权威缺） |
| 独立验证与晋级 | §4.8、§6 | E1 |
| Shadow、Paper 与发布 | §6.3、§8.2 | E1 |
| 真实执行与运营 | §8.1、§8.3 | E1（paper）/ 未启动（真钱） |
| 监控、归因、再验证与退役 | §9 | E1 |

**判定：部分对齐**。追溯链在文档层闭合，在执行层有三处断点（组合、Event、模型）。

---

## 4. 偏差登记册

> 只登记，不施工。严重度：P0 = 使白皮书核心命题不成立；P1 = 关键承诺只到装配/契约；
> P2 = 局部或文档层。

| ID | 严重度 | 章节 | 偏差 | 实现证据 | 影响 | 建议处置 |
|---|---|---|---|---|---|---|
| **V3A-01** | **P0** | §4.6 / §5.1 / §5.2 / §3.1 | 组合构建链（`policy` → `rebalance` → `OrderIntent`）**没有生产导入者**，只在 `e2e/v3m1` 与自身测试里成立 | `pkg/portfolio/rebalance/rebalance.go:31`；导入者仅 `e2e/v3m1/chain_test.go:34`、`rebalance_test.go:20`、`golden_test.go:17`；`pkg/backtest/tracker/tracker.go:16` 仍用旧 `tellurion/pkg/portfolio` | M1「完整策略与确定性组合」在生产回测里不存在；「信号不是组合」这一转换未落地 | 在回测主链（或新的事件入口）真实注入 `policy`/`rebalance`；同时修 `package_wiring_test.go:150-152` 把测试 import 当生产导入者的口径 |
| **V3A-02** | **P0** | §5.3 / §6.3 / §2.4 | **Event 权威精验缺失**：core 无 `event_kernel`；`event_validated` 只证明「装配层同版本 + 进程内双入口一致」 | `tellurion/docs/TASKS.md:1618-1626`；`cmd/analysis/champion_evidence.go:330`；`orchestration/internal/promotion/service.go:344-348`；`internal/research/binding.go:5-14` | 八级阶梯的 `EventValidated` 语义与白皮书不一致；「Batch 只有淘汰权、Event 是权威」未成立 | 保留当前「诚实缺」口径；若要补，按 ADR-044 K2–K4 独立立项，不得以装配层一致性冒充 |
| **V3A-03** | **P0** | §4.5 / §5.4 / §8.1 | `StrategyDefinition.definition_hash` 未进入 core 决策真相；run 只能回溯到代码版本 | `pkg/persistence/types.go:25-40` 无 `DefinitionHash`；core 全仓无 `contracts/strategy` import；`pkg/backtest/strategy_source_identity.go:1-28` 只给 `git:` / `exe-sha256:` | 「任何订单都必须能回溯到策略版本」在 core 侧不成立；证据包与 run 用两套身份 | 在 `run_provenance` 增列并打通 orchestration→core 的 `definition_hash` 透传（需走 DDL 与契约变更流程） |
| **V3A-04** | P1 | §4.7 / §8.1 | 六门链在生产只覆盖**手工单**；封装它的 `Firewall` 生产零调用者 | `cmd/analysis/main.go:686`；`pkg/risk/firewall.go:65`；`NewFirewall` 仅 `e2e/v2/firewall_test.go` 调用 | 回测 run 的订单路径不过六门链（用 `RiskManager`/cooldown/breaker），与「确定性最终裁决」的一体化有距离 | 明确回测 run 的风险裁决口径，或在文档中写明两路径差异 |
| **V3A-05** | P1 | §3.2 / §3.4 / §4.2-4.4 | 研究输入（`ResearchSpec` / `UniverseSpec` / `LabelSpec` / `Protocol`）不进 core 回测 | core 全仓无 `contracts/research` 引用 | 「研究协议先于结果」在 core 执行层无法自证；只能靠 orchestration 记账 | 至少让 core run 携带 `protocol_hash` / `universe_ref` / `label_ref` 并落 provenance |
| **V3A-06** | P1 | §7.2 | **知识截止泄漏零实现**，生成式特征制品无落点 | 12 仓 Go 代码搜 `knowledge cutoff` / `KnowledgeCutoff` / `知识截止` 零命中 | 一旦引入 LLM 特征，白皮书要求的隔离与标注无从执行 | 在引入生成式特征前先落契约（可标为「未触发」但需登记重开条件） |
| **V3A-07** | P1 | §3.1 / §10 | 跨仓 HTTP 编排链（orchestration→core）**真栈联调未跑**；`Resolver` 已有真实 HTTP 实现但 E2E 未验 | 原判定「research 的回测 runner 仍是 httptest 夹具」**已更正（2026-12-08）**：`research/ownerclient.go:109` 是 `HTTPResolver`，并在 `cmd/orchestrationservice/main.go:536` 装配；`service.go:27` 的注释只描述历史。收口 §5.1 自述跨仓链未跑 | 「一个课题可从假设重放到负结论」的端到端链路**未在真栈验证**（实现存在，证据缺失） | 用隔离栈补 orchestration→core 的真实调用腿（不改实现） — **已验证 2026-12-08**：`tellurion-next` 真栈（core=当前工作树 head）跑通 `TestRealReplayAgainstStack`，见 §9.1 |
| **V3A-08** | P1 | §7.1 / §10 | M4 模型宿主未通电：`Predictor` 恒 `nil`，模型分数不进热路径 | `pkg/model/host.go:31`；`pkg/bootstrap/model.go:30`；收口 §3 | 模型能力实际为「回基线」；承诺的增量未验证 | 保持现状（符合 §2.5），Tier 2 按闸门另立项 |
| **V3A-09** | P1 | §6.3 / §8.2 | **无生产 FP spec 与比较报告**（M2 出口 #3 partial）；FP 控制面**已接线** | 原判定「FP spec 控制面未接入」**已更正（2026-12-08）**：`cmd/orchestrationservice/main.go:329-339` 装配 `FPStore`、`:632-635` `WithForwardPaper`；`promotion/service.go:337-340` 的 409 只在「探针 nil / 查不到相符 spec」时触发 | 八级阶梯第 6 级有控制面但**没有真实 spec 走过**，晋级仍不可复核 | 产出预注册 FP spec + 同窗口比较报告（不改接线） — **四项缺口已闭合 2026-12-09**：真栈已登记真实预注册 spec、strategy 定义聚合、修通 replay→run 证据链接（阶梯真实推进到 `research_ready`）、paperday 进镜像并出五维同窗报告（§9.3）；再往上级需真实分析产物，已登记重开条件 |
| **V3A-10** | P1 | §8（执行纪律） | 接线护栏把「外部测试包 import」计为「有导入者」，掩盖了 V3A-01 | `internal/repoguard/package_wiring_test.go:150-152` | 假绿：`pkg/portfolio/rebalance` 看起来「已接线」，实际只有测试 | 护栏改为只认非 `_test.go` 导入者；这是本次审查最该先修的治理项 |
| **V3A-11** | P2 | §9.2 | TCA / 实际 vs 预期成交只在 data_gap 场景验过 | 收口 §9.4；`pkg/backtest/actual_vs_expected.go:43` | 归因闭环的「成交与成本」维度证据薄 | 补同窗口、同成本的对照 run |
| **V3A-12** | P2 | §8.2 | UI 只有纸面手工单与风控链展示，无晋级 / 证据 / 五维面 | `tellurion-ui/web/src/api/execution.ts:132-154`；`ManualOrderPanel.vue:73` | 人类批准环节缺可用界面，只能走 API | 按需补只读面，不阻塞后端 |
| **V3A-13** | P2 | §7.4 / §10 | Tier 2 / 路由 / 蒸馏未触发 | 全仓无落点 | 符合设计「未触发不建设」 | 登记重开条件即可 |
| **V3A-14** | P2 | §1.2 / §11.4 | 「负结论可验收」无独立判据 | 收口 §2 M0「`passed` 无真实触发」 | 平台成功定义的第一条缺可执行判据 | 为一个研究课题产出「负结论」的完整证据包并归档 — **已归档 2026-12-08**：真栈产出 `failed/overall_pass_false` 完整证据包，见 §9.2 与 [证据 JSON](evidence/v3a14-negative-conclusion.json) |

### 4.1 P0 反向核验（确认不是假接线）

- **V3A-01**：反向核验方式 = 枚举 `tellurion/pkg/portfolio/rebalance` 的全部 import 命中（3 条，全部是测试/e2e），
  并确认 `pkg/backtest` 不 import 它。结论成立。**不是**「没搜到」，是「搜到了且都带 `_test` / `e2e`」。
- **V3A-02**：反向核验方式 = 读 `TASKS.md` 的登记单、promotion 写入路径的 reason 拼接、
  `champion_evidence.go` 的实时探测说明。三处互相印证，结论成立。
- **V3A-03**：反向核验方式 = 读 `RunProvenanceRecord` 全字段（14 列无 `DefinitionHash`），
  并搜索 core 对 `contracts/strategy` 的 import（零命中）。结论成立。

---

## 5. 设计自洽性检查

> 本节只登记「原文之间」的矛盾，不把实现决策塞进来。

### 5.1 §6.3 的 `EventValidated` 与实现口径

- 白皮书 §6.3：「`EventValidated`（权威精验完成）」；
- 契约注释：`contracts/promotion/stage.go:34`「装配层同版本 + 进程内双入口一致」；
- 晋级服务：`promotion/service.go:344-348` 强制写 `event_kernel=absent`。

三处对同一级给出三种强度。属**设计缺口**：白皮书未说明「权威」在无事件内核期间的替代口径。

### 5.2 §10.1 的阶段命名与实际 M3 / M4 错位

- 白皮书 §10.1：M3 = 模型扩展（GBDT/DL 或生成式）；M4 = 可选 challenger（路由 / 校准 / 蒸馏）；
- 实际：M3 = 双跑 / 监控 / 退役；M4 = 可选模型宿主与 challenger 主干。

阶段号在文档与代码之间不可互引。属**设计缺口**（文档层）。

### 5.3 §5.2 组合构建 owner 未指定

白皮书 §5.2 只写「新增领域职责不意味着新增仓库，归属由现有 owner、依赖方向与必要 ADR 决定」；
ADR-053 D4 判给 core；core 代码在但未接线。
这不是原文矛盾，而是**设计把「owner」与「接线」分开处理**留下的空档，实现侧因此可以「合法地」停在 e2e。

### 5.4 §4.8 `EvidenceBundle` 字段与实现范围

白皮书 §4.8 的字段含 `reviewer_identities / challenges / decisions`；
实现的 bundle 是 7 类证据聚合读模型，复核结论在 promotion 迁移账本
（`promotion/service.go:351-361` 的 `EvidenceID` / `EvidenceRefs`）。
两者不矛盾（一个是引用，一个是被引用），但白皮书未说明「复核结论留在迁移账本」，
读者容易误以为 bundle 自带复核正文。

---

## 6. 诚实边界（本轮未验证）

以下各项**未验证**，不得据本报告推断为通过：

1. **未运行任何测试 / 未启真栈 / 未打 HTTP 端点**。所有「生产接线」判断来自静态 import 与调用点，
   不代表运行时真的通。
2. **未核 `tellurion-data` 的 PIT 实现细节**：只确认 `UniverseSpec` 的存储与解析入口存在，
   未验证「当时可见信息」的逐日语义。
3. **未核 `tellurion-analytics` 归因 / 增量算法的正确性**：只确认 owner 边界（不复制 core 口径）。
4. **未核 `tellurion-ui` 全量页面**：只抽查 `execution` 相关 API 与手工单组件。
5. **未核 `tellurion-risk` / `tellurion-kit` / `tellurion-broker` 的 V3 专属落点**：
   三仓在 V3 白皮书中没有新增设计对象，只确认了它们在链路上的位置。
6. **未核 `tellurion-agent` 的 5+1 验证器实现质量**：只确认复用关系（§6.2）与不得自批（§7.3）。
7. **未核跨仓 HTTP 编排链**：收口 §9.7 自述未跑，本报告沿用「未验」。
8. **未核 M2 FP 比较报告**：收口 §5 判 partial，本报告不重新评估。

---

## 7. 复现指引

每条判定对应的最小静态核查命令（在 Windows PowerShell / Git Bash 下均可）：

```bash
# V3A-01：组合链是否有生产导入者
rg -n "tellurion/pkg/portfolio/rebalance" tellurion --glob '*.go'
rg -n "tellurion/pkg/portfolio\"" tellurion --glob '*.go'
#   期望：rebalance 的命中全部带 _test.go / e2e

# V3A-03：core 是否消费 StrategyDefinition
rg -n "contracts/strategy" tellurion --glob '*.go'
rg -n "DefinitionHash" tellurion/pkg/persistence
#   期望：前者零命中；后者零命中

# V3A-02：事件内核是否缺失
rg -n "event_kernel" tellurion/docs/TASKS.md
rg -n "event_kernel=absent" tellurion-orchestration/internal/promotion

# V3A-04：六门链的装配点
rg -n "NewOrderChain" tellurion --glob '*.go'
rg -n "NewFirewall" tellurion --glob '*.go'
#   期望：NewOrderChain 生产 1 处（cmd/analysis/main.go）；NewFirewall 仅测试

# V3A-06：知识截止是否有实现
rg -ni "knowledge.?cutoff|知识截止" . --glob '*.go'
#   期望：零命中

# V3A-10：护栏口径
sed -n '140,155p' tellurion/internal/repoguard/package_wiring_test.go

# §4.8：证据包是否为第二本账
sed -n '1,30p' tellurion-orchestration/internal/evidencebundle/bundle.go

# §6.3：八级阶梯
sed -n '26,101p' tellurion-contracts/promotion/stage.go

# §9.4：八态退役
sed -n '40,90p' tellurion-contracts/lifecycle/lifecycle.go

# §9.1：五维监控
sed -n '1,66p' tellurion-contracts/monitor/monitor.go
```

---

## 8. 结论

**总体判断：设计承接完整，执行接线有三处断裂。**

- **做得好的**：契约层（12 个包）几乎逐条对应白皮书 §4；证据三态与「不建第二本账」在代码里是硬纪律；
  风险六门、八态退役、五维监控、八级阶梯都是真实形状且有生产服务；「未触发不建设」「回基线」
  这类范围纪律执行得比多数工程更严格；已知缺口（事件内核、模型未通电、Tier 2）**都被如实登记**，
  没有伪装成通过。

- **最该处理的三条（P0）**：
  1. **V3A-01 组合链未进生产**——这是 M1 的核心承诺，也是「信号不是组合」这一转换的全部意义；
  2. **V3A-03 决策真缺少 `definition_hash`**——「任何订单可回溯到策略版本」目前只回溯到代码版本；
  3. **V3A-02 Event 权威缺失**——这一条已被官方登记为待办，但白皮书 §6.3 的措辞尚未同步降级。

- **最该先修的治理项（P1）**：**V3A-10**——护栏把测试包 import 当成生产导入者，
  这让 V3A-01 在任何自动化判据上都不存在。先修护栏口径，再谈接线。

- **文档层需要一次校正**：§10.1 的 M3 / M4 命名与实际交付错位（§5.2），
  以及 §6.3 `EventValidated` 的强度措辞（§5.1）。这两条不涉及代码，但会让后续派工继续引用错的那份。

> 本报告只做审计，不构成施工授权。偏差的处置顺序由实验室主任裁决；
> 每条偏差的重开条件与验收标准应按 core `AGENTS.md` §8.5 的 task 六字段另行成单。

---

## 9. 修复与验证记录（2026-12-08 之后）

> 本节记录报告出具后**运行期验证**的结果，用来关闭「未验证」类缺口。与 §6「诚实边界」互补：
> §6 写明静态审计未覆盖什么；本节给出后续真栈取证。报告正文（§2–§8）保留出具时判定，不改写。

### 9.1 V3A-07 · 跨仓 HTTP 编排链真栈联调（已验证）

- **环境**：`tellurion-next` 隔离全栈（`docker compose -p tellurion-next`），core = 当前工作树构建的
  `tellurion-core:head`；orchestration 显式装配 `DATA_URL` / `ANALYTICS_URL` / `CORE_BACKTEST_URL`，
  worker（`cmd/worker`）已注册为 `active`。
- **夹具**：`market.universe_specs`（`c3-replay-50-real`）与 `analysis.label_specs`（`label-momentum-v1`）
  由 `c3` 库复制到 `next` 库；data `POST /internal/research/universes/.../resolve` 返回
  `status=ok / unavailable=0 / 33 symbols / pit_assertion=not_asserted`。
- **命令**：`cd tellurion-orchestration; $env:C3_REAL_ORCHESTRATION_URL='http://127.0.0.1:8088';
  go test ./internal/researche2e -run TestRealReplayAgainstStack -count=1 -v`
- **结果**：`PASS (355.59s)` —— 登记 spec → 登记协议（冻结）→ replay（`created=true`）→ 父作业
  `walkforward` 3 折全结算（`oos_status=locked / oos_valid=true`）→ 无入参生产端点产出 OOS 证据 →
  三态结论 → 重试（attempt=2、父作业复用同一 `parent_job_id`）。这条腿真的打了 data / analytics /
  core / orchestration 四个服务，不是 httptest 夹具。

### 9.2 V3A-14 · 负结论可验收（已归档）

- 同一趟真栈运行产出一个**合法负结论**：`failed / overall_pass_false`
  （`overall_pass=false` 来自 core 逐窗 metrics，不是环境故障）。
- 归档文件：[`evidence/v3a14-negative-conclusion.json`](evidence/v3a14-negative-conclusion.json)，
  含 研究课题 / 冻结协议 / 两次 attempt / 父作业 plan_hash / OOS 证据 payload_hash / 结论 report_hash
  的完整追溯链，供栈销毁后复核。
- 判据口径：`passed` / `failed` / `inconclusive` 都是合法结论（设计 §6.1 / ADR-052）；只有
  `environment_failed` / `uncovered` 表示环境或未执行。本证据证明「平台成功 ≠ 策略成功」的第一条
  （负结论可验收）可由真栈产出并留痕。

### 9.3 V3A-09 · 预注册 FP spec（2026-12-09 四项缺口已闭合，晋级「可复核」）

- **已做（2026-12-08）**：在 `tellurion-next` 真栈用 `POST /api/forward-paper/specs` 登记一份**真实**预注册 spec
  （`201 created`，`state=registered`），字段全部指向真栈真实坐标：`definition_hash` = strategy 服务
  `momentum` 的真实 `active_version_hash`；`baseline_ref` = 一条真实 `completed` run；
  `protocol_ref` / `universe_ref` = V3A-14 冻结协议与已解析票池；前向窗口 `2026-12-02..2027-06-30`
  （起点晚于行情上界 `2026-12-01`）。归档：[`evidence/v3a09-forward-paper-spec.json`](evidence/v3a09-forward-paper-spec.json)。
- **已闭合（2026-12-09）**：
  1. **`STRATEGY_SERVICE_URL`**：`docker-compose.yml` 的 orchestration 段补 `STRATEGY_SERVICE_URL: http://strategy:8090`
     （缺省空 = reader 不装配、bundle 如实 `definition_reader_unwired`）；重建 orchestration 后实测
     orchestration→`strategy:8090` 定义读面 `HTTP 200`。
  2. **`strategy_definition_aggregates`**：经 strategy 真实登记路径 `POST /api/strategies/momentum/definitions`
     登记 1 行（`201`），`definition_hash=863dc11b…`，`protocol_ref` / `universe_ref` / `label_ref` 全指向 V3A-14
     真栈坐标，`version_hash=7d002222…`（momentum builtin）。
  3. **replay→run 证据链接**：按设计（v3-0-m0 §4.1「`run_id` 可空，为空时用 `parent_job_id` + 父作业子 run 汇总
     定位，不伪造 run 身份」）在 `research.EvidenceRuns` 落实现，`evidencebundle.Build` 与 `promotion.ledgerRows`
     两处读面共用；新 trial（`definition_hash=863dc11b…`、`parent_job_id=16117545…`、`run_id` 空）落账后，
     bundle 的 `oos_conclusion` 由 `unavailable` 变 **`present`**（取自子 run `a1f7532…`），`strategy_identity` /
     `trial_counts` 亦 `present`。归档：[`evidence/v3a09-evidence-bundle.json`](evidence/v3a09-evidence-bundle.json)。
     两条新用例 + 破坏验证（在 `%TEMP%` 独立 worktree 里把 Children 置 nil ⇒ 两条用例各自变红，还原后绿）。
     晋级阶梯真实推进 `draft → research_ready`（`201 created`）；再试 `→event_validated` 返回
     `409 missing_evidence` 且点名 **`bundle 条目 absent`**（而非修复前的 `unavailable`），证明两级读面
     口径已统一。归档：[`evidence/v3a09-promotion-ladder.json`](evidence/v3a09-promotion-ladder.json)。
     > 修复过程中暴露并补掉的第二点：`promotion.ApplyTransition` 内部组装 bundle 时漏传 `Children`，
     > 导致「ledger 读到子 run、bundle 仍判 unavailable」两处口径分叉（真栈 409 原文即此症状）；
     > 已补 `evidencebundle.Deps.Children: s.children`，并加 `TestTransitionBundleUsesParentChildren` 钉住。
  4. **paperday 进镜像 + 同窗口报告**：`Dockerfile.service` 增建 `./cmd/paperday`；compose `full` profile 增
     `paperday` 服务（`8092`，避开 ai-service 的 8086）；`CORE_PAPER_URL=http://paperday:8092`。真跑 91 个交易日
     （`2026-07-03..2026-12-01`，baseline `61774cab…` 期末 `2026-07-02`）→ 权益落 `quant.paper_equity`；
     `POST /api/paper/actual-vs-expected` 出五维同窗报告（`coverage=complete`，`unresolved=[]`）：
     exposure `within`（28=28），fills `0 vs 163`（v1 buy-and-hold 无调仓，事实性差异），returns `1.352 vs 0.962`、
     risk `0.030 vs 0.053`、stability `28 vs 0` 均 `exceeded`（两侧周期口径按设计不同）。
     归档：[`evidence/v3a09-actual-vs-expected.json`](evidence/v3a09-actual-vs-expected.json)。
- **仍如实登记（未伪造）；四类证据的可行性已逐条判定（2026-12-09）**：
  - **`batch_event_diff` —— 硬阻塞**：本质是 batch 结果 vs **event-kernel** 结果的差异归因，需要一条真实的
    `kernel:"event_kernel"` run；该 kernel 在 K3 权威开关授权前对任何入口返回 400（ADR-044 D6「不许双权威」）。
    没有真实 event run 就没有可归因的差异，不能造。**重开：K3 授权并注册 event_kernel 之后。**
  - **`shadow_comparison` —— 非硬阻塞，缺两条接线 + 一次真实影子 run**：analytics 的
    `ShadowDeltaReport.BuildComparisonEvidence` 已就绪但**没有 HTTP 路由**；且 `POST /api/runs/jobs/{id}/shadow-comparison`
    的 `AssertReportDefinition` 只按 `trial.run_id` 匹配。故要做需：(a) 加一条 analytics 影子比较端点（或 orchestration
    in-process 调用）；(b) `POST /api/runs/shadow` 跑出真实影子 run；(c) 把该 run 绑成某 trial 的 `run_id`（当前无
    「绑定已有 run 到 trial」的对外接口，亦属可补接线）；(d) 入账。
  - **`investment_validation` / `technical_validation` —— 报告可产，但受真实产物 / 人审 / K3 三重约束**：analytics
    端点 `POST /api/analysis/investment-validation|technical-validation` 已接线；但 (i) 每条 present item 需真实
    `ref`+64hex `hash`（部分产物尚无，如 `multiple_testing`、`return_concentration`）；(ii) technical 链的
    `batch_event_diff_explained` 依赖 batch_event_diff ⇒ 受 K3 阻塞；(iii) 晋级 `independently_challenged` 另需
    investment / technical 两位**人类** reviewer 的 `approved` 声明（C-4：agent 不得签）⇒ 属人审步骤，非环境缺口。
  - **预注册 spec 身份 —— 已闭合**：已登记修正 spec `paper_id=v3a09-momentum-fp-v1-h`、`definition_hash=863dc11b…`
    （`201 created`，`state=registered`，`spec_hash=53bcddcb…`，由服务端复算）。注意这只满足 `→forward_paper` 的
    **FP 准入**一项；到达该级仍需先过 `event_validated` / `independently_challenged` / `shadow`。
  - 报告窗口 `2026-07-03..2026-12-01` 是数据可覆盖的**样本外回填验证**（行情上界 `2026-12-01`）；预注册的
    活窗口 `2026-12-02..` 尚无行情，属真正前瞻、等待数据。
- **重开条件（按可做性分层）**：
  - 近期可做（无硬阻塞）：补「绑定已有 run→trial.run_id」接口 → `POST /api/runs/shadow` 跑影子 run → 加 analytics
    影子比较端点产出 `shadow_comparison`；备齐 investment 5 项真实产物并出 `investment_validation` 报告。
  - 硬阻塞（须 K3 后）：`batch_event_diff`；technical 链的 `batch_event_diff_explained`。
  - 人审：`independently_challenged` 的 investment / technical `approved` 声明由两位不同人类 reviewer 签署。

### 9.4 仍未验证（沿用 §6）

- §6 其余各项（PIT 逐日语义 / analytics 归因正确性 / UI 全量 / agent 验证器质量）本轮未复核。
