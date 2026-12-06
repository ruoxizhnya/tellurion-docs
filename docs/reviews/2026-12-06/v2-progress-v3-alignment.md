---
status: active
type: review
last-verified: 2026-12-06
verified-by: "以 2026-12-01 V2 落地率/实现设计、core 真栈报告、六仓本地分支与代码只读取证复核；本轮未复跑各仓测试。2026-12-06 更新：docs 设计追踪分支已按授权合入 main；其余五支仍本地"
---

# V2.0 进度审查与 V3.0 对齐（2026-12-06）

> **结论先行**：V2.0 不是「90% 完成」。`237/263 = 90.1%` 只是**代码落点存在率**，`111/160 = 69.4%` 只是**判据入口率**，截至 2026-12-01，且端到端档无法统计。真实状态是**组件多、证据强弱不均、真栈 V1 未闭环**。
>
> V3.0 白皮书是**目标提案**，不是施工授权。原始审查轮只做承接设计与迁移计划，不修改业务代码、不合并 V2 后续分支；**2026-12-06 后续授权**仅把 docs 设计追踪分支合入 main（见 §6），其余五支仍本地，M0 业务仓实现不在本审查轮内。

## 0. 一页结论

1. **V2 三档必须分开读**：① 有实现 237/263；② 判据入口 111/160（另有 19 条产物型判据经人工核过，30 条仍判不了）；③ 端到端**没有按 V- 维度的统计口径**，不能折算成完成率。
2. **真栈五要素没有一项同时满足「可跑 + 有产出物」**：`file_lake`、`wide_table`、`event_engine` 在分析栈不可达；`risk_firewall` 只到「链路装配并拒绝」，四道门未被评估；`oos_and_identity` 机制可跑但身份不全。
3. **OOS 已经有真报告，结论是「策略未通过」**：50 只票池（含 20 只退市）、3 折、样本外 221 笔成交，`pass_rate=0`、`avg_test_sharpe=-1.3683`。**这是有价值的负结论，必须保留，不能洗成平台失败，也不能洗成通过。**
4. **V2 主阻断链未断**：S1 出口（隔离全栈 + LLM 配额 + 消耗授权）→ `hypothesis_source` → P1b → strategy 精验凭证写入面与冻结身份 → core V1 冻结。V1 冻结节仍是 `status: unfrozen`。
5. **六个 V2 后续分支中五支仍只在本地**：kit、agent、analytics、orchestration、broker 均未合 main、无 upstream；kit `v0.8.0` 未打 tag。**docs 设计追踪分支已按 2026-12-06 授权合入 main**（`b756469` + `8a012a5`，经 `5b1036a` 推送）。core 另有未提交评审报告与 `docs/TASKS.md` 改动，不能当已合入事实。
6. **V3 的承重对象尚未形成**：`ResearchSpec / UniverseSpec / LabelSpec / ResearchProtocol / StrategyDefinition / PortfolioPolicy / EvidenceBundle / ForwardPaper` 中，只有部分种子能力；没有一项达到 V3 要求的完整形态。
7. **V3 可以复用五类资产**：PIT 与快照、core `pkg/mining` 因子账本、strategy 制品与版本、core 确定性风控与执行账本、orchestration 证据三态与 Shadow、analytics 归因/TCA、agent 试验计数与记忆 provenance。
8. **第一项本轮已裁决的不是代码，而是口径**：平台验收与策略晋级分离。平台可以用负结论验收成功；champion 仍必须有预注册的样本外证据。见 [ADR-052](../../adr/adr-052-platform-acceptance-vs-strategy-promotion.md)（Accepted，非亲签）。

## 1. 审查基线与证据口径

### 1.1 四种事实不得混写

| 口径 | 本轮如何判定 | 不代表 |
|---|---|---|
| 本地实现 | 代码/类型/测试在**本地分支或工作区**存在 | 已合入、已发布、真栈可跑 |
| 有验证记录 | 仓内已提交的 `reports/v2/**` 有实跑、改坏即红或真库/真栈记录 | 本轮复跑过、端到端通过 |
| 已合入 | 目标提交在 `main` 历史里 | 已部署、已通过验收 |
| 已发布 | 有 tag / 镜像 / 部署记录 | 下游已升级、生产在用 |

本轮只读核对，**没有重跑**各分支测试（docs 设计追踪分支已合入，其专项也未复跑）、没有启动或触碰 `tellurion-next` 共享栈、没有修改其他 11 仓。凡引用既有证据，文中都写明「沿用既有证据，未复跑」。

### 1.2 证据来源

| 证据 | 用途 | 入口 |
|---|---|---|
| V2 落地率（2026-12-01） | 三档计数、分组表、30 条未判项 | [v2-0-landing-rate.md](../../design/v2-0-landing-rate.md) |
| V2 实现设计 | `I-` 落点、`E-` 判据、W0–W5 波次 | [v2-0-implementation-design.md](../../design/v2-0-implementation-design.md) |
| V2 高层设计 | 七层架构、三条真相源、V-12/V-22/V-33/V-36/V-39/V-42/V-44 重裁 | [v2-0-high-level-design.md](../../design/v2-0-high-level-design.md) |
| V2 目标架构 | P0a~P3 门禁、状态口径、真钱边界 | [v2-0-target-architecture.md](../../design/v2-0-target-architecture.md) |
| V3 白皮书 | 目标提案与章节覆盖对象 | [v3-0-target-design-whitepaper.md](../../design/v3-0-target-design-whitepaper.md) |
| 量化工作流 Review | 端到端 12 环节与独立验证要求 | [tellurion-v2-quant-workflow-review-2026-12-01.md](../../design/tellurion-v2-quant-workflow-review-2026-12-01.md) |
| core 真栈五要素 | `file_lake` / `wide_table` / `event_engine` / `risk_firewall` / `oos_and_identity` | `tellurion:reports/v2/E-V44-1/real-stack.md` |
| core OOS 报告 | 负结论、票池、扣费、身份缺口 | `tellurion:reports/v2/E-V44-2/oos.md` |
| core 台账 | S1、P1b、P1d、P2a 当前状态 | `tellurion:docs/TASKS.md` |
| orchestration 证据账本 | 三态读取、证据 kind、Shadow | `tellurion-orchestration:internal/queue/evidence.go`、`evidence_pack.go` |
| strategy 资产模型 | `Definition` / `Version` / `Artifact` 的真实边界 | `tellurion-strategy:internal/asset/model.go` |

跨仓可点击入口：core 真栈报告见 [real-stack.md](https://github.com/ruoxizhnya/tellurion/blob/main/reports/v2/E-V44-1/real-stack.md)，OOS 报告见 [oos.md](https://github.com/ruoxizhnya/tellurion/blob/main/reports/v2/E-V44-2/oos.md)，core 台账见 [TASKS.md](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md)，orchestration 证据账本见 [evidence.go](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/internal/queue/evidence.go)，strategy 资产模型见 [model.go](https://github.com/ruoxizhnya/tellurion-strategy/blob/main/internal/asset/model.go)。

## 2. V2.0 三档审查

| 档 | 机器可判 | 2026-12-01 结果 | 能证明 | 不能证明 |
|---|---|---|---|---|
| ① 有实现 | 是 | 落点代码存在 **237/263（90.1%）** | 「不是零文件」 | 判据会红、端到端可跑 |
| ② 判据入口在位 | 是（只证入口） | `-run` 正则匹配 **111/160（69.4%）**；产物型 19 条经人工核；30 条仍判不了 | 测试入口或报告存在 | 改坏会红、真数据/真栈 |
| ② 判据没走空 | 否（需人读/破坏验证） | 14 条空转逐条重判后：12 条真判据、2 条未建/已判不可判；后续轮次又补了 `E-V34-3` / `E-V43-1` 等 | 部分判据有破坏留痕 | 全量判据强度 |
| ③ 端到端可跑通 | 否 | **无按 V- 维度的端到端记录** | — | 任何「V2 完成率」 |

### 2.1 数字的正确读法

- `237/263` 的分母是 `v2-0-implementation-design.md` §1 可解析的 `I-` 行，不是 263 个已验收项。
- `111/160` 的分母是 `E-` 判据，不是 160 个已通过项；30 条「仍判不了」分别属于产物不在仓、缺破坏留痕、主体在他仓、明写未覆盖、门禁未建。
- **`E-V43-1` 仍不能通过，但不是 shadow/OOS 读面缺失**：该读面已建，`TestProductionStageSource_RealEvidenceStopsAtIdentityV1` 已证明 shadow/OOS 为 present；gate 仍停在 `strategy_identity`、`v1_elements` 等证据 absent。不能把「有测试名」当通过。
- **`E-V44-1` 明确写着「不得据此声称通过」**：截至本次复核，五要素仍没有一项满足完整判据；`oos_and_identity` 后来有 E-V44-2 的产出，但身份仍未闭环。

### 2.2 V2 一句话状态

> **组件面广、判据面不齐、真栈面未闭环、V1 面未冻结。** 任何单一百分比都不能回答「V2 做到哪」。

## 3. W0–W5 波次状态

| 波次 | 主题 | 代码/证据现状 | 状态 | 主要阻断 |
|---|---|---|---|---|
| **W0** | 契约冻结与地基 | contracts 新形状已发版；`pkg/state`/`pkg/feature` 最小切片；`e2e/v2` 已建成；契约与工具测试在仓 | **组件面基本完成，真栈未覆盖** | 守卫启用项、真栈 e2e 未跑 |
| **W1** | 数据双轨与目录 | data 有 lake writer/reader/manifest；钉版本库有 TimescaleDB；`dataset_snapshot_hash` 可读 | **代码落点存在，分析栈不可达** | 分析栈 data-service 未接 lake/Timescale；数据集读面 502 `dataset_snapshot_contract_invalid` |
| **W2** | 事件内核与制度执行 | `go` 内核可跑且同输入两次逐位一致；event kernel 代码存在；风控链路会拒绝 | **部分实现，真栈主门未过** | `kernel:"event_kernel"` → 400 `kernel not registered`；四道风控门未评估 |
| **W3** | V1 验收与证据链 | OOS 报告已产出；champion 身份机制已落但 `status: unfrozen`；TCA/对账/监控有局部证据 | **未通过** | OOS 负结论；`version_hash`/`artifact_hash` 全库为空；P1b 未过；strategy 两单 ⏸ |
| **W4** | 研究增强 | GBM/OU/HMM 估计器与校准/压力报告存在；合成数据有风格化检验 | **部分完成；两项正式挂起** | Hawkes / TSFM 未立项；真数据校准覆盖有限 |
| **W5** | 治理与演进 | MCP 只读、Skill 锁定、Agent 委员会/记忆有实现与证据；docs 追踪分支已合入，其余五支未合入 | **部分完成，分支部分** | `V-42` 路由未起步；`V-43.P2/P3` 被前置阻塞；UI 零 V2 落点 |

> W0–W5 的「完成」只按本表证据判断；不以 `I-` 行存在或单仓测试绿代替波次出口。

## 4. V1 五要素与真栈证据

| 要素 | 真栈结论 | 证据要点 | 能证明 | 不能证明 |
|---|---|---|---|---|
| `file_lake` | **absent** | data 容器无 parquet/lake；数据集读面 502；data 仓的 lake 是另一条部署 | 本栈不读湖 | Parquet 往返与身份 |
| `wide_table` | **absent** | 栈库只有 `plpgsql`；data-service `DATA_TIMESCALE_VERIFY=off`；钉版本库 15433 不在链路 | 能力可用但未接线 | hypertable + EXPLAIN 在本栈 |
| `event_engine` | **absent** | `kernel:"event_kernel"` 400 未注册；只有 `go` 日频内核可跑 | 同输入两次逐位一致 | 事件内核权威 |
| `risk_firewall` | **present（带保留）** | 订单被 422 `risk_rejected`；熔断读面 200 | 闸门链装配并拒绝 | 边界/流动性/冷静期/熔断四门被评估 |
| `oos_and_identity` | **机制可跑、身份未闭环** | WFA 200 + `oos_status=locked` + `oos_valid=true`；E-V44-2 的 50 只票池 3 折产出 221 笔样本外成交；但 `version_hash` / `artifact_hash` 空 | 锁、隔离带、负结论可产出 | 样本外绩效达标、策略版本身份 |

### 4.1 OOS 负结论必须保留

`E-V44-2` 的第二次真跑（50 只票池，含 20 只退市票）给出：

- `oos_status=locked`、`oos_valid=true`、`folds=3`，样本外成交 **78 / 76 / 67 = 221 笔**；
- `pass_rate=0`、`overall_pass=false`、`avg_test_sharpe=-1.3683`、`avg_test_return=-4.10%`；
- 同一报告仍是**有效平台侧 OOS 证据**（真跑、真锁、真成交、含退市），但**策略结论是未通过**。

**两件事必须分开**：

1. **平台侧**：能产出「锁齐全、有成交、含退市」的负结论，是平台可信度的正证据；
2. **策略侧**：这份报告不能用于 champion 晋级，也不能被改写成「跑通了所以合格」。

### 4.2 身份缺口是结构性的

- `quant.run_provenance` 749 行，`version_hash` / `artifact_hash` 非空行数均为 **0**；`engine_version=devel`。
- 根因：`momentum` 是编译进二进制的内置策略，`lookupStrategyGitHash` 只查插件 loader；没有 `.so` 就没有版本 hash。
- `risk_rules_hash` 也为空（本栈未接 risk 服务）。
- **影响**：`E-V44-3` 仍被挡；V1 冻结节只能覆盖 `run_spec_hash` + `dataset_snapshot_hash` 两维，不能声称「策略版本已冻结」。

## 5. 主阻断链

```mermaid
flowchart TD
    S1["S1 出口<br/>隔离全栈 + LLM 配额 + 消耗授权"] --> HYP["hypothesis_source<br/>AGENT-S2 ⏸"]
    HYP --> P1B["P1b<br/>产业链假设 + 完整验证"]
    P1B --> REG["strategy 精验凭证<br/>EVIDENCE-REGISTRATION ⏸"]
    REG --> FROZEN["strategy 冻结身份<br/>FROZEN-V1-IDENTITY ⏸"]
    FROZEN --> V1["core V1 冻结<br/>CORE-V2-P1D ⏸"]
    FILL["真实成交事实<br/>V-35 / V-42"] --> V1
    XTP["XTP / 真钱<br/>X6c ⏸"] --> FILL
    V1 --> V2GATE["V2 后续门禁<br/>P2a / P2b / V-42"]
    V2GATE --> V3["V3 承接<br/>M0–M4"]
```

### 5.1 链路逐项状态

| 节点 | 当前事实 | 性质 |
|---|---|---|
| **S1 出口** | `CORE-S1-EXIT-EVIDENCE` ⏸：唯一活跃全栈是共享 `tellurion-next`，无第二套隔离全栈；LLM key 只在共享容器；无消耗授权 | **外部前置，不是代码缺陷** |
| **`hypothesis_source`** | `AGENT-S2-HYPOTHESIS-SOURCE` ⏸；12 仓 grep 零命中；空值语义未定义 | 产品功能缺口 |
| **P1b** | `AGENT-V2-P1B-REDUNDANCY-EXISTING` 已收口，但 P1b 整体仍等 `hypothesis_source` | 未通过 |
| **精验凭证** | `STRATEGY-V2-P1D-EVIDENCE-REGISTRATION` ⏸；`validate` 不消费 5+1 verdict；写入面 A/B/C 未裁决 | 未通过，且**写入面未定义** |
| **冻结身份** | `STRATEGY-V2-P1D-FROZEN-V1-IDENTITY` ⏸；`active_version_hash` 存在但「活动版本 ≠ 冻结基线」 | 未通过 |
| **V1 冻结** | core `CORE-V2-P1D-FREEZE-V1` ⏸；机制半边 `CORE-V2-P1D-A-CHAMPION-IDENTITY` 已落，`docs/v1-champion.md` 为 `status: unfrozen` | 未通过 |
| **真实成交事实** | V-35 / V-42 受真实成交限制；XTP/真钱 X6c ⏸ | 挂起 |
| **V2 后续** | P2a 已落接线骨架、父单 ⏸；P2b/V-42 未立项；V-43.P2/P3 被门禁对象阻塞 | 未启动/挂起 |

### 5.2 不依赖 S1 可以先做的事

- V3 的**文档承接**：对象定义、owner 边界、身份链、迁移阶段（本轮范围）。
- V2 的**机制补强**：strategy 精验凭证写入面裁决、冻结身份机制、core 身份字段补齐（`version_hash` 走资产路径或构建期注入）。
- **旧证据兼容**：把 legacy/unfrozen 读面做出来；不依赖 LLM 配额。
- **不先做**：任何需要 100 轮真实实验、真钱、XTP 或生产参数包的工作。

## 6. 六个 V2 后续分支

> **2026-12-06 更新**：docs 设计追踪分支已按授权合入 main；其余五支仍**未合 main、无 upstream**，只证明「本地实现」，不证明「已合入/已发布」。

| 仓 | 本地分支 | 提交 | 内容 | 合入/发布状态 |
|---|---|---|---|---|
| docs | `ruoxizhnya-v2-design-trace-guard` | `b756469`、`8a012a5` | DD-02④ 静态校验、DD-03/04/05 收口、TC-01 回写 | **已合入 main**（`5b1036a` 合并提交，2026-12-06 推送） |
| kit | `ruoxizhnya-sandbox-capability-declaration` | `bfeb944`、`1f04850` | `SandboxCapabilities` 能力声明、v0.8.0 发版前置 | 需先合 main、再打 `v0.8.0` tag；下游 pin 另行升级 |
| agent | `ruoxizhnya-wire-json-tag-guard` | `f607bda` | walk-forward wire 消费侧守卫 | 需单独评审；与 V3 协议无冲突 |
| analytics | `ruoxizhnya-skill-report-schema` | `a9587ea` | `SkillReport` schema v1 | 需单独评审；V3 的 Label/评估可复用 |
| orchestration | `ruoxizhnya-skill-host-closeout` | `36e6dd8` | `ORCH-V2-P2D-SKILL-EXEC` 收口 | 需单独评审；V3 ForwardPaper 控制面可复用宿主 |
| broker | `ruoxizhnya-contracts-pin-doc-fix` | `0ad7371` | TC-01 ARCHITECTURE pin 方向订正 | 纯文档订正；不影响 V3 |

### 6.1 core 未提交项

- `tellurion:docs/TASKS.md` 有未提交修改；`reports/` 下有 13 份未跟踪评审报告。
- 这些是**工作区事实**，不是 main 能力；本轮不把它们当「已合入证据」，也不替 core 提交。

## 7. V2 余项的四种处置

| 处置 | 项 | 理由 |
|---|---|---|
| **继续完成** | S1 前置、`hypothesis_source`、strategy 精验凭证写入面、冻结身份、V1 冻结、`E-V44-3` 身份、真栈 lake/wide/event、四道风控门、UI 读面 | 这些是 V2 门禁的直接缺口，V3 不能绕过 |
| **可与 V3 并行** | V3 研究协议/研究对象的契约设计；EvidenceBundle 读模型；StrategyDefinition 聚合；deterministic PortfolioPolicy；Label/Universe 语义；UI 只读设计 | 不依赖 S1 真实实验，且能复用现有账本 |
| **继续挂起** | XTP/真钱、V-42 路由、V-43.P2/P3、Hawkes/TSFM/蒸馏、V-17 实盘到达账本写入 | 触发条件未到；不因 V3 白皮书提前解冻 |
| **在 V3 下重定义** | V-43/V-44 的单一成功定义、V-38 自动休眠、V-41 多 Agent 辩论、V-05 80/20、V-16 固定 24 项数据清单 | 与 V3 的平台/策略分离、正式退役、独立复核、按证据扩范围冲突 |

## 8. V3 全量覆盖矩阵（按白皮书 §1–§12）

**状态词表**：`已实现（有端到端）` / `部分（组件或单腿）` / `未实现` / `正式挂起` / `目标冲突或重定义`。
**证据口径**：类型存在只算「组件」；生产接线与端到端证据分开写；没有生产者的类型不写成「已实现」。

### §1 产品定位与成功定义

| V3 承诺 | 状态 | 现有落点/证据 | 缺口与不能声称 | 建议 owner |
|---|---|---|---|---|
| 平台成功与策略成功分离 | **目标冲突/重定义** | V2 V-44 仍把「样本外正期望」写进 V1；`E-V44-2` 负结论；ADR-052 已 Accepted（V3 语境） | 当前平台还没有把两层结论统一展示的读面 | docs + core + orchestration |
| 单人、自托管、日频 A 股 | **部分** | `SYSTEM-DESIGN` 与 V2 目标 non-goals 一致；Mock/Shadow/Paper 存在 | 真钱、SaaS、盘中实时仍挂起 | docs |
| 通过/失败/不可判三类结论 | **部分** | orchestration 证据三态 `present/absent/unavailable`；core 台账有「未覆盖/环境失败」 | 还没有策略级统一结论对象；策略晋级仍混用 | orchestration + strategy |

### §2 六项设计哲学

| V3 承诺 | 状态 | 现有落点/证据 | 缺口与不能声称 | 建议 owner |
|---|---|---|---|---|
| 完整策略中心化 | **未实现** | `strategy/internal/asset.Definition` 只是制品路由；`pkg/mining` 只是因子账本 | 没有聚合 `StrategyDefinition`；不能把 `Definition` 改名冒充 | strategy |
| 研究协议先于结果 | **未实现** | WFA 有测试窗锁、隔离带；agent 有试验计数 | 没有完整预注册：主指标、参数空间、停止规则、协议修订 | orchestration |
| 控制面/执行面隔离 | **部分（单腿强）** | `domain.IntentEnvelope` 无订单字段；core `pkg/risk.CheckOrder`；真栈 422 拒绝 | `risk_firewall` 四门未评估；控制面直连旁路未做全链审计 | core + risk |
| 语义一致、差异归因 | **部分** | 共享策略内核、Batch/Event 两内核代码存在 | 真栈 event kernel 未注册；Batch/Event 差异未在真栈归因 | core |
| 确定性基线优先 | **部分** | 日频 `go` 内核确定；规则/统计基线存在 | 学习型组合/模型未进入；高级模型仍挂起 | core + analytics |
| 范围经济服从证据 | **部分** | data 有成本台账（`E-V05-3`）；analytics 有贡献/冗余 | 没有「每个数据项→研究问题→边际贡献」的统一账 | data + docs |

### §3 端到端研究工作流

| V3 承诺 | 状态 | 现有落点/证据 | 缺口与不能声称 | 建议 owner |
|---|---|---|---|---|
| `ResearchSpec` 投资授权 | **未实现** | agent 有探索请求/任务队列，但不是版本化投资授权 | 无 research_id/version、无经济假设/反例/权限 | orchestration |
| 数据快照与 provenance | **部分** | `dataset_snapshot_hash`、`visible_at`、run provenance 三 hash | 真栈数据集读面 502；快照身份只覆盖部分语义 | data + core |
| `UniverseSpec` | **部分** | data `ResolveUniverse` 有 `as_of`、`universe_hash`、`PITEligible`；listing windows | 无完整成员规则、进出原因、版本化 `UniverseSpec` | data |
| `LabelSpec` | **未实现** | analytics 只有 regime 标签/评估标签，不是预测目标契约 | 无 return definition、horizon、purge/embargo 关联 | analytics |
| `ResearchProtocol` | **未实现** | WFA 窗口锁是种子；试验计数在 agent | 无完整协议冻结、修订、主指标预注册 | orchestration |
| 因子/信号模型 | **部分** | factor DSL、`pkg/mining` 账本、HMM/GBM/OU、DSL 表达式 | 无统一 `SignalModel` 生命周期；GDBT/DL 未建 | core + analytics + agent |
| `StrategyDefinition` | **未实现** | strategy Version/Artifact/active_version_hash | 无聚合策略对象；规则/组合/执行/成本/退出未进版本身份 | strategy |
| `PortfolioPolicy` + `RiskPolicy` | **部分** | `IntentEnvelope.TargetPortfolio`、`pkg/risk` 约束、risk 服务规则 | 无目标权重生成、调仓规则、成本/换手联合；risk 只做裁剪 | core + risk |
| Batch/Event | **部分** | go/event 内核、WFA、影子任务 | event kernel 真栈不可达；Batch 只有淘汰权的生产链未证 | core |
| `EvidenceBundle` | **部分** | orchestration 证据账本 + `evidence_pack` 三态（只 2 类） | 无 protocol_ref、reviewer、挑战、结论聚合；不能建第二本账 | orchestration |
| Shadow/Paper/人类批准 | **部分** | shadow job/evidence；`PaperSession` 确定性回放 | `PaperSession` 不是前瞻 paper；无批准阶梯/停止条件 | orchestration + core |
| 监控/归因/再验证/退役 | **部分** | core monitor（regime/drift）、analytics TCA/regime 研究 | 无实际 vs 预期成对、无再验证触发、无正式退役状态机 | core + analytics + strategy |

### §4 核心领域契约

| V3 契约 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| `ResearchSpec` | 未实现 | 无同名类型；agent 请求不是授权 | 字段/版本/审批/权限全缺 | orchestration |
| `UniverseSpec` | 部分 | data 有 universe resolve 与 `universe_hash` | 无成员规则/进出原因/内容 hash | data |
| `LabelSpec` | 未实现 | 无预测目标契约 | 期限、执行时点、停牌/退市、重叠标签全缺 | analytics |
| `ResearchProtocol` | 未实现 | WFA 锁、试验计数种子 | 主指标/参数空间/停止规则/协议修订全缺 | orchestration |
| `StrategyDefinition` | 未实现 | `asset.Definition`/Version/Artifact 是路由与制品 | 不能改义；需新聚合对象与独立 `definition_hash` | strategy |
| `PortfolioPolicy` | 部分（仅目标组合形状） | `IntentEnvelope.TargetPortfolio` 只接受权重 | 无 objective/risk model/rebalance/no-trade band | core |
| `RiskPolicy` 三层 | 部分 | `contracts/risk` 规则、core 裁剪/裁决、risk 规则真相 | 组合风险预算/执行前约束/最终裁决未统一对象化 | risk + core |
| `EvidenceBundle` | 部分（读模型种子） | orchestration `evidence.Pack` 三态 | 只覆盖 shadow/OOS 两类；无完整聚合 | orchestration |

### §5 逻辑架构与领域

| V3 承诺 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| 在现有骨架补策略/组合承重域 | **设计方向，未实现** | 12 仓拓扑不变；无新仓 | ADR-053 已确认 owner（Accepted，非亲签）；实现看 M0 设计 | docs + 各 owner |
| 领域职责分离 | **设计方向** | 各仓现有边界清楚 | ADR-053 已确认 owner（Accepted，非亲签）；实现看 M0 设计 | docs |
| Batch/Event 共享完整策略 | **未实现** | 两内核存在，但无共享 `StrategyDefinition` | 同版本、同语义、差异归因均未做 | core + strategy |
| 三条真相链 | **部分** | data 快照、core 决策/执行账、strategy 资产 | 策略版本身份缺失；不能声称三链闭合 | core + data + strategy |

### §6 验证、晋级与变更治理

| V3 承诺 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| 投资/技术双重复核 | **未实现** | agent 委员会/辩论存在，但不是独立验证 | 无独立 reviewer 身份、无技术复核证据链 | agent + orchestration |
| 与现有 5+1 的关系 | **部分** | 5+1 验证器与 verdict 存在 | 5+1 以因子为对象；未升级为策略级 | agent + analytics |
| 晋级阶梯 | **未实现** | V2 V-43 有 Draft→Champion 概念，`V-43.P2/P3` 挂起 | 无状态机、无每级出口/回退、无冻结制品 | orchestration + strategy |
| 变更控制 | **部分** | strategy 资产状态机、risk 规则 hash 设计 | `risk_rules_hash` 空；无策略/参数包变更审批 | strategy + core + risk |

### §7 AI 的三条路径

| V3 承诺 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| ML/DL 预测建模 | **部分** | HMM/GBM/OU 在 kit/analytics；无 GBDT/DL | 无模型制品/训练/校准/再训练完整链 | analytics + kit |
| 生成式信息处理 | **部分** | agent 有 LLM 工具/记忆；无知识截止护栏 | 原文/来源/可见时点/抽取版本缺失；知识截止泄漏未评估 | agent |
| Agent 研究自动化 | **部分（本地实现多）** | MCP 只读、Skill 锁定、委员会、记忆 provenance、试验计数、LLM 预算 | 无 protocol_ref/version 约束；分支未合入；Agent 自评不能替代复核 | agent + orchestration |
| 动态路由/蒸馏 | **正式挂起** | V-42 设计存在；参数包不存在 | 路由/校准/隐私 ADR 未立；蒸馏无训练链路 | core + analytics |

### §8 执行、Paper 与真实运营

| V3 承诺 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| 信号→目标组合→订单→成交 | **部分** | `IntentEnvelope`、`OrderIntent`、`PaperSession`、执行引擎、对账 | 无 `PortfolioPolicy`/`RebalanceDecision`；无真实成交事实 | core |
| Shadow/前瞻 Paper | **部分** | shadow job/evidence；`PaperSession` 确定性回放 | 前瞻 paper 控制面缺失；无停止条件/回退 | orchestration + core |
| 真钱运营 | **正式挂起** | broker Mock；X6c ⏸ | 券商重连/回报去重/对账/灾备/合规均未建 | broker + core |

### §9 监控、归因、再验证与退役

| V3 承诺 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| 实际 vs 预期 | **部分** | core monitor regime/drift；analytics TCA | 无前瞻 paper 的成对实际/预期视图 | core + analytics |
| 归因闭环 | **部分** | analytics TCA/regime/贡献/冗余 | 无策略级因子/行业/风格/个股归因闭环 | analytics |
| 再验证触发 | **未实现** | 无触发对象/规则 | 数据/标签/模型/策略变化未绑定再验证 | strategy + orchestration |
| 正式退役 | **部分** | strategy 资产 `deprecated` 状态 | 无 active→watch→reduced→suspended→revalidating→retired 状态机 | strategy + core |

### §10 演进路线与门禁

| V3 承诺 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| M0–M4 路线 | **M0 已授权；M1–M4 未授权** | [M0 实现设计](../../design/v3-0-m0-implementation-design.md)、[v3-0-migration-plan.md](../../design/v3-0-migration-plan.md) | M0 按设计执行；M1–M4 每阶段进入/出口/回退需单独评审 | docs + core |
| 统一结论口径 | **部分** | 证据三态、台账状态词存在 | 策略晋级未统一使用 pass/fail/inconclusive/environment/uncovered | orchestration + strategy |
| 范围膨胀处理 | **设计原则** | V3 §10.3 | 需落成评审清单 | docs |

### §11 从 V2 到 V3 的实质变化

| V3 承诺 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| 保留稳定能力 | **部分** | PIT、事件内核、指标、风控、证据三态 | 真栈未闭环；不能声称已稳定 | 各 owner |
| 升级为一级对象 | **未实现/部分** | 研究协议、StrategyDefinition、PortfolioPolicy 等 | 见 §4；均为新增承重对象 | 各 owner |
| 降为候选 | **设计结论** | 80/20、TSFM、Hawkes、System One、蒸馏 | 不删除，保持挂起 | docs |
| 纠正成功观 | **ADR-052（Accepted，非亲签）** | 平台/策略分离；V3 语境生效 | 不回溯改 V2 台账；V2 继续按 V-43/V-44 | docs + core |

### §12 追溯与后续承接

| V3 承诺 | 状态 | 现有落点/证据 | 缺口 | 建议 owner |
|---|---|---|---|---|
| Review 12 环节对应 | **已映射** | 本表 §1–§12；V3 白皮书 §12.1 | 需后续实现设计绑定 `I-`/`E-` | docs |
| 后续设计顺序 | **本轮执行** | 本审查 + 三份 V3 设计 + M0 实现设计 + ADR-052/053 | M0 最小切片已授权；M1–M4 未授权 | docs |

## 9. V3 可复用资产与真实缺口

### 9.1 可复用（只能作为「引用对象」，不能改名冒充）

| 资产 | 现有事实 | V3 用法 | 禁止 |
|---|---|---|---|
| PIT + 快照 | data `visible_at` 唯一执行；core `InfoSet` 断言 | `UniverseSpec`/`DatasetSnapshot` 引用 | 在 core 再建第二套 PIT |
| 因子账本 | core `pkg/mining` 唯一权威（ADR-045） | `SignalModel`/因子引用 | 升级成「策略账本」 |
| 策略制品 | strategy `Definition`/`Version`/`Artifact`/active hash | `StrategyDefinition` 引用 artifact/version | 把 `Definition` 改义成完整策略 |
| 风控与执行账 | core `CheckOrder`、`pkg/decision` 账本、执行/成交账 | `PortfolioPolicy` 之后的风险裁剪与订单意图 | 把组合构建塞进风控 |
| 证据三态 | orchestration `evidence_pack` + `evidence.go` | `EvidenceBundle` 聚合读模型 | 建第二本证据账 |
| Shadow | orchestration shadow job/evidence | M2 `ForwardPaper` 控制面种子 | 把确定性回放当前瞻 paper |
| 归因/TCA | analytics 只读分析 | M2/M3 监控与归因 | 接管运行时指标 |
| Agent 试验计数/记忆 | agent `TrialStats`、`ai.ai_costs`、`ai.experience` | M0 试验预算；M2 复核证据 | 让 Agent 自批 |

### 9.2 真实缺口（V3 承重对象）

| 对象 | 当前最接近的东西 | 为什么不够 | 应先做什么 |
|---|---|---|---|
| `ResearchSpec` | agent 探索请求/任务 | 没有投资授权、假设/反例、权限、版本 | 定义最小契约与审批 |
| `UniverseSpec` | data `ResolveUniverse` + listing windows | 没有完整成员规则/进出原因/版本 | 版本化规则 + 原因 |
| `LabelSpec` | analytics regime/评估标签 | 不是预测目标契约 | 定义 return/horizon/可交易性 |
| `ResearchProtocol` | WFA 窗口锁 + 试验计数 | 没有完整预注册/修订/停止规则 | 协议对象 + 修订坐标 |
| `StrategyDefinition` | `asset.Definition` + Version/Artifact | 只是制品路由 | 新聚合对象 + `definition_hash` |
| `PortfolioPolicy` | `IntentEnvelope.TargetPortfolio` | 只接受权重，不生成权重 | 确定性组合基线 |
| `EvidenceBundle` | `evidence.Pack` 两类 | 不是完整策略证据聚合 | 扩类 + 聚合读面 |
| 双重复核 | agent 委员会 | 不是独立验证 | reviewer 身份 + 技术复核 |
| `ForwardPaper` | `PaperSession` 确定性回放 | 不是前瞻运行 | 控制面 + 停止条件 |
| 再验证/退役 | asset `deprecated` | 不是完整状态机 | 生命周期对象 |

## 10. 结论与下一步

1. **V2 真实状态**：组件面广、判据面不齐、真栈未闭环、V1 未冻结；不能用 90.1% 回答进度。
2. **V2 负结论**：`E-V44-2` 是平台侧有效证据、策略侧未通过；保留负结论是 V3 平台成功定义的前提。
3. **V3 当前定位**：目标提案 + 承接设计；白皮书本身不是施工授权。M0 设计与最小切片已按 2026-12-06 批准计划授权；M1–M4 仍需单独评审/授权。
4. **第一项决策**：ADR-052 平台验收与策略晋级分离（已 Accepted，非亲签；本轮用户确认口径）。
5. **第二项决策**：ADR-053 领域 owner 与身份边界（已 Accepted，非亲签；M0 设计见 [M0 实现设计](../../design/v3-0-m0-implementation-design.md)）。
6. **不建议在 docs 会话做**：合并其余五支、发布 kit v0.8.0、把 V3 草案写成 `I-`/`E-` 台账；M0 业务仓实现由各自会话按设计执行。

## 11. 本轮附带订正与复现边界

### 11.1 附带订正（不改变计数/波次/判据）

- `I-V25.P2` / `E-V25-1` 的 shadow 落点在 V2 实现设计里仍指向已删除的 `pkg/backtest/walkforward/shadow_spec.go`，导致 `check_design_trace.py` 引用路径失败。已按 core 当前实现订正为 `contracts:shadow` + `pkg/backtest/shadow_caliber.go`，测试命令改为 `./pkg/backtest`；**未改 `I-`/`E-` 计数、波次、判据或任何旧结论**。这是一次 stale path 订正，不是把 V2 写成已完成。

### 11.2 复现边界

- 本轮只读证据：`v2-0-landing-rate.md`、`v2-0-implementation-design.md`、`v2-0-high-level-design.md`、`v2-0-target-architecture.md`、`v3-0-target-design-whitepaper.md`、`tellurion-v2-quant-workflow-review-2026-12-01.md`。
- 跨仓只读：`tellurion:reports/v2/E-V44-1/real-stack.md`、`tellurion:reports/v2/E-V44-2/oos.md`、`tellurion:docs/TASKS.md`、`tellurion-orchestration:internal/queue/evidence*.go`、`tellurion-strategy:internal/asset/model.go`、`tellurion-agent`/`tellurion-analytics` 相关台账。
- 未复跑：其余分支测试、core 全量测试、真栈。引用这些证据时按「沿用既有证据」处理；docs 追踪分支虽已合入，其专项也未在本会话复跑。
- 本文不是施工台账；任何 V3 工作必须另立工单并遵循 core 的施工纪律。
