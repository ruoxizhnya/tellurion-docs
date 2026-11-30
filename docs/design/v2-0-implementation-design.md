---
status: draft
type: design
last-verified: 2026-12-01
verified-by: 2026-12-01 由高层设计 V-01~V-44 的 V-xx.Pn 逐条展开；未改业务代码
---

# Tellurion V2.0 实现设计（I-V01.P1 ~ I-V44.P6）

> **上游**：[高层设计](v2-0-high-level-design.md) 的 `V-xx.Pn`；[Vision 清单](v2-0-vision-register.md) 的 `V-xx`。
>
> **规则**：每个 `V-xx.Pn` 对应一个 `I-Vxx.Pn`，不合并、不遗漏。标记 `[新建]` / `[改造]` / `[复用]` 表示实现处置。
>
> **证据**：文中的测试路径与命令是实现完成后必须真实存在并运行的验收项；报告落在各仓 `reports/`，不得用「代码看起来对」替代实跑。

## 0. 实现总纲

### 0.1 仓与包映射

| 简称 | 仓 | 主要实现域 |
|---|---|---|
| core | `tellurion` | 决策账本、策略内核、回测、表达式、风控、执行、存储、champion、repoguard |
| contracts | `tellurion-contracts` | 跨仓纯形状：domain、run、engine、risk、broker、dataprotocol |
| kit | `tellurion-kit` | 公共库：auth、authz、clock、db、httpserver、sandbox、statistics |
| data | `tellurion-data` | 采集、归一、Schema、PIT、快照、文件湖、宽表、合约主数据 |
| agent | `tellurion-agent` | AI loop、5+1 验证、drift、MCP、Skill、辩论、经验库 |
| analytics | `tellurion-analytics` | 指标参考、归因、敏感性、MC、Hawkes/HMM 研究、TCA、TSFM |
| risk | `tellurion-risk` | 规则、快照、裁剪、熔断、冷静期、换手预算 |
| strategy | `tellurion-strategy` | 定义、版本、制品、promote、冻结、回滚 |
| orch | `tellurion-orchestration` | 队列、租约、父作业、重放、证据、调度 |
| broker | `tellurion-broker` | 网关、Mock/柜台、订单/成交/持仓账本、对账 |
| ui | `tellurion-ui` | 证据、未评估、环境失败、V1/challenger 对照与回退态 |
| docs | `tellurion-docs` | 设计、ADR/ODR、追溯检查、索引 |

### 0.2 证据与命令规范

- **单测**：`go test ./<pkg> -run <TestName> -v`；仓级全绿：`go build ./... && go vet ./... && go test ./...`。
- **跨仓 e2e**：在 core 仓 `go test ./e2e/v2 -run <TestName> -v`（需隔离栈；缺环境时按「未覆盖」记录，不得写通过）。
- **前端**：`cd web && npm run test:unit -- <pattern>`；构建 `npm run build`。
- **文档**：`python tools/check_doc_links.py`、`python tools/check_doc_counts.py`，新增 `python tools/check_design_trace.py`。
- **破坏验证**：每个新增守卫至少一次「改坏必红、逐字节还原后必绿」，记录到 `reports/`。

### 0.3 14 项恢复项的差距与处置

> 与 [高层设计 §0.6](v2-0-high-level-design.md#06-对旧目标收窄改判项的逐条裁决) 一一对应。现状事实取自 as-built（2026-11-30）与对账报告。

| # | V-ID | 旧目标口径 | 现状（as-built） | 差距 | 处置 | 首个可验收切片 |
|---|---|---|---|---|---|---|
| 1 | V-03 | 信号层同构、撮合层硬隔离 | `pkg/strategy` 与 `pkg/trading` 共享信号层；`internal/repoguard/backtest_live_isolation_test.go` 禁止 backtest import trading；无共享内核 | 策略逻辑仍可能分叉，撮合差异未适配器化 | **改造 core**：新建 `pkg/strategy/kernel`，backtest/trading 共同注入；护栏改为「内核唯一」 | `kernel` 接口 + 双适配器 parity 事件序测试 |
| 2 | V-04 / V-21 | 不引入 Parquet/TimescaleDB，列为非目标 | data 仅 25 张 PG 表；导出是服务端流式 JSON/CSV；无 arrow/parquet/timescale 依赖 | 无列式文件湖、无 hypertable、无两态身份 | **新建 data** `internal/lake`、`internal/timescale`；**改造** `internal/serving` 导出与身份 | 快照 → Parquet manifest + 内容 hash 稳定 |
| 3 | V-07 | 盘中/逐笔为 non-goal，Hawkes 不设计 | 只有日频/分钟 bar；无逐笔/盘口；`market_activity` 是聚合 | 无微结构数据与自激励估计 | **新建 data** tick 声明与表；**新建 kit** Hawkes 估计器；**改造** core regime 消费 | 单日单标的 tick 样本 + 分支比参数恢复 |
| 4 | V-13 / V-19 | 编译期种子是执行真相，登记不驱动计算 | `contracts/domain/factor.go` 编译期名册；`pkg/backtest/factor_derive.go` 编译期种子；`public.factor_definitions` 仅为治理投影 | 新增因子=跨仓代码改动；登记不生效 | **改造 contracts** 增加 `FactorDefinition`；**改造 core** `pkg/expression` 从定义编译；**改造** data/serving 因子目录 | 数据定义因子在回测中生效，零代码改动 |
| 5 | V-16b | 新资产类别为 non-goal | `market.*` 25 表只有标的 + 日频 OHLCV；无合约/期限/条款 | 数据模型装不下期权/可转债/期货 | **新建 data** `internal/schema/contract.go` 与 `market.contract_*`；**新建** connectors；**改造** core marketdata | 期权合约主数据 + IV 快照可回测 |
| 6 | V-17 / V-37 | 归入真钱工程，不提前做 | broker 订单/成交/持仓在 Mock 内存；唯一表 `broker.order_acks`；无 TCA | 无可审计对象，滑点无法分解 | **新建 broker** `internal/ledger`；**改造** `internal/gateway` 写账本；**新建 analytics** `tca.go` | paper 订单全生命周期落库 + 滑点分解 |
| 7 | V-32 | 因数据缺失降为不可达 | 无 USD/CNH、US10Y、A50 表；risk 仅 4 类规则 | 数据与规则都缺 | **新建 data** 海外/汇率 connector；**新建 risk** `overnight.go`；**改造** core 全局预算 | 三类指标 PIT + 盘前风险快照 |
| 8 | V-35 | 动态路由触发时才做 | 无冷静期/换手预算；risk 仅 4 类规则 | 无状态机与预算计量 | **新建 risk** `cooldown.go`、`turnover_budget.go`；**改造** core risk 与执行面延后队列 | 参数重构间隔 + 超预算延后 |
| 9 | V-40 | SKILL.md 不作为运行时能力 | 12 仓无产品化 SKILL.md；现有 skill 是开发侧工具 | 无声明式契约与锁定参数 | **新建 agent** `pkg/ai/skill`；**改造** core 回测接口暴露锁定参数 | `run-backtest` 契约 + 覆盖锁定参数必败 |
| 10 | V-41 | 多 Agent 投票/arbitrator 为 non-goal | 5+1 验证器与 drift 已实装；无辩论与经验库 | 无逻辑审查与 RAG | **新建 agent** `pkg/ai/debate`、`pkg/ai/memory`；接入 loop 前置门 | 辩论记录 + 无逻辑假设拒绝 |
| 11 | V-42 | 只允许离散选包，不默认概率融合 | 无路由层；旧目标判「不起草」 | 无状态编码、校准、融合 | **新建 core** `pkg/router`；**改造** risk 后处理；需 ADR Accepted | 离线校准报告 + 失败回退默认包 |
| 12 | V-15 | TSFM 为显式 non-goal | analytics 只有 MC/敏感性/归因；无 TSFM | 无适配器与评测 | **新建 analytics** `internal/analysis/tsfm` | 分位数/尾部对比 GARCH 基线 |
| 13 | V-43 / V-44 | V1 不要求文件湖/宽表，五要素被削减 | `internal/champion` 明写 `status: unfrozen`；无 Parquet/Timescale；V1 未冻结 | 五要素缺二 + 冻结动作未执行 | **改造 core** `internal/champion`；**改造 strategy** `internal/asset/promotions.go`；依赖 V-04/V-21 | V1 身份冻结 + 五要素验收报告 |
| 14 | V-18 | 固定 struct 替代动态容器 | `domain.OHLCV`/`BacktestResponse` 固定结构；无 FeatureMap | 新增因子/数据源需改结构体 | **改造 contracts** `domain/market`；**新建** `domain/feature.go`；**改造** core marketdata | FeatureKey/FeatureMap + 适配器契约测试 |

### 0.4 施工波次（依赖顺序）

1. **W0 地基**：V-10 状态模型、V-28 契约、V-18/19 FeatureMap、V-02 权限边界、V-23/30 PIT。
2. **W1 数据**：V-04/21 双轨、V-05 目录、V-16 数据宽度、V-31/32 治理与隔夜数据。
3. **W2 特征与精验**：V-09 DSL、V-11 海选、V-12 事件引擎、V-22 撮合、V-20 归一化隔离。
4. **W3 验证与转正**：V-24~27 验证工具箱、V-13 转正、V-06~08 过程模型、V-14/15 压力与 TSFM。
5. **W4 风控与执行**：V-33~38、V-17 账本、V-03 同构、V-01 决策账本。
6. **W5 治理与演进**：V-39~44（MCP/Skill/辩论/路由/阶段门禁）。
7. **W6 前端与证据**：ui 对照/回退/未评估展示，贯穿各波。

每波结束必须：本仓 `go build/vet/test` 全绿 + 至少一条破坏验证 + 更新证据路径；跨仓任务按仓单独 commit。

## 1. 逐条实现设计

### V-01 · 决策中心化

**实现策略**：在 core 新建决策域，order 必须外键引用 decision；决策质量报告由 core + analytics 产出。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V01.P1 | `[新建] core:pkg/decision/model.go` · `DecisionRecord`、`InfoSetHash` | 缺 `info_set_hash` 拒绝落账 | `pkg/decision/model_test.go`；`go test ./pkg/decision -run TestDecisionRecord -v` |
| I-V01.P2 | `[新建] core:pkg/decision/ledger.go` + `pkg/storage` DDL `quant.decision_ledger` · 追加写接口 | 写失败→拒绝订单并告警 | `pkg/decision/ledger_test.go`；`go test ./pkg/decision -run TestLedgerAppendOnly -v` |
| I-V01.P3 | `[改造] core:pkg/backtest` 指标口径 + `[新建] analytics:internal/analysis/pbo.go` · `DSR/PBO/WFA` 报告 | 样本不足→标记「未评估」 | `analytics/internal/analysis/pbo_test.go`；`go test ./internal/analysis -run TestPBO -v` |
| I-V01.P4 | `[新建] core:pkg/decision/report.go` · `DecisionQualityReport` | 缺类型→未分类，不省略 | `pkg/decision/report_test.go`；`go test ./pkg/decision -run TestDecisionQuality -v` |
| I-V01.P5 | `[改造] core:pkg/decision` + `analytics:internal/analysis/attribution.go` · 决策-亏损归因关联 | 归因缺数据→标记不可判定 | `pkg/decision/review_test.go`；`go test ./pkg/decision -run TestDecisionReview -v` |

**恢复项**：否。**依赖**：V-17 账本、V-37 TCA。

### V-02 · 控制面与执行面隔离

**实现策略**：core 鉴权从角色制升级为能力令牌；执行面自治；依赖方向用 repoguard 守住。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V02.P1 | `[改造] core:cmd/analysis/route_policy.go`、`kit/auth`、`kit/authz` · `CapabilityToken` | 无能力→401/403；拒绝审计 | `cmd/analysis/route_policy_test.go`；`go test ./cmd/analysis -run TestCapability -v` |
| I-V02.P2 | `[新建] contracts:domain/intent.go` + `core:pkg/decision/intent.go` · `IntentEnvelope` | 非法 intent→拒绝；不生成订单 | `contracts/domain/intent_test.go`；`go test ./domain -run TestIntentEnvelope -v` |
| I-V02.P3 | `[改造] core:pkg/trading` + `pkg/risk` · 本地规则缓存、自治降仓 | 控制面不可用→默认不新增风险 | `e2e/v2/execution_autonomy_test.go`；`go test ./e2e/v2 -run TestExecutionAutonomy -v` |
| I-V02.P4 | `[新建] core:internal/repoguard/execution_plane_imports_test.go` | 违规 import→测试红 | `go test ./internal/repoguard -run TestExecutionPlaneImports -v` |
| I-V02.P5 | `[新建] core:pkg/decision/audit.go` · `CrossPlaneAuditEvent` | 审计写失败→阻断跨面调用 | `pkg/decision/audit_test.go`；`go test ./pkg/decision -run TestCrossPlaneAudit -v` |
| I-V02.P6 | `[改造] agent:pkg/ai/tools/sideeffect.go` + core 校验 · 禁止代码/SQL/订单指令 | 检测到可执行载荷→拒绝 | `agent/pkg/ai/tools/sideeffect_test.go`；`go test ./pkg/ai/tools -run TestNoExecutablePayload -v` |

**恢复项**：V-02 属强化，不是 14 项之一。**依赖**：V-01。

### V-03 · 代码同构

**实现策略**：把策略逻辑抽成纯内核，回测/paper/实盘只换适配器；用事件序 parity 测试证明。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V03.P1 | `[新建] core:pkg/strategy/kernel` · `StrategyKernel`、`KernelState` | 内核出现 I/O/时钟→编译或测试失败 | `pkg/strategy/kernel/kernel_test.go`；`go test ./pkg/strategy/kernel -v` |
| I-V03.P2 | `[改造] core:pkg/backtest`、`pkg/trading` · `Clock`、`MarketFeed`、`ExecutionAdapter` | 适配器缺失→启动失败 | `pkg/strategy/kernel/adapter_test.go`；`go test ./pkg/strategy/kernel -run TestAdapters -v` |
| I-V03.P3 | `[改造] strategy:internal/asset` + `core:pkg/strategy/loader` · `StrategyArtifact` hash | hash 不一致→拒绝加载 | `internal/asset/artifact_hash_test.go`；`go test ./internal/asset -run TestArtifactHash -v` |
| I-V03.P4 | `[新建] core:e2e/v2/parity_test.go` · 录制事件流重放 | 意图序列不一致→失败并打印差异 | `go test ./e2e/v2 -run TestStrategyParity -v` |
| I-V03.P5 | `[新建] core:e2e/v2/mutation_parity_test.go` | 只红一边→判定分叉 | `go test ./e2e/v2 -run TestMutationParity -v` |

**恢复项**：是（#1）。**依赖**：V-28 契约、V-10 状态模型。

### V-04 · 存储隔离与零 DDL 迭代

**实现策略**：data 新建文件湖与 Timescale 层；身份与 PIT 复用现有快照体系；因子定义改为数据。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V04.P1 | `[新建] data:internal/lake` · `SnapshotManifest`、`ParquetWriter/Reader` | Schema 不匹配→拒绝写入 | `internal/lake/writer_test.go`；`go test ./internal/lake -run TestParquetRoundTrip -v` |
| I-V04.P2 | `[新建] data:internal/timescale` + `migrations/` · hypertable DDL | 扩展缺失→启动失败并给出修复命令 | `internal/timescale/ddl_test.go`；`go test ./internal/timescale -v` |
| I-V04.P3 | `[改造] contracts:domain/factor.go` + `core:pkg/expression` · `FactorDefinition` | 未注册因子→拒绝求值 | `domain/factor_expr_test.go`；`go test ./domain -run TestFactorDefinition -v` |
| I-V04.P4 | `[改造] data:internal/serving/version.go`、`dataset.go` · `DatasetIdentity` | 身份缺失→禁止转正 | `internal/serving/version_test.go`；`go test ./internal/serving -run TestDatasetIdentity -v` |
| I-V04.P5 | `[改造] data:internal/serving/export.go`、`internal/schema` · 导出/转正路径 | 转正失败→回滚并告警 | `internal/serving/export_test.go`；`go test ./internal/serving -run TestExportParquet -v` |
| I-V04.P6 | `[新建] data:internal/lake/lifecycle.go` · 保留/压缩/归档 | 归档失败→保留原分区并告警 | `internal/lake/lifecycle_test.go`；`go test ./internal/lake -run TestLifecycle -v` |

**恢复项**：是（#2）。**依赖**：V-21、V-05。

### V-05 · 二八数据法则

**实现策略**：data 建数据目录与质量门；analytics 做边际贡献；按批次接入，不一次铺开。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V05.P1 | `[新建] data:internal/catalog` · `DataCatalogEntry` | 未登记数据→拒绝入特征 | `internal/catalog/catalog_test.go`；`go test ./internal/catalog -v` |
| I-V05.P2 | `[新建] data:internal/catalog/tier.go` · P0~P4 分层 | 分层缺失→默认 P4 不参与生产 | `internal/catalog/tier_test.go`；`go test ./internal/catalog -run TestTier -v` |
| I-V05.P3 | `[新建] analytics:internal/analysis/contribution.go` · 边际贡献报告 | 样本不足→标记不可判定 | `internal/analysis/contribution_test.go`；`go test ./internal/analysis -run TestContribution -v` |
| I-V05.P4 | `[新建] data:internal/catalog/cost.go` · 成本账本 | 成本超预算→需显式批准 | `internal/catalog/cost_test.go`；`go test ./internal/catalog -run TestCost -v` |
| I-V05.P5 | `[改造] data:internal/normalize`、`internal/store` · 双源校验 | 源冲突→按规则裁决并告警 | `internal/normalize/reconcile_test.go`；`go test ./internal/normalize -run TestDualSource -v` |
| I-V05.P6 | `[改造] data:internal/schema/guard.go`、`internal/ingest/gate.go` · 质量门 | 质量门失败→拒绝入库 | `internal/ingest/gate_test.go`；`go test ./internal/ingest -run TestQualityGate -v` |

**恢复项**：否。**依赖**：V-16。

### V-06 · 四类随机过程

**实现策略**：kit 提供纯统计估计器；core/analytics 消费；每个估计器有参数恢复测试。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V06.P1 | `[新建] kit:statistics/process` · `GBM/OU/Hawkes/HMM` 估计器 | 不收敛→返回 `ErrNotIdentified` | `statistics/process/estimate_test.go`；`go test ./statistics/process -v` |
| I-V06.P2 | `[新建] kit:statistics/process/diagnostics.go` · CI/残差/稳定性 | 诊断失败→标记不可用 | `statistics/process/diagnostics_test.go`；`go test ./statistics/process -run TestDiagnostics -v` |
| I-V06.P3 | `[改造] core:pkg/risk/regime.go`、`pkg/backtest/factor_derive.go` · 消费映射 | 无消费点→设计评审拒绝 | `pkg/risk/regime_test.go`；`go test ./pkg/risk -run TestProcessConsumption -v` |
| I-V06.P4 | `[改造] core:pkg/backtest/provenance.go` · 模型版本/窗口快照 | 缺版本→不可复现，拒绝晋级 | `pkg/backtest/provenance_test.go`；`go test ./pkg/backtest -run TestProcessProvenance -v` |
| I-V06.P5 | `[改造] core:pkg/risk/regime.go` · 估计失败显式降级 | 失败沿用旧值→测试红 | `pkg/risk/regime_failure_test.go`；`go test ./pkg/risk -run TestEstimateUnavailable -v` |

**恢复项**：否。**依赖**：V-08。

### V-07 · Hawkes 微观订单流

**实现策略**：先补 tick 数据与离线估计，再进 regime/风控；不做毫秒级实时承诺。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V07.P1 | `[新建] data:internal/ingest/declarations_tick.go` + `internal/schema/market.go` · `tick_trade`/`tick_quote` | 数据缺口→分区标记不可用 | `internal/ingest/declaration_tick_test.go`；`go test ./internal/ingest -run TestTickDeclaration -v` |
| I-V07.P2 | `[新建] kit:statistics/process/hawkes.go` · MLE、分支比 `n=α/β` | 不收敛→返回错误，不默认为 0 | `statistics/process/hawkes_test.go`；`go test ./statistics/process -run TestHawkesRecovery -v` |
| I-V07.P3 | `[新建] analytics:internal/analysis/hawkes_feature.go` · 滚动分支比特征 | 数据不足→标记缺失 | `internal/analysis/hawkes_feature_test.go`；`go test ./internal/analysis -run TestHawkesFeature -v` |
| I-V07.P4 | `[新建] analytics:internal/analysis/hawkes_study.go` · 增量解释报告 | 无增量→保留规则基线 | `go test ./internal/analysis -run TestHawkesStudy -v`；报告 `reports/hawkes-study.md` |
| I-V07.P5 | `[改造] core:pkg/risk/regime.go` + `docs/guides/nt-sidecar-operations.md` · 消费与运行说明 | 实时不可用→回退离线特征 | `pkg/risk/regime_test.go`；`go test ./pkg/risk -run TestHawkesConsumption -v` |

**恢复项**：是（#3）。**依赖**：V-04 文件湖、V-06。

### V-08 · HMM 市场状态

**实现策略**：kit 提供 HMM，core 在线前向滤波；规则基线保留为 fallback。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V08.P1 | `[改造] core:pkg/risk/regime.go` · 特征与因果标准化 | 未来窗口→测试红 | `pkg/risk/regime_test.go`；`go test ./pkg/risk -run TestRegimeFeaturesCausal -v` |
| I-V08.P2 | `[新建] kit:statistics/process/hmm.go` · Baum-Welch、BIC、多起点 | 不收敛→返回错误 | `statistics/process/hmm_test.go`；`go test ./statistics/process -run TestHMMFit -v` |
| I-V08.P3 | `[改造] core:pkg/risk/regime.go` · 前向滤波 `RegimeState` | 概率缺失→回退规则基线 | `pkg/risk/regime_filter_test.go`；`go test ./pkg/risk -run TestHMMFilter -v` |
| I-V08.P4 | `[改造] core:pkg/risk/policy.go`、`pkg/risk/manager.go` · 风险预算/参数包路由 | 路由失败→默认防守包 | `pkg/risk/policy_test.go`；`go test ./pkg/risk -run TestRegimeRouting -v` |
| I-V08.P5 | `[新建] analytics:internal/analysis/regime_study.go` · 稳定性/增量报告 | 无增益→记录并保留规则 | `internal/analysis/regime_study_test.go`；`go test ./internal/analysis -run TestRegimeStudy -v` |
| I-V08.P6 | `[改造] kit:statistics/process/hmm.go` + `docs/` · 重估频率与防过拟合 | 参数漂移超阈值→标记不可用 | `statistics/process/hmm_stability_test.go`；`go test ./statistics/process -run TestHMMStability -v` |

**恢复项**：否。**依赖**：V-06。

### V-09 · 双层语言与因子 DSL

**实现策略**：在现有 `pkg/expression` 上补类型系统、双编译器与配额；执行层不进入 DSL。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V09.P1 | `[改造] core:pkg/expression/parser.go`、`ast.go` · 禁止 loop/recursion/IO | 非法语法→解析失败 | `pkg/expression/parser_test.go`；`go test ./pkg/expression -run TestRejectNonTuring -v` |
| I-V09.P2 | `[改造] core:pkg/expression/registry.go` · `OperatorSpec{arity,types,window,causal}` | 类型/窗口非法→拒绝 | `pkg/expression/registry_test.go`；`go test ./pkg/expression -run TestOperatorSpec -v` |
| I-V09.P3 | `[改造] core:pkg/expression/evaluator.go`、`derive.go` · 向量化 + 事件增量 | 双引擎超容差→阻断 | `pkg/expression/equivalence_test.go`；`go test ./pkg/expression -run TestDualEngineEquivalence -v` |
| I-V09.P4 | `[新建] core:pkg/expression/limits.go` · 节点/窗口/内存/时间配额 | 超限→拒绝并审计 | `pkg/expression/limits_test.go`；`go test ./pkg/expression -run TestLimits -v` |
| I-V09.P5 | `[改造] core:pkg/expression/registry.go` · 版本/弃用/hash | 未登记算子→拒绝 | `pkg/expression/version_test.go`；`go test ./pkg/expression -run TestOperatorVersion -v` |
| I-V09.P6 | `[改造] core:pkg/strategy` + `docs/` · 执行层边界 | 执行逻辑进 DSL→评审拒绝 | `pkg/strategy/dsl_boundary_test.go`；`go test ./pkg/strategy -run TestDSLBoundary -v` |

**恢复项**：否。**依赖**：V-18/19、V-28。

### V-10 · 受控随机状态机

**实现策略**：core 新建状态域，用纯转移函数与性质测试统一回测/实盘。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V10.P1 | `[新建] core:pkg/state/model.go` · `SystemState`、`InfoSet` | 字段缺时点→测试失败 | `pkg/state/model_test.go`；`go test ./pkg/state -run TestStateModel -v` |
| I-V10.P2 | `[新建] core:pkg/state/transition.go` · `Apply(state, action, params)` | 出现 I/O→违规 | `pkg/state/transition_test.go`；`go test ./pkg/state -run TestPureTransition -v` |
| I-V10.P3 | `[新建] core:pkg/state/invariants_test.go` · 守恒/边界/单调 | 不变量破坏→测试红 | `go test ./pkg/state -run TestInvariants -v` |
| I-V10.P4 | `[新建] docs:docs/design/v2-0-state-spec.md` · 公式-类型映射 | 映射缺失→文档检查失败 | `python tools/check_design_trace.py` |
| I-V10.P5 | `[改造] core:pkg/backtest`、`pkg/trading` · 共用转移函数 | 两处状态模型分叉→测试红 | `e2e/v2/state_parity_test.go`；`go test ./e2e/v2 -run TestStateParity -v` |

**恢复项**：否。**依赖**：V-28。

### V-11 · 因子海选与零 DDL 经济学

**实现策略**：core `pkg/mining` 扩为海选流水线；候选由数据定义；只淘汰不转正。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V11.P1 | `[改造] core:pkg/mining` · `ScreenReport`、候选求值 | 数据缺失→候选标记不可评估 | `pkg/mining/screen_test.go`；`go test ./pkg/mining -run TestScreenPipeline -v` |
| I-V11.P2 | `[改造] core:pkg/mining/rules.go` · 预注册淘汰规则 | 规则运行后修改→拒绝 | `pkg/mining/rules_test.go`；`go test ./pkg/mining -run TestPreRegisteredRules -v` |
| I-V11.P3 | `[改造] core:cmd/analysis` + `contracts:domain` · 只淘汰接口 | 海选直接转正→接口不存在 | `cmd/analysis/screen_handler_test.go`；`go test ./cmd/analysis -run TestScreenNoPromotion -v` |
| I-V11.P4 | `[改造] contracts:domain/factor.go` + `core:pkg/expression` · `CandidateSpec` | 需要 DDL/代码→验收失败 | `e2e/v2/zero_ddl_candidate_test.go`；`go test ./e2e/v2 -run TestZeroDDLCandidate -v` |
| I-V11.P5 | `[改造] core:pkg/mining/cost.go` · 耗时/内存/扫描字节 | 成本不可测→报告不完整 | `pkg/mining/cost_test.go`；`go test ./pkg/mining -run TestCost -v` |
| I-V11.P6 | `[改造] core:pkg/mining` + `pkg/storage` · 淘汰审计 | 审计缺失→拒绝发布 | `pkg/mining/audit_test.go`；`go test ./pkg/mining -run TestEliminationAudit -v` |

**恢复项**：否。**依赖**：V-04、V-09、V-13。

### V-12 · 事件驱动精验

**实现策略**：在现有 `pkg/backtest` 主循环上补事件队列、组合状态机与制度约束；与向量化结果对账。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V12.P1 | `[改造] core:pkg/backtest/engine.go`、`pkg/eventstore` · `Market/Signal/Order/Fill` 事件 | 事件时间倒退→立即失败 | `pkg/backtest/event_order_test.go`；`go test ./pkg/backtest -run TestEventOrder -v` |
| I-V12.P2 | `[改造] core:pkg/portfolio` · `PortfolioSnapshot` 状态机 | 无成交回报改持仓→测试红 | `pkg/portfolio/state_machine_test.go`；`go test ./pkg/portfolio -run TestStateMachine -v` |
| I-V12.P3 | `[改造] core:pkg/backtest/pricelimit.go`、`pkg/settlement`、`pkg/execution` · 制度规则 | 规则缺失→拒绝运行 | `pkg/backtest/trading_rules_test.go`；`go test ./pkg/backtest -run TestTradingRules -v` |
| I-V12.P4 | `[改造] core:pkg/backtest/exec_algo.go`、`pkg/marketimpact`、`pkg/execalgo` · 成交/滑点 | 成交模型缺失→回退固定滑点并标记 | `pkg/backtest/fill_model_test.go`；`go test ./pkg/backtest -run TestFillModel -v` |
| I-V12.P5 | `[改造] core:pkg/backtest` + `internal/analysisartifact` · 权威指标 | 指标口径未版本化→拒绝发布 | `pkg/backtest/metrics_authority_test.go`；`go test ./pkg/backtest -run TestMetricAuthority -v` |
| I-V12.P6 | `[新建] core:e2e/v2/vector_event_diff_test.go` · 差异归因 | 差异无归因→阻断报告 | `go test ./e2e/v2 -run TestVectorEventDiff -v` |

**恢复项**：否。**依赖**：V-10、V-22。

### V-13 · 生产转正

**实现策略**：strategy 管生命周期与证据；core 执行「登记驱动计算」；data 管回填调度。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V13.P1 | `[改造] strategy:internal/asset/model.go`、`promotions.go` · `FactorLifecycle` | 非法迁移→拒绝并审计 | `internal/asset/lifecycle_test.go`；`go test ./internal/asset -run TestLifecycle -v` |
| I-V13.P2 | `[改造] strategy:internal/asset/validate.go` + `orch:internal/queue/evidence.go` · `PromotionEvidence` | 证据缺失→不能 approved | `internal/asset/evidence_test.go`；`go test ./internal/asset -run TestPromotionEvidence -v` |
| I-V13.P3 | `[改造] core:pkg/expression` + `data:internal/serving` · 目录驱动求值 | 草稿因子→fail-closed | `e2e/v2/factor_registration_test.go`；`go test ./e2e/v2 -run TestFactorRegistration -v` |
| I-V13.P4 | `[改造] data:internal/sync` + `orch:internal/queue` · 回填/调度 | 回填失败→重试并告警 | `internal/sync/backfill_test.go`；`go test ./internal/sync -run TestBackfill -v` |
| I-V13.P5 | `[改造] strategy:internal/asset/promotions.go` · 回滚 | 回滚失败→冻结新变更 | `internal/asset/rollback_test.go`；`go test ./internal/asset -run TestRollback -v` |
| I-V13.P6 | `[改造] strategy:internal/asset` + `docs/adr` · 审批角色/例外 | 提出/验证/批准同人→拒绝 | `internal/asset/approval_test.go`；`go test ./internal/asset -run TestApprovalRoles -v` |

**恢复项**：是（#4）。**依赖**：V-04、V-09、V-19。

### V-14 · 合成数据与压力测试

**实现策略**：analytics 新建 stress 包；生成器必须通过风格化事实检验；禁止用于调参。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V14.P1 | `[新建] analytics:internal/analysis/stress/bootstrap.go` · 移动块/stationary | 块长无效→拒绝 | `internal/analysis/stress/bootstrap_test.go`；`go test ./internal/analysis/stress -run TestBootstrap -v` |
| I-V14.P2 | `[新建] analytics:internal/analysis/stress/garch.go` · GARCH/GJR | 不收敛→返回错误 | `internal/analysis/stress/garch_test.go`；`go test ./internal/analysis/stress -run TestGARCH -v` |
| I-V14.P3 | `[新建] analytics:internal/analysis/stress/regime.go` · regime 条件生成 | regime 缺失→回退全样本并标记 | `internal/analysis/stress/regime_test.go`；`go test ./internal/analysis/stress -run TestRegimeConditional -v` |
| I-V14.P4 | `[新建] analytics:internal/analysis/stress/scenarios.go` · 压力场景库 | 场景版本缺失→拒绝 | `internal/analysis/stress/scenarios_test.go`；`go test ./internal/analysis/stress -run TestScenarios -v` |
| I-V14.P5 | `[新建] analytics:internal/analysis/stress/facts.go` · 风格化事实 | 未通过→不采用 | `internal/analysis/stress/facts_test.go`；`go test ./internal/analysis/stress -run TestStylizedFacts -v` |
| I-V14.P6 | `[改造] analytics:internal/analysis/montecarlo.go` + `docs` · 用途纪律 | 合成数据调参→报告拒绝 | `internal/analysis/montecarlo_test.go`；`go test ./internal/analysis -run TestSyntheticUsage -v` |

**恢复项**：否。**依赖**：V-06、V-08。

### V-15 · 时序基础模型定位

**实现策略**：analytics 新建 TSFM 适配器与评测；只做仿真/先验/分位，不做收益预测。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V15.P1 | `[新建] analytics:internal/analysis/tsfm/adapter.go` · `TSFMAdapter` | 外部服务不可用→返回错误 | `internal/analysis/tsfm/adapter_test.go`；`go test ./internal/analysis/tsfm -run TestAdapter -v` |
| I-V15.P2 | `[新建] analytics:internal/analysis/tsfm/synthetic.go` · 场景生成 | 生成失败→回退 GARCH | `internal/analysis/tsfm/synthetic_test.go`；`go test ./internal/analysis/tsfm -run TestSynthetic -v` |
| I-V15.P3 | `[新建] analytics:internal/analysis/tsfm/prior.go` · 冷启动先验 | 先验置信度低→标记不可用 | `internal/analysis/tsfm/prior_test.go`；`go test ./internal/analysis/tsfm -run TestPrior -v` |
| I-V15.P4 | `[新建] analytics:internal/analysis/tsfm/quantile.go` · 波动分位 | 分位越界→拒绝 | `internal/analysis/tsfm/quantile_test.go`；`go test ./internal/analysis/tsfm -run TestQuantile -v` |
| I-V15.P5 | `[新建] analytics:internal/analysis/tsfm/eval.go` · 预注册评测 | 无泄漏证据→不采用 | `internal/analysis/tsfm/eval_test.go`；`go test ./internal/analysis/tsfm -run TestEval -v` |
| I-V15.P6 | `[改造] analytics:internal/analysis` + `docs` · 版本/回退 | 模型版本缺失→不可复现 | `internal/analysis/tsfm/version_test.go`；`go test ./internal/analysis/tsfm -run TestVersion -v` |

**恢复项**：是（#12）。**依赖**：V-14。

### V-16 · 数据宽度

**实现策略**：先补现有资产字段，再扩合约/条款/期限模型；每类新资产先立 ADR。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V16.P1 | `[新建] data:internal/schema/contract.go` · `Instrument/Contract/TermStructure/ClauseState` | 模型冲突→拒绝迁移 | `internal/schema/contract_test.go`；`go test ./internal/schema -run TestContractModel -v` |
| I-V16.P2 | `[改造] data:internal/schema/market.go` + `internal/ingest/declarations_*` · 两融/解禁/估值/ST/ETF 份额 | 字段缺失→数据类标记未接入 | `internal/schema/market_width_test.go`；`go test ./internal/schema -run TestMarketWidth -v` |
| I-V16.P3 | `[新建] data:internal/ingest/declarations_options.go`、`convertible.go`、`futures.go`、`overseas.go` | 合约主数据缺失→拒绝入库 | `internal/ingest/declaration_options_test.go`；`go test ./internal/ingest -run TestOptionsDeclaration -v` |
| I-V16.P4 | `[改造] data:internal/schema/visible_at.go`、`internal/normalize` · PIT/公司行动 | 时区/日历错误→阻断 | `internal/schema/visible_at_test.go`；`go test ./internal/schema -run TestPITContract -v` |
| I-V16.P5 | `[改造] data:internal/catalog` + `internal/ingest/gate.go` · 质量 SLO | 覆盖率不达标→不进入策略 | `internal/catalog/slo_test.go`；`go test ./internal/catalog -run TestSLOWidth -v` |
| I-V16.P6 | `[新建] docs:docs/adr/adr-044-contract-data-model.md` · 数据模型 ADR | 未 Accepted→不施工 | `python tools/check_doc_links.py`；ADR 状态检查 |

**恢复项**：是（#5，V-16b）。**依赖**：V-04、V-21。

### V-17 · 成交与滑点审计

**实现策略**：broker 新建持久化账本；core paper 也写账本；analytics 做 TCA。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V17.P1 | `[新建] broker:internal/ledger/model.go` + DDL · `OrderLedgerEntry/FillLedgerEntry/PositionLot` | 写失败→拒绝回报确认 | `internal/ledger/model_test.go`；`go test ./internal/ledger -run TestLedgerModel -v` |
| I-V17.P2 | `[新建] broker:internal/ledger/audit.go` · JSONL + Parquet | 双写不一致→告警并阻断 TCA | `internal/ledger/audit_test.go`；`go test ./internal/ledger -run TestDualAudit -v` |
| I-V17.P3 | `[新建] analytics:internal/analysis/tca.go` · 滑点分解 | 数据不足→标记不可判定 | `internal/analysis/tca_test.go`；`go test ./internal/analysis -run TestSlippageBreakdown -v` |
| I-V17.P4 | `[改造] broker:internal/reconcile/reconcile.go` · 逐笔对账 | 差异未处理→禁止发布 TCA | `internal/reconcile/reconcile_test.go`；`go test ./internal/reconcile -run TestReconcile -v` |
| I-V17.P5 | `[新建] broker:internal/ledger/query.go` · 聚合查询/保留 | 查询超时→降级只读日聚合 | `internal/ledger/query_test.go`；`go test ./internal/ledger -run TestQuery -v` |
| I-V17.P6 | `[改造] core:pkg/trading/paper_session.go` + broker ledger · paper 写账本 | 账本缺失→paper 结果不可晋级 | `pkg/trading/paper_ledger_test.go`；`go test ./pkg/trading -run TestPaperLedger -v` |

**恢复项**：是（#6）。**依赖**：V-01、V-22、V-36。

### V-18 · Schema Contract 与适配器

**实现策略**：contracts 定义标准事件与动态特征；core marketdata 适配器多态；引擎不感知数据源。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V18.P1 | `[改造] contracts:domain/market` + `[新建] domain/feature.go` · `StandardMarketEvent` | 字段/单位缺失→拒绝 | `domain/market_event_test.go`；`go test ./domain -run TestStandardEvent -v` |
| I-V18.P2 | `[改造] core:pkg/marketdata/adapter.go`、`provider.go` · `MarketFeedAdapter` | 适配器不支持→启动失败 | `pkg/marketdata/adapter_test.go`；`go test ./pkg/marketdata -run TestAdapterContract -v` |
| I-V18.P3 | `[改造] core:pkg/backtest` · 引擎只消费标准事件 | 引擎出现数据源分支→测试红 | `pkg/backtest/source_agnostic_test.go`；`go test ./pkg/backtest -run TestSourceAgnostic -v` |
| I-V18.P4 | `[新建] contracts/conformance/market_event_test.go` · 契约测试套件 | 任一适配器不通过→拒绝合入 | `go test ./conformance -run TestMarketEventContract -v` |
| I-V18.P5 | `[改造] core:pkg/marketdata` · 缺字段 fail-fast | 缺失→首批数据即失败 | `pkg/marketdata/failfast_test.go`；`go test ./pkg/marketdata -run TestFailFast -v` |
| I-V18.P6 | `[改造] contracts/domain` + `docs` · 版本兼容 | 不兼容降级→拒绝 | `domain/version_test.go`；`go test ./domain -run TestContractVersion -v` |

**恢复项**：是（#14）。**依赖**：V-10、V-28。

### V-19 · FeatureMap 动态特征

**实现策略**：contracts 定义强类型键；core 实现容器与访问器；data 提供目录。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V19.P1 | `[新建] contracts:domain/feature.go` · `FeatureKey<T>`、`FeatureCatalogEntry` | 重名/类型冲突→拒绝注册 | `domain/feature_test.go`；`go test ./domain -run TestFeatureKey -v` |
| I-V19.P2 | `[新建] core:pkg/feature/map.go` · `FeatureMap`、`Missing` 语义 | 缺失→显式 Missing，不返 0 | `pkg/feature/map_test.go`；`go test ./pkg/feature -run TestFeatureMap -v` |
| I-V19.P3 | `[改造] data:internal/catalog` · 特征生命周期 | 弃用键无警告→测试红 | `internal/catalog/feature_lifecycle_test.go`；`go test ./internal/catalog -run TestFeatureLifecycle -v` |
| I-V19.P4 | `[改造] core:pkg/backtest/factor_derive.go` · 引擎不枚举因子 | 引擎出现因子分支→测试红 | `pkg/backtest/factor_agnostic_test.go`；`go test ./pkg/backtest -run TestFactorAgnostic -v` |
| I-V19.P5 | `[改造] data:internal/catalog` + `agent:pkg/ai/tools` · 目录发现 | 未登记特征→不可发现 | `internal/catalog/discovery_test.go`；`go test ./internal/catalog -run TestDiscovery -v` |
| I-V19.P6 | `[新建] core:pkg/feature/equivalence_test.go` · 双引擎一致 | 超容差→阻断 | `go test ./pkg/feature -run TestEngineEquivalence -v` |

**恢复项**：是（#4，V-19）。**依赖**：V-18、V-28。

### V-20 · 数值归一化隔离

**实现策略**：引擎只认真实量；归一化进 `pkg/feature`；用静态守卫与变换不变性测试锁死。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V20.P1 | `[改造] core:pkg/backtest/engine.go` · 只处理价格/现金/费用/保证金 | 引擎内归一化→测试红 | `pkg/backtest/raw_ledger_test.go`；`go test ./pkg/backtest -run TestRawLedger -v` |
| I-V20.P2 | `[新建] core:pkg/feature/normalize.go` · 截面/时序归一化 | 拟合窗口含未来→拒绝 | `pkg/feature/normalize_test.go`；`go test ./pkg/feature -run TestNormalization -v` |
| I-V20.P3 | `[新建] core:pkg/backtest/transform_invariance_test.go` · 变换不变性 | 账本随变换变化→测试红 | `go test ./pkg/backtest -run TestTransformInvariance -v` |
| I-V20.P4 | `[改造] core:pkg/backtest/provenance.go` · 归一化版本/参数 | 缺版本→不可复现 | `pkg/backtest/normalization_provenance_test.go`；`go test ./pkg/backtest -run TestNormalizationProvenance -v` |
| I-V20.P5 | `[新建] core:internal/repoguard/no_normalization_in_engine_test.go` | 违规调用→测试红 | `go test ./internal/repoguard -run TestNoNormalizationInEngine -v` |
| I-V20.P6 | `[改造] docs` · 口径说明 | 文档缺失→链接/计数检查失败 | `python tools/check_doc_links.py` |

**恢复项**：否。**依赖**：V-19。

### V-21 · 双态存储身份一致

**实现策略**：data 复用快照身份，新增双向导出与一致性校验；转正单向。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V21.P1 | `[改造] data:internal/serving/version.go` · `DatasetIdentity` | 身份缺失→不可用 | `internal/serving/version_test.go`；`go test ./internal/serving -run TestIdentity -v` |
| I-V21.P2 | `[改造] data:internal/serving/export.go` + `internal/lake` · 双向导出 | hash 不一致→阻断 | `internal/serving/export_test.go`；`go test ./internal/serving -run TestBidirectionalExport -v` |
| I-V21.P3 | `[改造] data:internal/serving` + `internal/store` · 转正路径 | 生产反写研发→拒绝 | `internal/serving/promotion_test.go`；`go test ./internal/serving -run TestPromotionPath -v` |
| I-V21.P4 | `[新建] data:internal/evidence/consistency.go` · 一致性报告 | 抽检不一致→告警并阻断 | `internal/evidence/consistency_test.go`；`go test ./internal/evidence -run TestConsistency -v` |
| I-V21.P5 | `[改造] data:internal/serving` · 失败回退上一快照 | 回退失败→冻结查询 | `internal/serving/fallback_test.go`；`go test ./internal/serving -run TestSnapshotFallback -v` |
| I-V21.P6 | `[改造] data:internal/lake/lifecycle.go` · 保留/归档 | 归档丢身份→拒绝 | `internal/lake/lifecycle_test.go`；`go test ./internal/lake -run TestArchiveIdentity -v` |

**恢复项**：是（#2）。**依赖**：V-04。

### V-22 · 微观撮合保真

**实现策略**：把交易所规则、T+1、费用、冲击模型拆成可配置组件，逐条对拍。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V22.P1 | `[改造] core:pkg/backtest/pricelimit.go`、`pkg/risk/lot.go` · `TradingRuleSet` | 规则缺失→拒绝运行 | `pkg/backtest/rule_set_test.go`；`go test ./pkg/backtest -run TestRuleSet -v` |
| I-V22.P2 | `[改造] core:pkg/settlement/settlement.go`、`pkg/portfolio` · T+1 交收 | 当日买入可卖→测试红 | `pkg/settlement/t1_test.go`；`go test ./pkg/settlement -run TestT1 -v` |
| I-V22.P3 | `[改造] core:pkg/execution/cost.go`、`pkg/trading/paper_cost.go` · 费用/税费 | 费用为负/口径错→测试红 | `pkg/execution/cost_test.go`；`go test ./pkg/execution -run TestFees -v` |
| I-V22.P4 | `[改造] core:pkg/marketimpact/market_impact.go` · 参与率/平方根冲击 | 参数未校准→标记未校准 | `pkg/marketimpact/calibration_test.go`；`go test ./pkg/marketimpact -run TestImpactCalibration -v` |
| I-V22.P5 | `[改造] core:pkg/backtest/engine.go`、`pkg/execalgo` · 成交/部分成交 | 涨跌停成交→测试红 | `pkg/backtest/fill_constraints_test.go`；`go test ./pkg/backtest -run TestFillConstraints -v` |
| I-V22.P6 | `[新建] core:pkg/conformance/trading_rules_test.go` · 规则对拍 | 任一条失败→阻断发布 | `go test ./pkg/conformance -run TestTradingRuleConformance -v` |

**恢复项**：否（但补齐旧目标缺失）。**依赖**：V-12、V-17。

### V-23 · 杜绝未来函数

**实现策略**：双时间字段 + 类型化信息集 + 运行时闸门 + 静态守卫；反例套件常态跑。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V23.P1 | `[改造] data:internal/schema/visible_at.go` + `contracts:domain` · `TimedValue` | 缺 `visible_at`→不可用 | `internal/schema/visible_at_test.go`；`go test ./internal/schema -run TestVisibleAt -v` |
| I-V23.P2 | `[新建] core:pkg/state/infoset.go` · `InfoSet` 访问器 | 直接访问原表→编译失败 | `pkg/state/infoset_test.go`；`go test ./pkg/state -run TestInfoSet -v` |
| I-V23.P3 | `[改造] core:pkg/backtest/run_context.go` · 运行时闸门 | 越界→拒绝并审计 | `pkg/backtest/pit_gate_test.go`；`go test ./pkg/backtest -run TestPitGate -v` |
| I-V23.P4 | `[新建] core:internal/repoguard/no_future_access_test.go` · 静态检查 | 未来窗口访问→测试红 | `go test ./internal/repoguard -run TestNoFutureAccess -v` |
| I-V23.P5 | `[新建] core:e2e/v2/lookahead_cases_test.go` · 反例套件 | 任一反例通过→阻断发布 | `go test ./e2e/v2 -run TestLookaheadCases -v` |
| I-V23.P6 | `[改造] core:pkg/sandbox` + `docs` · 沙箱禁闭与 `unsafe` 标记 | 沙箱产物晋级→拒绝 | `pkg/sandbox/unsafe_test.go`；`go test ./pkg/sandbox -run TestUnsafeArtifact -v` |

**恢复项**：否。**依赖**：V-30、V-10。

### V-24 · 参数高原

**实现策略**：analytics 新建高原与 PBO 分析；core 回测提供邻域评估入口；选择规则预注册。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V24.P1 | `[新建] analytics:internal/analysis/plateau.go` · `ParameterGrid` | 网格未声明→拒绝评估 | `internal/analysis/plateau_test.go`；`go test ./internal/analysis -run TestPlateauGrid -v` |
| I-V24.P2 | `[改造] analytics:internal/analysis/plateau.go` · 邻域统计/热力图 | 样本不足→标记不可判定 | `internal/analysis/plateau_stats_test.go`；`go test ./internal/analysis -run TestPlateauStats -v` |
| I-V24.P3 | `[改造] analytics:internal/analysis/plateau.go` · 选择规则 | 孤立尖峰→拒绝 | `internal/analysis/plateau_select_test.go`；`go test ./internal/analysis -run TestPlateauSelect -v` |
| I-V24.P4 | `[改造] analytics:internal/analysis/pbo.go` · CSCV/PBO | PBO 超阈值→不晋级 | `internal/analysis/pbo_test.go`；`go test ./internal/analysis -run TestPBOThreshold -v` |
| I-V24.P5 | `[改造] analytics:internal/analysis/plateau.go` · OOS 相关性报告 | 无相关性→复核规则 | `internal/analysis/plateau_oos_test.go`；`go test ./internal/analysis -run TestPlateauOOS -v` |
| I-V24.P6 | `[改造] orch:internal/queue` · 邻域任务预算/缓存 | 超预算→拒绝并报告 | `internal/queue/plateau_budget_test.go`；`go test ./internal/queue -run TestPlateauBudget -v` |

**恢复项**：否。**依赖**：V-01.P3、V-27。

### V-25 · 影子对照

**实现策略**：基线身份进 strategy；orch 自动生成影子任务；analytics 产增量报告；strategy 做门禁。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V25.P1 | `[改造] strategy:internal/asset/model.go` + `contracts` · `BaselineIdentity` | 基线缺失→不可比较 | `internal/asset/baseline_test.go`；`go test ./internal/asset -run TestBaselineIdentity -v` |
| I-V25.P2 | `[改造] core:pkg/backtest/run_context.go` · 口径锁定 | 口径变更→任务失败 | `pkg/backtest/shadow_spec_test.go`；`go test ./pkg/backtest -run TestShadowSpec -v` |
| I-V25.P3 | `[改造] analytics:internal/analysis/benchmark.go` · 预注册指标 | 指标事后改→拒绝 | `internal/analysis/benchmark_test.go`；`go test ./internal/analysis -run TestPreRegisteredMetrics -v` |
| I-V25.P4 | `[改造] orch:internal/queue` · 影子任务 | 队列失败→重试并告警 | `internal/queue/shadow_test.go`；`go test ./internal/queue -run TestShadowJob -v` |
| I-V25.P5 | `[新建] analytics:internal/analysis/shadow.go` · Δ 报告 | 缺置信区间→报告不完整 | `internal/analysis/shadow_test.go`；`go test ./internal/analysis -run TestShadowDelta -v` |
| I-V25.P6 | `[改造] strategy:internal/asset/promotions.go` · 晋级门禁 | 未达标→拒绝替换 | `internal/asset/shadow_gate_test.go`；`go test ./internal/asset -run TestShadowGate -v` |

**恢复项**：否。**依赖**：V-24、V-27。

### V-26 · 分行情归因

**实现策略**：analytics 扩 attribution 为切片报告；小样本显式标记；结果进 V-38。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V26.P1 | `[改造] analytics:internal/analysis/attribution.go` · `SliceDefinition` | 定义缺失→拒绝出报告 | `internal/analysis/slice_test.go`；`go test ./internal/analysis -run TestSliceDefinition -v` |
| I-V26.P2 | `[改造] analytics:internal/analysis/attribution.go` · 切片指标 | 指标缺失→报告失败 | `internal/analysis/slice_metrics_test.go`；`go test ./internal/analysis -run TestSliceMetrics -v` |
| I-V26.P3 | `[改造] analytics:internal/analysis/stats.go` · 样本量/CI | 小样本→「不可判定」 | `internal/analysis/stats_test.go`；`go test ./internal/analysis -run TestSmallSample -v` |
| I-V26.P4 | `[改造] analytics:internal/analysis/attribution.go` · 行业/风格/成本分解 | 分解不平→残差报告 | `internal/analysis/attribution_breakdown_test.go`；`go test ./internal/analysis -run TestAttributionBreakdown -v` |
| I-V26.P5 | `[改造] analytics:internal/analysis/report.go` · 标准报告 | 缺交易清单→报告不完整 | `internal/analysis/report_test.go`；`go test ./internal/analysis -run TestSliceReport -v` |
| I-V26.P6 | `[改造] core:pkg/risk` + `analytics` · 必亏环境输出 | 无输出→V-38 无法消费 | `pkg/risk/slice_link_test.go`；`go test ./pkg/risk -run TestSliceToRegime -v` |

**恢复项**：否。**依赖**：V-27。

### V-27 · 滚动前向测试

**实现策略**：复用现有 WFA 契约，补 purge/embargo 与锁定纪律；逐折记录。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V27.P1 | `[改造] contracts:domain/walkforward_json.go` + `core:pkg/backtest` · `WalkForwardSpec` | 折叠非法→拒绝 | `domain/walkforward_json_test.go`；`go test ./domain -run TestWFAFold -v` |
| I-V27.P2 | `[改造] core:pkg/backtest` · purge/embargo | 泄漏→结果作废 | `pkg/backtest/purge_embargo_test.go`；`go test ./pkg/backtest -run TestPurgeEmbargo -v` |
| I-V27.P3 | `[改造] core:pkg/backtest/run_context.go` · 测试窗锁定 | 测试后改参→拒绝 | `pkg/backtest/locked_oos_test.go`；`go test ./pkg/backtest -run TestLockedOOS -v` |
| I-V27.P4 | `[改造] analytics:internal/analysis/report.go` · 逐折记录 | 缺记录→不可复现 | `internal/analysis/wfa_record_test.go`；`go test ./internal/analysis -run TestWFARecord -v` |
| I-V27.P5 | `[改造] analytics:internal/analysis/report.go` · 汇总/漂移 | 缺汇总→报告失败 | `internal/analysis/wfa_summary_test.go`；`go test ./internal/analysis -run TestWFASummary -v` |
| I-V27.P6 | `[改造] analytics:internal/analysis/report.go` · 差异解释 | 差异过大→标记可疑 | `internal/analysis/wfa_diff_test.go`；`go test ./internal/analysis -run TestWFADiff -v` |

**恢复项**：否。**依赖**：V-23、V-30。

### V-28 · MarketBar 与强类型特征键

**实现策略**：contracts 固化核心 bar，动态键独立版本；适配器只做装配。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V28.P1 | `[改造] contracts:domain/market` · `MarketBar` 不可变 | 字段可变/单位缺失→测试红 | `domain/marketbar_test.go`；`go test ./domain -run TestMarketBar -v` |
| I-V28.P2 | `[改造] contracts:domain/feature.go` · `FeatureKey<T>`/`FeatureMap` | 类型不匹配→拒绝 | `domain/feature_test.go`；`go test ./domain -run TestFeatureKey -v` |
| I-V28.P3 | `[改造] contracts/domain` · 核心/动态版本策略 | 不兼容升级→拒绝 | `domain/versioning_test.go`；`go test ./domain -run TestContractVersioning -v` |
| I-V28.P4 | `[改造] core:pkg/marketdata` · 适配器装配 | 适配器缺失→启动失败 | `pkg/marketdata/assembly_test.go`；`go test ./pkg/marketdata -run TestAssembly -v` |
| I-V28.P5 | `[改造] contracts:domain/market` · 单位/空值语义 | 用 0 代缺失→测试红 | `domain/null_semantics_test.go`；`go test ./domain -run TestNullSemantics -v` |
| I-V28.P6 | `[新建] contracts/conformance/marketbar_test.go` · 核心契约 | 任一实现失败→拒绝合入 | `go test ./conformance -run TestMarketBarContract -v` |

**恢复项**：否。**依赖**：V-18。

### V-29 · 配置驱动与启动校验

**实现策略**：contracts 定义 manifest；strategy loader 启动校验；run_spec_hash 进 provenance。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V29.P1 | `[改造] contracts/run/run.go` · `StrategyManifest` | 声明缺失→拒绝启动 | `run/run_test.go`；`go test ./run -run TestManifest -v` |
| I-V29.P2 | `[改造] core:pkg/strategy/loader.go` · 启动校验 | 特征/参数/契约缺失→失败 | `pkg/strategy/loader_test.go`；`go test ./pkg/strategy -run TestStartupValidation -v` |
| I-V29.P3 | `[改造] core:pkg/strategy/loader.go` · fail-fast | 启动后才发现→测试红 | `pkg/strategy/failfast_test.go`；`go test ./pkg/strategy -run TestFailFast -v` |
| I-V29.P4 | `[改造] contracts/engine/runspec.go` · `RunSpecHash` | 不可复现→拒绝晋级 | `engine/runspec_test.go`；`go test ./engine -run TestRunSpecHash -v` |
| I-V29.P5 | `[改造] core:pkg/strategy` + `pkg/feature` · 无隐式读取 | 未声明访问→失败 | `pkg/strategy/implicit_read_test.go`；`go test ./pkg/strategy -run TestNoImplicitRead -v` |
| I-V29.P6 | `[改造] core:pkg/strategy/errors.go` · 可读错误 | 只给堆栈→评审拒绝 | `pkg/strategy/errors_test.go`；`go test ./pkg/strategy -run TestReadableError -v` |

**恢复项**：否。**依赖**：V-19、V-28。

### V-30 · 事前 PIT 校验

**实现策略**：core 统一 `PitGate`，回测/paper/实盘共用；沙箱例外显式标记。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V30.P1 | `[改造] core:pkg/backtest/run_context.go` · `PitGate` | 闸门缺失→拒绝运行 | `pkg/backtest/pit_gate_test.go`；`go test ./pkg/backtest -run TestPitGatePlacement -v` |
| I-V30.P2 | `[改造] data:internal/schema/visible_at.go` · 语义/时区 | 缺时点/时区错→拒绝 | `internal/schema/visible_at_test.go`；`go test ./internal/schema -run TestPITSemantics -v` |
| I-V30.P3 | `[新建] core:pkg/state/pit_audit.go` · 拒绝审计 | 审计写失败→阻断 | `pkg/state/pit_audit_test.go`；`go test ./pkg/state -run TestPITAudit -v` |
| I-V30.P4 | `[改造] core:pkg/trading` + `pkg/backtest` · 同实现 | 两套实现→测试红 | `e2e/v2/pit_shared_test.go`；`go test ./e2e/v2 -run TestPITShared -v` |
| I-V30.P5 | `[改造] core:pkg/sandbox` · 沙箱例外 | 未标记→拒绝产物 | `pkg/sandbox/pit_exception_test.go`；`go test ./pkg/sandbox -run TestPITSandbox -v` |
| I-V30.P6 | `[新建] core:e2e/v2/pit_injection_test.go` · 注入测试 | 任一注入通过→阻断发布 | `go test ./e2e/v2 -run TestPITInjection -v` |

**恢复项**：否。**依赖**：V-23。

### V-31 · 治理黑名单

**实现策略**：data 接治理事件；risk 存名单并做订单闸门；回测按 PIT 应用。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V31.P1 | `[新建] data:internal/ingest/declarations_governance.go` · 公告/解禁/处罚 | 源失败→告警，不默认放行 | `internal/ingest/declaration_governance_test.go`；`go test ./internal/ingest -run TestGovernanceSource -v` |
| I-V31.P2 | `[新建] risk:internal/rule/blacklist.go` + `contracts:risk` · `BlacklistEntry` | 缺原因/有效期→拒绝入库 | `internal/rule/blacklist_test.go`；`go test ./internal/rule -run TestBlacklistEntry -v` |
| I-V31.P3 | `[改造] risk:internal/rule` + `orch:internal/queue` · 盘前扫描 | 漏扫/失败→告警 | `internal/rule/premarket_test.go`；`go test ./internal/rule -run TestPreMarketScan -v` |
| I-V31.P4 | `[改造] core:pkg/risk/checkorder.go` · 订单闸门 | 命中买入→拒绝 | `pkg/risk/blacklist_gate_test.go`；`go test ./pkg/risk -run TestBlacklistGate -v` |
| I-V31.P5 | `[改造] core:pkg/backtest` · PIT 应用 | 事后名单→测试红 | `pkg/backtest/blacklist_pit_test.go`；`go test ./pkg/backtest -run TestBlacklistPIT -v` |
| I-V31.P6 | `[改造] risk:internal/rule` + `internal/httpapi` · 复核/移除 | 无审批移除→拒绝 | `internal/rule/blacklist_review_test.go`；`go test ./internal/rule -run TestBlacklistReview -v` |

**恢复项**：否。**依赖**：V-16.P4。

### V-32 · 隔夜风险开关

**实现策略**：先补数据，再在 risk 做盘前快照与全局预算调整；缺数据保守降级。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V32.P1 | `[改造] data:internal/ingest/declarations_yahoo_finance.go`、`alpha_vantage.go`、`tushare_macro.go` · USD/CNH、US10Y、A50、VIX | 源缺失→指标不可用 | `internal/ingest/declaration_overnight_test.go`；`go test ./internal/ingest -run TestOvernightSource -v` |
| I-V32.P2 | `[新建] risk:internal/rule/overnight.go` · 阈值/分档 | 阈值未校准→拒绝启用 | `internal/rule/overnight_test.go`；`go test ./internal/rule -run TestOvernightThreshold -v` |
| I-V32.P3 | `[改造] orch:internal/queue` · 盘前作业 | 作业失败→告警并保守降级 | `internal/queue/preopen_test.go`；`go test ./internal/queue -run TestPreOpenJob -v` |
| I-V32.P4 | `[改造] core:pkg/risk/manager.go` · 全局仓位/杠杆下调 | 只改记录不生效→测试红 | `pkg/risk/overnight_budget_test.go`；`go test ./pkg/risk -run TestOvernightBudget -v` |
| I-V32.P5 | `[改造] risk:internal/rule/overnight.go` · 缺数据降级 | 默认放行→测试红 | `internal/rule/overnight_degrade_test.go`；`go test ./internal/rule -run TestOvernightDegrade -v` |
| I-V32.P6 | `[改造] risk:internal/event` + `analytics` · 审计/事件研究 | 无审计→拒绝发布 | `internal/event/overnight_test.go`；`go test ./internal/event -run TestOvernightAudit -v` |

**恢复项**：是（#7）。**依赖**：V-05、V-16。

### V-33 · 硬参数边界

**实现策略**：risk 新建唯一裁剪器；core 所有参数路径接入；性质测试证明不可越界。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V33.P1 | `[新建] risk:internal/rule/clipper.go` + `core:pkg/risk` · `ParameterClipper` | 旁路→测试红 | `internal/rule/clipper_test.go`；`go test ./internal/rule -run TestClipper -v` |
| I-V33.P2 | `[改造] risk:internal/rule/params.go` · 边界规则 | 规则缺失/冲突→取保守值 | `internal/rule/params_test.go`；`go test ./internal/rule -run TestGuardrailParams -v` |
| I-V33.P3 | `[改造] core:pkg/risk/checkorder.go` + `agent:pkg/ai/tools` · 全路径接入 | 未接入路径→测试红 | `pkg/risk/clipper_paths_test.go`；`go test ./pkg/risk -run TestClipperPaths -v` |
| I-V33.P4 | `[改造] risk:internal/event` · 裁剪审计 | 无审计→拒绝 | `internal/event/clipper_test.go`；`go test ./internal/event -run TestClipperAudit -v` |
| I-V33.P5 | `[新建] risk:internal/rule/clipper_property_test.go` · 性质测试 | 任意输入越界→测试红 | `go test ./internal/rule -run TestClipperProperty -v` |
| I-V33.P6 | `[改造] risk:internal/rule/clipper.go` · 失败模式 | 规则缺失→拒绝执行 | `internal/rule/clipper_failure_test.go`；`go test ./internal/rule -run TestClipperFailure -v` |

**恢复项**：否。**依赖**：V-02、V-31、V-32。

### V-34 · 流动性容量

**实现策略**：ADT 口径统一到 core，事前与回测共用；容量报告由 analytics 产出。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V34.P1 | `[改造] core:pkg/backtest` + `data:internal/serving` · `ADTProfile` | ADT 缺失→拒绝而非无限容量 | `pkg/backtest/adt_test.go`；`go test ./pkg/backtest -run TestADTProfile -v` |
| I-V34.P2 | `[改造] core:pkg/risk` + `pkg/backtest` · 参与率约束 | 参数缺失→取保守值 | `pkg/risk/capacity_test.go`；`go test ./pkg/risk -run TestCapacityConstraint -v` |
| I-V34.P3 | `[改造] core:pkg/trading` · 事前/回测同口径 | 口径不一致→测试红 | `pkg/trading/capacity_parity_test.go`；`go test ./pkg/trading -run TestCapacityParity -v` |
| I-V34.P4 | `[改造] core:pkg/execalgo` · 拒绝/分批 | 静默放大→测试红 | `pkg/execalgo/capacity_split_test.go`；`go test ./pkg/execalgo -run TestCapacitySplit -v` |
| I-V34.P5 | `[新建] analytics:internal/analysis/capacity.go` · 容量报告 | 缺瓶颈日→报告不完整 | `internal/analysis/capacity_test.go`；`go test ./internal/analysis -run TestCapacityReport -v` |
| I-V34.P6 | `[改造] risk:internal/rule` · 参与率审批 | 无审批调整→拒绝 | `internal/rule/capacity_policy_test.go`；`go test ./internal/rule -run TestCapacityPolicy -v` |

**恢复项**：否。**依赖**：V-22、V-17。

### V-35 · 冷静期与换手预算

**实现策略**：risk 新建冷静期与预算规则；core 执行面加延后队列；回测同规则生效。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V35.P1 | `[新建] risk:internal/rule/cooldown.go` · `CooldownState` | 状态缺失→默认冻结 | `internal/rule/cooldown_test.go`；`go test ./internal/rule -run TestCooldown -v` |
| I-V35.P2 | `[改造] core:pkg/risk/manager.go` · 冻结/紧急通道 | 非防御走紧急→拒绝 | `pkg/risk/cooldown_freeze_test.go`；`go test ./pkg/risk -run TestCooldownFreeze -v` |
| I-V35.P3 | `[新建] risk:internal/rule/turnover_budget.go` · `TurnoverBudget` | 预算缺失→拒绝调仓 | `internal/rule/turnover_budget_test.go`；`go test ./internal/rule -run TestTurnoverBudget -v` |
| I-V35.P4 | `[改造] core:pkg/execalgo` · 平滑/延后队列 | 队列无限堆积→告警/丢弃低优先级 | `pkg/execalgo/deferred_queue_test.go`；`go test ./pkg/execalgo -run TestDeferredQueue -v` |
| I-V35.P5 | `[改造] core:pkg/backtest` · 回测同规则 | 只在实盘生效→测试红 | `pkg/backtest/cooldown_parity_test.go`；`go test ./pkg/backtest -run TestCooldownParity -v` |
| I-V35.P6 | `[改造] risk:internal/event` · 审计 | 无审计→拒绝发布 | `internal/event/turnover_test.go`；`go test ./internal/event -run TestTurnoverAudit -v` |

**恢复项**：是（#8）。**依赖**：V-42（路由启用时）、V-33。

### V-36 · 净值硬熔断

**实现策略**：risk breaker 扩为执行闭环；broker ACK；core 强制执行；定期演练。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V36.P1 | `[改造] risk:internal/breaker/breaker.go` · `CircuitBreakerRule` | 阈值缺失→拒绝启用 | `internal/breaker/rule_test.go`；`go test ./internal/breaker -run TestBreakerRule -v` |
| I-V36.P2 | `[改造] core:pkg/risk/manager.go` · 确定性接管 | 模型可覆盖→测试红 | `pkg/risk/breaker_takeover_test.go`；`go test ./pkg/risk -run TestBreakerTakeover -v` |
| I-V36.P3 | `[改造] core:pkg/trading` · 停开仓/降杠杆/平仓 | 动作未执行→升级告警 | `pkg/trading/breaker_actions_test.go`；`go test ./pkg/trading -run TestBreakerActions -v` |
| I-V36.P4 | `[改造] broker:internal/ackstore` · `ExecutionAck` | 未 ACK→重试并升级 | `internal/ackstore/ack_test.go`；`go test ./internal/ackstore -run TestExecutionAck -v` |
| I-V36.P5 | `[改造] risk:internal/breaker` · 恢复条件 | 自动无记录恢复→拒绝 | `internal/breaker/recovery_test.go`；`go test ./internal/breaker -run TestBreakerRecovery -v` |
| I-V36.P6 | `[新建] core:e2e/v2/circuit_breaker_test.go` · 注入演练 | 演练失败→阻断发布 | `go test ./e2e/v2 -run TestCircuitBreakerDrill -v` |

**恢复项**：否。**依赖**：V-02、V-17。

### V-37 · 事后 TCA

**实现策略**：analytics TCA 消费 broker 账本；结果回灌冲击模型；改进前后对照。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V37.P1 | `[改造] analytics:internal/analysis/tca.go` + `broker:internal/ledger` · `TCAReport` | 账本缺失→TCA 不可用 | `internal/analysis/tca_pipeline_test.go`；`go test ./internal/analysis -run TestTCAPipeline -v` |
| I-V37.P2 | `[改造] analytics:internal/analysis/tca.go` · 聚合维度 | 维度缺失→报告不完整 | `internal/analysis/tca_aggregate_test.go`；`go test ./internal/analysis -run TestTCAAggregate -v` |
| I-V37.P3 | `[改造] analytics:internal/analysis/tca.go` · 归因/残差 | 残差过大→标记异常 | `internal/analysis/tca_attribution_test.go`；`go test ./internal/analysis -run TestTCAAttribution -v` |
| I-V37.P4 | `[改造] core:pkg/marketimpact` · 成本模型回灌 | 无影响评估→拒绝更新 | `pkg/marketimpact/tca_feedback_test.go`；`go test ./pkg/marketimpact -run TestTCAFeedback -v` |
| I-V37.P5 | `[改造] analytics:internal/analysis/tca.go` · 改进对照 | 无对照→不宣称改进 | `internal/analysis/tca_improvement_test.go`；`go test ./internal/analysis -run TestTCAImprovement -v` |
| I-V37.P6 | `[改造] analytics:internal/analysis/report.go` · 月度报告 | 缺订单清单→报告不完整 | `internal/analysis/tca_report_test.go`；`go test ./internal/analysis -run TestTCAReport -v` |

**恢复项**：是（#6，V-37）。**依赖**：V-17、V-22。

### V-38 · 失效环境识别

**实现策略**：risk 建规则；analytics 做 OOS 验证；core 休眠状态与影子记录。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V38.P1 | `[改造] core:pkg/risk/regime.go` + `analytics` · 环境特征 | 特征缺失→不可判定 | `pkg/risk/failure_features_test.go`；`go test ./pkg/risk -run TestFailureFeatures -v` |
| I-V38.P2 | `[新建] risk:internal/rule/failure_regime.go` · `FailureRegimeRule` | 规则未校准→拒绝启用 | `internal/rule/failure_regime_test.go`；`go test ./internal/rule -run TestFailureRegime -v` |
| I-V38.P3 | `[新建] analytics:internal/analysis/failure_regime_study.go` · OOS 验证 | 无增益→保留观察不启用 | `internal/analysis/failure_regime_study_test.go`；`go test ./internal/analysis -run TestFailureRegimeStudy -v` |
| I-V38.P4 | `[改造] risk:internal/rule/failure_regime.go` · 滞后/确认 | 单日噪声触发→测试红 | `internal/rule/failure_hysteresis_test.go`；`go test ./internal/rule -run TestFailureHysteresis -v` |
| I-V38.P5 | `[改造] core:pkg/backtest` · 休眠期影子记录 | 无影子→无法复核 | `pkg/backtest/dormancy_shadow_test.go`；`go test ./pkg/backtest -run TestDormancyShadow -v` |
| I-V38.P6 | `[改造] risk:internal/event` · 审计/复盘 | 静默解除→测试红 | `internal/event/dormancy_test.go`；`go test ./internal/event -run TestDormancyAudit -v` |

**恢复项**：否。**依赖**：V-08、V-26。

### V-39 · MCP 工具边界

**实现策略**：agent 新建 MCP server 层；工具 schema/权限/沙箱/审计四件套；威胁模型测试。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V39.P1 | `[新建] agent:pkg/ai/mcp/server.go` · `McpToolSpec` | 未注册工具→拒绝 | `pkg/ai/mcp/server_test.go`；`go test ./pkg/ai/mcp -run TestServerTools -v` |
| I-V39.P2 | `[改造] agent:pkg/ai/tools/registry.go` · JSON Schema | Schema 不合法→拒绝注册 | `pkg/ai/tools/registry_test.go`；`go test ./pkg/ai/tools -run TestToolSchema -v` |
| I-V39.P3 | `[改造] kit/authz` + `agent:pkg/ai/mcp` · `ToolCapability` | 越权→拒绝并审计 | `pkg/ai/mcp/capability_test.go`；`go test ./pkg/ai/mcp -run TestToolCapability -v` |
| I-V39.P4 | `[改造] kit/sandbox` + `agent:pkg/ai/mcp` · 资源限制 | 沙箱逃逸→测试红 | `pkg/ai/mcp/sandbox_test.go`；`go test ./pkg/ai/mcp -run TestSandbox -v` |
| I-V39.P5 | `[改造] agent:pkg/ai/ratelimit.go` + `pkg/aistore` · 限额/审计 | 无限流→拒绝上线 | `pkg/ai/mcp/audit_test.go`；`go test ./pkg/ai/mcp -run TestToolAudit -v` |
| I-V39.P6 | `[新建] agent:internal/conformance/mcp_security_test.go` · 混淆代理/投毒 | 任一攻击成功→阻断 | `go test ./internal/conformance -run TestMCPSecurity -v` |

**恢复项**：否。**依赖**：V-02、V-40。

### V-40 · 原子 Skill

**实现策略**：agent 新建 skill 契约包；锁定参数由 core 回测接口强制；orch 执行；产物结构化。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V40.P1 | `[新建] agent:pkg/ai/skill/spec.go` · `RunBacktestSkill`、`DiagnoseBacktestSkill` | 契约缺字段→拒绝 | `pkg/ai/skill/spec_test.go`；`go test ./pkg/ai/skill -run TestSkillSpec -v` |
| I-V40.P2 | `[改造] agent:pkg/ai/skill` + core 回测接口 · 锁定参数 | 覆盖锁定→失败 | `pkg/ai/skill/locked_test.go`；`go test ./pkg/ai/skill -run TestLockedParams -v` |
| I-V40.P3 | `[改造] orch:internal/queue` + core · 宿主执行 | 宿主不可用→返回明确错误 | `internal/queue/skill_exec_test.go`；`go test ./internal/queue -run TestSkillExecution -v` |
| I-V40.P4 | `[改造] analytics:internal/analysis/report.go` + agent · 结构化产物 | 缺字段→拒绝返回 | `internal/analysis/skill_output_test.go`；`go test ./internal/analysis -run TestSkillOutput -v` |
| I-V40.P5 | `[改造] agent:pkg/ai/skill` · 版本/复现 | 版本缺失→不可复现 | `pkg/ai/skill/version_test.go`；`go test ./pkg/ai/skill -run TestSkillVersion -v` |
| I-V40.P6 | `[改造] agent:pkg/aistore` · 调用审计 | 无审计→拒绝上线 | `pkg/aistore/skill_audit_test.go`；`go test ./pkg/aistore -run TestSkillAudit -v` |

**恢复项**：是（#9）。**依赖**：V-39、V-25。

### V-41 · 多 Agent 制衡

**实现策略**：agent 新建辩论与经验库；loop 前置门；只在研发面，无下单权。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V41.P1 | `[新建] agent:pkg/ai/debate/roles.go` · 逻辑/对抗/Critic | 角色缺失→拒绝运行 | `pkg/ai/debate/roles_test.go`；`go test ./pkg/ai/debate -run TestRoles -v` |
| I-V41.P2 | `[新建] agent:pkg/ai/debate/protocol.go` · `HypothesisDebate` | 记录缺失→拒绝晋级 | `pkg/ai/debate/protocol_test.go`；`go test ./pkg/ai/debate -run TestProtocol -v` |
| I-V41.P3 | `[改造] agent:pkg/ai/loop/loop.go` · 辩论准入 | 未质询生成 AST→测试红 | `pkg/ai/loop/debate_gate_test.go`；`go test ./pkg/ai/loop -run TestDebateGate -v` |
| I-V41.P4 | `[新建] agent:pkg/ai/memory/store.go` · `ExperienceEntry` | 无来源→拒绝入库 | `pkg/ai/memory/store_test.go`；`go test ./pkg/ai/memory -run TestExperienceStore -v` |
| I-V41.P5 | `[改造] agent:pkg/ai/loop/proposer.go` · 经验检索 | 检索无 provenance→拒绝 | `pkg/ai/loop/memory_steer_test.go`；`go test ./pkg/ai/loop -run TestMemorySteer -v` |
| I-V41.P6 | `[改造] agent:pkg/ai/tools/sideeffect.go` · 无下单权 | 生成订单/改生产→拒绝 | `pkg/ai/tools/agent_boundary_test.go`；`go test ./pkg/ai/tools -run TestAgentBoundary -v` |

**恢复项**：是（#10）。**依赖**：V-39、V-40。

### V-42 · System One 路由

**实现策略**：core 新建 router；校准与融合有门槛；后处理接风控；失败回默认包。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V42.P1 | `[新建] core:pkg/router/encode.go` · `StatePayload` | 编码缺失→拒绝路由 | `pkg/router/encode_test.go`；`go test ./pkg/router -run TestStatePayload -v` |
| I-V42.P2 | `[新建] core:pkg/router/distribution.go` · `RoutingDistribution` | 概率和≠1→拒绝 | `pkg/router/distribution_test.go`；`go test ./pkg/router -run TestRoutingDistribution -v` |
| I-V42.P3 | `[新建] core:pkg/router/blend.go` · `ParameterBlend` | 不可组合→回退离散 | `pkg/router/blend_test.go`；`go test ./pkg/router -run TestParameterBlend -v` |
| I-V42.P4 | `[改造] core:pkg/risk` + risk 规则 · 冷静期/预算/边界 | 绕过风控→测试红 | `pkg/router/postprocess_test.go`；`go test ./pkg/router -run TestRouterPostprocess -v` |
| I-V42.P5 | `[改造] core:pkg/router` · 延迟/回退 | 超时→默认稳健包 | `pkg/router/fallback_test.go`；`go test ./pkg/router -run TestRouterFallback -v` |
| I-V42.P6 | `[新建] analytics:internal/analysis/calibration.go` · ECE/Brier/可靠性图 | 未校准→禁止融合 | `internal/analysis/calibration_test.go`；`go test ./internal/analysis -run TestCalibration -v` |

**恢复项**：是（#11）。**依赖**：V-43（V2 门禁）、V-35、V-33；ADR 必须 Accepted。

### V-43 · 三阶段准入

**实现策略**：champion/strategy 扩为阶段门禁；每级证据与身份冻结；回退演练。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V43.P1 | `[改造] core:internal/champion` + `strategy:internal/asset` · `StageGate` V1 | 五要素缺一→拒绝 | `internal/champion/v1_gate_test.go`；`go test ./internal/champion -run TestV1Gate -v` |
| I-V43.P2 | `[改造] strategy:internal/asset/promotions.go` · V2 门禁 | OOS 不达标→保持 V1 | `internal/asset/v2_gate_test.go`；`go test ./internal/asset -run TestV2Gate -v` |
| I-V43.P3 | `[改造] strategy:internal/asset` + `agent` · V3 门禁 | 蒸馏不达标→保持 V2 | `internal/asset/v3_gate_test.go`；`go test ./internal/asset -run TestV3Gate -v` |
| I-V43.P4 | `[改造] strategy:internal/asset` · 晋级/回退 | 回退依赖新级→测试红 | `internal/asset/stage_rollback_test.go`；`go test ./internal/asset -run TestStageRollback -v` |
| I-V43.P5 | `[改造] orch:internal/queue/evidence.go` · 证据账本 | 缺证据→拒绝晋级 | `internal/queue/stage_evidence_test.go`；`go test ./internal/queue -run TestStageEvidence -v` |
| I-V43.P6 | `[改造] strategy:internal/asset/hash.go` · 身份冻结 | hash 不可复现→拒绝 | `internal/asset/stage_identity_test.go`；`go test ./internal/asset -run TestStageIdentity -v` |

**恢复项**：是（#13）。**依赖**：V-44、V-13、V-25。

### V-44 · V1 阶段定义

**实现策略**：把 V1 五要素做成可验收清单；V1 冻结为默认基线；回退路径演练。

| 点 | 实现落点（仓/包/接口/数据结构） | 失败与降级 | 验收证据（路径；命令） |
|---|---|---|---|
| I-V44.P1 | `[改造] data:internal/lake` · 文件湖验收 | 无 PIT/不可导出→不通过 | `internal/lake/v1_acceptance_test.go`；`go test ./internal/lake -run TestV1Lake -v` |
| I-V44.P2 | `[改造] data:internal/timescale` · 宽表验收 | hypertable/回填缺失→不通过 | `internal/timescale/v1_acceptance_test.go`；`go test ./internal/timescale -run TestV1Timescale -v` |
| I-V44.P3 | `[改造] core:pkg/backtest` + `contracts` · 事件引擎验收 | 制度约束缺失→不通过 | `pkg/backtest/v1_engine_test.go`；`go test ./pkg/backtest -run TestV1Engine -v` |
| I-V44.P4 | `[改造] core:pkg/risk` + `risk` · 风控防火墙验收 | 任一闸门缺失→不通过 | `pkg/risk/v1_firewall_test.go`；`go test ./pkg/risk -run TestV1Firewall -v` |
| I-V44.P5 | `[改造] analytics` + core · OOS 正期望验收 | 未扣费/含退市缺失→不通过 | `internal/analysis/v1_oos_test.go`；`go test ./internal/analysis -run TestV1OOS -v` |
| I-V44.P6 | `[改造] core:internal/champion` · V1 基线/回退 | 未冻结→不得启动 challenger | `internal/champion/v1_freeze_test.go`；`go test ./internal/champion -run TestV1Freeze -v` |

**恢复项**：是（#13）。**依赖**：V-04、V-21、V-22、V-30~V-36。

## 2. 施工顺序与提交纪律

1. **W0 地基**：V-10 → V-28 → V-18/19 → V-02 → V-23/30。出口：契约与 PIT 测试全绿。
2. **W1 数据**：V-04/21 → V-05 → V-16 → V-31/32。出口：文件湖/宽表/身份/质量门可用。
3. **W2 特征与精验**：V-09 → V-11 → V-12 → V-22 → V-20。出口：零 DDL 因子 + 事件精验对拍。
4. **W3 验证与转正**：V-24~27 → V-13 → V-06~08 → V-14/15。出口：证据包 + 转正/回滚。
5. **W4 风控与执行**：V-33~38 → V-17 → V-03 → V-01。出口：执行闭环 + 决策账本。
6. **W5 治理与演进**：V-39~44。出口：MCP/Skill/辩论/路由/阶段门禁。
7. **W6 前端与证据**：ui 展示未评估、失败列、对照、回退态；贯穿各波。

**提交纪律**：一单一 commit，消息 `feat(scope): Vxx …` / `docs(scope): Vxx …`；跨仓任务按仓拆分；提交前 `git status` 确认无他人改动；推送后核对远端 SHA；工作树干净。

## 3. 证据索引与完整性自检

| 检查项 | 结果 |
|---|---|
| 高层设计 `V-xx.Pn` 是否全部有 `I-Vxx.Pn` | 是（见 §1，共 259 条） |
| 是否存在无上游的 `I-` 项 | 否 |
| 14 项恢复项是否写明现状/差距/新建或改造 | 是（§0.3） |
| 每条是否有失败/降级路径 | 是 |
| 每条是否有测试路径与命令 | 是 |
| 是否包含跨仓施工顺序 | 是（§2） |
| 是否改动业务代码 | 否；本轮仅设计文档 |

本轮已用脚本比对：高层设计 259 个 `V-xx.Pn` 与本文 259 个 `I-Vxx.Pn`，缺失 0、多余 0。工具化版本在实现轮次落为 `tools/check_design_trace.py`，不得以人工目测替代。

**计数校验命令**：
```bash
python tools/check_doc_counts.py   # 校验 44 节 / 259 个 I- 项 / 44 个 V- 节
python tools/check_design_trace.py # 校验 V-xx.Pn ↔ I-Vxx.Pn 双向存在
```

## 4. 实现设计的已知边界

1. 文中包路径基于 2026-12-01 的仓库布局；若实现时目录调整，必须在 `I-Vxx.Pn` 处同步更新，不得留下悬空路径。
2. 需要外部条件的项（TSFM 供应商、逐笔数据、实盘柜台）按「挂起 + 重开条件」处理，不得用 mock 冒充通过。
3. V-42 路由与 V-41 多 Agent 的启用必须以 ADR Accepted 为前提；未 Accepted 只允许离线研究，不得进入生产链。
4. V1 验收以 `E-V44-*` 五项证据为准；缺一项即不算 V1，不得用「后续补齐」宣称完成。
