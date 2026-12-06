---
status: evergreen
last-verified: 2026-12-06
verified-by: 2026-12-06 新增 ADR-052（平台验收与策略晋级分离，Accepted 非亲签）与 ADR-053（V3 领域对象 owner/身份边界，Accepted 非亲签，随 M0 前置批准），计数 53 / 077；此前 2026-12-01 新增 ADR-044~049（事件内核 / 因子账本 / 风控契约 / 存储拓扑 / 指标与 TCA / PIT），ADR-002 改标 Superseded by ADR-047；计数同步 49 / 077；同日再增 ADR-051（文件湖列式依赖 `parquet-go/parquet-go` v0.33.0）与 ADR-050（合约与数据模型四类型，经主任授权代裁 Accepted、非亲签），计数 51 / 077
---

# Architecture Decision Records (ADR) & Operational Decision Records (ODR)

> 本页仅作状态与导航索引。施工史、测量数据和实施记录由决策正文、archive 与 git history 承接；索引精简不修改任何决策正文、状态或决策含义。

## ADR Index — Architectural Decisions

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| [ADR-001](adr/adr-001-plugin-loading.md) | Dynamic Plugin Loading vs. Compiled Strategies | Accepted（人工编写的策略插件机制保留；AI 生成代码不加载不执行，见 ADR-024 §4） | 2026-03-24 |
| [ADR-002](adr/adr-002-timescaledb.md) | TimescaleDB vs. Vanilla PostgreSQL for OHLCV Storage | Superseded by [ADR-047](adr/adr-047-storage-topology-timescaledb-v1-gate.md)（V1 恢复 hypertable 硬要求） | 2026-03-24 |
| [ADR-003](adr/adr-003-background-worker.md) | In-Process Backtest vs. Background Worker | Accepted | 2026-03-24 |
| [ADR-004](adr/adr-004-scoring-method.md) | Rank-Based Composite Scoring vs. Portfolio Optimization | Accepted | 2026-03-24 |
| [ADR-005](adr/adr-005-strategy-config.md) | YAML Strategy Config vs. Database-Driven Strategy Config | Accepted | 2026-03-24 |
| [ADR-006](adr/adr-006-job-queue.md) | Job Queue Technology Selection | Accepted（PG-backed） | 2026-03-24 |
| [ADR-007](adr/adr-007-ai-sandbox.md) | AI Evolution Layer — Sandbox & Safety | **Accepted** (2026-06-11) | 2026-03-24 |
| [ADR-008](adr/adr-008-inter-service-comm.md) | Synchronous vs. Async Inter-Service Communication | **Accepted** (2026-06-11) | 2026-03-24 |
| [ADR-009](archive/superseded-adr/adr-009-speed-target-revision.md) | Speed Target Revision — Phase 1 Exit Criteria | Decided | 2026-03-25 |
| [ADR-010](archive/superseded-adr/adr-010-speed-architecture.md) | Speed Optimization Architecture — Phase 2 | Draft | 2026-03-25 |
| [ADR-011](adr/adr-011-vue-spa-frontend.md) | Vue 3 SPA as Official Frontend (Replacing Legacy HTML) | Accepted | 2026-04-11 |
| [ADR-012](archive/superseded-adr/adr-012-strategy-service-standby.md) | Strategy-Service Standby Decision | Closed（服务已删除，REV-16） | 2026-04-11 |
| [ADR-013](adr/adr-013-data-sync-enhancement.md) | Data Synchronization Enhancement | Accepted | 2026-05-03 |
| [ADR-014](adr/adr-014-strategy-framework-refactor.md) | Strategy Framework Refactor & Unified Interface | Superseded by ADR-020 §6 | 2026-05-04 |
| [ADR-015](adr/adr-015-ai-agent-architecture.md) | AI Agent Quantitative Research Architecture | Accepted | 2026-05-04 |
| [ADR-016](adr/adr-016-multi-source-data-architecture.md) | Multi-Source Data Architecture | Accepted | 2026-05-17 |
| [ADR-017](adr/adr-017-observability-and-auth.md) | Observability Stack + API Authentication (前置 Phase 4) | Accepted（鉴权/指标已落地；OTel 冻结） | 2026-06-11 |
| [ADR-018](adr/adr-018-test-and-async-safety.md) | Testing Architecture + Async Safety + Determinism | Accepted（-race/停机/确定性已落地；dockertest 不在 CI） | 2026-06-11 |
| [ADR-019](adr/adr-019-service-merge-ai-copilot.md) | Service 合并 + AI Copilot Sandbox 重构 | Accepted | 2026-06-11 |
| [ADR-020](adr/adr-020-engine-decomposition.md) | Engine God Object 拆分 + 函数式依赖注入 (含 Strategy 接口 ISP §6) | **Accepted** | 2026-06-11 |
| [ADR-021](archive/superseded-adr/adr-021-equitydeep-research-layer.md) | EquityDeep 纵向基本面研究层 — 双时间尺度层定位 + 契约式整合 | **Superseded by ADR-023** | 2026-09-15 |
| [ADR-022](archive/superseded-adr/adr-022-unified-research-platform.md) | 统一研究平台 — 单一数据面 + 双对等工作面 + 内容坐标证据 + 飞轮闭环 | **Superseded by ADR-023**（Proposed 期间即被取代，从未实施） | 2026-09-15 |
| [ADR-023](adr/adr-023-ai-experimenter-lab.md) | **AI 实验员 + 人类监督者实验室** — 三层模型（AI 编排 / 能力 / 数据）+ EquityDeep 数据底座 | **Accepted** | 2026-09-16 |
| [ADR-024](adr/adr-024-expression-as-execution-target.md) | **策略执行载体是表达式，LLM 生成的代码只是 artifact**；不做 `plugin.Open` | **Accepted**（2026-10-06 部分由 ADR-029 修订：表达式唯一载体→双轨；「不做 `plugin.Open`」及理由保留） | 2026-09-17 |
| [ADR-025](adr/adr-025-auth-exposure-publish-layer.md) | **P0-4 鉴权豁免的判据从「绑定地址」换成「发布层」** | **Accepted** | 2026-09-25 |
| [ADR-026](adr/adr-026-first-admin-bootstrap-and-spa-auth.md) | **首个管理员自助引导 + SPA 鉴权** | **Accepted** | 2026-09-25 |
| [ADR-027](adr/adr-027-modular-decomposition-to-independent-services.md) | 模块化拆解为独立服务 | **Superseded by [ADR-036](adr/adr-036-service-topology-and-readiness-gate.md)** | 2026-10-06（2026-10-26 被 036 取代） |
| [ADR-028](adr/adr-028-tiered-extension-of-strategy-expression-capability.md) | 策略表达能力分层扩展；定位由 ADR-029 调整为「轨道 A 的能力扩展」 | **Proposed** | 2026-10-06 |
| [ADR-029](adr/adr-029-ai-layer-2026-agent-practice-alignment.md) | AI 层 2026 agent 实践对齐 — 双轨执行载体（轨道 A 表达式 / 轨道 B WASM） | **Proposed** | 2026-10-06 |
| [ADR-030](adr/adr-030-draft-observed-improvements.md) | 观察到的改进点清单（vnpy/nautilus/本项目对比）—— 不取代任何 ADR，仅登记 | **Draft（未裁决）** | 2026-10-07 |
| [ADR-031](adr/adr-031-kernel-pluggable-nt-ready.md) | **内核可插拔 + 外围服务 NT-ready** —— buy vs build 路线 | **Accepted**（2026-10-14 决策门已裁决） | 2026-10-12 |
| [ADR-032](adr/adr-032-module-topology-and-coarse-grained-edge.md) | **模块拓扑与跨进程边界（原 D24 升格）** —— agent↔core 六类粗粒度 HTTP 动作 | **Accepted**（第 1 条被 [ADR-034](adr/adr-034-repo-topology-and-ladder.md) 局部替代，其余不变） | 2026-10-19 / 升格 2026-10-22 |
| [ADR-033](adr/adr-033-carrier-order-m0-market-first.md) | **执行载体落地顺序（原 D25 升格）** —— M0 市场级先行 | **Accepted**（正式载体仍是 ADR-029 §3 修订草案，本单不替它升格） | 2026-10-19 / 升格 2026-10-22 |
| [ADR-034](adr/adr-034-repo-topology-and-ladder.md) | **分仓拓扑与 S0~S3 阶梯（原 D29 升格）** | **Accepted**（§7 的 S1 形态已被 ADR-D31 替代，其余不变） | 2026-10-19 / 升格 2026-10-22 |
| [ADR-035](adr/adr-035-repo-inventory-and-naming.md) | **仓清单与命名（原 D30 升格）** | **Accepted**（M5 结论已由 ADR-036 取代，其余不变） | 2026-10-19 / 升格 2026-10-22 |
| [ADR-036](adr/adr-036-service-topology-and-readiness-gate.md) | **服务化目标拓扑：仓定位、服务就绪门与并行 MVP** | **Accepted** | 2026-10-26 |
| [ADR-037](adr/adr-037-factor-value-ownership.md) | **因子值按需求值，不设跨上下文写者** | **Accepted** | 2026-11-11 |
| [ADR-038](adr/adr-038-factor-derived-tables-ownership.md) | **因子派生表归属：`factor_returns` / `ic_analysis` 归 core** | **Accepted** | 2026-11-11 |
| [ADR-039](adr/adr-039-metric-authority-and-dual-implementation.md) | **指标权威：core 运行时权威，analytics 只读参考实现** | **Accepted** | 2026-11-11 |
| [ADR-040](adr/adr-040-risk-snapshot-single-source.md) | **风控快照形状唯一真相 = `contracts/risk`** | **Accepted** | 2026-11-11 |
| [ADR-041](adr/adr-041-ai-factor-tools-no-phantom-endpoints.md) | **AI 因子工具面：不新造端点** | **Accepted** | 2026-11-11 |
| [ADR-042](adr/adr-042-readonly-snapshot-and-coarse-screening-boundary.md) | **只读研究快照与粗筛边界** | **Accepted**（2026-11-30；六条待答问题由主任授权本轮代裁，非主任亲签） | 2026-11-30 |
| [ADR-043](adr/adr-043-provenance-readsurface-freeze-and-dataset-identity-openness.md) | **冻结读面与新数据源开放：provenance 读面不承载数据版本状态** | **Accepted**（2026-12-01） | 2026-12-01 |
| [ADR-044](adr/adr-044-event-kernel-replaces-daily-bar-authority.md) | **事件内核替换日频 bar 引擎的权威地位**（分阶段 parity，不并行两套权威） | **Accepted**（2026-12-01） | 2026-12-01 |
| [ADR-045](adr/adr-045-factor-ledger-single-authority.md) | **因子账本唯一权威 = core `pkg/mining`**；`strategy/internal/asset` 不承载因子生命周期 | **Accepted**（2026-12-01） | 2026-12-01 |
| [ADR-046](adr/adr-046-risk-rule-contract-extension-and-clipper-host.md) | **风控规则契约扩三族 + 裁剪器宿主 = core 进程内** | **Accepted**（2026-12-01） | 2026-12-01 |
| [ADR-047](adr/adr-047-storage-topology-timescaledb-v1-gate.md) | **存储拓扑：恢复 TimescaleDB hypertable 为 V1 硬要求**（Supersedes ADR-002） | **Accepted**（2026-12-01） | 2026-12-01 |
| [ADR-048](adr/adr-048-metric-authority-and-tca-writeback-boundary.md) | **指标权威落点与 TCA 回写边界**（ADR-039 补充） | **Accepted**（2026-12-01） | 2026-12-01 |
| [ADR-049](adr/adr-049-pit-single-implementation-and-infoset-guard.md) | **PIT 单一实现：data 读面执行 + core `InfoSet` fail-closed 断言** | **Accepted**（2026-12-01） | 2026-12-01 |
| [ADR-050](adr/adr-050-contract-data-model.md) | **合约与数据模型：`Instrument` / `Contract` / `TermStructure` / `ClauseState` 四类型、冲突判定与 `market.*` 映射**（`I-V16.P6` ADR 门禁） | **Accepted**（2026-12-01；经主任授权本轮代裁、非亲签，五项裁决见该 ADR §5） | 2026-12-01 |
| [ADR-051](adr/adr-051-parquet-lake-vendor.md) | **文件湖列式依赖 = `parquet-go/parquet-go` v0.33.0；mmap 零拷贝按 `B/op < 堆读 50%` 可证伪** | **Accepted**（2026-12-01） | 2026-12-01 |
| [ADR-052](adr/adr-052-platform-acceptance-vs-strategy-promotion.md) | **平台验收与策略晋级分离**：平台可用负结论验收成功，冠军仍需预注册 OOS；V2 工程门禁不回溯改写 | **Accepted**（2026-12-06；本轮用户确认口径，非亲签） | 2026-12-06 |
| [ADR-053](adr/adr-053-v3-domain-ownership-and-identity.md) | **V3 领域对象 owner 与身份边界**：聚合对象引用既有权威，不建第二账本；`StrategyDefinition` 是新聚合，不改义 `asset.Definition` / `pkg/mining` | **Accepted**（2026-12-06；主任批准 M0 前置，非亲签） | 2026-12-06 |

> **ADR-050 为授权代裁 Accepted**：主任 2026-12-01 授权本轮定案，按 ADR-042 同口径注明「非亲签」；五项开放口径的裁决（`contract_id` 全局唯一、`tenor` 词表、`ClauseState` 五态、跨仓枚举暂不并入等）见该 ADR §5。`I-V16.P6` 对 D-14/D-15/D-16/D-20 的阻塞状态随之改为「已裁决、可施工」。

> **状态唯一真相源**：上表是 ADR 状态的唯一维护处，本页不另设状态清单或状态变更日志；改状态只改对应索引行。
> **归档规则**：Superseded 文件通常移入 [`archive/superseded-adr/`](archive/superseded-adr/)；被大量在版 ADR 正文引用者可留原位，但须在文首与本表同时标注。

---

## ODR Index — Operational Decisions

| ODR | Title | Status | Category | Date |
|-----|-------|--------|----------|------|
| [ODR-001](archive/odr/odr-001-document-cleanup.md) | Document Cleanup Operation | Completed | Cleanup | 2026-04-09 |
| [ODR-002](archive/odr/odr-002-design-doc-audit.md) | Design Document Audit Framework | Completed | Audit | 2026-04-09 |
| [ODR-003](archive/odr/odr-003-agents-md-adoption.md) | AGENTS.md Adoption Decision | Completed | Migration | 2026-04-09 |
| [ODR-004](archive/odr/odr-004-verification-standard.md) | Verification Standard Definition | Completed | Process | 2026-04-09 |
| [ODR-005](archive/odr/odr-005-agents-md-v3-migration.md) | AGENTS.md v3.0 Migration to Template v2.0 | Completed | Migration | 2026-04-11 |
| [ODR-006](archive/odr/odr-006-document-consolidation.md) | Document Consolidation & TASKS.md Creation | Completed | Cleanup | 2026-04-11 |
| [ODR-007](archive/odr/odr-007-task-consolidation.md) | Task Consolidation & Document Migration | Completed | Migration | 2026-04-11 |
| [ODR-008](archive/odr/odr-008-next-steps-archive.md) | NEXT_STEPS.md Archival to docs/archive/ | Completed | Cleanup | 2026-05-03 |
| [ODR-009](archive/odr/odr-009-code-doc-audit.md) | 代码与文档对齐全面审查 | Completed | Audit | 2026-05-06 |
| [ODR-010](archive/odr/odr-010-code-doc-audit-2026-05-17.md) | 2026-05-17 全项目代码与文档一致性审查 | Completed | Audit | 2026-05-17 |
| [ODR-011](archive/odr/odr-011-multi-source-integration.md) | Multi-Source Data Integration (ashare-data-source-fetchers 整合) | Completed | Migration | 2026-05-17 → 2026-06-08 |
| [ODR-012](archive/odr/odr-012-comprehensive-code-review.md) | Sprint 5 — 全项目综合代码审查 | Completed | Audit | 2026-06-08 |
| [ODR-013](archive/odr/odr-013-comprehensive-audit-2026-06-11.md) | Sprint 6 — 全项目综合审查 | Accepted | Audit | 2026-06-11 |
| [ODR-014](archive/odr/odr-014-sprint6-spec-migration.md) | Sprint 6 对齐审查 Spec 文件迁移 + 合并回长效文档 | Completed | Migration | 2026-06-11 |
| [ODR-015](archive/odr/odr-015-p1-1-docs-consistency.md) | P1-1 文档一致化 — Strategy 接口 ISP 拆分 + Phase 3/4 编号统一 | Completed | Audit | 2026-06-12 |
| [ODR-016](archive/odr/odr-016-p1-3-live-limit-orders.md) | P1-3 LiveEngine 限价单 (Limit / Stop / Trailing) | Completed | Implementation | 2026-06-12 |
| [ODR-017](archive/odr/odr-017-p1-13-p1-14-ai-hardening.md) | P1-13 + P1-14 AI 研究闭环加固 | Completed | Implementation | 2026-06-12 |
| [ODR-018](archive/odr/odr-018-p1-5-p1-6-ashare-microstructure.md) | P1-5 + P1-6 A 股交易所微观结构 — 价格笼子 + 集合竞价 | Completed | Implementation | 2026-06-12 |
| [ODR-019](archive/odr/odr-019-p1-2-rbac-jwt-auth.md) | P1-2 + P1-8 RBAC + JWT auth + audit_logs | Completed | Implementation | 2026-06-12 |
| [ODR-020](archive/odr/odr-020-p1-11-copilot-sandbox.md) | P1-11 AI Copilot 进程隔离 sandbox | Completed | Implementation | 2026-06-12 |
| [ODR-021](archive/odr/odr-021-p1-15-service-merge-risk-execution.md) | P1-15 risk + execution 服务合并到 analysis | Completed | Implementation | 2026-06-12 |
| [ODR-022](archive/odr/odr-022-p1-26-execution-entity-consolidation.md) | P1-26 执行实体合并 | Completed | Refactor | 2026-06-12 |
| [ODR-023](archive/odr/odr-023-p1-29-alert-manager.md) | P1-29 AlertManager 风险告警 | Completed | Implementation | 2026-06-12 |
| [ODR-024](archive/odr/odr-024-p1-30-copilot-e2e.md) | P1-30 E2E AI Copilot 端到端 + SSE 契约 | Completed | Implementation | 2026-06-12 |
| [ODR-025](archive/odr/odr-025-p2-alert-integration.md) | P2 alert 接入 | Completed | Implementation | 2026-06-12 |
| [ODR-026](archive/odr/odr-026-p2-3-emergency-flatten.md) | P2-3 远程紧急平仓 kill-switch | Completed | Implementation | 2026-06-12 |
| [ODR-027](archive/odr/odr-027-p2-1-p2-2-export-compare.md) | P2-1 HTML 自包含报告导出 + P2-2 多策略对比 | Completed | Implementation | 2026-06-12 |
| [ODR-028](archive/odr/odr-028-p2-4-p2-5-p2-6-compliance.md) | P2-4 投资者适当性 + P2-5 异常交易监控 + P2-6 大额交易报告 | Completed | Implementation | 2026-06-13 |
| [ODR-029](archive/odr/odr-029-p2-7-divestment-engine.md) | P2-7 减持规则引擎 | Completed | Implementation | 2026-06-13 |
| [ODR-030](archive/odr/odr-030-p2-13-delisting-forced-liquidation.md) | P2-13 退市整理期 + 强制清仓引擎 | Completed | Implementation | 2026-06-14 |
| [ODR-031](archive/odr/odr-031-p2-14-take-profit.md) | P2-14 止盈三件套 | Completed | Implementation | 2026-06-14 |
| [ODR-032](archive/odr/odr-032-p2-15-corporate-action.md) | P2-15 公司行为 | Completed | Implementation | 2026-06-14 |
| [ODR-033](archive/odr/odr-033-p2-16-api-versioning.md) | P2-16 API 版本化 | Completed | Implementation | 2026-06-14 |
| [ODR-034](archive/odr/odr-034-p2-9-margin-trading.md) | P2-9 融资融券 + 做空 | Completed | Implementation | 2026-06-14 |
| [ODR-035](archive/odr/odr-035-p2-10-convertible-bond.md) | P2-10 可转债策略 | Completed | Implementation | 2026-06-14 |
| [ODR-036](archive/odr/odr-036-p2-11-options-pricing.md) | P2-11 期权定价 + Greeks | Completed | Implementation | 2026-06-14 |
| [ODR-037](archive/odr/odr-037-p2-12-hkex-northbound.md) | P2-12 港股通/北向因子 | Completed | Implementation | 2026-06-14 |
| [ODR-038](archive/odr/odr-038-p2-17-openapi-spec.md) | P2-17 OpenAPI 3.0 spec + Swagger UI | Completed | Implementation | 2026-06-14 |
| [ODR-039](archive/odr/odr-039-p2-18-p2-26-test-quality.md) | P2-18~P2-26 测试质量提升 | Completed | Implementation | 2026-06-14 |
| [ODR-040](archive/odr/odr-040-p2-27-p2-30-infrastructure.md) | P2-27~P2-30 基础设施 — WASM sandbox + EventBus + 跨日状态持久化 + Decimal | Completed | Implementation | 2026-06-14 |
| [ODR-041](archive/odr/odr-041-p2-31-p2-33-code-quality.md) | P2-31~P2-33 代码质量 | Completed | Implementation | 2026-06-14 |
| [ODR-042](archive/odr/odr-042-p1-4-xtp-broker.md) | P1-4 中泰 XTP 券商对接（SDK CGo binding 待接入） | Completed | Implementation | 2026-06-14 |
| [ODR-043](archive/odr/odr-043-comprehensive-audit-2026-06-29.md) | 全项目可维护性、模块化与测试覆盖综合审计 | Accepted | Audit | 2026-06-29 |
| [ODR-044](archive/odr/odr-044-s7-plan-archive-and-pattern-extraction.md) | S7 执行计划归档 + 工程模式提取 | Completed | Migration | 2026-07-01 |
| [ODR-045](archive/odr/odr-045-frontend-ai-component-deprecation.md) | 前端 AI 组件弃用 — Hermes Agent 替代 | Accepted | Cleanup | 2026-07-02 |
| [ODR-046](archive/odr/odr-046-hermes-agent-integration-decision.md) | Hermes Agent 集成决策 | Accepted | Migration | 2026-07-02 |
| [ODR-047](archive/odr/odr-047-equitydeep-integration-audit.md) | EquityDeep 集成审计 | Accepted | Audit | 2026-09-15 |
| [ODR-048](archive/odr/odr-048-top-level-product-redefinition.md) | 顶层产品重定义 | Accepted | Refactor | 2026-09-15 |
| [ODR-049](archive/odr/odr-049-adr-022-downstream-consistency.md) | ADR-022 下游一致性收口 | Completed | Audit | 2026-09-15 |
| [ODR-050](archive/odr/odr-050-p1-base-contract-landing.md) | P1 底座契约落地 — L0-2 `ingest.raw` / L0-3 Evidence API / L0-4 `research` schema | Completed | Implementation | 2026-09-15 |
| [ODR-051](archive/odr/odr-051-l0-1-single-ingest-entry.md) | P1 底座契约落地 — L0-1 单一摄取入口 | Completed | Implementation | 2026-09-15 |
| [ODR-052](archive/odr/odr-052-p1-contract-freeze-and-spot-check.md) | P1 底座契约收尾 — EQD-P0-1 契约冻结 + EQD-P0-2 抽检泛化 | Completed | Implementation | 2026-09-15 |
| [ODR-053](archive/odr/odr-053-p3-fundamentals-detail-table.md) | P3 计算面起步 — EQD-P1-1 `fundamentals_detail` 表落地 | Completed | Implementation | 2026-09-15 |
| [ODR-054](archive/odr/odr-054-dr-reverification.md) | P1 收口 — EQD-P3-2 文档漂移一致性复核 | Completed | Audit | 2026-09-15 |
| [ODR-055](archive/odr/odr-055-eqd-p1-2-vertical-factors.md) | P3 计算面 — EQD-P1-2 摄取链 + 纵向基本面因子 | Completed | Implementation | 2026-09-15 |
| [ODR-056](archive/odr/odr-056-fundamentals-table-consolidation.md) | P3 计算面收口 — EQD-P3-1 `fundamentals` / `stock_fundamentals` 表合并 | Completed | Implementation | 2026-09-15 |
| [ODR-057](archive/odr/odr-057-eqd-p2-1-research-profile-tool.md) | P4 飞轮打通起步 — EQD-P2-1 MCP 工具 `research.profile` | Completed | Implementation | 2026-09-15 |
| [ODR-058](archive/odr/odr-058-p5-1-retire-direct-providers.md) | P5 切片 1 — 封潜伏直连，退役 marketdata 直连 providers | Completed | Implementation | 2026-09-15 |
| [ODR-059](archive/odr/odr-059-p5-1-retire-datasource-switch.md) | P5 切片 2 — 退役运行时数据源切换门 | Completed | Implementation | 2026-09-15 |
| [ODR-060](archive/odr/odr-060-p5-1-frontend-evidence-api.md) | P5 切片 3 — Vue SPA 对接 L0 Evidence API | Completed | Implementation | 2026-09-15 |
| [ODR-061](archive/odr/odr-061-p5-1-slice-c-citation-evaluation.md) | 阶段 P5 切片 C 评估 — Research Engine 输出携 citation 元组 | Completed | Audit | 2026-09-16 |
| [ODR-062](archive/odr/odr-062-p5-1-bypass-residue-audit.md) | 阶段 P5 切片 B+D 评估+实施 — 旁路取数残留全量收口 | Completed | Audit | 2026-09-16 |
| [ODR-063](archive/odr/odr-063-e2e-runtime-forensics.md) | Sprint 8 e2e 运行时全套件取证 | Completed | Audit | 2026-09-16 |
| [ODR-064](archive/odr/odr-064-p5-3-spa-citation-coordinates.md) | P5-3 对接 L0 单一数据面 + Evidence API — SPA 消费 citation 坐标 | Completed | Implementation | 2026-09-16 |
| [ODR-065](archive/odr/odr-065-fullstack-static-review.md) | 全栈静态审查 2026-09 | Completed | Audit | 2026-09-21 |
| [ODR-066](archive/odr/odr-066-stitch-design-review-and-boundary-ruling.md) | Stitch 设计稿评审与产品边界裁决 | Accepted | Audit | 2026-10-13 |
| [ODR-067](archive/odr/odr-067-single-maintainer-trunk-commits.md) | 单人维护期允许直接提交 `main`（分支约定改判） | Accepted | Process | 2026-10-14 |
| [ODR-068](archive/odr/odr-068-audit-wave1-product-governance.md) | 第五轮全系统审查 · 产品与治理（W1） | Accepted | Audit | 2026-11-11 |
| [ODR-069](archive/odr/odr-069-audit-wave2-core-architecture.md) | 第五轮 · core 架构与契约（W2） | Accepted | Audit | 2026-11-11 |
| [ODR-070](archive/odr/odr-070-audit-wave3-backtest-correctness.md) | 第五轮 · 回测正确性（W3） | Accepted | Audit | 2026-11-11 |
| [ODR-071](archive/odr/odr-071-audit-wave4-agent-ai-risk.md) | 第五轮 · agent AI 风险（W4） | Accepted | Audit | 2026-11-11 |
| [ODR-072](archive/odr/odr-072-audit-wave5-security-reliability-deps.md) | 第五轮 · 安全 / 可靠性 / 依赖（W5） | Accepted | Audit | 2026-11-11 |
| [ODR-073](archive/odr/odr-073-audit-wave6-service-repos-frontend.md) | 第五轮 · 服务仓 / 前端逐仓巡检（W6） | Accepted | Audit | 2026-11-11 |
| [ODR-074](archive/odr/odr-074-rulings-on-nine-suspended-tasks.md) | 九条挂起任务裁决（退役 / 不做 / 保留 / 维持挂起） | Accepted | Process | 2026-11-13 |
| [ODR-075](archive/odr/odr-075-v2-four-rulings.md) | v2.0 四个裁决点（C-1 接线 / C-2 入 hash / P1c 归属 / 前置 ADR 起草顺序） | Accepted | Process | 2026-11-30 |
| [ODR-076](archive/odr/odr-076-p1b-block-and-p1d-p2a-split.md) | P1b 判外部阻塞 / P1d 与 P2a 拆两段 / P1c 收口 / B-05 只读解锁 | Accepted | Process | 2026-11-30 |
| [ODR-077](archive/odr/odr-077-real-money-gate-system-verification.md) | 真钱通道冻结：系统全面验证通过 + 主任明确启动前不接触真钱 | Accepted | Process | 2026-12-01 |

> ODR 正文均保存在 [`archive/odr/`](archive/odr/)；本表保留其状态、类别与日期，不另复制实施记录。

---

**索引规模**：ADR 51 条（ADR-001~051，含已归档 009/010/012/021/022；050 为经主任授权代裁 Accepted、非亲签）；ODR 77 条（ODR-001~077）。当前状态一律以上方索引表为准。
