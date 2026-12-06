---
status: active
last-verified: 2026-12-06
verified-by: 2026-12-06 补 V3 关系注记（V3 目标提案不取代本文；ADR-052 只对 V3 生效；V2 台账不回溯改写）；此前 2026-12-01 §8 补真钱重开的两层条件（ODR-077 + broker ADR-0005：裁决条件 = 系统全面验证通过 + 主任明确启动；开工前提 = P1~P5）；目标与门禁其余文字未改
---

# Tellurion v2.0 目标架构与演进门禁

> **V3.0 关系注记（2026-12-06）**：V3 白皮书与三份承接设计是**目标提案**，不自动取代本文；本文的 P0a~P3 门禁对 V2 工作继续有效。平台/策略两层验收只在 [ADR-052](../adr/adr-052-platform-acceptance-vs-strategy-promotion.md) 的 V3 语境生效，V2 的 V-43/V-44 台账不回溯改写。V3 承接见 [Vision 承接](v3-0-vision-register.md)、[目标架构](v3-0-target-architecture.md)、[迁移计划](v3-0-migration-plan.md)与 [V2 进度审查](../reviews/2026-12-06/v2-progress-v3-alignment.md)。

> **本文是唯一 v2.0 目标真相。** 除明确引用的现行边界外，全文描述的都是**目标**，不是已经完成的能力，也不授权施工。
>
> - **今天怎么运行**：看 [SYSTEM-DESIGN](../SYSTEM-DESIGN.md) 与 [REPO-MAP](../REPO-MAP.md)。
> - **产品进度到哪**：看 [ROADMAP](../ROADMAP.md)，不要用本文倒推阶段已完成。
> - **要做什么工单**：只认 [core `docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md)；本文不是施工台账。
> - **决策是否批准**：看对应 ADR。本文所需 ADR 在未 `Accepted` 前，不得当成已批准；未触发阶段不提前建设。

## 1. 目标与 non-goals

**唯一演进主线**：可信、可复现的研究 → 因果解释与策略宽度 → 冻结一个 V1 champion → 监控失效 → 可选的动态 challenger。

每一步都为下一步提供证据，而不是先搭一个“未来可能需要”的平台。V1 是默认安全状态；动态路由与模型蒸馏都可以永远不做。

**Non-goals**：

- 单人、自托管、日频研究；不做真钱实盘，不做 SaaS / 多租户，不做盘中实时交易循环。
- 不做多 Agent 投票或 arbitrator 仲裁；AI 不直接预测点位或绕过确定性执行链下单。
- 不用 Python 重写 Go core，不拆逐 bar / 逐笔热路径，不恢复因子缓存写者。
- 不把 core 的指标权威迁到 `analytics`，不为 v2.0 新增仓或复制一套指标口径。
- 不把白皮书中的厂商、时延、加速倍数或模型效果当成 Tellurion 的已验证结论。

## 2. 稳定内核：演进中不改变什么

| 稳定边界 | **目标**中继续遵守 |
|---|---|
| 总体原则与拓扑 | 沿用现行 [P1~P5](../SYSTEM-DESIGN.md#2-五条设计原则每条都有代价不是口号) 与 [12 仓地图](../REPO-MAP.md)；稳定优先于先进，未触发不建仓。 |
| 契约与执行 | `contracts` 只承载跨仓纯形状，零实现、零 DB、零配置；Go core 继续持有事件引擎、撮合、结算与热路径。 |
| 存储与求值 | 继续使用原生 PostgreSQL 与 schema 单一写者；因子在消费点按需求值，不恢复 `factor_cache` 写者。 |
| 数据归属 | core 自持 `quant` / `audit`；`run` 与 `ai` 分属编排和研究域，不把任务状态、运行真相与实验日志混成一份账。 |
| 指标与分析 | core 是运行时指标权威；`analytics` 只做独立、只读的参考与压力分析，不接管生产结果。 |
| 风控与编排 | 最终订单仍由 core 进程内 `risk.RiskEngine.CheckOrder` 裁决（接线状态 = P1a④，见 core `docs/TASKS.md`）；Hermes 是唯一编排者，5+1 验证器被调用，不自主循环。 |

具体依赖、数据归属和表粒度例外以现行文档为准；本文不重画 12 仓全表，也不复制端点或实现契约。

## 3. 一张目标链路

```text
PIT 快照 + provenance
        │
        ▼
确定性特征 ──► [可选] 向量粗筛：只有淘汰权
        │                         │ 幸存候选
        ▼                         ▼
core 事件精验与权威指标 ◄─────────┘
        │
        ▼
5+1 验证：缺输入 = 未评估，不等于通过
        │
        ▼
冻结一个静态、确定性的 V1 champion
        │
        └──── Phase 2 才开启旁路 challenger ────┐
             shadow：规则 / HMM 或 System One   │
             离散选包 + 保持 / 防抖              │
             与 V1、确定性基线同口径比较          │
             失败 / 超时 / 越界 ──► 回 V1 ◄──────┘
```

- **控制面**：研究、粗筛、资产选择、验证、监控和 challenger 评估。它只能选择已审资产与参数包，不能取得生产写权或直接发出不受约束的订单。
- **执行面**：core 完成事件精验、权威指标、同步风控与 Mock 报送；`risk` 提供规则真相。任何模型或 Python 侧车都不进入逐 bar / 逐笔裁决链。
- challenger 在 Phase 2 只能旁路；任何后续升级都须另行决策。V1 始终可用，回退不依赖 challenger 自身是否健康。

## 4. 仓级目标增量：只写变化

| 仓 | **目标**增量；未写出的现行职责不变 |
|---|---|
| [core](https://github.com/ruoxizhnya/tellurion) | 补齐经反例证明的可复现性缺口；保留精验、指标与最终 `CheckOrder`。仅在启动 V2 时增加确定性的选包执行、保持 / 防抖和 fail-safe 回 V1。 |
| [contracts](https://github.com/ruoxizhnya/tellurion-contracts) | 仅当至少两仓确需共享时，版本化调整快照身份、验证证据或选包结果的纯形状；不加入业务实现。 |
| [data](https://github.com/ruoxizhnya/tellurion-data) | 按真实痛点提供只读研究快照导出，复用 PIT 与快照身份；按 S3 增加低成本日频宽度，不计算因子、不写生产缓存。 |
| [strategy](https://github.com/ruoxizhnya/tellurion-strategy) | 登记通过精验的定义与版本、被冻结的 V1；仅在 V2 触发时管理已审参数包及其版本，不做参数优化或回测。 |
| [risk](https://github.com/ruoxizhnya/tellurion-risk) | 仅在 V2 触发时扩展选包保持 / 防抖、切换预算与防守回退的规则真相；逐笔同步裁决仍留 core。 |
| [orchestration](https://github.com/ruoxizhnya/tellurion-orchestration) | 按门禁调度重放、样本外、影子与前瞻 paper 对照，保留任务和证据坐标；不解释结果、不重算权威指标。 |
| [analytics](https://github.com/ruoxizhnya/tellurion-analytics) | 提供只读对照；仅启动动态路由时增加显式 `seed` 的 Block Bootstrap 等压力检验，不接管 core 指标。 |
| [agent](https://github.com/ruoxizhnya/tellurion-agent) | 维持 Hermes 单一编排，复用 5+1 验证并完整计数；按痛点接入可选 Python 粗筛，按门禁评估旁路 challenger。 |
| [ui](https://github.com/ruoxizhnya/tellurion-ui) | 展示证据、未评估项、环境失败及 V1 / challenger 对照与回退状态；不变成实时交易操作台。 |

`kit`、`broker`、`docs` 无 v2.0 目标增量；尤其 `broker` 继续维持 Mock 边界，真钱重开见第 8 节。

## 5. 关键契约

### 5.1 先复现，再扩展

复用现有 `dataset_snapshot_hash`、`visible_at`、`quant.run_provenance` 的三 hash、`seed` 及生效参数 / 执行口径，不新建 Manifest 表，不另造通用 PIT 框架。

**只有实证缺口才修**：先用重放、未来数据反例或性能测量证明缺口，再做最小修正；跨仓形状仍走契约版本纪律。hash 能标识输入，不应被夸大成对所有未覆盖语义的自动证明。

### 5.2 向量粗筛只有淘汰权

粗筛可删除低信噪比或高冗余候选，但不能直接转正、改变回测结论或替代 core 精验；core 的精验与指标权威不变。

Python 侧车只读研究快照，**无生产写权**。不承诺“100x”等未测加速，只报告同数据、同硬件、同口径下可复测的吞吐与淘汰质量。

### 5.3 V1 与 5+1 验证不重建

V1 是**一个**静态、确定性的 champion，不要求凑出 3～5 套参数包。冻结的是可复现资产与基线，不是一个“参数高原库”建设任务。

试验数必须包含失败与人工重试，不得只报成功或静默重试后清零。现有 5+1 验证器已经存在；输入不足时相应维度是“未评估”，不是通过。优先接通与补齐证据，不重建另一套验证框架。

### 5.4 动态路由先离散、可回退

默认是**离散选包 + 保持 / 防抖 / 冷静期**，不默认采用 `θ = ΣPθ` 的连续融合。归一化权重不等于校准概率；若未来要做概率融合，必须另证参数可组合性、样本外校准与扣费后收益。

规则 / HMM 确定性基线优先，System One 只是可选 challenger 且厂商无关。向外部推理方发送 `StatePayload` **默认禁止**；确需启用，必须先通过隐私与决策权 ADR。无论谁选包，最终订单仍过 core `CheckOrder`。

### 5.5 MCP / Skill 不是安全边界

MCP 与 Skill 只是工具接口和使用规约，不授予信任。认证授权、权限 / RBAC、沙箱、审计与副作用准入必须由宿主和服务端执行；模型输出、工具描述或本地提示词都不能替代这些硬约束。

## 6. 九段演进门禁

主顺序为 `P0a → P1a → P1b → P1c → P1d → P2a → P2b`。P0b 是可选旁路，不阻塞 P0a；P3 独立可选。每项只交最小证据，失败即回退，不用后续阶段的成果倒灌补证。

| 门禁 | 最小范围与通过证据 | 回退 |
|---|---|---|
| **P0a · 最小 S1** | 沿用 core [`CORE-S1-EXIT-EVIDENCE`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md) 的隔离全栈与真实依赖口径：无人干预连续 100 次实验，留逐轮终态、run id 与可审阅摘要；环境失败单列，不能包装为策略成功。 | 留在当前回路修缺陷；不以 mock、静默重试或额外增强伪造出口。 |
| **P0b · 单项增强** | 只针对已测得的真实痛点选一项增强，留痛点测量与前后对照；不得打包多项，也不得成为 P0a 前置。 | 痛点未证实就不做；增强无效即摘除，回 P0a 最小回路。 |
| **P1a · 四项最小可信证据** | **仅四项**：① provenance 可读；② 同一冻结输入重放结果逐位一致；③ 构造 `visible_at` 未来数据反例且其不可见；④ Mock 报送前被拒绝时 broker 调用次数为零。 | 任一失败即停止转正，只修对应证据链；不借机新建通用框架。 |
| **P1b · 原 S2 出口** | 至少 1 个从产业链假设出发的因子完成完整验证，并带 `hypothesis_source` 因果来源。 | 来源或验证不完整则不转正、不宣称 S2 完成，留在本门。 |
| **P1c · 原 S3 出口** | 新增策略与已有策略滚动相关性 `< 0.5`，且回测 universe 含退市标的。 | 拒绝高重复或有幸存者偏差的增量，保留既有策略集。 |
| **P1d · 冻结一个 V1** | 冻结 1 个静态、确定性的 champion 及其身份与对照口径，作为后续唯一默认基线；不要求参数包数量。 | 无法形成可复现基线就没有 V1，不进入 Phase 2。 |
| **P2a · 先原 S4** | 先让 regime + drift 接入主流程、策略健康度周报可回答原 S4 两问。**仅启动动态路由时**，才增加带 `seed` 的 Block Bootstrap 与规则 / HMM 确定性基线。 | 只做监控即可停于此；新增验证失败则关闭动态路由，保留 S4 与 V1。 |
| **P2b · challenger 对照** | 严格按影子 → 前瞻 paper 排序；预注册**一个**扣费主指标与风险约束，在同窗口、同成本下同时比较 V1 和确定性基线。达标才允许另立后续评审，不自动替换 V1。 | 未达标、证据中断或风险越界即保持 / 恢复 V1，不进入真钱。 |
| **P3 · 可选 V3 研究** | 仅当 V2 长期有效，且隐私、成本或延迟出现实测瓶颈时，研究蒸馏 / DPO；采用“收益与风险非劣 + 预登记运维指标改善”的门禁，不把提高 alpha 作为蒸馏的必然目标。未触发则不立项。 | 未达到非劣或运维改善条件就保留 V2；V2 失效则回 V1，不以研究模型兜底。 |

## 7. 门禁使用规则

- 门禁证明“可以进入下一步”，不证明收益未来持续，也不替代代码评审、测试或 ADR。
- 每个阶段保存原始证据与失败分类；没有执行就写“未覆盖”，不能写“通过”。
- 范围膨胀时删范围，不降低证据标准；一个门禁只解决其表内问题。

### 7.1 统一状态口径

- **通过**：本门表内证据全部存在且可复核，不包含下阶段成果。
- **未通过**：已经执行，但任一判据失败；按表内路径回退。
- **未覆盖**：未执行或缺少输入；如实记录原因，不折算成通过。
- **环境失败**：依赖或资源故障单列，既不是策略失败，也不是策略成功。

状态只描述证据，不描述信心；人工口头认可不能补齐缺失的机器证据。

## 8. 未来真钱重开时才适用

完整订单生命周期、broker 重连、回报去重与对账、恢复和灾备，都是未来真钱工程的必需范围，**不进入 P0～P2 的前置条件**，也不得借 v2.0 提前复活。

真钱重开受 [broker ADR-0003](https://github.com/ruoxizhnya/tellurion-broker/blob/main/docs/adr/0003-真钱通道暂不实施与重开条件.md) 与 [ODR-077](../archive/odr/odr-077-real-money-gate-system-verification.md) / [broker ADR-0005](https://github.com/ruoxizhnya/tellurion-broker/blob/main/docs/adr/0005-真钱通道重开条件-系统全面验证与主任启动.md) 共同约束：**裁决条件 = 系统全面验证通过 + 主任明确启动**（两条同时成立）；**开工物理前提 = P1~P5 逐项取证**（原 ADR-0003 条件，不放宽）。两层都成立后另立 X6c 工单并另立真钱形态 ADR。Mock 全绿、外部条件到手或上游正式版发布都**不**自动解冻。

## 9. 所需决策：最小 ADR 清单

以下只是待裁决主题，不是已存在或已批准的 ADR。**状态（2026-11-30 更新）**：① 已落为 [`ADR-042`](../adr/adr-042-readonly-snapshot-and-coarse-screening-boundary.md) `Accepted`（经主任授权本轮代裁，非亲签）；② 已判定「不起草」并入触发式登记（触发链见下行）；③ 未起草。

| 触发时机 | 最小 ADR 主题 | 状态 |
|---|---|---|
| 只读研究快照 / 粗筛确有实证需求时 | **只读研究快照与粗筛边界**：快照身份、PIT 复用、侧车只读、粗筛仅淘汰及 core 权威不变。 | **Accepted**（ADR-042，2026-11-30 授权代裁） |
| 启动动态路由前 | **动态选包、隐私、校准与回退**：离散默认、防抖、外部 `StatePayload` 禁令、校准证据、决策权与 fail-safe 回 V1。 | 未起草（**2026-11-30 判定：不起草**，触发未到——`CORE-V2-P2A-MONITOR-WIRING` ⏸ → P1d ⏸ → P1b ⏸ → `CORE-S1-EXIT-EVIDENCE` ⏸；且无校准证据。立项条件 = P2a 通过 + 可复核校准证据） |
| 仅 P3 触发时 | **V3 蒸馏准入**：长期 V2 证据、实际瓶颈、轨迹使用边界与对照退出条件。 | 未起草（不触发不立） |

修改既有能力若不跨仓、不搬移代码或数据所有权，不强行新立 ADR，按 owner 仓评审执行；触及既有 Accepted 决策或跨仓边界时，仍须遵循 ADR 只增不删与取代流程。

## 10. Coding agent 读取顺序

1. 先读 [core `docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md)：确认确有工单、范围与前置；不要从本文自行造单。
2. 读[本仓 `AGENTS.md`](../../AGENTS.md)：确认跨仓引用、文档边界与检查纪律。
3. 只读 [SYSTEM-DESIGN](../SYSTEM-DESIGN.md) / [REPO-MAP](../REPO-MAP.md) 的相关节，建立今天的依赖与所有权基线。
4. 回到本文，只读工单所处阶段、稳定边界和所需 ADR 状态；后续阶段不是本单范围。
5. 用 [SERVICE-INDEX](../SERVICE-INDEX.md) 找 owner 仓与边界入口，不从仓名猜实现位置。
6. 依次读 owner 仓 `AGENTS.md`、`ARCHITECTURE.md`、`db-schema.md`、`api-schema.md`、`dataflow.md`；core 改读 [`ARCHITECTURE.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/ARCHITECTURE.md)、[`SPEC.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/SPEC.md)、[`openapi.yaml`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/openapi.yaml) 与[内联 DDL](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/postgres.go)。
7. 最后读代码与测试，先证伪工单前提，再在已授权范围内实施和验证。

**冲突即停**：工单、现行文档、本目标、ADR 或代码互相冲突时，停止施工并报告冲突与证据；不得自行选择有利解释，也不得先改代码再补决策。

## 11. 历史研究输入

[原 v2.0 白皮书](v2-0-target-design-whitepaper.md)（2026-12-01 由 archive 移入本文档目录）仅是历史研究输入，其中的通用蓝图、性能数字、厂商示例与参考代码都不是 Tellurion 的现行事实或施工依据。

施工依据只能来自已授权工单、现行 owner 契约、有效决策与可复核证据；本文负责约束目标与门禁，不替代它们。
