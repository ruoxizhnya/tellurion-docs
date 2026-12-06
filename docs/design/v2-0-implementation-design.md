---
status: draft
type: design
last-verified: 2026-12-06
verified-by: 2026-12-06 订正 I-V25.P2 / E-V25-1 的 shadow 落点（旧 walkforward `shadow_spec` 文件已删除，实现下沉 contracts 并接回 `pkg/backtest/shadow_caliber.go`）；此前 2026-12-01 全量重写：现状列逐条对 12 仓代码取证（go list / git ls-files / git grep），波次改为 DAG，验收绑 159 条 E-Vxx-n；未改业务代码
---

# Tellurion V2.0 实现设计（I-V01.P1 ~ I-V44.P7）

> **上游**：[高层设计](v2-0-high-level-design.md) 的 `V-xx.Pn`；[Vision 清单](v2-0-vision-register.md) 的 `V-xx`；最高裁决是 [ADR-044~049](../adr/)（均 Accepted，2026-12-01）。
>
> **本文只回答四件事**：这一点在**哪个仓/哪个包**落地（落点）、**现状是什么**（实测取证）、**现在做还是挂起**（状态）、**怎么证明做完**（验收，绑 `E-Vxx-n`）。
>
> **不可越界**：本文不改高层设计、不改 ADR、不改业务代码。与高层或 ADR 冲突时，以 ADR 为准，其次高层；本文只做承接与订正，不回写上游。

## 0. 施工总纲

### 0.1 取证基线（2026-12-01 实测）

**取证方法（可复跑）**

- 包存在性：在各仓根目录执行 `go list ./...`，或 `git -C <repo> ls-files <path>`；
- 文件与行号：`git -C <repo> grep -n <symbol>`；
- 前端脚本：`Get-Content tellurion-ui/web/package.json`（真实脚本见 §0.5）；
- 时点与对象：2026-12-01，`C:\Users\ruoxi\Workspace\` 下 12 仓当前工作树。

**表 0-1 · 既有能力（实测存在，可 `[复用]` 或 `[改造]`）**

| 仓 | 实测存在的关键包/文件（路径:行） | 对设计的含义 |
|---|---|---|
| core | `pkg/backtest/engine.go:1271`（日频 `for i, date := range tradingDays`）、`engine_daily.go`；子包 `tracker/state/metrics/walkforward/batch/execution/reporting/workers` | 现行权威是日频循环；**事件内核不存在**，V-12 是换内核 |
| core | `pkg/backtest/tracker/tracker.go`、`pkg/settlement/settlement.go:23/36/48`（`IsFlat`/`RollOver`/`SellableQty`）、`tracker/tracker_t1_test.go` | T+1 已具备；状态机 owner 是 tracker，不是 `pkg/settlement`/`pkg/portfolio` |
| core | `pkg/marketimpact/market_impact.go:47`（`impact = sigma*sqrt(Q/ADV)*lf`） | 平方根冲击已具备 |
| core | `pkg/execution/cost.go:139`（`Commission`）、`:86`（`SlippagePrice`）、`pkg/trading/paper_cost.go` | 费用/滑点核算已具备 |
| core | `pkg/backtest/metrics/performance.go:119/163/237`（`CalculateMaxDrawdown`/`CalculateSharpeRatio`/`CalculateCalmarRatio`） | 指标唯一定义落点（ADR-048 D1） |
| core | `pkg/risk/checkorder.go:149`、`policy.go:106`（`PolicyFromSnapshot`）、`regime.go`（均线+波动规则） | 订单裁决、快照策略、规则 regime 已具备 |
| core | `pkg/expression/{parser,ast,evaluator,registry,operators,derive}.go` | DSL 骨架已具备；无 `limits.go`、无版本/hash |
| core | `pkg/mining/{pipeline,registration_book,governance,snapshot}.go`、`pkg/storage/{factor_registration,mining}.go` | 海选与因子账本雏形已具备；需按 ADR-045 接线 |
| core | `pkg/backtest/state/{state,state_store,persistence}.go` | 是 **run 状态持久化**，不是市场状态机 |
| core | `internal/champion/champion.go:34/38`（`StatusUnfrozen`） | 身份七项已定义，冻结未执行 |
| core | `internal/repoguard/*.go`（40 个测试，含 `backtest_live_isolation_test.go`） | 守卫包只有测试；可扩静态护栏 |
| core | `e2e/{backtest_live,guard,tests}` | **无 `e2e/v2`**，跨仓测试床需新建 |
| data | `internal/{serving,schema,ingest,normalize,store,sync,evidence,httpapi,assembly}`；`serving/export.go`（仅 JSON，拒绝 CSV）；`schema/visible_at.go:104`（`GateClass`）；`normalize/pit.go` | 数据面读面与 PIT 已具备 |
| analytics | `internal/analysis/{attribution,benchmark,correlation,metrics,montecarlo,report,rolling,sensitivity,stats}.go` | **无 tca/pbo/plateau/calibration/capacity/shadow/stress/tsfm** |
| broker | `internal/{ackstore,gateway,reconcile,httpapi}`；`ackstore/ddl.go:24`（`broker.order_acks`）；`reconcile/reconcile.go` | **无 ledger**；订单/成交在内存 |
| risk | `internal/{rule,breaker,event,httpapi,pgstore}`；规则类型冻结 4 类（`contracts/risk/snapshot.go:52-62`） | **无 cooldown/turnover/overnight/blacklist/clipper** |
| orch | `internal/queue/{artifacts,evidence,worker,model,ddl}.go`；`evidence.go:43/92`、`artifacts.go:22/76` | 证据/产物账本已具备 |
| strategy | `internal/asset/{model,promotions,validate,hash,pgstore}.go`；`hash.go:41/68` | 策略制品生命周期；**不承载因子生命周期**（ADR-045 D2） |
| agent | `pkg/ai/{tools,loop}`、`pkg/ai/ratelimit.go`、`pkg/ai/tools/sideeffect.go:13/95`、`pkg/aistore` | 工具注册与副作用分类已具备；**无 mcp/skill/debate/memory** |
| contracts | `domain/market/`（包目录：`types.go`/`visibility.go`/`provider.go`/`frequency.go`）、`domain/factor.go`、`run/run.go`、`engine/*`、`risk/snapshot.go`、`conformance/`（含 `conformance_test.go`） | **无 `intent.go`、`feature.go`** |
| kit | `auth`、`authz/policy.go`、`sandbox/runner/runner.go:61`（自述无网络隔离）、`statistics/{basic,correlation,percentile,regression}.go` | **无 process 估计器**；沙箱网络隔离未支持 |
| ui | `web/package.json`：`dev/build/preview/lint/typecheck/test/test:watch/test:coverage` | **无 `test:unit`**；测试用 `npm test -- <pattern>` |

**表 0-2 · 审查反例订正（原稿四张表失真的根因，逐条改口）**

| 审查反例 | 原稿写法 | 实测事实 | 本文订正 |
|---|---|---|---|
| `e2e/v2` | 多处把它当既有测试床，直接给 `go test ./e2e/v2 ...` | 只有 `e2e/{backtest_live,guard,tests}`；`e2e/v2` 不存在 | 列为 W0 首个新建切片（`I-V12.P6`）；建成前相关 `E-` 一律「未覆盖」 |
| `data/internal/{lake,timescale,catalog}` | 标 `[改造]` | 三目录均不存在；全仓 0 处 parquet/arrow/timescale 命中 | 全部 `[新建]`，各给首个可验收切片与出口判据（I-V04.P1/P2、I-V05.P1） |
| `analytics/tca.go` | 标 `[改造]` | 文件不存在 | 新建 `internal/analysis/tca.go`（聚合/报告侧）；逐笔分解归 core 账本（ADR-048 D4） |
| `pkg/feature`、`pkg/state` | 部分行标 `[改造]` | 两包均不存在；`pkg/backtest/state` 是 run 状态 | 全部 `[新建]`；不得拿 `pkg/backtest/state` 冒充市场状态机 |
| `contracts:domain/market` | 当成单文件改造 | 它是**包目录**（types/visibility/provider/frequency） | 写「改造 `domain/market` 包（新增 `event.go`/`marketbar.go`）」，不再写不存在的文件路径 |
| T+1 | 当缺口，落点错指 `pkg/settlement`/`pkg/portfolio` | `pkg/backtest/tracker` + `pkg/settlement/settlement.go` 已具备 | 改 `[复用]`，只补事件序可见性（I-V22.P2） |
| 非线性/平方根冲击 | 当缺口 | `pkg/marketimpact/market_impact.go:47` 已实现 | 改 `[复用]`；真缺口是校准与 `adv<=0` 语义（I-V22.P4） |
| 成本核 | 当缺口 | `pkg/execution/cost.go:139`、`pkg/trading/paper_cost.go` 已具备 | 改 `[复用]`；只补口径版本化（I-V22.P3） |
| z-score | 当作新建能力 | `pkg/backtest/engine.go:2395-2413`、`factor_derive.go:218/284/312`、`run_context.go:451/551`、`internal/analysisartifact/builder.go:110-134/300` 已有 | 先迁移三处、再上守卫；守卫早于迁移必红（I-V20.P1/P5） |

### 0.2 状态词表与判定规则

| 状态 | 判定 | 要求 |
|---|---|---|
| `[复用]` | 实测已有代码，直接接入 | 必须给 `路径:行`；不得把「已有相似功能」写成复用 |
| `[改造]` | 文件/包已存在，在其上改 | 只能用于实测存在的路径；不存在的包一律不得标改造 |
| `[新建]` | 包/文件不存在 | 必须给「首个可验收切片 + 出口判据」，不得只给目标态 |
| `[挂起]` | 本轮不派单 | 写明重开条件；相关 `E-` 标「未覆盖」，不得给可执行验收命令 |

补充规则：
1. 一个 `I-` 行只表达一个处置；同一 `V-xx.Pn` 需要跨仓时，在落点列写主仓 + 依赖仓，状态取主仓。
2. 「已存在」与「已接线」分开：存在但无调用方的（如 `pkg/mining`），状态是 `[改造]`，验收必须含「接线」证据。
3. 任何验收命令必须在目标仓能真实执行；未建成的包不得提前给命令，写「未覆盖 + 建成后命令」。

### 0.3 波次依赖图（DAG，无环）

```mermaid
graph LR
  W0["W0 契约与地基<br/>V-10.P1-P4·V-18.P1·V-19.P1/P2·V-23.P1/P2·V-28.P1-P6·V-30.P1/P2·V-01.P1/P2·V-02.P1/P2,P4-P6·V-03.P1-P3·V-29.P1/P4·V-33.P2"]
  W1["W1 数据双轨与目录<br/>V-04.P1/P2,P4-P6·V-21.P1-P6·V-05.P1/P2,P4-P6·V-16.P1-P7·V-31.P1/P2·V-32.P1/P2·V-44.P1/P2"]
  W2["W2 事件内核与制度执行<br/>V-12·V-22.P1-P3,P5·V-20·V-09·V-33.P1,P3-P6·V-34·V-35·V-36·V-30.P3-P6·V-23.P3-P6·V-29.P2/P3/P5/P6·V-31.P3-P6·V-32.P3-P6·V-03.P4/P5·V-18.P2-P6·V-19.P4/P6·V-10.P5·V-04.P3·V-02.P3·V-44.P3/P4/P7"]
  W3["W3 V1 验收与证据链<br/>V-01.P3-P5·V-05.P3·V-11·V-13·V-17·V-19.P3/P5·V-22.P4/P6·V-24·V-25·V-26·V-27·V-37·V-43.P1/P5/P6·V-44.P5/P6"]
  W4["W4 研究增强<br/>V-06.P1-P5·V-08.P1-P6·V-14.P1-P6·V-38.P1-P6·V-07⏸·V-15⏸"]
  W5["W5 治理与演进<br/>V-39.P1-P6·V-40.P1-P6·V-41.P1-P6·V-42.P1-P7·V-43.P2-P4（P3⏸）"]
  W0 --> W1
  W0 --> W2
  W1 --> W2
  W2 --> W3
  W1 --> W3
  W3 --> W4
  W3 --> W5
  W4 --> W5
```

**波次表**

| 波次 | 主题 | 进入条件 | 出口判据（门禁） | 明确不做 |
|---|---|---|---|---|
| W0 | 契约冻结与地基 | 无 | `contracts` 新形状发版且消费仓编译绿；`pkg/state`/`pkg/feature` 最小切片测试绿；`e2e/v2` 可 `go test`（即使只跑空套件）；repoguard 新守卫先以 `t.Skip` 记录待启用项 | 不改日频引擎行为 |
| W1 | 数据双轨与数据目录 | W0 | Parquet 往返 hash 稳定；hypertable 扩展缺失时 fail-closed；`dataset_snapshot_hash` 两态一致；24 项矩阵报告可查 | 不做因子计算 |
| W2 | 事件内核与制度执行 | W0、W1 | K1 两次 run 逐位一致；K2 制度对拍表逐条通过；三处 z-score 完成迁移后守卫才转绿；风控四闸门（边界/流动性/冷静期/熔断）有可失败用例 | 不切权威（K3 在 W3） |
| W3 | V1 验收与证据链 | W2 | 五要素逐项证据 + OOS 报告 + 身份冻结；V1 门禁红/绿可判；TCA 分解与对账报告可查 | V1 未过不得启动 V2/V3 |
| W4 | 研究增强 | W3（V1 已冻结） | 估计器参数恢复、真实数据校准报告、合成数据风格化事实报告 | V-07/V-15 不派单 |
| W5 | 治理与演进 | W3 | MCP 只读 Server + 能力声明一致；Skill 锁定参数生效；V2 门禁不可判时保持原级 | 路由启用、V3 蒸馏不派单 |

**表 0-3 · 审查查出的依赖环与破环方式**

| 原环 | 原依赖写法 | 破环方式 | DAG 上的有向边 |
|---|---|---|---|
| V-01 ↔ V-17 | V-01 依赖 V-17 账本；V-17 又要外键 `decision_id` | 决策 id 与记录先落地（W0），账本后建（W3）；决策质量归因排在账本之后 | `I-V01.P1/P2 → I-V17.P1 → I-V01.P3/P4/P5` |
| V-17 ↔ V-22 | V-17 依赖成交模型；V-22 校准依赖账本 | 制度/费用/成交先做（W2），冲击校准与对拍后做（W3） | `I-V22.P1/P2/P3/P5 → I-V17.P1 → I-V37.P1 → I-V22.P4/P6` |
| V-06 ↔ V-08 | 两边互相依赖 | 估计器先、消费后 | `I-V06.P1/P2 → I-V08.P2 → I-V08.P3/P4 → I-V06.P3` |
| V-12 → V-22 → V-17 → V-22 | 长链经账本回指 | 同 V-17↔V-22；V-12 只依赖 V-22 的规则集，不依赖账本 | `I-V22.P1 → I-V12.P4 → I-V17.P1` |
| V-35 ↔ V-42 | V-35 依赖路由启用；V-42 后处理依赖 V-35 | V-35 是无路由也能生效的执行面约束；路由只在后处理链里调用它（**目标态**：V-35 `I-V35.P1` 为新建，core `pkg/risk` 现无 cooldown 状态机，接线前不成立） | `I-V35.* → I-V42.P4`（无反向边） |
| V-39 ↔ V-40 | V-39 依赖 V-40，V-40 又依赖 V-39 | Skill 契约先于 MCP Server | `I-V40.P1/P2 → I-V39.P1` |
| V-42 ↔ V-43 | V-42 启用依赖 V2 门禁；V-43.P2 依赖路由 | 设计与启用分离：设计 W5，启用由 `V-42.P6` 四条件判定 | `I-V42.P1~P3 → I-V43.P2 → I-V42.P6（启用）` |

**V1 五要素的早期位置（硬约束）**：文件湖（V-04.P1/W1）、宽表（V-04.P2/W1）、事件引擎（V-12/W2）、风控防火墙（W2）、OOS 与身份（W3）。V1 验收在 **W3** 完成，**不得**压到 W5；W5 只做治理与 V2/V3 演进。

### 0.4 ADR-044~049 与七节重裁的落地约束

**表 0-4 · 六条 ADR 的决策原文要点（不得改写、不得与实现打架）**

| ADR | 决策（原文要点） | 本文必须落到的行 |
|---|---|---|
| ADR-044 D1 | 事件内核是 core 回测的**唯一权威引擎**；旧日频引擎产物只能标 `reference`/`screening`，不得进 `run_provenance` 权威字段，也不得作为 V1 证据 | I-V12.P1/P5、I-V44.P3 |
| ADR-044 D2 | 事件类型统一一套（`MarketEvent`/`SignalEvent`/`OrderEvent`/`FillEvent`），放跨仓纯形状层（`contracts/domain` 或 `contracts/engine`），**禁止** `MarketEvent` 与 `StandardMarketEvent` 双命名；内核只消费 `MarketBar`；`pkg/kernel` 继续只做模块装配，**不新建** `pkg/strategy/kernel`，事件内核用独立包名 | I-V12.P1、I-V18.P1、I-V03.P1、I-V28.P1 |
| ADR-044 D3 | 确定性四件事写进实现：逻辑时钟严格单调；同时间戳按「事件类型+序号」排序；并发取数按稳定键归并；浮点累加序固定；账本守恒逐日校验 | I-V12.P2、I-V12.P3 |
| ADR-044 D4 | 过渡期旧引擎带 `engine=legacy_daily`；事件内核对 `engine=event_kernel`；同一 run 不得混用两引擎指标 | I-V12.P5、I-V44.P3 |
| ADR-044 D5 | 分阶段 parity：K1 骨架（含 `pkg/state`/`pkg/feature` 最小切片）→ K2 制度对拍 → K3 权威切换 → K4 旧引擎退役；各级出口判据见 ADR §4 | I-V12.P6、I-V44.P3 |
| ADR-044 D6 | parity 未过时权威回退旧引擎；**不允许**并行两套权威 | I-V12.P6 |
| ADR-044 D7 | V1 先做日频股票闭环；分钟/逐笔是能力边界但 V1 不要求接完 | I-V12.P4、I-V07（挂起） |
| ADR-045 D1 | 因子生命周期唯一权威账本 = core `pkg/mining.RegistrationBook` + `public.factor_registrations`/`factor_registration_audit`；进程内对象不得单独作权威，重启必须重建，失败 fail-closed | I-V13.P1、I-V13.P6 |
| ADR-045 D2 | 生命周期是账本上的独立记录，不复用策略制品 `Status`；V-13 原落在 `strategy/internal/asset` 的条目全部改指 `pkg/mining` | I-V13.P1、I-V19.P3 |
| ADR-045 D3 | 按名解析最新 active 版本、按 `(名,版本哈希)` 解析历史钉住版本；`draft`/未批准不参与计算；`approved` 后无需发版 | I-V13.P3、I-V09.P5 |
| ADR-045 D4 | 回滚是账本操作（标 `rolled_back`），历史钉住仍可解析；回滚需 actor+reason；回滚后校验解析 | I-V13.P5 |
| ADR-045 D5 | `approved` 必须携带精验报告、5+1、OOS、快照身份、定义/表达式 hash、审批人；证据落 orchestration 坐标，账本只存引用 | I-V13.P2 |
| ADR-045 D6 | `pkg/mining` 必须真正接线：生产/回测 setup 必须有读账本入口 | I-V13.P3、I-V11.P3 |
| ADR-045 D7 | ADR-028 §6 定义迁移不排期；若启动必须整体迁移，禁止双写 | I-V13.P6（本轮不启动） |
| ADR-045 D8 | 海选候选走同一账本；FeatureMap 键的 owner/版本来自账本；V2 参数包/V3 蒸馏不塞进因子生命周期 | I-V11.P3、I-V19.P3、I-V43.P2 |
| ADR-046 D1 | `contracts/risk` 只新增三族可选规则：`governance_blacklist`/`overnight_budget`/`parameter_bounds`；旧四类不变；未知类型/未知键/缺 `version_hash` fail-closed；`DomainSnapshotHash` 保持 `v1` | I-V31.P2、I-V32.P2、I-V33.P2 |
| ADR-046 D2 | `ValidateScope` 仍只校验旧四类；新三族单独校验；部署顺序先升读者再写新快照 | I-V33.P6、I-V31.P2 |
| ADR-046 D3 | 裁剪器宿主 = core 进程内 `pkg/risk`，只依赖 `contracts/risk` 纯形状；唯一入口是**参数包**进入处；`CheckOrder` 不替代；静态护栏证明无旁路 | I-V33.P1/P3/P5 |
| ADR-046 D4 | 黑名单：risk 是名单真相与审批面，core 按 `list_version_hash` 解析，缺失/不符 fail-closed；隔夜：缺数据按 `conservative_default` 降仓；两族走同一快照通道 | I-V31.P4、I-V32.P4/P5 |
| ADR-046 D5 | 参与率/换手/熔断阈值若进规则面，复用扩展机制或作为 `parameter_bounds` 字段；熔断指标定义归 ADR-048 | I-V34.P6、I-V35.P1、I-V36.P2 |
| ADR-047 D1 | TimescaleDB hypertable 是 V1 生产宽表唯一目标形态；禁止用原生 PG 普通表/分区表替代；Parquet 文件湖同属 V1 五要素 | I-V04.P2、I-V44.P2 |
| ADR-047 D2 | Supersedes ADR-002；不升 `dataset_snapshot_hash` 六分量，不改 `run_spec_hash` 口径 | I-V21.P1、I-V29.P4 |
| ADR-047 D3 | 扩展缺失或版本不符 ⇒ 启动失败并打印修复命令，不得 Warn 后继续；非 V1 profile 显式声明 | I-V04.P2、I-V44.P2 |
| ADR-047 D4 | `market.*` 由 data 建 hypertable（`index_daily` 例外归 core），core 自持 `quant.*` 自建，不跨 schema 代建 | I-V04.P2 |
| ADR-047 D5 | 存量表迁移先在副本验证；迁移后验证行数/抽样/`EXPLAIN` chunk exclusion；回滚以备份还原为准 | I-V04.P2、I-V44.P2 |
| ADR-047 D6 | V1 验收查真实证据（`pg_extension`、`hypertables`、`EXPLAIN`、行数与抽样、两态同 hash），缺一条即「未覆盖」 | I-V44.P1/P2 |
| ADR-047 D7 | 装不上扩展则 V1 保持阻塞；禁止把 V1 悄悄改成原生 PG 分区 | I-V44.P2 |
| ADR-048 D1 | 净值/回撤/Sharpe 唯一定义 = core `pkg/backtest/metrics`；analytics 同名实现只是参考；新指标先落 core | I-V12.P5、I-V36.P1、I-V37.P3 |
| ADR-048 D2 | 权益曲线单源 = tracker/组合状态机；`metrics` 只消费；熔断复用同一纯函数；抽中性子包也只得一份函数体 | I-V12.P3、I-V36.P1 |
| ADR-048 D3 | 每个权威指标带 `metric_caliber_id`，进入 provenance 与报告头；改公式 = 新 id；跨版本不可直接比较 | I-V12.P5、I-V25.P3 |
| ADR-048 D4 | 逐笔分解（arrival/impact/timing/fee）归 core 权威执行账本；聚合与报告归 analytics；回写走「建议→版本化成本假设包→审批→`run_spec`」 | I-V17.P1/P3、I-V37.P1/P4 |
| ADR-048 D5 | `arrival_price` 是账本必填，决策时点捕获；缺失记「未覆盖」，不得填 0 或用收盘价替代 | I-V17.P1、I-V37.P3 |
| ADR-048 D6 | 熔断与归因不得另立指标口径；在 risk 内重算净值视为破坏 D2 | I-V36.P1/P4、I-V38.P1 |
| ADR-049 D1 | PIT 唯一执行点 = data 读面；`PitGate` 作为执行组件属于 data，不属于 core | I-V23.P3、I-V30.P1 |
| ADR-049 D2 | core 只保留 `InfoSet` 类型约束与 fail-closed 断言，不保留第二套过滤器；谓词同源；core 不新建叫 `PitGate` 的过滤器 | I-V23.P2、I-V30.P2/P4 |
| ADR-049 D3 | 回测与实盘走同一读面、同一谓词；闸门不可配置关闭；沙箱绕过必须是独立进程/数据集并标 `pit_bypass=research_sandbox` | I-V30.P5/P6 |
| ADR-049 D4 | 读面不可用、`visible_at` 缺失/非法、时钟不可判：fail-closed 或显式降级；不得静默返回空集 | I-V30.P3 |
| ADR-049 D5 | 海外 `ingest_time` 是「已知边界」不是「盘前可见」；V-32 海外盘前判据标「未覆盖」 | I-V32.P1/P5 |
| ADR-049 D6 | 导出/快照继续复用 data `visible_at`，不另造 PIT 框架 | I-V21.P2、I-V44.P1 |

**表 0-5 · 高层七节重裁结论（原样承接）**

| 节 | 重裁结论 | 本文落点 |
|---|---|---|
| V-12 | 事件内核**替换**日频 bar 引擎的权威地位；旧引擎降为 `reference`/`screening`；分 K1~K4 parity；不并行两套权威 | §1 V-12 全节；`I-V12.P6` 为 K1~K4 施工顺序 |
| V-22 | 已具备六项改为「复用 + 纳入事件序语义」；真缺口 = tick 取整显式化、冲击参数校准、缺失数据语义、差异归因 | `I-V22.P1~P6`；六项能力均以 `[复用]` 为基座（另加改造与对拍） |
| V-33 | `contracts/risk` 扩三族可选规则；裁剪器宿主 = core 进程内、只依赖纯形状；唯一入口 = 参数包进入处，`CheckOrder` 不替代 | `I-V33.P1~P6` |
| V-36 | 净值/权益唯一来源 = 组合状态机；回撤唯一公式 = core `metrics`；熔断由执行面确定性执掌；ACK = 订单/持仓落账确认，**不复用** `broker.order_acks` | `I-V36.P1~P6` |
| V-39 | 能力声明必须与运行时一致：网络隔离标「未支持」并按不可信出网处理；capability 是**新增模型**不是 `kit/authz` 改造；协议栈未选型前只启用只读 Server | `I-V39.P1~P6` |
| V-42 | 生产端升为 P1 显式设计（模型载体、推理运行时、版本、延迟实测）；启用门禁四条件，其中「V2 参数包存在」当前不成立 | `I-V42.P1~P6`；启用标「不可判」 |
| V-44 | hypertable 为 V1 硬门禁（缺失 fail-closed）；OOS 用「报告 + 门禁」验收；V1 是 V2/V3 的排期前置 | `I-V44.P1~P6`；OOS 禁止用 `go test` 宣称通过 |

**表 0-6 · 挂起登记（与高层 §0.6.4 一致）**

| 范围 | 现状（为什么不可开工） | 重开条件 | 重开验证 |
|---|---|---|---|
| V-07 全节（P1~P5） | 逐笔/盘口数据源未定，连接器与数据源 ADR 未立，研究样本不可取 | ①数据源 ADR Accepted（供应商、字段、事件时间与交易所序号、复权口径）；②存储分区方案定稿；③至少一个完整交易日样本可查且有质量报告 | 数据源 ADR 编号 + 样本日清单 + 字段映射表 |
| V-15 全节（P1~P6） | analytics 为纯 Go，无推理运行时、无权重治理、无延迟测量 | ①推理运行时与权重治理 ADR Accepted；②硬件/成本预算确认；③预注册评测协议可执行（分位数/尾部 + GARCH 基线）；④数据出境合规结论 | ADR 编号 + 预注册协议文件 + 本地复测记录 |
| V-43.P3（V3 蒸馏门禁） | 无训练链路（轨迹采集/行为克隆/DPO/评测）；被门禁对象（V2 参数包）不存在 | ①V-43.P2 过门禁且有 OOS 证据；②V2 参数包与路由身份冻结；③训练链路立项并定义数据合规边界；④运维/成本瓶颈有实测 | P2 门禁报告 + 参数包身份 hash + 训练链路立项单 |

挂起期间：对应 `I-` 行状态写 `[挂起]`，验收列写「未覆盖」，**不得**给可执行命令或写成通过。

### 0.5 验收规范（全部命令可真实执行）

| 类型 | 规范 | 示例 |
|---|---|---|
| 单包测试 | `go test ./<pkg> -run <TestName> -v` | `go test ./pkg/decision -run TestDecisionRecord -v` |
| 仓级全绿 | `go build ./... && go vet ./... && go test ./...` | 每仓收工必跑 |
| 跨仓 e2e | 仅 `e2e/v2` 建成后可用：`go test ./e2e/v2 -run <TestName> -v`（core 仓根） | 建成前标「未覆盖」 |
| 前端 | `cd web && npm test -- <pattern>`；覆盖率 `npm run test:coverage`；构建 `npm run build` | **不得**写 `npm run test:unit`（脚本不存在） |
| 文档 | `python tools/check_doc_links.py`、`python tools/check_doc_counts.py`、`python tools/check_design_trace.py` | 本仓根目录执行 |
| 追溯硬校验 | `check_design_trace.py`：每个 `I-` 在 §2.2 恰好 1 个波次（0 个或多个都红）；§2.1 边表与各节「依赖（DAG）」方向一致（反向即红）；§1 现状列引用的路径必须在 12 仓真实存在，落点列仅 `复用/改造` 校验（`新建/挂起` 与 `reports/` 产物不校验，但新增文件须在正文标注「新增/新建」） | 改完必须跑绿；人工眼检不算通过 |
| 统计类判据 | **报告产物 + 门禁**，不得只给 `go test`：产物 `<repo>/reports/v2/<E-ID>/report.md` + `metrics.json`；门禁 `go test ./internal/repoguard -run TestV2Evidence -v`（core）或各仓等价守卫 | OOS、校准、覆盖率、归因、容量、TCA、延迟均属此类 |
| 数据查询类 | 真实 SQL 与期望结果写入报告，命令随报告附 | `psql -c "select extname from pg_extension where extname='timescaledb'"` |
| 破坏验证 | 每条新增守卫至少一次「改坏必红、逐字节还原后必绿」，输出存 `reports/v2/<E-ID>/mutation.log` | 缺一不算通过 |

### 0.6 覆盖与计数（自检口径）

- 高层 `V-xx.Pn`：**260** 个（去重）；本文 `I-Vxx.Pn`：**260** 个，一一对应。
- 高层 `E-Vxx-n`：**159** 个；§3 验收矩阵逐条绑定，缺失 0、多余 0。
- 每条 `I-` 四要素齐全：仓（落点列前缀）/落点/状态/验收。
- 校验命令：`python tools/check_design_trace.py`（实现本轮新增，见 §4）。

## 1. 逐条实现设计（I-V01.P1 ~ I-V44.P6）

> 列说明：**状态**取 §0.2 四档；**落点**给出仓:路径与首个可验收切片；**验收**绑 `E-Vxx-n`，统计类判据同时给报告产物与门禁。每节末尾的「依赖（DAG）」是与 §0.3 一致的边，不得反向解读。

### V-01 · 决策中心化

**取证**：`pkg/decision` 不存在；只有 run 级 provenance（`pkg/backtest/provenance.go`、`pkg/storage/backtest_provenance.go`）；订单记录 `pkg/trading/order_store.go` 的 `OrderRecord` 无 `decision_id` 字段。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V01.P1 | 决策记录 | 无 `pkg/decision`；无 `DecisionRecord` | 新建 | core:`pkg/decision/model.go`（`DecisionRecord`+`InfoSetHash`）；首切片 = 类型 + 序列化 | `info_set_hash` 缺失拒绝构造 | E-V01-1；`go test ./pkg/decision -run TestDecisionRecord -v` |
| I-V01.P2 | 决策账本 + 订单引用 `decision_id` | 无账本；`pkg/trading/order_store.go:22` `OrderRecord` 无 `decision_id`；`pkg/storage` 无 `quant.decision_ledger` | 新建 | core:`pkg/decision/ledger.go` + `pkg/storage/decision_ledger.go` 内联 DDL；**`OrderRecord` 增 `DecisionID` 且下单入口强制非空** | 无 `decision_id` 的订单拒绝；写失败拒绝订单并告警 | E-V01-1/E-V01-2；`go test ./pkg/decision -run TestLedgerAppendOnly -v`、`go test ./pkg/trading -run TestOrderRequiresDecision -v` |
| I-V01.P3 | 目标函数（OOS/扣费/DSR/PBO/WFA） | 指标函数已有（`pkg/backtest/metrics/performance.go:119/163/237`）；无 DSR/PBO 实现；WFA 有 `pkg/backtest/walkforward/walkforward.go` | 改造 | core:`pkg/backtest/metrics` 增 DSR；analytics:`internal/analysis/pbo.go`（不存在，新建） | 样本不足标「未评估」，不输出单点 Sharpe 结论 | E-V01-3；`go test ./pkg/backtest/metrics -run TestDeflatedSharpe -v` + 报告 `reports/v2/E-V01-3/decision-quality.md` + `go test ./internal/analysis -run TestPBO -v` |
| I-V01.P4 | 决策质量归因 | 无决策分类；analytics 仅有 `attribution.go:40/69` 因子/Brinson | 新建 | core:`pkg/decision/report.go`（`DecisionQualityReport`）；analytics 复用 `attribution.go` 出季度表 | 缺类型标「未分类」并计入分母 | E-V01-3；报告同上 + `go test ./pkg/decision -run TestDecisionQuality -v` |
| I-V01.P5 | 复盘闭环（亏损→状态/执行质量） | 无链路；TCA 未建（见 V-17/V-37） | 新建 | core:`pkg/decision/review.go` 关联 `ledger` 与 `pkg/ledger` 滑点分解 | 归因缺数据标「不可判定」 | E-V01-2；`go test ./pkg/decision -run TestDecisionReview -v` |

**依赖（DAG）**：`I-V01.P1/P2 → I-V17.P1 → I-V01.P3/P4/P5`；不反向依赖 V-17。

### V-02 · 控制面与执行面隔离

**取证**：`kit/auth` 有 `auth.go`/`service_token.go`；`kit/authz/policy.go` 只有角色→路径；`pkg/risk/checkorder.go:149` 是进程内裁决；无 capability token、无 `IntentEnvelope`。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V02.P1 | 双身份双权限 | `kit/auth/service_token.go` 已有服务令牌；无「控制面令牌禁止下单」规则 | 改造 | kit:`auth/service_token.go` 增 capability claim；core:`cmd/analysis/route_policy.go` 校验 | 无能力→401/403 并审计 | E-V02-1；`go test ./cmd/analysis -run TestCapability -v`（core）、`go test ./ -run TestServiceToken -v`（kit） |
| I-V02.P2 | 声明式意图 | 无 `contracts/domain/intent.go`；无 `IntentEnvelope` | 新建 | contracts:`domain/intent.go`；core:`pkg/decision/intent.go` | 非法 intent 拒绝，不生成订单 | E-V02-1；`go test ./domain -run TestIntentEnvelope -v`（contracts） |
| I-V02.P3 | 执行面自治 | `pkg/trading/paper_session.go` 可运行；无本地规则缓存/自治降仓 | 改造 | core:`pkg/trading` 增 `risk_cache.go`；`pkg/risk/manager.go` 支持离线策略快照 | 控制面不可用→默认不新增风险 | E-V02-2；`go test ./e2e/v2 -run TestExecutionAutonomy -v`（W0 建成后；此前未覆盖） |
| I-V02.P4 | 依赖方向守卫 | `internal/repoguard/backtest_live_isolation_test.go` 已存在；无执行面 import 守卫 | 改造 | core:`internal/repoguard/execution_plane_imports_test.go`（新增测试文件） | 违规 import→测试红 | E-V02-3；`go test ./internal/repoguard -run TestExecutionPlaneImports -v` |
| I-V02.P5 | 越权审计（**三条路径**） | 无跨面审计；三条路径（①控制面令牌直调下单接口；②直连 DB 写订单表；③内网绕过网关直连执行面）均无检测点 | 新建 | core:`pkg/decision/audit.go`；①`cmd/analysis/route_policy.go` 401/403；②`pkg/storage` 写权限与 `repoguard` SQL 扫描；③`deploy/` 网络策略 + 启动校验 | 审计写失败→阻断跨面调用 | E-V02-1；三路径用例 `go test ./pkg/decision -run TestCrossPlaneAudit -v`，报告 `reports/v2/E-V02-1/three-paths.md` |
| I-V02.P6 | 模型输出隔离 | `agent:pkg/ai/tools/sideeffect.go:13/95` 已分类副作用；无「可执行载荷」拒绝 | 改造 | agent:`pkg/ai/tools/sideeffect.go` 增 payload 检测；core 新建 `pkg/decision/intent.go` 只收结构化字段 | 检出代码/SQL/订单指令→拒绝 | E-V02-1；`go test ./pkg/ai/tools -run TestNoExecutablePayload -v` |

**依赖（DAG）**：W0 完成 `P1/P2/P4/P5/P6`；`P3` 的 e2e 用例待 `e2e/v2` 建成。

### V-03 · 代码同构

**取证**：`pkg/strategy` 有 `runtime.go`/`signal_strategy.go`/`state_identity.go`；`pkg/backtest/execution/{port,execution_bridge,live_bridge}.go` 已有桥接；`pkg/kernel` 只做装配；**无** `pkg/strategy/kernel`（ADR-044 D2 禁建）。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V03.P1 | 共享策略内核 | `pkg/strategy/runtime.go` 依赖运行时；无纯内核；`pkg/kernel` 仅装配 | 改造 | core:`pkg/strategy` 抽 `Kernel` 接口（纯函数）；事件内核纯逻辑落 `pkg/event`（ADR-044 D2，不建 `pkg/strategy/kernel`） | 内核出现 I/O/时钟→编译或测试失败 | E-V03-1；`go test ./pkg/strategy -run TestKernelPurity -v` |
| I-V03.P2 | 适配器注入 | `pkg/backtest/execution/port.go` 已有端口；`pkg/trading/bar_replay_feed.go` 已有回放 | 改造 | core:`pkg/backtest/execution` + `pkg/trading` 增 `Clock`/`MarketFeed`/`ExecutionAdapter` 三注入点 | 适配器缺失→启动失败 | E-V03-2；`go test ./pkg/backtest/execution -run TestAdapters -v` |
| I-V03.P3 | 单制品多环境 | `strategy:internal/asset/hash.go:41/68` 已有 `VersionHash`/`ArtifactHash`；`validate.go:68` 校验 | 复用 | strategy:`internal/asset/hash.go` 与 core 加载共用同一 hash；core `pkg/strategy/state_identity.go` 记录 | hash 不一致拒绝加载 | E-V03-1；`go test ./internal/asset -run TestArtifactHash -v`（strategy） |
| I-V03.P4 | 同构测试台 | `e2e/backtest_live/signal_reconcile_test.go` 只对信号；无 `e2e/v2` | 新建 | core:`e2e/v2/parity_test.go`（W0 建目录，W2 填用例） | 意图序列不一致→失败并打印差异 | E-V03-2；`go test ./e2e/v2 -run TestStrategyParity -v` |
| I-V03.P5 | 变异测试 | 无变异测试 | 新建 | core:`e2e/v2/mutation_parity_test.go` | 只红一边→判定分叉 | E-V03-3；`go test ./e2e/v2 -run TestMutationParity -v` |

**依赖（DAG）**：P3 在 W0；`I-V03.P1/P2 → I-V12.P1`；`P4/P5` 在 W2（依赖事件内核）。

### V-04 · 存储隔离与零 DDL 迭代

**取证**：data 无 `internal/lake`、`internal/timescale`；全仓 0 处 parquet/arrow/timescale 命中；导出仅 JSON（`internal/serving/export.go` 的 `normalizeExportFormat` 拒绝 CSV）；migrations 只有 `0001_x1d_set_schema`。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V04.P1 | 研发湖 Parquet/Arrow（含 **mmap** 零拷贝） | 无 lake；无 parquet/arrow 依赖 | 新建 | data:`internal/lake/{writer.go,reader.go,manifest.go,reader_mmap.go}`；首切片 = 快照→Parquet manifest + 内容 hash；mmap 切片 = `MmapReader` 与 heap 读数逐字节一致 | Schema 不匹配拒绝写；mmap 失败回退堆读并记录 | E-V04-1；`go test ./internal/lake -run TestParquetRoundTrip -v`、`-run TestMmapEquivalence -v`；报告 `reports/v2/E-V04-1/` |
| I-V04.P2 | 生产库 hypertable | 无 `internal/timescale`；生产库从未装扩展（ADR-002 历史） | 新建 | data:`internal/timescale/{ddl.go,verify.go}` + `migrations/0002_*`；启动校验 `timescaledb` 扩展。**首批切片** = 入选三判据（有时间轴列、主键/唯一约束含该列、观测流非参考数据）筛出的 5 张表 `market.{ohlcv_minute,realtime_quote,ohlcv_daily_qfq,global_ohlcv,daily_basic}`；其余 11 张走 `internal/schema` 主键改造单，不并入本切片 | 扩展缺失/版本不符→启动失败并打印修复命令（ADR-047 D3）。**首批外 11 张未宽表化时不得声称「全量时序表已完成」；ADR-047 D1 的 V1 目标仍是全量，首切片不构成缩减** | E-V04-3；`psql` 查 `pg_extension`/`hypertables`/`EXPLAIN`，产物 `reports/v2/E-V04-3/explain.txt` |
| I-V04.P3 | 零 DDL 因子路径 | 编译期种子 `pkg/domain/factor_def_seed.go`；`pkg/expression/registry.go` 编译期算子；`pkg/storage/factor_definition.go` 只是投影 | 改造 | contracts:`domain/factor.go` 增 `FactorDefinition`；core:`pkg/expression` 从定义编译；data:`internal/serving` 提供目录 | 未注册因子拒绝求值 | E-V04-2；`go test ./pkg/expression -run TestDefinitionDriven -v` |
| I-V04.P4 | 身份共享 | `data:internal/serving/version.go:37` 有 `DataVersion`；`dataset.go:112` 有 `snapshotInput` | 改造 | data:`internal/serving/{version.go,dataset.go}` 输出统一 `dataset_snapshot_hash`；与 `contracts` 六分量对齐（ADR-047 D2） | 身份缺失禁止转正 | E-V04-4；`go test ./internal/serving -run TestDatasetIdentity -v` |
| I-V04.P5 | 转正路径 | `internal/serving/export.go` 仅 JSON；无转正记录 | 改造 | data:`internal/serving/export.go` 增 Parquet 导出；`internal/serving/dataset.go` 记源快照 hash 与目标分区 | 转正失败回滚并告警 | E-V04-1；`go test ./internal/serving -run TestExportParquet -v` |
| I-V04.P6 | 生命周期 | 无保留/压缩/归档 | 新建 | data:`internal/lake/lifecycle.go`（保留/压缩/归档，身份不丢） | 归档失败保留原分区并告警 | E-V04-4；`go test ./internal/lake -run TestLifecycle -v` |

**依赖（DAG）**：W1；`I-V04.P1/P2 → I-V21.*`；`I-V04.P1 → I-V17.P2`（Parquet 归档）。

### V-05 · 二八数据法则

**取证**：data 无 `internal/catalog`；质量门只有 `internal/schema/guard.go` 与 `internal/ingest/gate.go`；无双源 reconcile（`normalize` 仅 `aggregate.go`/`pit.go`）。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V05.P1 | 数据目录（**24 项矩阵**） | 无目录；数据类散在 `ingest/declarations_*` | 新建 | data:`internal/catalog/{catalog.go,tier.go}`；首切片 = 24 项逐项登记（维度/字段/频率/时点/存储/PIT/owner/成本/SLO）；**24 项清单唯一现行来源 = `data:internal/catalog.DefaultRegistry().CSV()`**（`coverage-matrix.csv` 与之逐行对齐，设计不另枚举）；交付物 `reports/v2/E-V05-1/coverage-matrix.csv`（24 行，缺项标「未接入」） | 未登记数据拒绝进特征；清单与 `DefaultRegistry().CSV()` 不一致即拒绝出矩阵 | E-V05-1；`go test ./internal/catalog -run TestCoverageMatrix -v` + 矩阵产物 |
| I-V05.P2 | 分层接入 P0~P4 | 无分层 | 新建 | data:`internal/catalog/tier.go`（P0 价量/交易状态 → P4 另类） | 分层缺失默认 P4，不参与生产 | E-V05-1；`go test ./internal/catalog -run TestTier -v` |
| I-V05.P3 | 边际贡献评估 | analytics 无 contribution；有 `benchmark.go`/`report.go` 可复用 | 新建 | analytics:`internal/analysis/contribution.go`（IC/Sharpe/回撤/换手 + CI） | 样本不足标「不可判定」 | E-V05-2；报告 `reports/v2/E-V05-2/contribution.md` + 门禁 `go test ./internal/analysis -run TestContribution -v` |
| I-V05.P4 | 成本账本 | 无成本台账 | 新建 | data:`internal/catalog/cost.go`（采集/维护/延迟/存储） | 超预算需显式批准 | E-V05-3；`go test ./internal/catalog -run TestCostLedger -count=1` + 产物 `reports/v2/E-V05-3/{cost-ledger.csv,report.md}` + 破坏留痕 `reports/v2/E-V05-3/mutation.log` |
| I-V05.P5 | 关键源冗余 | `internal/ingest/dedupe.go` 有去重；无冲突裁决 | 改造 | data:`internal/normalize/reconcile.go`（新增文件）+ `internal/ingest/dedupe.go` 复用 | 源冲突按规则裁决并告警 | E-V05-1；`go test ./internal/normalize -run TestDualSource -v` |
| I-V05.P6 | 质量门 | `internal/schema/guard.go`、`internal/ingest/gate.go` 已存在 | 改造 | data:`internal/ingest/gate.go` 扩缺失率/异常/时间戳单调/复权一致/跨源一致五项 | 质量门失败拒绝入库 | E-V05-1；`go test ./internal/ingest -run TestQualityGate -v` |

**依赖（DAG）**：W1；`I-V05.P1 → I-V19.P3`（特征目录读账本）；`P3` 依赖 V-09/V-13，排 W3。

### V-06 · 四类随机过程

**取证**：kit `statistics` 只有 `basic.go`/`correlation.go`/`percentile.go`/`regression.go`；无 GBM/OU/Hawkes/HMM 估计器；core `pkg/risk/regime.go` 只有均线+波动规则。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V06.P1 | 估计器库 | 无 process 包 | 新建 | kit:`statistics/process/{gbm.go,ou.go,hawkes.go,hmm.go}`；首切片 = GBM/OU 参数恢复 | 不收敛返回 `ErrNotIdentified` | E-V06-1；`go test ./statistics/process -run TestParameterRecovery -v` |
| I-V06.P2 | 诊断 | 无 | 新建 | kit:`statistics/process/diagnostics.go`（CI/残差自相关/稳定性） | 诊断失败标「不可用」 | E-V06-1；`go test ./statistics/process -run TestDiagnostics -v` |
| I-V06.P3 | 消费映射 | `pkg/risk/regime.go` 已消费均线/波动；无 OU/Hawkes 消费点 | 改造 | core:`pkg/risk/regime.go` 接 OU（均值回归过滤）；`pkg/backtest/factor_derive.go` 接 GBM 基准 | 无消费点→设计评审拒绝 | E-V06-3；`go test ./pkg/risk -run TestProcessConsumption -v` |
| I-V06.P4 | 版本与快照 | `pkg/backtest/provenance.go` 已有 run provenance；无模型版本字段 | 改造 | core:`pkg/backtest/provenance.go` 增估计器版本/窗口/参数 | 缺版本拒绝晋级 | E-V06-1；`go test ./pkg/backtest -run TestProcessProvenance -v` |
| I-V06.P5 | 失败处理 | `pkg/risk/regime.go` 失败时降级不显式 | 改造 | core:`pkg/risk/regime.go` 输出「不可用」而非沿用旧值 | 沿用旧值→测试红 | E-V06-3；`go test ./pkg/risk -run TestEstimateUnavailable -v` |

**依赖（DAG）**：W4；`P1/P2 → V-08.P2`；`V-08.P3/P4 → P3`（破环，见 §0.3）。**真实数据校准报告**（E-V06-2）落 `analytics:internal/analysis/process_calibration.go`，产物 `reports/v2/E-V06-2/calibration.md` + 门禁；不得只给单测。

**校准取数落点（E-V06-2，2026-12-01 补记）**：V-06 对 data **无新增要求**（P1/P2 落 kit `statistics/process`，P3/P4/P5 落 core），也**不新开**「校准专用行情端点」。校准消费的真实行情走 data 现有三面，身份由 ADR-043 D3/T2 的 `DATA-V2-DATASET-IDENTITY-READ`（data ✅ 2026-12-01，`aab2361`）承接：

| 环节 | 落点（data） | 判据 |
|---|---|---|
| 取数 | `GET /datasets/resolve`（显式 `symbols`、`freq=1d`、`adjustment`、`as_of`）+ `GET /datasets/{hash}` | 同 hash 两次响应逐字节一致；`pit_eligible=false` 的指数票池不得用于校准 |
| 快照身份 | `GET /datasets/{hash}/identity`（返回 `data_version` / `data_version_registered` / `sampling{rows,symbols,digest}` / `as_of` / `resolved_at`） | 登记即事实：订正后旧 hash 的身份仍返回旧值；未登记 ⇒ 404 `dataset_identity_not_registered`，**不现算当前库** |
| 取段 | 窗口内每行 `visible_at <= as_of`；窗口内缺数据的 symbol 直接缺席 | 缺 symbol 不补零（停牌 ≠ 没请求）；`data_version` 的内容指纹随行变化 |
| 落库复用 | 缓存 / 落库的 key 必须是 `dataset_snapshot_hash`；复用前先查身份面 | 404 或 `data_version_registered=false` ⇒ 不得复用、不得声称重放一致；跨重启复用走 `GET /datasets/{hash}/export`（内容寻址、逐行 PIT） |

> 名称口径：analytics 侧 `internal/upstream.BenchmarkReader` 是 **benchmark 语义**（单 code + basis，basis 不一致即 409），不是校准读面；校准应另起适配器消费上面三面，**不要求 data 新增接口**，也不得用 benchmark 读面冒充收益序列。data 侧的持久身份面需设 `DATA_DATASET_IDENTITY_DIR`（未设 = 进程内登记，重启后身份面 404）。

### V-07 · Hawkes 微观订单流（⏸ 挂起）

**取证**：data 无 tick 声明与表；kit 无 Hawkes；analytics 无 `hawkes_*`；`market_activity` 是聚合表。**本轮不派单**（重开条件见 §0.4 表 0-6）。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仅设计保留） | 失败/降级 | 验收 |
|---|---|---|---|---|---|---|
| I-V07.P1 | 数据管道 | 无逐笔/盘口表 | 挂起 | data:`internal/ingest/declarations_tick.go` + `internal/schema` tick 表（重开后首切片） | 数据缺口分区标不可用 | E-V07-1；未覆盖 |
| I-V07.P2 | 估计 | kit 无 Hawkes | 挂起 | kit:`statistics/process/hawkes.go` | 不收敛返回错误，不默认 0 | E-V07-1；未覆盖 |
| I-V07.P3 | 特征 | 无 | 挂起 | analytics:`internal/analysis/hawkes_feature.go` | 数据不足标缺失 | E-V07-2；未覆盖 |
| I-V07.P4 | 验证 | 无 | 挂起 | analytics:`internal/analysis/hawkes_study.go` | 无增量保留规则基线 | E-V07-2；未覆盖 |
| I-V07.P5 | 部署 | 无 | 挂起 | core:`pkg/risk/regime.go` + `docs/guides/` | 实时不可用回退离线特征 | E-V07-3；未覆盖 |

**依赖（DAG）**：无出边（挂起不阻塞 V-12/V-22）；重开后依赖 V-04 文件湖与 V-06。

### V-08 · HMM 市场状态

**取证**：`pkg/risk/regime.go` 是 MA+波动规则；无 HMM 估计与滤波；kit 无 HMM；analytics 无 regime 研究文件。既有 z-score 见 I-V20.P1（先迁移再用）。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V08.P1 | 特征与因果标准化 | `regime.go` 用原始价格；标准化散在 `internal/analysisartifact/builder.go:110-134` | 改造 | core:`pkg/risk/regime.go` 特征改由 `pkg/feature` 提供（历史窗拟合） | 未来窗→测试红 | E-V08-1；`go test ./pkg/risk -run TestRegimeFeaturesCausal -v` |
| I-V08.P2 | 离线估计 | 无 HMM | 新建 | kit:`statistics/process/hmm.go`（Baum-Welch、BIC、多起点） | 不收敛返回错误 | E-V08-1；`go test ./statistics/process -run TestHMMFit -v` |
| I-V08.P3 | 在线推断 | 无滤波 | 改造 | core:`pkg/risk/regime_filter.go`（新增文件，包已存在） | 概率缺失回退规则基线 | E-V08-1；`go test ./pkg/risk -run TestHMMFilter -v` |
| I-V08.P4 | 消费 | `pkg/risk/policy.go:106` 快照策略可承载参数包路由；`manager.go`/`order_chain.go` 尚无 regime 路由调用 | 改造 | core:`pkg/risk/regime_routing.go`（新增，纯映射；`policy`/`manager`/`order_chain` 接线留后续单） | 不可判**默认拒**；`on_unknown` 显式声明兜底包版本时才用兜底，且结论必须标注 `fallback:on_unknown`（**不内置**默认包） | E-V08-3；`go test ./pkg/risk -run TestRegimeRouting -v` |
| I-V08.P5 | 验证 | 无 | 新建 | analytics:`internal/analysis/regime_study.go`（稳定性/OOS 增量） | 无增益记录并保留规则 | E-V08-3；`go test ./internal/analysis -run TestRegimeStudyEvidence -v` + 报告 `reports/v2/E-V08-3/regime-study.md` 逐字节比对 + 门禁 |
| I-V08.P6 | 防过拟合 | 无 | 改造 | kit:`statistics/process/hmm.go`（随 `I-V08.P2` 新建）增滚动重估与稳定性阈值；docs 记重估频率 | 漂移超阈值标不可用 | E-V08-2；`go test ./statistics/process -run TestHMMStability -v` |

**依赖（DAG）**：W4；`I-V06.P1/P2 → I-V08.P2`；`I-V08.P3/P4 → I-V06.P3`；`I-V08 → I-V38.P1`。

### V-09 · 双层语言与因子 DSL

**取证**：`pkg/expression` 已有 `parser.go`/`ast.go`/`evaluator.go`/`registry.go`/`operators.go`/`derive.go`；无配额、无算子版本表、无 `ExpressionHash`；`pkg/mining/pipeline.go` 可做批量求值的宿主。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V09.P1 | 语法 | `parser.go`/`ast.go` 已支持算术/函数；未显式拒绝 loop/递归/IO | 改造 | core:`pkg/expression/{parser,ast}.go` 增非图灵白名单 | 非法语法解析失败 | E-V09-1；`go test ./pkg/expression -run TestRejectNonTuring -v` |
| I-V09.P2 | 类型系统 | `registry.go` 已注册算子；无 arity/类型/窗口/因果声明 | 改造 | core:`pkg/expression/registry.go` 增 `OperatorSpec` | 类型/窗口非法拒绝 | E-V09-1；`go test ./pkg/expression -run TestOperatorSpec -v` |
| I-V09.P3 | 双编译器 | `evaluator.go`（向量化）+ `derive.go`（增量）已并存；无等价测试 | 改造 | core:`pkg/expression/equivalence_test.go`（新增） | 超容差阻断 | E-V09-2；`go test ./pkg/expression -run TestDualEngineEquivalence -v` |
| I-V09.P4 | 安全配额 | 无 | 新建 | core:`pkg/expression/limits.go`（节点/窗口/内存/时间） | 超限拒绝并审计 | E-V09-3；`go test ./pkg/expression -run TestLimits -v` |
| I-V09.P5 | 算子注册表版本/hash | 无版本与 hash | 改造 | core:`pkg/expression/registry.go` + `ast.go` 输出 `ExpressionHash` | 未登记算子拒绝 | E-V09-2；`go test ./pkg/expression -run TestOperatorVersion -v` |
| I-V09.P6 | 执行层边界 | 无边界测试 | 改造 | core:`pkg/strategy` + `internal/repoguard` 禁执行逻辑入 DSL | 执行逻辑进 DSL→评审拒绝 | E-V09-1；`go test ./pkg/strategy -run TestDSLBoundary -v` |

**批量生成（E-V09-4）**：落点 core:`pkg/expression/batch.go` + 宿主 `pkg/mining/pipeline.go`；判据 = 1000 条表达式批量编译/求值无泄漏、耗时与候选数线性；产物 `reports/v2/E-V09-4/batch-stability.md`，门禁 `go test ./pkg/expression -run TestBatchGeneration -v`。

**依赖（DAG）**：W2；`I-V09 → I-V11.P1/P4`、`I-V13.P3`。

### V-10 · 受控随机状态机

**取证**：`pkg/state` 不存在；`pkg/backtest/state/state.go` 是 run 状态持久化（导入 `contracts/engine`），不是市场/组合状态机。ADR-044 D5 K1 要求 `pkg/state` 最小切片。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V10.P1 | 状态类型 | 无 `pkg/state`；`pkg/backtest/state` 不可替代 | 新建 | core:`pkg/state/model.go`（`MarketState`/`PortfolioState`/`RiskState`/`InfoSet`，字段带时间戳） | 字段缺时点→测试失败 | E-V10-1；`go test ./pkg/state -run TestStateModel -v` |
| I-V10.P2 | 纯转移 | 无 | 新建 | core:`pkg/state/transition.go`（`Apply(state,action,params)`，随机源显式注入） | 出现 I/O→违规 | E-V10-1；`go test ./pkg/state -run TestPureTransition -v` |
| I-V10.P3 | 不变量性质测试 | 无 | 新建 | core:`pkg/state/invariants_test.go`；**必须在 P1/P2 合并后立即写，先写空壳测试属波次倒置** | 不变量破坏→测试红 | E-V10-1；`go test ./pkg/state -run TestInvariants -v` |
| I-V10.P4 | 规格-代码映射 | 无 | 新建 | docs:`docs/design/v2-0-state-spec.md`（公式↔类型/函数一一对应） | 映射缺失→文档检查失败 | E-V10-2；`python tools/check_design_trace.py` + 人工对照表 |
| I-V10.P5 | 回测/实盘复用 | `pkg/trading/paper_session.go` 与 `pkg/backtest/tracker` 各有一套状态推进 | 改造 | core:`pkg/trading`、`pkg/backtest/tracker` 改调 `pkg/state.Apply` | 两处状态分叉→测试红 | E-V10-3；`go test ./e2e/v2 -run TestStateParity -v`（W2 后） |

**依赖（DAG）**：W0；`I-V10.P1/P2 → I-V12.P2/P3`、`I-V23.P2`。

### V-11 · 因子海选与零 DDL 经济学

**取证**：`pkg/mining/{pipeline.go,mining.go,governance.go,snapshot.go,registration_book.go}` 已存在；`governance.go:50` 有 `DetectOverfit`、`:114` 有 `ValidateOutOfSample`；无成本核算、无千级批次证据。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V11.P1 | 海选流水线 | `pipeline.go` 有 Proposer/Evaluator/Record；缺列式快照求值 | 改造 | core:`pkg/mining/pipeline.go` 接 `data:internal/lake` 快照；首切片 = 单快照 100 候选 | 数据缺失候选标不可评估 | E-V11-1；`go test ./pkg/mining -run TestScreenPipeline -v` |
| I-V11.P2 | 预注册规则 | `governance.go` 有过拟合/OOS 校验；无规则版本锁定 | 改造 | core:`pkg/mining/governance.go` 增规则 hash 与运行前锁定 | 运行后改规则→拒绝 | E-V11-1；`go test ./pkg/mining -run TestPreRegisteredRules -v` |
| I-V11.P3 | 只有淘汰权 | `registration_book.go:31` 是账本雏形，但无「海选→精验」强制路径 | 改造 | core:`pkg/mining` + `cmd/analysis` 只暴露淘汰接口；候选走同一账本（ADR-045 D8） | 海选直接转正→接口不存在 | E-V11-4；`go test ./cmd/analysis -run TestScreenNoPromotion -v` |
| I-V11.P4 | 零 DDL 候选 | `contracts/domain/factor.go` 只有编译期名册；无 `CandidateSpec` | 改造 | contracts:`domain/factor.go` 增 `CandidateSpec`；core:`pkg/expression` 按定义求值 | 需要 DDL/代码→验收失败 | E-V11-2；`go test ./e2e/v2 -run TestZeroDDLCandidate -v` |
| I-V11.P5 | 成本核算 | 无 | 新建 | core:`pkg/mining/cost.go`（耗时/内存/扫描字节，每千候选） | 成本不可测→报告不完整 | E-V11-1；产物 `reports/v2/E-V11-1/thousand-batch.md` |
| I-V11.P6 | 审计 | `registration_book.go` 有登记；无淘汰理由/运行 hash 审计 | 改造 | core:`pkg/mining` + `pkg/storage/{mining,factor_registration}.go` 写审计 | 审计缺失拒绝发布 | E-V11-3；`go test ./pkg/mining -run TestEliminationAudit -v` |

**依赖（DAG）**：W3；`I-V09.P3/P4 → I-V11.P4`；`I-V11.P1 → I-V11.P5`。

### V-12 · 事件驱动精验（ADR-044 重裁）

**取证**：今日频循环 `pkg/backtest/engine.go:1271`；实测 0 个事件类型、0 个事件队列（`pkg/eventstore` 为 `interfaces.go`/`schema.go` + 3 个测试）；T+1/印花税/板块涨跌幅/整手/参与率/平方根冲击六项已具备。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V12.P1 | 一套事件词汇与 `MarketBar` | 无事件类型；`domain.OHLCV` 贯穿引擎 | 新建 | contracts:`engine/event.go`（D2 择 `contracts/engine`，与 `runspec.go` 同包）；core:`pkg/event/model.go`；引擎只消费 `MarketBar` | 双命名/双契约→契约测试红 | E-V12-5；`go test ./engine -run TestEventVocabulary -v`（contracts） |
| I-V12.P2 | 逻辑时钟与确定性 | 日频按日推进；无事件队列 | 新建 | core:`pkg/event/{clock.go,queue.go}`（单调时钟、类型+序号排序、稳定键归并） | 事件时间倒退立即失败 | E-V12-1；`go test ./pkg/event -run TestDeterministicOrder -v` |
| I-V12.P3 | 组合状态机与权益单源 | tracker 已有 T+1/费用/持仓；权益曲线由 `tracker.GetPortfolioValue` 产出 | 改造 | core:`pkg/backtest/tracker` 接事件推进；`pkg/backtest/metrics` 只消费 | 无成交回报改持仓→测试红 | E-V12-3；`go test ./pkg/backtest/tracker -run TestLedgerConservation -v` |
| I-V12.P4 | 撮合适配与规则单一实现 | `pricelimit.go`/`exec_algo.go`/`engine_daily.go` 各有撮合逻辑；规则实现分散 | 新建 | core:`pkg/event/fill.go` 调唯一规则集；旧日频循环的撮合降 `reference` | 规则第二实现→对拍失败 | E-V12-2；`go test ./pkg/event -run TestFillUsesRuleSet -v` |
| I-V12.P5 | 权威指标与口径版本 | `pkg/backtest/metrics` 有公式；无 `metric_caliber_id`；旧引擎产物无 `engine=` 标记 | 改造 | core:`pkg/backtest/metrics` + `pkg/backtest/provenance.go` 增 `EngineStamp`/`metric_caliber_id` | 权威字段出现 legacy→校验红 | E-V12-5；`go test ./pkg/backtest -run TestMetricAuthority -v` |
| I-V12.P6 | K1~K4 parity 与差异归因 | 无 `e2e/v2`；无对拍 | 新建 | core:`e2e/v2/{parity_test.go,diff_report_test.go}`；K1 两次 run 逐位一致 → K2 规则对拍 → K3 切权威 → K4 退役 | parity 未过回退旧引擎，不并行权威 | E-V12-1/E-V12-2/E-V12-4；`go test ./e2e/v2 -run TestK1Bitwise -v`、`go test ./e2e/v2 -run TestK2RulesParity -v` |

**依赖（DAG）**：W2；`I-V10.P1/P2 → I-V12.P3`；`I-V22.P1 → I-V12.P4`；`I-V12.P5 → I-V44.P3`。

### V-13 · 生产转正（ADR-045 重裁）

**取证**：因子账本在 `core:pkg/mining/registration_book.go:31`（非 strategy）；`pkg/storage/factor_registration.go`/`mining.go` 存在；`strategy:internal/asset/model.go` 的 `Status` 只服务策略制品；`data:internal/sync` 有 `runner.go`/`worker.go`/`job.go` 可做回填。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V13.P1 | 生命周期状态机 | 账本雏形存在但无六态迁移；无审计写入 | 改造 | core:`pkg/mining/lifecycle.go`（新增文件）+ `registration_book.go`（六态、按 `(名,版本hash)`） | 非法迁移拒绝并审计 | E-V13-1；`go test ./pkg/mining -run TestFactorLifecycle -v` |
| I-V13.P2 | 证据包 | `orch:internal/queue/evidence.go:43/92` 可存证据坐标；core 无引用 | 改造 | core:`pkg/mining` 存证据引用与 hash，正文落 orch | 证据缺失不能 approved | E-V13-1；`go test ./pkg/mining -run TestPromotionEvidence -v` |
| I-V13.P3 | 登记驱动计算 | `pkg/domain/factor_def_seed.go` 是编译期种子；`pkg/expression/registry.go` 不读账本 | 改造 | core:`pkg/expression` 按名解析 active 版本；`pkg/backtest` setup 读账本（ADR-045 D6） | 草稿因子 fail-closed | E-V13-2/E-V13-4；`go test ./e2e/v2 -run TestFactorRegistration -v` |
| I-V13.P4 | 回填与调度 | `data:internal/sync/{runner,worker,job}.go` 已具备 | 复用 | data:`internal/sync` 接转正触发；orch `internal/queue` 建任务 | 回填失败重试并告警 | E-V13-3；`go test ./internal/sync -run TestBackfill -v` |
| I-V13.P5 | 回滚 | 无账本回滚 | 改造 | core:`pkg/mining` 标 `rolled_back` + 解析校验（ADR-045 D4） | 回滚失败冻结新变更 | E-V13-3；`go test ./pkg/mining -run TestLedgerRollback -v` |
| I-V13.P6 | 治理与审批角色 | `pkg/storage/factor_registration.go` 有审计表；无角色分离 | 改造 | core:`pkg/mining` + `pkg/storage/factor_registration.go` 记录提出/验证/批准与例外到期 | 同人三角色→拒绝 | E-V13-1；`go test ./pkg/mining -run TestApprovalRoles -v` |

**依赖（DAG）**：W3；`I-V19.P3`、`I-V09.P5`、`I-V11.P3` 先行；`I-V13.P3 → I-V44.P5`（OOS 需登记因子版本）。

### V-14 · 合成数据与压力测试

**取证**：analytics 有 `montecarlo.go:45`（`buildMonteCarloPayload`），无 bootstrap/GARCH/regime 条件生成/场景库/风格化事实。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V14.P1 | Block Bootstrap | 无 | 新建 | analytics:`internal/analysis/stress/bootstrap.go`（移动块/stationary） | 块长无效拒绝 | E-V14-1；`go test ./internal/analysis/stress -run TestBootstrap -v` |
| I-V14.P2 | GARCH/GJR | 无 | 新建 | analytics:`internal/analysis/stress/garch.go` | 不收敛返回错误 | E-V14-1；`go test ./internal/analysis/stress -run TestGARCH -v` |
| I-V14.P3 | Regime 条件生成 | 无 | 新建 | analytics:`internal/analysis/stress/regime.go` | regime 缺失回退全样本并标记 | E-V14-1；`go test ./internal/analysis/stress -run TestRegimeConditional -v` |
| I-V14.P4 | 压力场景库 | 无 | 新建 | analytics:`internal/analysis/stress/scenarios.go`（流动性枯竭/跳空/相关性上升/波动突变，版本化） | 场景版本缺失拒绝 | E-V14-1；`go test ./internal/analysis/stress -run TestScenarios -v` |
| I-V14.P5 | 风格化事实检验 | 无 | 新建 | analytics:`internal/analysis/stress/facts.go` | 未通过不采用 | E-V14-1；报告 `reports/v2/E-V14-1/stylized-facts.md` + 门禁 |
| I-V14.P6 | 使用纪律 | `montecarlo.go` 无用途约束 | 改造 | analytics:`internal/analysis/montecarlo.go` + `report.go` 标「仅压力」 | 合成数据调参→报告拒绝 | E-V14-3；`go test ./internal/analysis -run TestSyntheticUsage -v` |

**依赖（DAG）**：W4；`I-V08.P3 → I-V14.P3`；`I-V06.P1 → I-V14.P2`。

### V-15 · 时序基础模型定位（⏸ 挂起）

**取证**：analytics 纯 Go（`go.mod` 仅 kit+pgx），无推理运行时、无权重治理、无 TSFM 适配器。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仅设计保留） | 失败/降级 | 验收 |
|---|---|---|---|---|---|---|
| I-V15.P1 | 适配器接口 | 无 | 挂起 | analytics:`internal/analysis/tsfm/adapter.go` | 服务不可用返回错误 | E-V15-1；未覆盖 |
| I-V15.P2 | 合成场景 | 无 | 挂起 | analytics:`internal/analysis/tsfm/synthetic.go` | 失败回退 GARCH | E-V15-1；未覆盖 |
| I-V15.P3 | 冷启动先验 | 无 | 挂起 | analytics:`internal/analysis/tsfm/prior.go` | 置信度低标不可用 | E-V15-2；未覆盖 |
| I-V15.P4 | 波动分位 | 无 | 挂起 | analytics:`internal/analysis/tsfm/quantile.go` | 越界拒绝 | E-V15-1；未覆盖 |
| I-V15.P5 | 评测协议 | 无 | 挂起 | analytics:`internal/analysis/tsfm/eval.go`（预注册 + GARCH 基线） | 无泄漏证据不采用 | E-V15-2；未覆盖 |
| I-V15.P6 | 治理/回退 | 无 | 挂起 | analytics:`internal/analysis/tsfm/version.go` + docs | 版本缺失不可复现 | E-V15-3；未覆盖 |

**依赖（DAG）**：无出边；重开后依赖 V-14。

### V-16 · 数据宽度

**取证**：data `internal/schema/market.go`、`visible_at.go:104`；`internal/ingest/declarations_{tushare,tushare_macro,tushare_daily_basic,tushare_moneyflow,eastmoney,xueqiu,juchao,mootdx,yahoo_finance,alpha_vantage}.go` 已存在；无合约/条款模型、无期权/可转债/期货声明。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V16.P1 | 统一数据模型 | 只有标的+日频 OHLCV | 新建 | data:`internal/schema/contract.go`（`Instrument/Contract/TermStructure/ClauseState`） | 模型冲突拒绝迁移 | E-V16-2；`go test ./internal/schema -run TestContractModel -v` |
| I-V16.P2 | 现有资产补项 | 已有 tushare_daily_basic/moneyflow/macro、eastmoney、xueqiu；缺两融/解禁/质押/ETF 份额 | 改造 | data:`internal/schema/market.go` + 现有 `declarations_*` 扩字段 | 字段缺失标「未接入」 | E-V16-1；产物 `reports/v2/E-V16-1/width-matrix.csv` |
| I-V16.P3 | 新资产类别 | 无期权/可转债/期货/海外声明 | 新建 | data:`internal/ingest/declarations_{options,convertible,futures,overseas}.go` | 合约主数据缺失拒绝入库 | E-V16-2；`go test ./internal/ingest -run TestOptionsDeclaration -v` |
| I-V16.P4 | PIT 与公司行动 | `internal/schema/visible_at.go:104`、`internal/normalize/pit.go` 已具备 | 改造 | data:`internal/normalize/pit.go` 增公告/生效/修订三时间 | 时区/日历错误阻断 | E-V16-3；`go test ./internal/normalize -run TestPITContract -v` |
| I-V16.P5 | 质量与覆盖 SLO | `internal/ingest/gate.go` 有基础门 | 新建 | data:`internal/catalog/slo.go` + `internal/ingest/gate.go` 扩覆盖率/延迟/缺失/异常 | 不达标不进入策略；零值与「未披露」不得折叠：成分权重 `0`/负值/`NaN`/`±Inf` 写面拒收（`ErrInvalidIndexWeight`）且库 `ck_index_constituents_weight` 兜底（ADR-0015，已落地） | E-V16-1；`go test ./internal/catalog -run TestSLOWidth -v` |
| I-V16.P6 | ADR 门禁 | 无数据模型 ADR | 新建 | docs:`docs/adr/adr-050-contract-data-model.md`（编号 ADR-050，**不得占用 ADR-044**） | 未 Accepted 不施工 | E-V16-2；`python tools/check_doc_links.py` + ADR 状态检查 |
| I-V16.P7 | 存量库不变式回填 | data:`internal/schema/guard.go` 已有 `GuardedConstraint`；`Check` 谓词字段与 `ck_index_constituents_weight` 两处登记已落 | 改造 | data:`internal/schema/{guard.go,market.go}`：既有库经 `ApplyGuardedConstraints` 补任意谓词 `CHECK`；脏库只 WARN（违规行数 + 样例）、不加约束、不击穿启动 | 只在建表生效→守卫红；脏库强行加约束→启动被击穿→测试红 | E-V16-4；`go test ./internal/schema -run TestGuardedConstraints_RegisterIndexWeightCheck -v`（真库腿另由 `TestApplyGuardedConstraints_WeightCheckSkipsDirtyData` 钉） |

**依赖（DAG）**：W1；`I-V04.P2 → I-V16.P1`；`I-V31.P1 ← I-V16.P4`。

### V-17 · 成交与滑点审计（ADR-048 D4/D5）

**取证**：broker 无 `internal/ledger`；订单/成交在 `internal/gateway/mock.go` 内存；唯一持久表 `broker.order_acks`（`ackstore/ddl.go:24`，语义是订单回执幂等映射，**不是**成交账本）；`internal/reconcile/reconcile.go` 已有对账。ADR-048 D4：逐笔分解归 core 权威账本。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V17.P1 | 账本模型（含 `arrival_price`） | 无订单/成交/持仓账本；`contracts/broker/orders.go` 无 `arrival_price` | 新建 | core:`pkg/ledger/model.go`（`OrderLedgerEntry/FillLedgerEntry/PositionLot/CashLedger`，主键含 `order_id`/`fill_id`，外键 `decision_id`）；broker 只回传 `arrival_price` | 缺 `arrival_price` 记「未覆盖」，不填 0 | E-V17-1；`go test ./pkg/ledger -run TestLedgerModel -v` |
| I-V17.P2 | 双格式审计 | 无 JSONL/Parquet 账本 | 新建 | core:`pkg/ledger/audit.go`（JSONL 追加不可变）；Parquet 日聚合由 data `internal/lake` 以**文件协议**消费（无 Go 依赖） | 双写不一致告警并阻断 TCA | E-V17-1；`go test ./pkg/ledger -run TestDualAudit -v` |
| I-V17.P3 | 滑点分解 | `pkg/marketimpact` 只能算冲击；无 arrival/timing/fee 分解 | 新建 | core:`pkg/ledger/slippage.go`（arrival/impact/timing/fee + 残差） | 数据不足标「不可判定」 | E-V17-2；报告 `reports/v2/E-V17-2/slippage.md` + 门禁 |
| I-V17.P4 | 对账 | `broker:internal/reconcile/reconcile.go` 已有差异分类 | 复用 | broker:`internal/reconcile` 输出差异；core 账本消费 | 差异未处理禁止发布 TCA | E-V17-3；`go test ./internal/reconcile -run TestReconcile -v`（broker） |
| I-V17.P5 | 查询与保留 | 无 | 新建 | core:`pkg/ledger/query.go`（按标的/时段/算法/规模聚合 + 保留策略） | 超时降级只读日聚合 | E-V17-2；`go test ./pkg/ledger -run TestQuery -v` |
| I-V17.P6 | paper 也写账本 | `pkg/trading/paper_session.go` 产出 `PaperFill`，不落账本 | 改造 | core:`pkg/trading/paper_session.go` 写 `pkg/ledger`；`order_store.go` 落 `decision_id` | 账本缺失→paper 结果不可晋级 | E-V17-1；`go test ./pkg/trading -run TestPaperLedger -v` |
| I-V17.P7 | 决策时点价捕获（来源 + 时戳） | core 无捕获点：`pkg/ledger.PriceObservation` 只有 state/value/reason；`BrokerHTTPPort.SubmitOrder` 从不填 `broker.OrderRequest.ArrivalPrice`（contracts v0.12.0 字段已就绪） | 新建 | core:`pkg/trading/arrival.go`（`ArrivalSource`/`CaptureArrival`：值 + 行情来源 + 行情时戳；缺失一律 uncovered 且原因必填）+ `pkg/brokerhttp/port.go`（下单 wire 带 `arrival_price`） | 无行情源/读失败/非正价/缺来源/缺时戳→uncovered+原因；不得填 0、不得用成交价或收盘价顶替；非法观测按 `ErrArrivalPriceInvalid` 拒绝 | E-V17-4；`go test ./pkg/trading -run TestDecisionArrivalCapture -v` |

**依赖（DAG）**：W3；`I-V01.P1/P2 → I-V17.P1`；`I-V22.P1/P2/P3/P5 → I-V17.P1`；`I-V17.P1 → I-V37.P1`、`I-V22.P4`。

### V-18 · Schema Contract 与适配器

**取证**：`contracts/domain/market/` 是**包目录**（`types.go`/`visibility.go`/`provider.go`/`frequency.go`）；`pkg/marketdata/{adapter,provider,router}.go` 已存在；`contracts/conformance/` 有 `cases.go`/`cases.json` 与 broker/run 用例；无事件契约、无 `domain/feature.go`。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V18.P1 | 标准事件契约 | 无事件类型；`domain/market/types.go` 有 OHLCV/单位 | 改造 | contracts:`domain/market/event.go`（包内新增）+ `domain/feature.go`；一套词汇（ADR-044 D2） | 单位/时点缺失拒绝 | E-V18-2；`go test ./domain/market -run TestStandardEvent -v` |
| I-V18.P2 | 适配器接口 | `pkg/marketdata/adapter.go`/`provider.go` 已有 Provider 接口 | 改造 | core:`pkg/marketdata` 增 `MarketFeedAdapter`（Parquet/DB/WS/回放） | 不支持→启动失败 | E-V18-1；`go test ./pkg/marketdata -run TestAdapterContract -v` |
| I-V18.P3 | 引擎无知 | `pkg/backtest/engine.go` 内有数据源分支 | 改造 | core:`pkg/backtest` 只消费标准事件 | 出现数据源分支→测试红 | E-V18-1；`go test ./pkg/backtest -run TestSourceAgnostic -v` |
| I-V18.P4 | 契约测试 | `contracts/conformance` 已有套件骨架 | 改造 | contracts:扩 `conformance/conformance_test.go` 增事件用例 | 任一适配器不通过拒绝合入 | E-V18-2；`go test ./conformance -run TestMarketEventContract -v` |
| I-V18.P5 | fail-fast | 无字段缺失快速失败 | 改造 | core:`pkg/marketdata` 启动/首批数据校验 | 缺字段首批即失败 | E-V18-3；`go test ./pkg/marketdata -run TestFailFast -v` |
| I-V18.P6 | 版本化 | 无契约版本策略 | 改造 | contracts:`domain/market` + `domain/version.go`（新增） | 不兼容升级拒绝 | E-V18-2；`go test ./domain -run TestContractVersion -v` |

**依赖（DAG）**：W0；`I-V28.P1 → I-V18.P1`；`I-V18.P1 → I-V12.P1`。

### V-19 · FeatureMap 动态特征

**取证**：`pkg/feature` 不存在；`contracts/domain/feature.go` 不存在；引擎通过 `pkg/backtest/factor_derive.go` 与 `pkg/domain/factor_def_seed.go` 枚举因子；`pkg/mining/registration_book.go` 可作目录真相（ADR-045 D8）。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V19.P1 | 强类型键 | 无 | 新建 | contracts:`domain/feature.go`（`FeatureKey<T>`/`FeatureCatalogEntry`） | 重名/类型冲突拒绝注册 | E-V19-2；`go test ./domain -run TestFeatureKey -v` |
| I-V19.P2 | FeatureMap | 无 | 新建 | core:`pkg/feature/map.go`（`FeatureMap`+显式 `Missing`） | 缺失返 `Missing`，不返 0 | E-V19-3；`go test ./pkg/feature -run TestFeatureMap -v` |
| I-V19.P3 | 生命周期 | 无特征生命周期；账本在 `pkg/mining` | 改造 | core:`pkg/mining` 记账本状态；`pkg/feature/catalog.go`（随 `I-V20.P2` 新建）只读解析（不复制目录真相） | 弃用键无警告→测试红 | E-V19-1；`go test ./pkg/feature -run TestFeatureLifecycle -v` |
| I-V19.P4 | 引擎不枚举因子 | `factor_derive.go:218/284/312` 有 z-score 与因子分支 | 改造 | core:`pkg/backtest/factor_derive.go` 改按键取值 | 引擎出现因子分支→测试红 | E-V19-1；`go test ./pkg/backtest -run TestFactorAgnostic -v` |
| I-V19.P5 | 目录与发现 | 无目录 API | 改造 | core:`pkg/mining` 暴露目录查询；agent:`pkg/ai/tools` 注册发现工具 | 未登记特征不可发现 | E-V19-1；`go test ./pkg/ai/tools -run TestFeatureDiscovery -v` |
| I-V19.P6 | 双引擎一致 | 无 | 新建 | core:`pkg/feature/equivalence_test.go` | 超容差阻断 | E-V19-4；`go test ./pkg/feature -run TestEngineEquivalence -v` |

**依赖（DAG）**：W0 先做 P1/P2；W3 做 P3/P5；`I-V28.P2 → I-V19.P1`。

### V-20 · 数值归一化隔离

**取证（关键订正）**：z-score **已存在**三处——`pkg/backtest/engine.go:2395-2413`、`pkg/backtest/factor_derive.go:218/284/312`、`pkg/backtest/run_context.go:451/551`；另有 `internal/analysisartifact/builder.go:110-134/300`、`pkg/backtest/cache/factor_cache.go:11/17/71`。`pkg/feature` 不存在。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V20.P1 | 引擎只认真实量 | 三处引擎内 z-score（上列行号） | 改造 | core:迁移 `engine.go`/`factor_derive.go`/`run_context.go` 的标准化到 `pkg/feature/normalize.go`（新建）；首切片 = 三处调用点清零 | 引擎内归一化→测试红 | E-V20-2；`go test ./pkg/backtest -run TestRawLedger -v` + 迁移清单 `reports/v2/E-V20-2/migration.md` |
| I-V20.P2 | 特征层归一化 | 无 `pkg/feature` | 新建 | core:`pkg/feature/normalize.go`（截面 z-score/rank、时序标准化、对数收益） | 拟合窗含未来拒绝 | E-V20-1；`go test ./pkg/feature -run TestNormalization -v` |
| I-V20.P3 | 变换不变性 | 无 | 新建 | core:`pkg/backtest/transform_invariance_test.go` | 账本随变换变化→测试红 | E-V20-1；`go test ./pkg/backtest -run TestTransformInvariance -v` |
| I-V20.P4 | 版本与快照 | `pkg/backtest/provenance.go` 已有 provenance，无归一化版本 | 改造 | core:`pkg/backtest/provenance.go` 增方法/参数/窗口 | 缺版本不可复现 | E-V20-3；`go test ./pkg/backtest -run TestNormalizationProvenance -v` |
| I-V20.P5 | 静态检查 | 守卫不存在；**先上守卫必红** | 新建 | core:`internal/repoguard/no_normalization_in_engine_test.go`；**启用条件 = P1 迁移完成** | 违规调用→测试红 | E-V20-2；`go test ./internal/repoguard -run TestNoNormalizationInEngine -v` |
| I-V20.P6 | 文档 | 无口径说明 | 改造 | docs:`docs/SYSTEM-DESIGN.md` §5 + 本文件 | 文档缺失→链接/计数检查失败 | E-V20-2；`python tools/check_doc_links.py` |

**依赖（DAG）**：W2；`I-V19.P2 → I-V20.P2`；`I-V20.P1 → I-V20.P5`（顺序不可颠倒）。

### V-21 · 双态存储身份一致

**取证**：`data:internal/serving/version.go:37`（`DataVersion`）、`dataset.go:112`（`snapshotInput`）、`export.go`（仅 JSON）、`internal/evidence/evidence.go:88`（`CanonicalHash`）；无 lake。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V21.P1 | 身份 | `internal/serving/version.go` 有 `DataVersion`，未与六分量打通 | 改造 | data:`internal/serving/{version,dataset}.go` 输出 `DatasetIdentity` | 身份缺失不可用 | E-V21-1；`go test ./internal/serving -run TestIdentity -v` |
| I-V21.P2 | 双向导出 | `internal/serving/export.go` 仅 JSON；无导入 | 改造 | data:`internal/serving/export.go` + `internal/lake` 双向；生产不反写研发 | hash 不一致阻断 | E-V21-1；`go test ./internal/serving -run TestBidirectionalExport -v` |
| I-V21.P3 | 转正路径 | 无转正记录 | 改造 | data:`internal/serving/dataset.go` 记源快照 hash + 目标分区 | 生产反写研发拒绝 | E-V21-3；`go test ./internal/serving -run TestPromotionPath -v` |
| I-V21.P4 | 一致性校验 | `internal/evidence/evidence.go` 有 canonical hash；无一致性报告 | 改造 | data:`internal/evidence/consistency.go`（新增）+ `internal/store/availability.go` 抽样 | 不一致告警并阻断 | E-V21-2；报告 `reports/v2/E-V21-2/consistency.md` + 门禁 |
| I-V21.P5 | 失败处理 | 无快照回退 | 改造 | data:`serving` 回退上一快照并告警 | 回退失败冻结查询 | E-V21-3；`go test ./internal/serving -run TestSnapshotFallback -v` |
| I-V21.P6 | 生命周期 | 无 | 新建 | data:`internal/lake/lifecycle.go`（归档不丢身份） | 归档丢身份拒绝 | E-V21-2；`go test ./internal/lake -run TestArchiveIdentity -v` |

**依赖（DAG）**：W1；`I-V04.P1/P2 → I-V21.P2`；`I-V21.P1 → I-V44.P1`。

### V-22 · 微观撮合保真（ADR-044/048 重裁）

**取证**：T+1（`pkg/backtest/tracker`+`pkg/settlement/settlement.go`）、涨跌停（`pkg/backtest/pricelimit.go`）、整手（`pkg/risk/lot.go`）、参与率截断（`pkg/backtest/exec_algo.go`）、平方根冲击（`pkg/marketimpact/market_impact.go:47`）、费用（`pkg/execution/cost.go:139`）**六项已具备**；真缺口 = tick 取整显式化、冲击校准、缺失语义、差异归因。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V22.P1 | 规则集单一实现 | `pricelimit.go`、`pkg/risk/lot.go` 各自实现；无 `TradingRuleSet` | 改造 | core:`pkg/backtest/pricelimit.go` 抽唯一规则集，`pkg/event/fill.go`（随 `I-V22.P5` 新建）调用（**目标态/新建待接线**：该包与撮合调用点均未存在）；tick 取整显式化（0.01 元） | 规则缺失拒绝运行 | E-V22-1；`go test ./pkg/backtest -run TestRuleSet -v` |
| I-V22.P2 | T+1 交收（**复用，不新建**） | `pkg/settlement/settlement.go:23/36/48` + `pkg/backtest/tracker/tracker.go` + `tracker_t1_test.go` | 复用 | core:`pkg/backtest/tracker` 状态机（多批次累加）与 `pkg/settlement` 纯函数（替换）双向钉住；二者语义不同不可互替，tracker 只调 `settlement.IsFlat`，不调用 `RollOver/SellableQty` | 当日买入可卖→测试红 | E-V22-2；`go test ./pkg/settlement -run TestT1 -v`、`go test ./pkg/backtest/tracker -run TestT1 -v`（事件序） |
| I-V22.P3 | 费用与税费（复用+版本化） | `pkg/execution/cost.go:139` Commission、`pkg/trading/paper_cost.go` | 改造 | core:`pkg/execution/cost.go` 增口径版本并进 `run_spec` | 费用为负/口径错→测试红 | E-V22-4；`go test ./pkg/execution -run TestFees -v` |
| I-V22.P4 | 冲击模型（复用+校准+缺失语义） | `market_impact.go:47` 平方根；`adv<=0` 返回 0（违反不变量） | 改造 | core:`pkg/marketimpact` 缺失改「未覆盖/拒绝」；analytics 用账本按标的分时段回归校准 | 缺失默认零冲击→测试红 | E-V22-3；报告 `reports/v2/E-V22-3/impact-calibration.md` + `go test ./pkg/marketimpact -run TestImpactCalibration -v` |
| I-V22.P5 | 成交模型 | `pkg/backtest/{pricelimit,exec_algo,engine_daily}.go` 有涨跌停/部分成交 | 新建 | core:`pkg/event/fill.go` 驱动；旧日频成交模型降 `reference` | 涨跌停成交→测试红 | E-V22-1；`go test ./pkg/backtest -run TestFillConstraints -v` |
| I-V22.P6 | 对拍与差异归因 | 无对拍；无归因表 | 新建 | core:`pkg/conformance/trading_rules_test.go`（`pkg/conformance` 已有 `conformance_test.go`）+ `e2e/v2/diff_attribution_test.go` | 未归因不得宣称保真 | E-V22-1/E-V22-5；`go test ./pkg/conformance -run TestTradingRuleConformance -v` + 报告 `reports/v2/E-V22-5/` |

**依赖（DAG）**：`P1/P2/P3/P5` 在 W2；`P4/P6` 在 W3（需 `I-V17.P1` 账本）。

### V-23 · 杜绝未来函数（ADR-049）

**取证**：`data:internal/schema/visible_at.go:104`（`GateClass`）、`contracts/domain/market/visibility.go` 已具备；core 无 `InfoSet`；`pkg/sandbox/{runner,staticcheck,wasm}` 存在；`kit/sandbox/runner/runner.go:61` 自述无网络隔离。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V23.P1 | 双时间 | `visible_at.go` 已有 A/B/C 表与 `GateClass`；无 `event_time` 类型 | 改造 | data:`internal/schema/visible_at.go` 增 `event_time`/`knowledge_time`；contracts `domain/market/visibility.go` 复用 | 缺 `visible_at` 不可用 | E-V23-3；`go test ./internal/schema -run TestVisibleAt -v` |
| I-V23.P2 | 信息集类型 | 无 `InfoSet` | 新建 | core:`pkg/state/infoset.go` + contracts `domain/timed.go`（`TimedValue<T>`） | 直接访问原表→编译失败 | E-V23-3；`go test ./pkg/state -run TestInfoSet -v` |
| I-V23.P3 | 运行时闸门（**执行点在 data**） | 原稿把 `PitGate` 放 core（与 as-built 相反）；data 读面已有 PIT | 改造 | data:`internal/store/{bars,availability}.go` 读面过滤；core:`pkg/backtest/run_context.go` 只做后置断言（ADR-049 D2） | 越界→fail-closed 并审计 | E-V23-3；`go test ./internal/store -run TestPITRead -v`（data）、`go test ./pkg/backtest -run TestInfoSetAssert -v` |
| I-V23.P4 | 静态检查 | 无 | 新建 | core:`internal/repoguard/no_future_access_test.go` | 未来窗口访问→测试红 | E-V23-2；`go test ./internal/repoguard -run TestNoFutureAccess -v` |
| I-V23.P5 | 反例套件 | 无 | 新建 | core:`e2e/v2/lookahead_cases_test.go`（提前财报/宏观/修订/复权/成分股） | 任一反例通过→阻断 | E-V23-1；`go test ./e2e/v2 -run TestLookaheadCases -v` |
| I-V23.P6 | 无旁路 | `pkg/sandbox` 存在；无 `unsafe` 标记 | 改造 | core:`pkg/sandbox` 产物标 `UnsafeArtifact`；独立进程/数据集 | 沙箱产物晋级→拒绝 | E-V23-1；`go test ./pkg/sandbox -run TestUnsafeArtifact -v` |

**依赖（DAG）**：W0 做 P1/P2，W2 做 P3~P6；`I-V10.P1 → I-V23.P2`；`I-V23.P3 → I-V30.P4`。

### V-24 · 参数高原

**取证**：analytics 只有 `sensitivity.go:23` 网格展开；无 plateau/PBO；`orch:internal/plan` 与 `queue` 可承载预算。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V24.P1 | 邻域定义 | 无 | 新建 | analytics:`internal/analysis/plateau.go`（`ParameterGrid`，预注册） | 网格未声明拒绝评估 | E-V24-1；`go test ./internal/analysis -run TestPlateauGrid -v` |
| I-V24.P2 | 邻域统计 | 无 | 新建 | analytics:`internal/analysis/plateau.go`（均值/方差/最差分位/胜率/换手 + 热力图） | 样本不足标不可判定 | E-V24-2；报告 `reports/v2/E-V24-2/plateau.md` |
| I-V24.P3 | 选择规则 | 无 | 新建 | analytics:`internal/analysis/plateau.go`（拒绝孤立尖峰） | 孤立尖峰→拒绝 | E-V24-2；`go test ./internal/analysis -run TestPlateauSelect -v` |
| I-V24.P4 | PBO/CSCV | 无 `pbo.go` | 新建 | analytics:`internal/analysis/pbo.go` | PBO 超阈值不晋级 | E-V24-3；报告 `reports/v2/E-V24-3/pbo.md` + 门禁 |
| I-V24.P5 | OOS 联动 | 无 | 新建 | analytics:`internal/analysis/plateau.go` + `report.go` 出相关性 | 无相关性→复核规则 | E-V24-4；`go test ./internal/analysis -run TestPlateauOOS -v` |
| I-V24.P6 | 计算预算 | orch 有 `internal/plan`/`internal/queue` | 改造 | orch:`internal/plan` + `internal/queue` 增邻域预算/缓存 | 超预算拒绝并报告 | E-V24-2；`go test ./internal/plan -run TestPlateauBudget -v` |

**依赖（DAG）**：W3；`I-V01.P3/P4 → I-V24.P4`；`I-V27.P1 → I-V24.P5`。

### V-25 · 影子对照

**取证**：`strategy:internal/asset/hash.go:41` 有 `VersionHash`；`promotions.go:16` 有 promotion 审计；`pkg/backtest/run_context.go` 可锁口径；无基线身份/影子任务/Δ 报告。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V25.P1 | 基线身份 | 无 `BaselineIdentity` | 新建 | strategy:`internal/asset/baseline.go`（策略版本+参数包+快照+引擎） | 基线缺失不可比较 | E-V25-1；`go test ./internal/asset -run TestBaselineIdentity -v` |
| I-V25.P2 | 同口径 | `run_context.go` 可锁 run spec；锁档主体已随 contracts v0.23.0 下沉 | 改造 | contracts:`shadow/shadow_caliber.go`（锁档主体，v0.23.0 下沉）+ core:`pkg/backtest/shadow_caliber.go`（黄金字节与未接入显式态） | 口径变更任务失败 | E-V25-1；`go test ./shadow -run TestLockGoldenBytes -v`（contracts）、`go test ./pkg/backtest -run TestLockShadowCaliber -v`（core）、`go test ./pkg/backtest -run TestShadowSpecSinkContext -v`（core） |
| I-V25.P3 | 预注册指标 | `internal/analysis/benchmark.go:67` 有基准负载 | 改造 | analytics:`internal/analysis/benchmark.go` 预注册主/约束指标，带 `metric_caliber_id` | 指标事后改拒绝 | E-V25-2；`go test ./internal/analysis -run TestPreRegisteredMetrics -v` |
| I-V25.P4 | 自动影子任务 | `orch:internal/queue` 有 worker/model | 改造 | orch:`internal/queue` 生成影子任务并落证据账本 | 队列失败重试并告警 | E-V25-2；`go test ./internal/queue -run TestShadowJob -v` |
| I-V25.P5 | 增量报告 | 无 | 新建 | analytics:`internal/analysis/shadow.go`（ΔSharpe/ΔMaxDD/ΔTurnover/容量/CI） | 缺 CI 报告不完整 | E-V25-2；报告 `reports/v2/E-V25-2/delta.md` |
| I-V25.P6 | 晋级门禁 | `strategy:promotions.go:16` 只有记录 | 改造 | strategy:`internal/asset/promotions.go` 增门禁（未达标拒绝替换） | 样本内比较→拒绝 | E-V25-3；`go test ./internal/asset -run TestShadowGate -v` |

**依赖（DAG）**：W3；`I-V24.* → I-V25.*`；`I-V27.P3 → I-V25.P2`。

**落点迁移（2026-12-04 订正，2026-12-06 合并复核）**：`I-V25.P2` 的同口径锁先落 `pkg/backtest/walkforward/shadow_spec.go`；core `6b053dd` 已把锁档主体下沉 contracts v0.23.0（`contracts:shadow/shadow_caliber.go`（`Caliber` / `Spec` / `Lock` / `Verify`）+ 测试），core 侧只剩 `pkg/backtest/shadow_caliber.go`（未导出 `lockShadowCaliber`（黄金字节）与 `WithShadowSpecSink`（未接入显式态））。判据随包改为 contracts `./shadow -run TestLockGoldenBytes` + core `./pkg/backtest -run TestLockShadowCaliber` / `-run TestShadowSpecSinkContext`；原 `./pkg/backtest/walkforward -run TestShadowSpec` 已零匹配（`go test -list` 无输出仍 exit 0），不得再用。**复核边界**：core `docs/TASKS.md` 的对应收口记录在该工作区仍是未提交改动，代码落地本身在 `6b053dd` / contracts `v0.23.0`；本文只引用已合入代码，不把未提交台账当 main 事实。重开条件：contracts 锁档再迁回 core 时，判据与断言不变、只随包改命令。

### V-26 · 分行情归因

**取证**：`analytics` 有 `attribution.go:40/69`、`metrics.go:70`、`stats.go:6/18/34`、`report.go:17`、`export.go:22`；无切片定义、无小样本纪律、无 V-38 输出。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V26.P1 | 切片定义 | 无 | 改造 | analytics:`internal/analysis/attribution.go` 增 `SliceDefinition`（波动分位/趋势/流动性/regime，版本化） | 定义缺失拒绝出报告 | E-V26-1；`go test ./internal/analysis -run TestSliceDefinition -v` |
| I-V26.P2 | 切片指标 | `metrics.go:70` 有全局指标 | 改造 | analytics:`internal/analysis/metrics.go` 按切片输出收益/回撤/胜率/换手/暴露/样本量/CI | 指标缺失报告失败 | E-V26-1；报告 `reports/v2/E-V26-1/slices.md` |
| I-V26.P3 | 小样本纪律 | `stats.go:18` 有样本标准差 | 改造 | analytics:`internal/analysis/stats.go` 增最小样本与「不可判定」 | 小样本下确定性结论→拒绝 | E-V26-2；`go test ./internal/analysis -run TestSmallSample -v` |
| I-V26.P4 | 归因分解 | `attribution.go` 有因子/Brinson | 改造 | analytics:`internal/analysis/attribution.go` 增行业/风格/成本分解与残差 | 分解不平→残差报告 | E-V26-1；`go test ./internal/analysis -run TestAttributionBreakdown -v` |
| I-V26.P5 | 标准报告 | `report.go:17` 有报告 ID；`export.go` 有 HTML/CSV | 改造 | analytics:`internal/analysis/report.go` 增切片章节与交易清单 | 缺清单报告不完整 | E-V26-3；`go test ./internal/analysis -run TestSliceReport -v` |
| I-V26.P6 | 输出到 V-38 | 无链路 | 改造 | analytics:切片结果落证据；core:`pkg/risk` 消费必亏环境候选 | 无输出→V-38 无法消费 | E-V26-3；`go test ./pkg/risk -run TestSliceToRegime -v` |

**依赖（DAG）**：W3；`I-V27.P5 → I-V26.P5`；`I-V26.P6 → I-V38.P2`。

### V-27 · 滚动前向测试

**取证**：`pkg/backtest/walkforward/walkforward.go` 已存在；`contracts/domain/walkforward_json.go` 已存在；无 purge/embargo、无锁定、无逐折记录。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V27.P1 | 折叠 | `walkforward.go` 已有窗口切分 | 复用 | core:`pkg/backtest/walkforward` 接 `WalkForwardSpec` | 折叠非法拒绝 | E-V27-2；`go test ./pkg/backtest/walkforward -run TestBuildWindows -v` |
| I-V27.P2 | purge/embargo | `cmd/analysis/handlers_walkforward.go` 已把 `purge_embargo` 定为必填并拒非法合计；`walkforward` 侧 `PurgeEmbargoSpec` 已具备 | 改造 | core:`pkg/backtest/walkforward/purge_embargo.go`（字段 `WalkForwardRequest.purge_embargo`，JSON tag 齐备） | 泄漏→结果作废；缺隔离带或两项合计为 0 ⇒ 400（显式 `0` 不得当「无隔离带」放行；能跑通 ≠ 测试窗被锁） | E-V27-1；`go test ./pkg/backtest/walkforward -run TestPurgeEmbargo -v` |
| I-V27.P3 | 锁定运行 | `run_context.go` 可锁；无测试窗锁定 | 改造 | core:`pkg/backtest/walkforward/oos_lock.go`（字段 `WalkForwardRequest.test_window_lock`，JSON tag 齐备） | 测试后改参拒绝 | E-V27-1；`go test ./pkg/backtest/walkforward -run TestLockedOOS -v` |
| I-V27.P4 | 逐折记录 | 无 | 改造 | analytics:`internal/analysis/report.go` 逐折落参数/指标/交易/快照/hash | 缺记录不可复现 | E-V27-2；`go test ./internal/analysis -run TestWFARecord -v` |
| I-V27.P5 | 汇总 | 无 | 改造 | analytics:`internal/analysis/report.go` + `rolling.go` 出 OOS 分布/CI/参数漂移/失效折 | 缺汇总报告失败 | E-V27-3；报告 `reports/v2/E-V27-3/wfa.md` |
| I-V27.P6 | 差异解释 | 无 | 新建 | analytics:`internal/analysis/wfa_diff.go` | 差异过大标可疑 | E-V27-3；`go test ./internal/analysis -run TestWFADiff -v` |

**依赖（DAG）**：W3；`I-V23.P3 → I-V27.P1`；`I-V27.P4 → I-V44.P5`。

**落点迁移（实测）**：`I-V27.P2/P3` **未落**本文原写的根目录 `pkg/backtest`，实际落在 `pkg/backtest/walkforward`——`purge_embargo.go`、`oos_lock.go` 两个文件，字段分别挂在 `WalkForwardRequest.PurgeEmbargo`（`purge_embargo,omitempty`）与 `WalkForwardRequest.TestWindowLock`（`test_window_lock,omitempty`），JSON tag 齐备。原因同上：当时根目录 `pkg/backtest` 被其他并行会话占用，落点整体上移一个包层级。实跑判据为 `go test ./pkg/backtest/walkforward -run "TestPurgeEmbargo|TestLockedOOS" -v`。重开条件：根目录释放后把两文件搬回根包——只搬文件不改判据，命令路径随包改回 `./pkg/backtest`。

### V-28 · MarketBar 与强类型特征键

**取证**：`contracts/domain/market/` 包内有 `types.go`（OHLCV）、`visibility.go`、`provider.go`、`frequency.go`；`engine/registry.go` 有引擎注册；`conformance/` 有套件；无 `MarketBar`、无 `feature.go`。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V28.P1 | 静态核心 `MarketBar` | 只有可变 `domain.OHLCV` | 改造 | contracts:`domain/market/marketbar.go`（包内新增，字段集按高层 P1，不可变） | 字段可变/单位缺失→测试红 | E-V28-1；`go test ./domain/market -run TestMarketBar -v` |
| I-V28.P2 | 动态层 | 无 `FeatureKey`/`FeatureMap` | 新建 | contracts:`domain/feature.go`（与 I-V19.P1 同一文件，先落形状） | 类型不匹配拒绝 | E-V28-2；`go test ./domain -run TestFeatureKey -v` |
| I-V28.P3 | 版本化 | 无核心/动态版本策略 | 改造 | contracts:`domain/market` + `domain/version.go` | 不兼容升级拒绝 | E-V28-3；`go test ./domain -run TestContractVersioning -v` |
| I-V28.P4 | 适配器装配 | `pkg/marketdata/router.go` 有路由 | 改造 | core:`pkg/marketdata` 装配 Parquet/DB/Stream | 适配器缺失启动失败 | E-V28-1；`go test ./pkg/marketdata -run TestAssembly -v` |
| I-V28.P5 | 单位与空值 | `types.go` 无单位/空值语义 | 改造 | contracts:`domain/market/types.go` 增单位与显式 null | 用 0 代缺失→测试红 | E-V28-2；`go test ./domain -run TestNullSemantics -v` |
| I-V28.P6 | 契约测试 | `conformance/` 有 broker/run 用例，无 marketbar | 改造 | contracts:`conformance/marketbar_test.go` + `cases.json` | 任一实现失败拒绝合入 | E-V28-1；`go test ./conformance -run TestMarketBarContract -v` |

**依赖（DAG）**：W0；`I-V28.P1 → I-V18.P1`、`I-V12.P1`；`I-V28.P2 → I-V19.P1`。

### V-29 · 配置驱动与启动校验

**取证**：`contracts/run/run.go` 有回测请求；`core:pkg/strategy/loader.go:22` 是插件加载器，不含特征/参数声明校验；`run_spec_hash` 已在 `cmd/analysis/handlers_backtest_provenance.go:52/102` 使用；无 `StrategyManifest`。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V29.P1 | 声明 | 无 manifest | 改造 | contracts:`run/run.go` 增 `StrategyManifest`（required_features/参数 schema/数据依赖/频率/universe） | 声明缺失拒绝启动 | E-V29-1；`go test ./run -run TestManifest -v` |
| I-V29.P2 | 启动校验 | `pkg/strategy/loader.go` 只加载插件 | 改造 | core:`pkg/strategy/loader.go` 增特征目录/类型/契约/参数/依赖校验 | 缺项立即失败 | E-V29-1；`go test ./pkg/strategy -run TestStartupValidation -v` |
| I-V29.P3 | fail-fast | 无 | 改造 | core:`pkg/strategy/errors.go` 列缺失项/owner/修复建议 | 启动后才发现→测试红 | E-V29-2；`go test ./pkg/strategy -run TestFailFast -v` |
| I-V29.P4 | `run_spec_hash` | 已有使用点；无字段级规范；`pkg/backtest/provenance.go` 已收 `InitialCapital` | 改造 | contracts:`engine/runspec.go` + core:`pkg/backtest/provenance.go` 纳入声明/参数/快照/引擎版本/本金 | 不可复现拒绝晋级；本金缺键/`0`/非有限 ⇒ 拒绝（它属 run 身份，不同本金 = 两次不可比的 run，不兜默认值） | E-V29-3；`go test ./pkg/backtest -run TestRunSpecHash -v` |
| I-V29.P5 | 无隐式读取 | 无 | 新建 | core:`pkg/feature` 访问器校验 + `pkg/strategy` 声明比对 | 未声明访问→失败 | E-V29-1；`go test ./pkg/strategy -run TestNoImplicitRead -v` |
| I-V29.P6 | 可读错误 | `pkg/strategy/errors.go` 已有错误类型 | 改造 | core:`pkg/strategy/errors.go` 增字段级说明 | 只给堆栈→评审拒绝 | E-V29-2；`go test ./pkg/strategy -run TestReadableError -v` |

**依赖（DAG）**：P1/P4 在 W0，P2/P3/P5/P6 在 W2；`I-V28.P2 → I-V29.P1`；`I-V29.P4 → I-V25.P2`（同口径 hash）。

### V-30 · 事前 PIT 校验（ADR-049）

**取证**：data 读面有 `normalize/pit.go`、`schema/visible_at.go`，`store/{bars,availability}.go` 可按 `visible_at` 过滤；core 无 `InfoSet`；无注入测试。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V30.P1 | 闸门位置（data 读面） | 原稿把闸门放 core，与 ADR-049 D1 相反 | 改造 | data:`internal/store/{bars,availability}.go` + `internal/normalize/pit.go` 统一谓词 | 闸门缺失拒绝运行 | E-V30-3；`go test ./internal/store -run TestPITGate -v` |
| I-V30.P2 | 语义 | `visible_at.go` 有表分类 | 复用 | data:`internal/schema/visible_at.go`（`visible_at <= as_of`，UTC） | 缺时点/时区错拒绝 | E-V30-3；`go test ./internal/schema -run TestPITSemantics -v` |
| I-V30.P3 | 拒绝与审计 | `internal/evidence/evidence.go` 可存证据 | 改造 | data:`internal/evidence/pit_audit.go`（新增）记录数据源/时间戳/上下文/调用方 | 审计写失败阻断 | E-V30-2；`go test ./internal/evidence -run TestPITAudit -v` |
| I-V30.P4 | 同实现（core 只断言） | core 无断言 | 新建 | core:`pkg/state/infoset.go` 后置断言；不新建 `PitGate` | 两套实现→守卫红 | E-V30-3；`go test ./internal/repoguard -run TestSinglePITImplementation -v` |
| I-V30.P5 | 沙箱例外 | `pkg/sandbox` 存在，无 PIT 例外标记 | 改造 | core:`pkg/sandbox` 标 `pit_bypass=research_sandbox` | 未标记拒绝产物 | E-V30-1；`go test ./pkg/sandbox -run TestPITSandbox -v` |
| I-V30.P6 | 测试 | 无 | 新建 | core:`e2e/v2/pit_injection_test.go`（未来数据/时区/修订/缺时点） | 任一注入通过→阻断 | E-V30-1；`go test ./e2e/v2 -run TestPITInjection -v` |

**依赖（DAG）**：W0 做 P1/P2；W2 做 P3~P6；`I-V23.P2 → I-V30.P4`。

### V-31 · 治理黑名单（ADR-046 D1/D4）

**取证**：data 有 `ingest/declarations_juchao.go`（公告）与 `eastmoney` 系；risk 无黑名单；`contracts/risk/snapshot.go:52-62` 规则类型冻结 4 类；`core:pkg/risk/{checkorder.go:149,policy.go:106}` 可接快照。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V31.P1 | 事件源 | 有公告类 connector；无处罚/解禁结构化 | 新建 | data:`internal/ingest/declarations_governance.go`（新增）+ 复用 `declarations_juchao.go` | 源失败告警，不默认放行 | E-V31-1；`go test ./internal/ingest -run TestGovernanceSource -v` |
| I-V31.P2 | 名单模型 | 无 `BlacklistEntry`；`RuleType` 只有 4 类 | 新建 | risk:`internal/rule/blacklist.go`（新增）；contracts:`risk/snapshot.go` 增 `governance_blacklist`（`list_version_hash`/`as_of`/`source_policy`） | 缺原因/有效期拒绝入库；未知键 fail-closed | E-V31-1；`go test ./internal/rule -run TestBlacklistEntry -v` |
| I-V31.P3 | 盘前扫描 | `risk:internal/rule/service.go` 有规则服务 | 改造 | risk:`internal/rule/service.go` + orch `internal/queue` 盘前作业 | 漏扫/失败告警 | E-V31-1；`go test ./internal/rule -run TestPreMarketScan -v` |
| I-V31.P4 | 订单闸门 | core 无黑名单 | 改造 | core:`pkg/risk/checkorder.go` 通过快照解析名单；缺失/不符 fail-closed | 命中买入→拒绝 | E-V31-2；`go test ./pkg/risk -run TestBlacklistGate -v` |
| I-V31.P5 | 回测 PIT | 无 | 改造 | core:`pkg/backtest` 按公告时间生效 | 事后名单→测试红 | E-V31-3；`go test ./pkg/backtest -run TestBlacklistPIT -v` |
| I-V31.P6 | 复核 | risk `internal/httpapi/api.go` 有 API | 改造 | risk:`internal/httpapi` 增申诉/移除（理由+审批+历史） | 无审批移除拒绝 | E-V31-4；`go test ./internal/httpapi -run TestBlacklistReview -v` |

**依赖（DAG）**：W1 做 P1/P2；W2 做 P3~P6；`I-V16.P4 → I-V31.P1`；`I-V33.P2 → I-V31.P2`。

### V-32 · 隔夜风险开关（ADR-046 D4 / ADR-049 D5）

**取证**：data 已有 `ingest/declarations_yahoo_finance.go`、`declarations_alpha_vantage.go`、`declarations_tushare_macro.go`；缺 USD/CNH、US10Y、A50、VIX 指标表；risk 无隔夜规则；core 无全局预算下调通道。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V32.P1 | 指标 | 三个 connector 已存在；无对应指标表与 `visible_at` | 改造 | data:三个 `declarations_*.go` 扩字段 + `internal/schema/market.go` 建指标表；**海外盘前可见性标「未覆盖」**（ADR-049 D5） | 源缺失指标不可用 | E-V32-2；`go test ./internal/ingest -run TestOvernightSource -v` |
| I-V32.P2 | 阈值 | 无 | 新建 | risk:`internal/rule/overnight.go`（新增）；contracts `risk/snapshot.go` 增 `overnight_budget`（含 `conservative_default`） | 阈值未校准拒绝启用 | E-V32-1；报告 `reports/v2/E-V32-1/thresholds.md` + 门禁 |
| I-V32.P3 | 盘前作业 | orch 有队列/worker | 改造 | orch:`internal/queue` 盘前固定时点作业 | 失败告警并保守降级 | E-V32-2；`go test ./internal/queue -run TestPreOpenJob -v` |
| I-V32.P4 | 动作 | `core:pkg/risk/policy.go:106` 可解析快照；无全局预算下调 | 改造 | core:`pkg/risk/{policy,manager}.go` 应用当日覆盖层（降仓位/杠杆），不生成个股订单 | 只改记录不生效→测试红 | E-V32-2；`go test ./pkg/risk -run TestOvernightBudget -v` |
| I-V32.P5 | 缺数据降级 | 无 | 改造 | core:`pkg/risk` 执行 `conservative_default` 降仓，不放行 | 默认放行→测试红 | E-V32-3；`go test ./pkg/risk -run TestOvernightDegrade -v` |
| I-V32.P6 | 审计与事件研究 | `risk:internal/event/event.go` 存在 | 改造 | risk:`internal/event` 记触发/解除/降级；analytics 出事件研究 | 无审计拒绝发布 | E-V32-4；报告 `reports/v2/E-V32-4/event-study.md` |

**依赖（DAG）**：W1 做 P1/P2；W2 做 P3~P6；`I-V33.P2 → I-V32.P2`（同一快照通道）。

### V-33 · 风险预算裁剪器（ADR-046 D3）

**取证**：`pkg/risk` 包存在（`checkorder.go`/`policy.go`/`manager.go`/`lot.go`/`regime.go`）；无 `clipper.go`；`contracts/risk/snapshot.go` 规则类型冻结 4 类；`risk:internal/rule/{hash,model,params,service,snapshot}.go` 可解析参数包。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V33.P1 | 唯一裁剪器 | 无 `Clipper`；无裁剪点 | 新建 | core:`pkg/risk/clipper.go`（`Clip(intents, budget) []intent`，只依赖 `contracts/risk` 纯形状） | 裁剪无解→返回不可行并拒绝下单 | E-V33-1；`go test ./pkg/risk -run TestClipperExists -v` |
| I-V33.P2 | 契约扩展 | `RuleType` 仅 4 类 | 改造 | contracts:`risk/snapshot.go` 增 `parameter_bounds`（ADR-046 D1）；risk:`internal/rule/{hash,model,params}.go` 解析 | 未知键/缺 `version_hash` fail-closed | E-V33-4；`go test ./risk -run TestParameterBounds -v`（contracts） |
| I-V33.P3 | 唯一入口 | 无参数包进入处 | 改造 | core:`pkg/risk/manager.go` 仅在此调用 `Clip`（**目标态/新建待接线**：`pkg/risk` 现无 `Clip` 入口，`TestClipperSingleEntry` 待立）；静态护栏证明无第二入口 | 旁路裁剪→守卫红 | E-V33-1；`go test ./internal/repoguard -run TestClipperSingleEntry -v` |
| I-V33.P4 | 版本审计 | 无版本审计 | 改造 | contracts:`risk/snapshot.go` + core:`pkg/backtest/provenance.go` 记 `version_hash` | 版本缺失拒绝 | E-V33-3；`go test ./pkg/risk -run TestClipAudit -v` |
| I-V33.P5 | 性质测试 | 无 | 新建 | core:`pkg/risk/clipper_property_test.go`（暴露不增/现金不变负/换手不超/边界不突破/幂等） | 任一性质破坏→测试红 | E-V33-2；`go test ./pkg/risk -run TestClipperProperties -v` |
| I-V33.P6 | 部署顺序 | 无 | 改造 | risk:读侧先升；core 释放后生产写新快照 | 旧读者拒收未升→回滚 | E-V33-5；`reports/v2/E-V33-5/rollout.md` + `go test ./internal/rule -run TestCompat -v` |

**依赖（DAG）**：P2 在 W0（只升读者）；P1/P3~P6 在 W2；`I-V33.P2 → I-V32.P2`（读者先行）；`I-V33.P1 → I-V34.P2`、`I-V35.P3`、`I-V36.P3`。

### V-34 · 流动性约束

**取证**：`pkg/execalgo/{twap,vwap,schedule,dispatch}.go` 已存在；`pkg/backtest/exec_algo.go` 有参与率截断；ADT/参与率口径分散在 core `pkg/backtest` 与 `cmd/dualrun/wrreplay.go:171`；无容量报告。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V34.P1 | ADT 口径 | 无 ADT 类型；媒介量口径散落 | 新建 | core:`pkg/backtest/adt.go`（新增，20 日中位、停牌剔除、新股不足即不可用） | ADT 缺失→拒绝下单 | E-V34-1；`go test ./pkg/backtest -run TestADT -v` |
| I-V34.P2 | 参与率 | `exec_algo.go` 有截断；`risk` 无预算 | 新建 | core:`pkg/risk/clipper.go` 参与率与成交量上限（同一入口） | 超限拒绝/切分 | E-V34-2；`go test ./pkg/risk -run TestParticipationCap -v` |
| I-V34.P3 | 同口径 | paper 与回测各算 | 改造 | core:`pkg/trading/paper_session.go` 复用同一 ADT/参与率函数 | 口径分叉→测试红 | E-V34-2；`go test ./pkg/trading -run TestLiquidityParity -v` |
| I-V34.P4 | 超限拒绝/分批 | `pkg/execalgo` 有 TWAP/VWAP | 复用 | core:`pkg/execalgo` 接裁剪器结论 | 超限强行成交→测试红 | E-V34-2；`go test ./pkg/execalgo -run TestSlicing -v` |
| I-V34.P5 | 容量报告 | 已落：`analytics/internal/analysis/capacity.go`（容量 = 净收益过零点）+ ADT 取数口 `core:pkg/risk/liquidity_adt.go`（端口 + 口径校验 + 缺数据不可判）与 `core:pkg/backtest/adt_provider.go`（日线适配） | 新建 | analytics:`internal/analysis/capacity.go`（容量-成本曲线/最大容量/瓶颈） | ADT 不可判定 ⇒ 容量不可判定（不给数）；网格未见顶 ⇒ 不可判定 | E-V34-3；`go test ./internal/analysis -run TestCapacityCurve -v`、`go test ./internal/analysis -run TestCapacityEvidence -v`、`reports/v2/E-V34-3/capacity.md`；取数口腿 `go test ./pkg/risk -run TestLiquidityADTPort -v` |
| I-V34.P6 | 参数治理 | 部分：core 口径侧已落（`ADTCaliber` 版本/窗口/最少观测/陈旧天数未登记即拒）；risk 词典与 contracts 字段未发版 | 改造 | risk:`internal/rule/params.go` + contracts `parameter_bounds` 可选字段 | 未登记参数拒绝 | E-V34-3 的 risk 腿：`go test ./internal/rule -run TestLiquidityParams -v`（未建，重开条件见落地率 §未建余量） |

**依赖（DAG）**：W2；`I-V33.P1 → I-V34.P2`；`I-V34.P5 → I-V42.P6`（启用条件之一）。

### V-35 · 冷静期 / 降频 / 换手预算（ADR-046 D5）

**取证**：`core:pkg/risk` 无 `cooldown.go`/`turnover_budget.go`；`pkg/execalgo/{dispatch,schedule}.go` 可做平滑；risk 只承载阈值规则。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V35.P1 | 冷静期 | 状态机已有（tick 窗口 / `CheckOpen`）；本轮补触发判据、持久化与读面：`cooldown_trigger.go`（单笔大亏与连续小亏同一判据）、`cooldown_persist.go`（判据→内存→落库、Restore 剩余窗口、unknown 不放行、解除留痕）、`core:pkg/storage/cooldown.go` + Migration 080；`pkg/trading` 与 `pkg/backtest` 的止损调用点仍是裸 `Trigger`，接线待单独一单 | 新建 | core:`pkg/risk/cooldown.go`、`pkg/risk/cooldown_trigger.go`、`pkg/risk/cooldown_persist.go`、`pkg/storage/cooldown.go` | 冷却中订单拒绝；重启不自动解除、读不到库拒绝开仓 | E-V35-1；`go test ./pkg/risk -run TestCooldown -v`、`go test ./pkg/risk -run TestCooldownTriggerPolicy -v`、`go test ./pkg/risk -run TestCooldownPersistence -v`、`go test ./pkg/storage -run TestCooldownDDL -v` |
| I-V35.P2 | 冻结范围 | `pkg/risk/manager.go` 无冻结状态 | 改造 | core:`pkg/risk/manager.go` 冻结新开仓/加仓，允许保护性减仓 | 冻结后仍开仓→测试红 | E-V35-1；`go test ./pkg/risk -run TestFreezeScope -v` |
| I-V35.P3 | 换手预算 | `pkg/risk/turnover_budget.go` 已有预算对象（`NewTurnoverBudget` 拒 `(0,1]` 之外） | 新建 | core:`pkg/risk/turnover_budget.go`（日度分配 + 裁剪器执行）；记账面 `pkg/turnover/ledger.go` + `pkg/storage/turnover_ledger.go`（Migration 079） | 超预算拒绝/降级；`nil` 未配置 ⇒ 装配失败（不得当无约束）、显式 `0` ⇒ 非法、未开账 ⇒ 拒绝（不退化成「无预算」）；重启后已用额度不得归零、跨日按交易日重置、读不到账拒绝 | E-V35-2；`go test ./pkg/risk -run TestTurnoverBudget -v`；E-V35-4 `go test ./pkg/storage -run TestTurnoverLedger -v`（真库 DSN） |
| I-V35.P4 | 平滑与延后 | `pkg/execalgo/{dispatch,schedule}.go` 存在 | 改造 | core:`pkg/execalgo` 按预算排队，不丢单不超预算 | 静默丢单→测试红 | E-V35-2；`go test ./pkg/execalgo -run TestBudgetScheduling -v` |
| I-V35.P5 | 回测同规则 | 日频引擎无冷静期 | 改造 | core:`pkg/backtest/engine.go` 走同一 `pkg/risk` 接口 | 回测绕过→对拍失败 | E-V35-3；`go test ./e2e/v2 -run TestCooldownParity -v` |
| I-V35.P6 | 审计 | risk `internal/event` 可记事件 | 改造 | risk:`internal/event` + core ledger 记冻结/解除/预算 | 无审计拒绝发布 | E-V35-3；`go test ./internal/event -run TestCooldownAudit -v` |

**依赖（DAG）**：W2，**不依赖 V-42**；`I-V35.* → I-V42.P4`（后处理链）。

### V-36 · 硬熔断与 ACK（ADR-048 D1/D2、ADR-046 D5）

**取证**：指标在 `pkg/backtest/metrics/performance.go:119/163/237`；组合权益在 `pkg/backtest/tracker`；`pkg/trading` 有 `order_manager.go`/`position_manager.go`；`broker.order_acks` 是回执幂等映射（`ackstore/ddl.go:24`），**不是** ACK。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V36.P1 | 输入单源 | tracker 产出权益；risk 无重算（正确） | 改造 | core:`pkg/backtest/tracker` + `pkg/backtest/metrics` 产出；`pkg/risk` 只消费（ADR-048 D1/D2） | 重算净值→守卫红 | E-V36-4；`go test ./internal/repoguard -run TestSingleEquitySource -v` |
| I-V36.P2 | 触发阈值 | 无熔断规则 | 改造 | contracts:`risk/snapshot.go` 的 `parameter_bounds` 内可选字段（日亏/回撤/连续亏损，**不新增第四族**） | 阈值缺失→默认保守并告警 | E-V36-1；`go test ./risk -run TestCircuitParams -v`（contracts） |
| I-V36.P3 | 接管 | `pkg/risk/manager.go` 无接管 | 改造 | core:`pkg/risk/manager.go` 熔断后确定性执掌：只平仓/只减仓/禁止开仓 | 接管后仍加仓→测试红 | E-V36-1；`go test ./pkg/risk -run TestBreakerTakeover -v` |
| I-V36.P4 | 动作分级 | `pkg/trading/{order_manager,position_manager}.go` 可执行 | 改造 | core:`pkg/trading` 执行减仓/撤单/禁开仓 | 动作与登记不符→测试红 | E-V36-3；`go test ./pkg/trading -run TestBreakerActions -v` |
| I-V36.P5 | ACK 语义 | 无 ACK；`broker.order_acks` 不可复用 | 新建 | core:`pkg/ledger/ack.go`（订单/持仓落账确认；与 broker 回执映射分开） | ACK 缺失不视为成交 | E-V36-2；`go test ./pkg/ledger -run TestAckChain -v` |
| I-V36.P6 | 恢复演练 | 无 | 新建 | core:`e2e/v2/circuit_breaker_test.go`（触发→接管→确认→恢复） | 无恢复证据不得解除 | E-V36-3；`go test ./e2e/v2 -run TestCircuitBreakerRecovery -v` |

**依赖（DAG）**：W2；`I-V36.P5 → I-V17.P1`（ACK 契约先定，账本消费）；`I-V36.P1 → I-V37.P2`。

### V-37 · 交易成本分析

**取证**：`analytics` 无 `tca.go`；`montecarlo.go`/`stats.go` 不涉 TCA；core `pkg/marketimpact` 只有冲击函数；账本见 V-17。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V37.P1 | TCA 流水线 | 无 | 新建 | analytics:`internal/analysis/tca.go` 消费 core 账本分解（不重算） | 分解缺失标不可判定 | E-V37-1；`go test ./internal/analysis -run TestTCAPipeline -v` |
| I-V37.P2 | 聚合 | 无 | 新建 | analytics:`internal/analysis/tca.go` 按标的/时段/算法/规模聚合 | 样本不足标不可判定 | E-V37-2；报告 `reports/v2/E-V37-2/tca.md` |
| I-V37.P3 | 归因 | `attribution.go` 有因子归因 | 新建 | analytics:`internal/analysis/tca.go` 拆冲击/时机/费用 + 市场/行业/选股 | 分解不平→残差报告 | E-V37-1；`go test ./internal/analysis -run TestTCAAttribution -v` |
| I-V37.P4 | 回灌（建议→审批） | 无 | 改造 | core:`pkg/marketimpact` 成本假设包版本化；`run_spec` 指定；审批在 risk | 直接回写模型系数→拒绝 | E-V37-3；`go test ./pkg/marketimpact -run TestCostPackApproval -v` |
| I-V37.P5 | 改进对照 | 无 | 改造 | analytics:`internal/analysis/report.go` 前后对照 | 无对照不接受改进结论 | E-V37-3；`go test ./internal/analysis -run TestTCAImprovement -v` |
| I-V37.P6 | 月度报告 | `report.go:17` 有报告骨架 | 改造 | analytics:`internal/analysis/report.go` 月度 TCA 章节 | 缺章节报告不完整 | E-V37-2；报告产物 + 门禁 |

**依赖（DAG）**：W3；`I-V17.P1/P3 → I-V37.P1`；`I-V37.P4 → I-V22.P4`（校准输入）。

### V-38 · 必亏环境识别

**取证**：`pkg/risk/regime.go` 只有均线/波动；analytics 无 `failure_regime`；V-26 切片输出是前置。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V38.P1 | 特征 | `pkg/risk/regime.go` 特征单一 | 改造 | core:`pkg/risk/regime.go` 增波动/相关性/流动性/趋势/成本门槛特征 | 特征缺失标不可用 | E-V38-1；`go test ./pkg/risk -run TestFailureFeatures -v` |
| I-V38.P2 | 规则 | 无 | 新建 | risk:`internal/rule/failure_regime.go`（新增，阈值进快照 `parameter_bounds`） | 阈值未登记拒绝 | E-V38-1/E-V38-2；`go test ./internal/rule -run TestFailureRegimeRule -v` |
| I-V38.P3 | 验证 | 无 | 新建 | analytics:`internal/analysis/failure_regime_study.go`（OOS 识别 + 误报/漏报） | 无 OOS 不采用 | E-V38-1；报告 `reports/v2/E-V38-1/failure-regime.md` + 门禁 |
| I-V38.P4 | 滞后确认 | 无 | 改造 | core:`pkg/risk/manager.go` 连续 N 期确认后生效 | 单期抖动即切→测试红 | E-V38-3；`go test ./pkg/risk -run TestRegimeConfirmation -v` |
| I-V38.P5 | 影子记录 | 无 | 改造 | core:`pkg/backtest` 休眠态影子交易记录 | 影子缺失无法评估 | E-V38-3；`go test ./pkg/backtest -run TestDormancyShadow -v` |
| I-V38.P6 | 审计 | risk `internal/event` 存在 | 改造 | risk:`internal/event` 记识别/切换/成本门槛 | 无审计拒绝发布 | E-V38-3；`go test ./internal/event -run TestRegimeAudit -v` |

**依赖（DAG）**：W4；`I-V08.P1 → I-V38.P1`；`I-V26.P6 → I-V38.P2`。

### V-39 · MCP 只读先行（ADR-049 / 重裁）

**取证**：agent 只有 `pkg/ai/{tools,loop}`、`pkg/ai/ratelimit.go`、`pkg/aistore`；**无** `pkg/ai/mcp`、`pkg/ai/skill`、`pkg/ai/debate`、`pkg/ai/memory`；`tools/registry.go:27` 有注册表但无 JSON Schema 校验；`kit/sandbox/runner/runner.go:61` 自述无网络隔离。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V39.P1 | Server 分层 | 无 MCP Server；协议栈未选型 | 新建 | agent:`pkg/ai/mcp/server.go`（**只读 Server 先行**；写 Server 不启用） | 写能力未启用→返回不可用 | E-V39-1；`go test ./pkg/ai/mcp -run TestReadOnlyServer -v` |
| I-V39.P2 | Schema 校验 | 注册表有描述，无 JSON Schema | 改造 | agent:`pkg/ai/tools/registry.go` 增入参 schema 校验 | 非法入参拒绝 | E-V39-2；`go test ./pkg/ai/tools -run TestSchemaValidation -v` |
| I-V39.P3 | capability（**新增模型**） | `kit/authz/policy.go` 只有角色→路径，不能当 capability | 新建 | agent:`pkg/ai/mcp/capability.go`（工具/路径/数据域/限额）；kit `authz` 只做主体鉴权 | 越权调用拒绝 | E-V39-1；`go test ./pkg/ai/mcp -run TestCapability -v` |
| I-V39.P4 | 沙箱真实能力 | `kit/sandbox/runner` 无网络隔离；core `pkg/sandbox` 有工具级限制 | 改造 | kit:`sandbox/runner/runner.go` 声明 `network=unsupported`（机器可读的 `capability.go` 随 kit `bfeb944` 新增，未合入 main 前以该提交为准）；core:`pkg/sandbox` 限制读写与进程 | 能力声明与运行时不一致→测试红 | E-V39-3；`go test ./sandbox/runner -run TestCapabilityDeclared -v` |
| I-V39.P5 | 审计与限额 | `pkg/ai/ratelimit.go` 有基础限流；无审计 | 改造 | agent:`pkg/ai/ratelimit.go` + `pkg/aistore` 落调用审计 | 超限阻断并审计 | E-V39-4；`go test ./pkg/ai -run TestMCPAudit -v` |
| I-V39.P6 | 威胁模型 | 无 | 新建 | agent:`internal/conformance/mcp_security_test.go`（注入/越权/SSRF/资源耗尽） | 任一用例通过→阻断 | E-V39-2；`go test ./internal/conformance -run TestMCPSecurity -v` |

**依赖（DAG）**：W5；`I-V40.P1/P2 → I-V39.P1`。

### V-40 · Skill 锁定参数

**取证**：agent 无 `pkg/ai/skill`；`pkg/ai/loop/loop.go` 与 `proposer.go` 存在；core `cmd/analysis/handlers_backtest_provenance.go` 与 `contracts/engine/runspec.go` 可承载锁定；`analytics/report.go` 可定产物 schema。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V40.P1 | 契约 | 无 | 新建 | agent:`pkg/ai/skill/spec.go`（`SkillSpec`/`SkillRun`） | 契约缺字段拒绝 | E-V40-2；`go test ./pkg/ai/skill -run TestSkillSpec -v` |
| I-V40.P2 | 锁定参数 | 无 | 改造 | core:`cmd/analysis` 回测入口强制 `locked_params`；agent 校验 | 覆盖锁定→拒绝 | E-V40-1；`go test ./cmd/analysis -run TestLockedParams -v` |
| I-V40.P3 | 宿主执行 | orch 有队列/worker | 改造 | orch:`internal/queue/worker.go` + core API 执行 | 宿主失败重试并告警 | E-V40-3；`go test ./internal/queue -run TestSkillExecution -v` |
| I-V40.P4 | 产物 schema | `internal/analysis/report.go` 有负载 | 改造 | analytics:`internal/analysis/report.go` 定 `SkillReport` schema | 不合 schema 拒绝 | E-V40-2；`go test ./internal/analysis -run TestSkillReportSchema -v` |
| I-V40.P5 | 版本复现 | 无 | 新建 | agent:`pkg/ai/skill/version.go`（skill/工具/模型/参数 hash） | 版本缺失不可复现 | E-V40-3；`go test ./pkg/ai/skill -run TestSkillRepro -v` |
| I-V40.P6 | 审计 | `pkg/aistore` 有存储 | 改造 | agent:`pkg/aistore` 落输入/输出/工具/数据/模型版本 | 审计缺失拒绝发布 | E-V40-4；`go test ./pkg/aistore -run TestSkillAudit -v` |

**依赖（DAG）**：W5；`I-V39.P1` 依赖 `P1/P2`；`I-V40.P3 → I-V43.P2`（参数包执行宿主）。

### V-41 · 交易委员会

**取证**：`pkg/ai/loop/{loop,proposer,mcts_proposer}.go` 存在；`pkg/aistore` 可存经验；无 debate/memory 包。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V41.P1 | 角色 | 无 | 新建 | agent:`pkg/ai/debate/roles.go` | 角色越界（绕过风控）拒绝 | E-V41-1；`go test ./pkg/ai/debate -run TestRoles -v` |
| I-V41.P2 | 协议 | 无 | 新建 | agent:`pkg/ai/debate/protocol.go` | 无证据结论不计票 | E-V41-1；`go test ./pkg/ai/debate -run TestProtocol -v` |
| I-V41.P3 | 准入门槛 | `pkg/ai/loop/loop.go` 有循环 | 改造 | agent:`pkg/ai/loop/loop.go` 增证据门槛 | 未过门槛拒绝 | E-V41-2；`go test ./pkg/ai/loop -run TestDebateGate -v` |
| I-V41.P4 | 经验库 | `pkg/aistore` 可存 | 新建 | agent:`pkg/ai/memory/store.go`（成功/失败/regime/解释/provenance） | 无 provenance 不入库 | E-V41-3；`go test ./pkg/ai/memory -run TestExperienceStore -v` |
| I-V41.P5 | 跨轮次 | `proposer.go` 无记忆输入 | 改造 | agent:`pkg/ai/loop/proposer.go` 读经验库 | 读不到降级为无记忆 | E-V41-3；`go test ./pkg/ai/loop -run TestMemoryInLoop -v` |
| I-V41.P6 | 边界 | `pkg/ai/tools/sideeffect.go` 有分类 | 改造 | agent:`pkg/ai/tools/sideeffect.go` 禁下单/改风控 | 越界→拒绝并审计 | E-V41-2；`go test ./pkg/ai/tools -run TestDebateNoExecution -v` |

**依赖（DAG）**：W5；`I-V40.P1 → I-V41.P1`。

### V-42 · 预测路由（重裁：生产端升 P1）

**取证**：core 无 `pkg/router`；analytics 为纯 Go（无推理运行时）；`pkg/expression` 有确定性算子，但无概率输出；`pkg/risk/manager.go` 是后处理唯一点。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V42.P1 | 生产端 | 无生产模型，仅研究代码 | 新建 | core:`pkg/router/{model.go,runtime.go}` + `ModelRuntimeSpec`（载体/运行时/版本/硬件） | 运行时缺失→不可启用 | E-V42-5；产物 `reports/v2/E-V42-5/production-models.md` |
| I-V42.P2 | 输出与校准 | 无 | 新建 | core:`pkg/router/distribution.go`；analytics:`internal/analysis/calibration.go`（可靠性图/分位/漂移） | 校准未过→只输出分布不参与决策 | E-V42-1；报告 `reports/v2/E-V42-1/calibration.md` + 门禁 |
| I-V42.P3 | 融合 | `pkg/expression` 可做先验 | 新建 | core:`pkg/router/blend.go`（先验+似然+收缩） | 不可解释→拒绝启用 | E-V42-4；`go test ./pkg/router -run TestBlendOOSGain -v`；`go test ./pkg/router -run TestEnablementRejectsNoGain -v` |
| I-V42.P4 | 后处理顺序 | `pkg/risk/{gate_order.go,order_chain.go}` 已是单点顺序源：两类六道、`GateOrderVersion`+`RenderGateOrder`/`GateOrderHash`、`RequireGateOrder` 拒不可比；门序身份已落 core 结果面 `run.backtest_results`，重算入口覆盖写前调 `RequireComparable`；`quant.run_provenance` 14 列冻结面不承载门序列 | 改造 | core:`pkg/risk/gate_order.go`（唯一顺序源）+ `pkg/risk/order_chain.go`（整链唯一执行入口）+ `pkg/storage/backtest_results.go`（重算入口校不可比）；HTTP `risk_chain` 与日志同时暴露 | 顺序变更→测试红；改顺序必须同升 `GateOrderVersion`；旧版本/旧 hash 重算 ⇒ `ErrGateOrderIncomparable`（拒出数） | E-V42-4；`go test ./pkg/risk -run TestPostprocessOrder -v`；**E-V42-7**：`go test ./pkg/risk -run TestTradingAge -v`（是前缀，实命中 `TestTradingAgeSkipsNonTradingTime` / `TestTradingAgeUndecidableSources` 两条）、`-run TestSessionFreshness -v`（实命中 5 条）、`-run TestReferenceQuote -v`（实命中 2 条） |
| I-V42.P5 | 延迟与降级 | 无实测 | 新建 | core:`pkg/router/fallback.go` + 延迟报告 | 延迟超预算→回退规则基线 | E-V42-2；报告 `reports/v2/E-V42-2/latency.md` + 门禁 |
| I-V42.P6 | 启用门禁 | 四条件未成立（V2 参数包不存在） | 新建 | core:`pkg/router/gate.go` 读 V-43 报告判定四条件（质量/可解释/校准/参数包）；`strategy:internal/asset/v2_gate.go` 提供证据 | 任一为红→保持不可判 | E-V42-4/E-V43-1；`reports/v2/E-V42-4/enablement.md`（**启用标不可判**） |
| I-V42.P7 | 门序身份接线自证 | `pkg/backtest/clip_provenance_wiring_test.go` 已把守卫翻成「必须已接线」：钉住生产代码里 `RequireComparable` 的真实调用点、且必须含重算入口 `pkg/storage/backtest_results.go`，并自证扫描生产 `.go` 文件数 ≥100 | 改造 | core:`pkg/backtest/clip_provenance_wiring_test.go` + `pkg/storage/backtest_results.go` | 摘掉重算入口校验、或退回「只有测试调用」→守卫红；扫到 0 个文件→同样红（靠自证，不靠零命中） | E-V42-6；`go test ./pkg/backtest -run TestClipProvenanceRequireComparableIsWiredToRecomputeEntry -v` |

**依赖（DAG）**：W5；`I-V35.* → I-V42.P4`；`I-V42.P1~P3 → I-V43.P2 → I-V42.P6`。

### V-43 · 分级晋升

**取证**：`core:internal/champion/champion.go:34/38`（`StatusUnfrozen`，身份七项）；`strategy:internal/asset/promotions.go:16` 有晋级审计；`orch:internal/queue/evidence.go` 有证据账本；无 `stage_gate`。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V43.P1 | V1 门禁 | 身份有，状态未冻结；V1 五要素未验收 | 新建 | core:`internal/champion/stage_gate.go`（新增）+ `champion.go` 状态迁移；五要素逐项 + OOS + 可复现 | 任一缺失→V1 不成立 | E-V43-1；`go test ./internal/champion -run TestV1Gate -v` + `reports/v2/E-V43-1/v1-gate.md` |
| I-V43.P2 | V2 门禁 | 被门禁对象（V2 参数包）不存在 | 新建 | strategy:`internal/asset/v2_gate.go`（新增）+ 参数包身份；ADR-045 D8：参数包不进因子账本 | 无参数包→不可判，保持原级 | E-V43-1；`go test ./internal/asset -run TestV2GateUndecidable -v` |
| I-V43.P3 | V3 门禁 | 无训练链路 | 挂起 | strategy:`internal/asset/v3_gate.go`（重开后） | — | E-V43-1；**未覆盖**（重开条件见 §0.4 表 0-6） |
| I-V43.P4 | 晋级与回退 | `promotions.go:16` 只记录 | 改造 | strategy:`internal/asset/promotions.go` 增晋级/回退单调性（不跳级、不降级绕过） | 跳级/降级→拒绝 | E-V43-2；`go test ./internal/asset -run TestStagePromotion -v` |
| I-V43.P5 | 证据账本 | `orch:internal/queue/evidence.go:43/92` + `internal/pgstore/evidence.go` 已有 `run.run_evidence`/`run.evidence_attempts` 写面；core 无账本表；**读取面 2026-12-01 已建**（`cmd/analysis/champion_stage_source.go` + `champion_evidence.go` 按 `evidence.Pack` 消费三态，`496b102` / contracts `v0.19.0`） | 改造 | orch:`internal/queue/evidence.go` 是唯一写面；core:`internal/champion` 增只读面，按 `present/absent/unavailable` 三态消费 | 证据缺失不可晋级；`unavailable`（读不到）不得当 `absent`（查过没有）也不得当 `present` | E-V43-1；`go test ./internal/queue -run TestStageEvidence -v`；`go test ./cmd/analysis -run TestProductionStageSource_RealEvidenceStopsAtIdentityV1 -v` |
| I-V43.P6 | 身份冻结 | `champion.go` 有七项；无冻结 | 改造 | core:`internal/champion/champion.go` 冻结并校验复现 | 不能复现→拒绝冻结 | E-V43-3；`go test ./internal/champion -run TestFreezeIdentity -v` |

**依赖（DAG）**：W3 做 P1/P5/P6；W5 做 P2/P4，P3 挂起（列在 W5 但标 ⏸）；`I-V42.P1~P3 → I-V43.P2`；`I-V43.P2 → I-V42.P6`。

### V-44 · V1 五要素与门禁（ADR-044/047 重裁）

**取证**：五要素中仅文件湖/hypertable 为新建（data 无 lake/timescale）；事件引擎见 V-12；防火墙组件多数已存在（见 V-31~V-36）；OOS 有 `pkg/backtest/walkforward` 与 `pkg/mining/governance.go:114`，但无报告门禁；身份在 `internal/champion`。

| 点 | 高层要点 | 现状（实测） | 状态 | 落点（仓:路径；首个切片） | 失败/降级 | 验收（E-；命令/产物） |
|---|---|---|---|---|---|---|
| I-V44.P1 | 文件湖 | 无 lake | 新建 | data:`internal/lake`（与 V-04.P1 同一实现，不重复建设） | 湖不可用→V1 阻塞 | E-V44-1；`reports/v2/E-V44-1/`（Parquet 往返 + 身份 + 24 项矩阵摘要） |
| I-V44.P2 | 宽表 | 无 timescale | 新建 | data:`internal/timescale`（与 V-04.P2 同一实现） | 扩展缺失→启动失败（ADR-047 D3/D7） | E-V44-1；真实证据：`pg_extension`/`hypertables`/`EXPLAIN`/行数抽样/两态同 hash |
| I-V44.P3 | 事件引擎 | 日频循环 | 新建 | core:`pkg/event` + `pkg/backtest`（与 V-12 同一交付） | parity 未过回退旧引擎 | E-V44-1；`go test ./e2e/v2 -run TestK3Authority -v` |
| I-V44.P4 | 风控防火墙 | `pkg/risk` 六道门已按两类落为单点顺序源（`gate_order.go`/`order_chain.go`）；手工单入口 `verdict=not_adjudicated`（零风控在判，P0 前置单） | 改造 | core:`pkg/risk`（V-33/34/35/36 同一链）+ risk 规则 | 任一闸门缺失→V1 阻塞；未评估的门被渲染成通过→测试红（三种 verdict 之外不得出现第四种） | E-V44-1；`go test ./e2e/v2 -run TestFirewallChain -v` |
| I-V44.P5 | OOS 报告 + 门禁 | `walkforward.go` + `governance.go:114` 有校验；无报告门禁 | 改造 | analytics:`internal/analysis/report.go` + core:`internal/repoguard` 门禁；报告 `reports/v2/E-V44-2/oos.md` | 无报告/未过门禁→V1 不成立；**禁止用 `go test` 宣称 OOS 通过** | E-V44-2；`go test ./internal/repoguard -run TestV2Evidence -v` + 报告产物 |
| I-V44.P6 | 身份冻结与排期 | `champion.go` 未冻结；无排期门禁 | 改造 | core:`internal/champion` 冻结；V2/V3 排期读取 V1 报告 | V1 未冻结→V2/V3 不可启动 | E-V44-3/E-V44-4/E-V44-5；`go test ./internal/champion -run TestV1Freeze -v` + `reports/v2/E-V44-4/rollback.md` |
| I-V44.P7 | 适用集与裁决三态 | `pkg/risk/gate_order.go` 已有 `GatePreset`/`GateStatus`/`OrderChainDecision.Verdict()`；`StrategyRunPreset`/`ManualOrderPreset` 与 golden 用例齐备 | 复用 | core:`pkg/risk/{gate_order.go,order_chain.go}`（按来源声明适用集；逐门三态给原因；总体 verdict 三值） | 未评估渲染成 `pass`、或空集渲染成 `adjudicated` → 测试红；声明适用却没配置 → 装配 error（非跳过） | E-V44-6；`go test ./pkg/risk -run TestGatePresetGolden -v`（总体三值另由 `TestOrderChainVerdict` 钉） |

**依赖（DAG）**：P1/P2 在 W1；P3/P4 在 W2；P5/P6 在 W3；五要素**不得**推迟到 W5。

## 2. 波次图与施工顺序

### 2.1 DAG 边表（只允许下列方向）

| 从 | 到 | 理由 |
|---|---|---|
| I-V28.P1 | I-V18.P1、I-V12.P1 | 标准 `MarketBar` 是事件词汇的前置 |
| I-V28.P2 | I-V19.P1、I-V29.P1 | 特征键先落形状，manifest 才能声明 required_features |
| I-V10.P1/P2 | I-V12.P2/P3、I-V23.P2 | 状态类型与纯转移是事件推进与 InfoSet 的前置 |
| I-V01.P1/P2 | I-V17.P1 | 订单/成交账本外键依赖 `decision_id` |
| I-V17.P1/P3 | I-V37.P1、I-V22.P4 | TCA 分解与冲击校准都消费账本 |
| I-V22.P1 | I-V12.P4 | 撮合只能调用唯一规则集 |
| I-V04.P1/P2 | I-V21.P2、I-V44.P1/P2 | 文件湖/宽表是双态身份与 V1 五要素的前置 |
| I-V05.P1 | I-V19.P3 | 目录项与账本登记对齐 |
| I-V23.P3 | I-V30.P4、I-V27.P1 | PIT 执行点在 data，core 只断言；WFA 依赖 PIT |
| I-V33.P2 | I-V31.P2 / I-V32.P2 | 先升读者再写快照（ADR-046 D2）；三族规则共用同一通道 |
| I-V33.P1 | I-V34.P2、I-V35.P3、I-V36.P3 | 裁剪器是唯一入口 |
| I-V36.P5 | I-V17.P1 | ACK 契约先定，账本消费（替代 V-17→V-36 反向依赖） |
| I-V19.P2 | I-V20.P2 | 归一化落在特征层 |
| I-V20.P1 | I-V20.P5 | 先迁移、后守卫（顺序硬约束） |
| I-V06.P1/P2 | I-V08.P2 | 估计器库先于 HMM 消费 |
| I-V08.P3/P4 | I-V06.P3 | 破环：消费点后置 |
| I-V09.P3/P4 | I-V11.P4 | 批量候选依赖双编译器与配额 |
| I-V27.P4 | I-V44.P5 | OOS 报告依赖逐折记录 |
| I-V42.P1~P3 | I-V43.P2 | V2 门禁依赖路由/参数包身份 |
| I-V43.P2 | I-V42.P6 | 启用门禁依赖 V2 门禁结论 |
| I-V40.P1/P2 | I-V39.P1 | Skill 契约先于 MCP Server |
| I-V35.* | I-V42.P4 | 后处理链调用冷静期，不反向依赖路由（**目标态**：冷静期待建，接线前非现状） |

**禁止出现的边**（审查环的反向边）：`V-17 → V-01`、`V-01 → V-17` 双向同时存在；`V-22 → V-17` 与 `V-17 → V-22` 同时存在；`V-08 → V-06` 与 `V-06 → V-08` 同时存在；`V-42 → V-35`；`V-39 → V-40`；`V-43 → V-42.P1~P3`。

### 2.2 每波施工单（组间可并行、组内串行）

| 波次 | 串行组（按顺序） | 可并行组 | 出口证据 |
|---|---|---|---|
| W0 | ①`I-V28.P1~P6` ②`I-V18.P1` ③`I-V19.P1/P2` ④`I-V10.P1~P4` ⑤`I-V23.P1/P2` ⑥`I-V30.P1/P2` ⑦`I-V01.P1/P2` ⑧`I-V02.P1/P2/P4/P5/P6` ⑨`I-V03.P1~P3` ⑩`I-V29.P1/P4` ⑪`I-V33.P2`（只升读者）⑫`e2e/v2` 目录与空套件 | `V-28`/`V-10`/`V-02` 三组互不依赖，可并行；`V-19` 依赖 `V-28.P2` 后并行 | `contracts` 发版 + 消费仓编译绿；`pkg/state`/`pkg/feature` 最小切片测试绿；`go test ./e2e/v2` 可跑 |
| W1 | ①`I-V04.P1` ②`I-V04.P2` ③`I-V04.P4/P5/P6` ④`I-V21.P1/P2/P3` ⑤`I-V21.P4/P5/P6` ⑥`I-V05.P1/P2/P4/P5/P6` ⑦`I-V16.P1~P7` ⑧`I-V31.P1/P2` ⑨`I-V32.P1/P2` ⑩`I-V44.P1/P2` | `V-04`/`V-05`/`V-16` 可并行；`V-31`/`V-32` 在 `V-16.P4` 后并行 | Parquet 往返 hash 稳定；hypertable 启动校验；24 项矩阵 CSV；双源对账 |
| W2 | ①`I-V20.P1` ②`I-V20.P2/P3/P4` ③`I-V20.P5/P6` ④`I-V22.P1/P2/P3/P5` ⑤`I-V12.P1~P5` ⑥`I-V12.P6` ⑦`I-V33.P1/P3~P6` ⑧`I-V34.P1~P4/P6` ⑨`I-V35.P1~P6` ⑩`I-V36.P1~P5` ⑪`I-V36.P6` ⑫`I-V30.P3~P6` ⑬`I-V23.P3~P6` ⑭`I-V09.P1~P6` ⑮`I-V29.P2/P3/P5/P6` ⑯`I-V03.P4/P5` ⑰`I-V31.P3~P6` ⑱`I-V32.P3~P6` ⑲`I-V18.P2~P6` ⑳`I-V19.P4/P6` ㉑`I-V10.P5` ㉒`I-V34.P5` ㉓`I-V04.P3` ㉔`I-V02.P3` ㉕`I-V44.P3/P4/P7` | `V-33`/`V-34`/`V-35`/`V-36` 在 `V-33.P1` 后可并行；`V-30`/`V-23` 在 data 读面完成后并行 | K1 逐位一致；K2 对拍表；z-score 迁移清单 + 守卫转绿；四闸门可失败用例 |
| W3 | ①`I-V17.*` ②`I-V37.*` ③`I-V22.P4/P6` ④`I-V27.*` ⑤`I-V24.*` ⑥`I-V25.*` ⑦`I-V26.*` ⑧`I-V01.P3/P4/P5` ⑨`I-V13.*` ⑩`I-V11.*` ⑪`I-V19.P3/P5` ⑫`I-V05.P3` ⑬`I-V44.P5/P6` ⑭`I-V43.P1/P5/P6` | `V-24`/`V-25`/`V-26` 在 `V-27` 后可并行；`V-13`/`V-11` 可并行 | TCA 报告；OOS 报告 + 门禁；V1 五要素逐项；身份冻结 |
| W4 | ①`I-V06.P1/P2` ②`I-V08.P1/P2` ③`I-V08.P3/P4/P5/P6` ④`I-V06.P3/P4/P5` ⑤`I-V14.*` ⑥`I-V38.*` ⑦`I-V07.*`（⏸）⑧`I-V15.*`（⏸） | `V-14`/`V-38` 可并行 | 参数恢复；真实数据校准报告；风格化事实；必亏环境 OOS |
| W5 | ①`I-V40.P1/P2` ②`I-V39.*` ③`I-V40.P3~P6` ④`I-V41.*` ⑤`I-V42.P1~P3` ⑥`I-V43.P2` ⑦`I-V42.P4~P7` ⑧`I-V43.P3`（⏸）⑨`I-V43.P4` | `V-41` 与 `V-42.P1~P3` 可并行 | 只读 MCP + 能力声明；Skill 锁定；V2 门禁不可判；启用仍关 |

### 2.3 V1 五要素时间线（不得后移）

| 要素 | 首个可运行波次 | 证据 | 验收 |
|---|---|---|---|
| 文件湖（Parquet） | W1 | `data:internal/lake` 往返 + 身份 | `I-V44.P1` / E-V44-1 |
| 宽表（hypertable） | W1 | 扩展校验 + `EXPLAIN` chunk exclusion | `I-V44.P2` / E-V44-1 |
| 事件引擎 | W2 | K1 两次 run 逐位一致 | `I-V44.P3` / E-V44-1 |
| 风控防火墙 | W2 | 四闸门可失败用例 | `I-V44.P4` / E-V44-1 |
| OOS + 身份 | W3 | 报告 + 门禁 + 冻结 | `I-V44.P5/P6` / E-V44-2/3 |

## 3. 验收矩阵（158 条 E-Vxx-n）

> 约定：`[T]`=单包/仓测试；`[R]`=报告产物（`reports/v2/<E>/`）+ 门禁；`[Q]`=真实数据库/查询证据；`[A]`=审计/文档检查；`[X]`=跨仓 e2e（`e2e/v2` 建成后可用）。统计、覆盖率、校准、OOS、容量、TCA、延迟一律 `[R]`，不得只给 `go test`。
>
> 测试名一致性：同一 `E-` 在 §1 与 §3 使用同一入口测试名；`[T]/[X]` 的入口测试必须出现在其绑定 `I-` 行的验收列，`[R]` 必须有 `TestV2Evidence` 或等价门禁（由 `tools/check_design_trace.py` 校验）。
>
> **`-run` 取证通则**：凡判据含 `go test … -run X`，必须同时给出「`X` 确实存在」的取证点——同仓 `git ls-files` 命中用例文件（例：`data:internal/normalize/pit_contract_test.go` 承载 `TestPITContract`），或门禁里断言该 `-run` 至少匹配一条用例（`go test -run X -list '.*'` 非空、或 `repoguard` 守卫显式断言包内确有该测试）。
>
> **收口全量复跑通则**：每条提交收口前必须跑**本仓全量** `go test ./...`，定向 `-run` 不算收口证据；测试夹具/基准数据的改动必须与代码**同一个 commit** 落库。依据：analytics 那一路曾每条 commit 只做定向 `-run` 验证，TCA 夹具改好之后没跟着提交，工作树一直挂着未提交修复，收口复跑全量时 HEAD 是红的，而入库的 `tca.md` 已按修好的夹具渲染——报告比代码漂亮。本条的价值是让这种错位在收口时自动暴露。
>
> **「判据先行、门禁未建」标注**：包与门禁尚未建成的 `[R]` 行，命令列尾统一标 `（**门禁未建**：<仓>:<包> 与 TestV2Evidence 建成前，本条不得声称通过）`；标注期间该行不得声称通过，包与门禁建成后删标注、命令改指真实门禁，并在台账 DD-02 销项。
>
> 理由：`go test -run` 在零匹配时仍 exit 0，已撞到两次假绿——`TestPITContract` 被指到 `data:internal/schema`（实际在 `internal/normalize`）；`TestV2Evidence` 虽已在 core/data/risk 三仓的 `internal/repoguard` 落地（`7c60e1e`/`046b857`/`0befce9`），但本表原 11 条把它写在 analytics `internal/analysis`、risk `internal/event`/`internal/rule`、orch `internal/champion` 这些不承载该用例的包上——risk 两条已改指 `./internal/repoguard`，余 9 条按上述标注处理（逐仓复核与空跑实证见台账 DD-02 复核记录）。缺陷登记见 `docs/design/v2-0-design-defect-register.md`（DD-01/DD-02）。

| E-ID | 判据（高层） | 绑定 I- | 类型 | 命令 / 产物 | 失败条件 |
|---|---|---|---|---|---|
| E-V01-1 | 决策覆盖率 100% | I-V01.P1/P2 | T | `go test ./pkg/decision -run TestDecisionRecord -v` | 任一下单无 `decision_id` |
| E-V01-2 | 重放逐位一致 | I-V01.P2/P5 | T | `go test ./pkg/decision -run TestLedgerAppendOnly -v` | 账本出现非确定性 |
| E-V01-3 | 季度决策质量报告 | I-V01.P3/P4 | R | `go test ./pkg/backtest/metrics -run TestDeflatedSharpe -v` + `go test ./internal/analysis -run TestPBO -v` + `reports/v2/E-V01-3/decision-quality.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 缺报告或指标不全 |
| E-V02-1 | 三条越权路径全拒绝 | I-V02.P1/P2/P5/P6 | T | `go test ./pkg/decision -run TestCrossPlaneAudit -v` + `reports/v2/E-V02-1/three-paths.md` | 任一放行 |
| E-V02-2 | 控制面停机演练 | I-V02.P3 | X | `go test ./e2e/v2 -run TestExecutionAutonomy -v`（建成前未覆盖） | 停机后无法自治 |
| E-V02-3 | 依赖方向检查 | I-V02.P4 | T | `go test ./internal/repoguard -run TestExecutionPlaneImports -v` | 违规 import |
| E-V03-1 | 制品 hash 一致 | I-V03.P1/P3 | T | strategy `internal/asset` 只有 `TestMemoryStore_ArtifactsKeyedByArtifactHash`/`TestPG_ArtifactsKeyedByArtifactHash`（存储按 hash 取键，不证明跨仓同源）；缺「strategy `ArtifactHash` 与 core 加载路径同一 hash」断言，由 I-V03.P3（strategy + core `pkg/strategy/state_identity.go`）补：**门禁未建**，建成前本条不得声称通过 | hash 不一致 |
| E-V03-2 | 事件序列一致 | I-V03.P2/P4 | X | `go test ./e2e/v2 -run TestStrategyParity -v` | 意图序列差异 |
| E-V03-3 | 变异测试双红 | I-V03.P5 | X | `go test ./e2e/v2 -run TestMutationParity -v` | 只红一边 |
| E-V04-1 | 导出 hash 稳定 | I-V04.P1/P5 | T | `go test ./internal/lake -run TestParquetRoundTrip -v` | 往返 hash 变 |
| E-V04-2 | 零 DDL 新增因子 | I-V04.P3 | T | `go test ./pkg/expression -run TestDefinitionDriven -v` | 需要 DDL/改代码 |
| E-V04-3 | hypertable 查询计划 | I-V04.P2 | Q | `psql`：`pg_extension` / `hypertables` / `EXPLAIN`，产物 `reports/v2/E-V04-3/{explain.txt,report.md}`；**取证载体 = 钉版本验证容器 `tellurion-timescale-verify`**（`timescale/timescaledb:2.17.2-pg16`、`TEMPLATE template0` 空库 + 28800 行合成样本），破坏验证同样在该容器内做（有扩展 / 无扩展两库对照），留痕 `reports/v2/E-V04-3/mutation.log`。**验证容器 ≠ 生产库**：本条只证扩展/宽表/查询计划在钉版本容器内的语义，不证生产实例已装扩展或已转 hypertable；启动 fail-closed 另由包语义单测守，进程装配不在本条。**2026-12-01 订正**：原写「无 chunk exclusion」已过期 | 无 chunk exclusion |
| E-V04-4 | 身份一致性抽检 | I-V04.P4/P6 | T | `go test ./internal/serving -run TestDatasetIdentity -v` | 两态 hash 不一致 |
| E-V05-1 | 24 项覆盖矩阵 | I-V05.P1/P2/P5/P6 | R | `go test ./internal/catalog -run TestCoverageMatrix -v` + `reports/v2/E-V05-1/coverage-matrix.csv`（24 行）+ go test ./internal/repoguard -run TestV2Evidence -v | 少于 24 行或未标注 |
| E-V05-2 | 边际贡献报告 | I-V05.P3 | R | `analytics: go test ./internal/analysis -run 'TestContribution\|TestV2Evidence' -count=1` + 报告 `reports/v2/E-V05-2/contribution.md`（由 `TestContribution` 重算并逐字节比对）+ 破坏验证：把「正贡献」判定从 `CI.Lower > 0` 放宽到 `> -1` ⇒ `contribution_test.go:86` 红 | 无 CI 或样本不足未标 |
| E-V05-3 | 成本账本 | I-V05.P4 | T | `data: go test ./internal/catalog -run TestCostLedger -count=1` + `reports/v2/E-V05-3/{cost-ledger.csv,report.md}`（24 行 × 7 列，与默认账本渲染逐字节比对）+ 破坏验证：`CostEntry.Check` 放行超预算 ⇒ `cost_test.go:52` 红；`reports/v2/E-V05-3/mutation.log` 记两刀「改坏 exit 1 → 还原 exit 0」。**类型订正（2026-12-01，第二次）**：原标 `[R]` 想当门禁用，实际一直是可跑测试；§1 绑定行补齐命令后三者对齐，改 `[T]` | 缺项/超预算未批准 |
| E-V06-1 | 参数恢复 | I-V06.P1/P2/P4 | T | `kit: go test ./statistics/process -run TestParameterRecovery -v`（包随 kit `v0.6.0` 发布，不再零匹配）。**2026-12-01 订正**：原写「kit 无 `statistics/process` 包」已过期；本条**无 mutation 留痕**，强度弱于其余条目，按「版本已发 + 判据在位」登记 | 恢复误差超阈值 |
| E-V06-2 | 真实数据校准报告 | I-V06 | R | `reports/v2/E-V06-2/calibration.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 仅单测无报告 |
| E-V06-3 | 消费点集成 | I-V06.P3/P5 | T | core `pkg/risk` 无 `TestProcessConsumption`（`regime.go` 只消费均线/波动，未接 OU/Hawkes）；缺「无消费点即拒绝」断言，由 I-V06.P3 补：**门禁未建**，建成前本条不得声称通过 | 无消费点/沿用旧值 |
| E-V07-1 | 参数恢复（挂起） | I-V07.P1/P2 | — | 未覆盖 | — |
| E-V07-2 | 增量解释（挂起） | I-V07.P3/P4 | — | 未覆盖 | — |
| E-V07-3 | 风控集成（挂起） | I-V07.P5 | — | 未覆盖 | — |
| E-V08-1 | 滤波复现 | I-V08.P1/P2/P3 | T | core `pkg/risk` 无 `TestRegimeFeaturesCausal`（`TestRegimeIsInvariantToUniformPriceScaling` 只测尺度不变），kit 无 HMM 拟合/滤波实现；缺「特征只用历史窗、两次滤波逐位一致」断言，由 I-V08.P1/P3 补：**门禁未建**，建成前本条不得声称通过 | 两次滤波不一致 |
| E-V08-2 | 稳定性 | I-V08.P6 | T | `kit: go test ./statistics/process -run 'TestHMMStability$' -count=1` + 报告 `reports/v2/E-V08-2/stability.md` + 破坏验证：均值漂移阈值放大 1000 倍 ⇒ `hmm_test.go:468`「均值整体平移后应判不可用」红（证据 `reports/v2/E-V08-2/mutation-kit.log`，基线 EXIT=0 / 改坏 EXIT=1 / 逐字节还原） | 漂移超阈未标不可用 |
| E-V08-3 | OOS 增益或回退记录 | I-V08.P4/P5 | T | 双腿已建：analytics `go test ./internal/analysis -run TestRegimeStudyEvidence -count=1`（报告 `reports/v2/E-V08-3/regime-study.md` 逐字节比对，adopted/keep_rules 两态）；core `go test ./pkg/risk -run TestRegimeRouting -count=1`（8 组子用例：命中/不可判默认拒/映射缺项/版本·状态错配/兜底必须标注/装配期歧义/`on_unknown` 解析/只读快照）。破坏验证在独立 worktree（@ `16f7cbf`，基线 EXIT=0）逐条做并还原：① 未声明兜底却回落默认包 ⇒ 红；② 映射缺项静默 ⇒ 红；③ 版本/状态错配放行 ⇒ 红；④ 兜底不标注（冒充判定）⇒ 红；⑤ 装配期不核「兜底包是否在表里」⇒ 红。**接线未做**：`Route` 今天没有生产调用方（`policy`/`manager`/`order_chain` 接 regime→参数包留后续单），本条证的是路由本体，不证订单链已用上 | 无增益记录/未回退 |
| E-V09-1 | 非法语法拒绝 | I-V09.P1/P2/P6 | T | `go test ./pkg/expression -run TestRejectNonTuring -v` | 非法语法通过 |
| E-V09-2 | 差分测试 | I-V09.P3/P5 | T | `go test ./pkg/expression -run TestDualEngineEquivalence -v` | 超容差 |
| E-V09-3 | 配额测试 | I-V09.P4 | T | `go test ./pkg/expression -run TestLimits -v` | 超限未拒绝 |
| E-V09-4 | 批量生成稳定性 | I-V09 | R | `reports/v2/E-V09-4/batch-stability.md` + `go test ./pkg/expression -run TestBatchGeneration -v` + `go test ./internal/repoguard -run TestV2Evidence -v` | 泄漏/耗时非线性 |
| E-V10-1 | 性质测试 | I-V10.P1/P2/P3 | T | `go test ./pkg/state -run TestStateModel -v` | 不变量破坏 |
| E-V10-2 | 规格映射表 | I-V10.P4 | A | `python tools/check_design_trace.py` + 映射表 | 公式无对应类型 |
| E-V10-3 | 新字段检查 | I-V10.P5 | X | `e2e/v2` 无 `TestStateParity`（现有 9 例不含状态对拍）；缺「`pkg/trading` 与 `pkg/backtest/tracker` 同走 `pkg/state.Apply`」断言，由 I-V10.P5 补：**门禁未建**，建成前本条不得声称通过 | 两处状态分叉 |
| E-V11-1 | 千级候选批次 | I-V11.P1/P2/P5 | R | `go test ./pkg/mining -run TestScreenPipeline -v` + `reports/v2/E-V11-1/thousand-batch.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 批次不可复现/成本缺失 |
| E-V11-2 | 零代码/零 DDL | I-V11.P4 | X | `e2e/v2` 无 `TestZeroDDLCandidate`，contracts 无 `CandidateSpec`；缺「新增候选零 DDL/零代码」断言，由 I-V11.P4（contracts `domain/factor.go` + core `pkg/expression`）补：**门禁未建**，建成前本条不得声称通过 | 需改代码/DDL |
| E-V11-3 | 淘汰审计 | I-V11.P6 | T | `go test ./pkg/mining -run TestEliminationAudit -v` | 缺理由/运行 hash |
| E-V11-4 | 幸存者全进精验 | I-V11.P3 | T | `go test ./cmd/analysis -run TestScreenNoPromotion -v` | 海选直接转正 |
| E-V12-1 | 两次 run 逐位一致 | I-V12.P2/P6 | X | `go test ./pkg/event -run TestDeterministicOrder -v` | 任意位差 |
| E-V12-2 | 制度对拍表 | I-V12.P4/P6 | X | `go test ./e2e/v2 -run TestK2RulesParity -v` | 任一规则不一致 |
| E-V12-3 | 账本守恒 | I-V12.P3 | T | `go test ./pkg/backtest/tracker -run TestLedgerConservation -v` | 现金/持仓不平 |
| E-V12-4 | 差异归因 | I-V12.P6 | R | `reports/v2/E-V12-4/diff-attribution.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 差异未归因 |
| E-V12-5 | 权威字段唯一性 | I-V12.P1/P5 | T | `go test ./pkg/backtest -run TestMetricAuthority -v`（依据：`pkg/backtest/metric_authority_test.go` 钉「每阶段恰一个权威引擎、非权威须显式双跑」；contracts `engine` 无 `TestEventVocabulary`，事件词汇腿由 E-V18-2 的 `TestStandardEvent` 覆盖） | legacy 进权威字段 |
| E-V13-1 | 状态迁移审计 | I-V13.P1/P2/P6 | T | `go test ./pkg/mining -run TestFactorLifecycle -v` | 非法迁移/缺审计 |
| E-V13-2 | 无发版生效 | I-V13.P3 | X | `e2e/v2` 无 `TestFactorRegistration`（`cmd/analysis` 的 `TestFactorRegistration_*` 只测登记 API，不证「不发版即生效」）；缺该断言，由 I-V13.P3（core `pkg/expression` 按名解析 active 版本）补：**门禁未建**，建成前本条不得声称通过 | 需发版 |
| E-V13-3 | 回填/回滚演练 | I-V13.P4/P5 | T | data `internal/sync` 无 `TestBackfill`（`TestBackfill*` 在 `internal/schema`，属 schema 回填不属因子转正）；缺「回滚后仍可解析」演练，由 I-V13.P4/P5 补：**门禁未建**，建成前本条不得声称通过 | 回滚后不可解析 |
| E-V13-4 | 草稿因子拒绝 | I-V13.P3 | X | `e2e/v2` 无 `TestFactorRegistration`；缺「草稿因子参与计算即阻断」断言，由 I-V13.P3（ADR-045 D6 fail-closed）补：**门禁未建**，建成前本条不得声称通过 | 草稿参与计算 |
| E-V14-1 | 风格化事实报告 | I-V14.P1~P5 | R | `analytics: go test ./internal/analysis/stress -run 'TestStylizedFacts\|TestBootstrap\|TestGARCH\|TestRegimeConditional\|TestScenarios' -count=1` + 报告 `reports/v2/E-V14-1/stylized-facts.md`（逐字节比对）+ 破坏验证：`Adopted` 恒真 ⇒ `facts_test.go:128`「iid 正态不该被采用」红 | 事实未通过 |
| E-V14-2 | 数千路径生存率 | I-V14.P1/P5 | R | `analytics: go test ./internal/analysis/stress -run 'TestSurvivalEvidence\|TestBootstrap' -count=1` + `reports/v2/E-V14-2/survival.md`（5000 路径，逐字节比对）+ 破坏验证：放宽生存判定式 ⇒ `bootstrap_test.go:190`「生存数手算 3684 / 评估器 5000」红 | 路径数不足 |
| E-V14-3 | 复现性 | I-V14.P6 | T | `analytics: go test ./internal/analysis -run TestSyntheticUsage -count=1`；证据 `reports/v2/E-V14-3/{reproducibility.md,metrics.json,mutation.log}`（同参两次同一报告身份 / 同一字节，改坏 exit=1 → 还原 exit=0）。**2026-12-01 订正**：原写「无 `TestSyntheticUsage`」已过期 | 两次生成不同 |
| E-V15-1 | 分位/尾部对比（挂起） | I-V15.P1/P2/P4 | — | 未覆盖 | — |
| E-V15-2 | 无泄漏审计（挂起） | I-V15.P3/P5 | — | 未覆盖 | — |
| E-V15-3 | 成本/延迟与回退（挂起） | I-V15.P6 | — | 未覆盖 | — |
| E-V16-1 | 覆盖矩阵 | I-V16.P2/P5 | R | `go test ./internal/catalog -run TestSLOWidth -v` + `reports/v2/E-V16-1/width-matrix.csv` + `go test ./internal/repoguard -run TestV2Evidence -v` | 缺项未标 |
| E-V16-2 | 新资产模型与回填 | I-V16.P1/P3/P6 | T | `go test ./internal/schema -run TestContractModel -v` | 模型不完整 |
| E-V16-3 | PIT/时区测试 | I-V16.P4 | T | `go test ./internal/normalize -run TestPITContract -v`（用例：data `internal/normalize/pit_contract_test.go`） | 时区/日历错误 |
| E-V17-1 | 生命周期重建 | I-V17.P1/P2/P6 | T | `go test ./pkg/ledger -run TestLedgerModel -v` | 重启丢账/不可重建 |
| E-V17-2 | 滑点分解 | I-V17.P3/P5 | R | `go test ./pkg/ledger -run TestQuery -v` + `reports/v2/E-V17-2/slippage.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 出现无法解释残差 |
| E-V17-3 | 对账报告 | I-V17.P4 | T | `go test ./internal/reconcile -run TestReconcile -v`（broker） | 差异未分类 |
| E-V17-4 | 决策时点价捕获 | I-V17.P7 | T | `go test ./pkg/trading -run TestDecisionArrivalCapture -v` | 缺来源/缺时戳却标 captured，或用成交价/收盘价/0 冒充 |
| E-V18-1 | 新适配器零引擎改动 | I-V18.P2/P3 | T | core `pkg/marketdata` 无 `TestAdapterContract`（`TestDataAdapter_*` 测 Provider 回退，不含 `MarketFeedAdapter` 契约）；缺「新适配器接入零引擎改动」断言，由 I-V18.P2/P3 补：**门禁未建**，建成前本条不得声称通过 | 改引擎 |
| E-V18-2 | 契约测试全绿 | I-V18.P1/P4/P6 | T | `go test ./domain/market -run TestStandardEvent -v`（依据：用例在 contracts `domain/market/event_test.go`，`./domain` 根包零匹配） | 任一适配器失败 |
| E-V18-3 | 缺字段 fail-fast | I-V18.P5 | T | core `pkg/marketdata` 无 `TestFailFast`；缺「首批数据缺字段即启动失败」断言，由 I-V18.P5 补：**门禁未建**，建成前本条不得声称通过 | 缺字段继续跑 |
| E-V19-1 | 新因子零引擎改动 | I-V19.P3/P4/P5 | T | `go test ./pkg/feature -run TestFeatureLifecycle -v` | 改引擎 |
| E-V19-2 | 类型错误拒绝 | I-V19.P1 | T | `go test ./domain -run TestFeatureKey -v`（contracts） | 类型错放行 |
| E-V19-3 | 缺失语义 | I-V19.P2 | T | `go test ./pkg/feature -run TestFeatureMap -v` | 缺失返 0 |
| E-V19-4 | 双引擎一致 | I-V19.P6 | T | core `pkg/feature` 仅 3 例（`TestFeatureLifecycle`/`TestFeatureMap`/`TestNormalization`），无 `TestEngineEquivalence`；缺双引擎逐位对拍断言，由 I-V19.P6 补：**门禁未建**，建成前本条不得声称通过 | 超容差 |
| E-V20-1 | 变换不变性 | I-V20.P2/P3 | T | `go test ./pkg/feature -run TestNormalization -v` | 账本随变换变 |
| E-V20-2 | 静态检查 | I-V20.P1/P5/P6 | T | `go test ./pkg/backtest -run TestRawLedger -v` | 引擎内归一化 |
| E-V20-3 | 版本快照 | I-V20.P4 | T | `go test ./pkg/backtest -run TestNormalizationProvenance -v` | 缺版本 |
| E-V21-1 | 双向导出 hash | I-V21.P1/P2 | T | `go test ./internal/serving -run TestIdentity -v` | hash 不一致 |
| E-V21-2 | 一致性抽检 | I-V21.P4/P6 | R | `go test ./internal/lake -run TestArchiveIdentity -v` + `reports/v2/E-V21-2/consistency.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 抽检不一致 |
| E-V21-3 | 转正回滚 | I-V21.P3/P5 | T | `go test ./internal/serving -run TestPromotionPath -v` | 回退失败 |
| E-V22-1 | 规则对拍表 | I-V22.P1/P5/P6 | T | `go test ./pkg/backtest -run TestRuleSet -v` | 任一规则不一致 |
| E-V22-2 | T+1 不变量 | I-V22.P2 | T | `go test ./pkg/settlement -run TestT1 -v` + `go test ./pkg/backtest/tracker -run TestT1 -v`（事件序） | 当日买入可卖 |
| E-V22-3 | 冲击校准报告 | I-V22.P4 | R | `go test ./pkg/marketimpact -run TestImpactCalibration -v` + `reports/v2/E-V22-3/impact-calibration.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 缺失默认零冲击 |
| E-V22-4 | 费用对账 | I-V22.P3 | T | `go test ./pkg/execution -run TestFees -v` | 费用为负/口径错 |
| E-V22-5 | 差异归因表 | I-V22.P6 | R | `go test ./pkg/conformance -run TestTradingRuleConformance -v` + `reports/v2/E-V22-5/diff-attribution.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 差异未归因 |
| E-V23-1 | 反例套件 | I-V23.P5/P6 | X | `go test ./e2e/v2 -run TestLookaheadCases -v`（8 条前视反例）；证据 `reports/v2/E-V23-1/mutation.log`（7 组改坏各红）。**2026-12-01 订正**：原写「`e2e/v2` 无 `TestLookaheadCases`」已过期 | 任一反例通过 |
| E-V23-2 | 静态检查 | I-V23.P4 | T | `go test ./internal/repoguard -run TestNoFutureAccess -v`（core / data / risk / agent / analytics 五仓各自）；证据见五仓 `reports/v2/E-V23-2/mutation.log`。**2026-12-01 订正**：原写「五仓均无 `TestNoFutureAccess`」已过期 | 未来访问 |
| E-V23-3 | 生产/回测同闸门 | I-V23.P1/P2/P3 | T | `go test ./internal/schema -run TestVisibleAt -v`（data） | 两套实现 |
| E-V24-1 | 高原图 | I-V24.P1 | R | `analytics: go test ./internal/analysis -run 'TestPlateauNeighborhood\|TestPlateauGrid' -count=1` + `reports/v2/E-V24-1/plateau-map.md`（逐字节比对）+ 破坏验证：`StdDev` 放大 2 倍 ⇒ `plateau_neighborhood_test.go:53` 红（断言用独立算式的样本标准差） | 网格未预注册 |
| E-V24-2 | 邻域统计 | I-V24.P2/P3/P6 | R | `go test ./internal/analysis -run TestPlateauSelect -v` + `reports/v2/E-V24-2/plateau.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 接受孤立尖峰 |
| E-V24-3 | PBO 报告 | I-V24.P4 | R | `reports/v2/E-V24-3/pbo.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | PBO 超阈值仍晋级 |
| E-V24-4 | OOS 相关性 | I-V24.P5 | T | `analytics: go test ./internal/analysis -run TestPlateauOOS -count=1` + `reports/v2/E-V24-4/plateau-oos.md`（逐字节比对）+ 破坏验证：`Pass` 恒真 ⇒ `plateau_oos_test.go:48`「反向序列必须不通过」红（证据 `reports/v2/E-V24-4/mutation.log`，基线 exit 0 / 改坏 exit 1） | 无相关性证据 |
| E-V25-1 | 口径锁定 | I-V25.P1/P2 | T | `go test ./internal/asset -run TestBaselineIdentity -v`（strategy）+ `go test ./shadow -run TestLockGoldenBytes -v`（contracts，锁档主体 v0.23.0 下沉）+ `go test ./pkg/backtest -run TestLockShadowCaliber -v`（core，黄金字节）+ `go test ./pkg/backtest -run TestShadowSpecSinkContext -v`（core，未接入显式态）。**2026-12-04 订正**：原 core 腿 `./pkg/backtest/walkforward -run TestShadowSpec` 随 core `6b053dd` 删文件后零匹配（`go test -list` 无输出仍 exit 0），不得再用 | 口径被改 |
| E-V25-2 | 增量报告 | I-V25.P3/P4/P5 | R | `go test ./internal/analysis -run TestPreRegisteredMetrics -v` + `reports/v2/E-V25-2/delta.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 缺 CI |
| E-V25-3 | 晋级拒绝/通过记录 | I-V25.P6 | T | `go test ./internal/asset -run TestShadowGate -v`（strategy） | 样本内比较晋级 |
| E-V26-1 | 标准报告 | I-V26.P1/P2/P4 | R | `go test ./internal/analysis -run TestSliceDefinition -v` + `reports/v2/E-V26-1/slices.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 缺章节 |
| E-V26-2 | 小样本标记 | I-V26.P3 | T | `go test ./internal/analysis -run TestSmallSample -v` | 小样本给确定结论 |
| E-V26-3 | 结论可复核 | I-V26.P5/P6 | T | `analytics: go test ./internal/analysis -run TestSliceReport -count=1` + `reports/v2/E-V26-3/reviewable.md`（含交易清单，逐字节比对）+ 破坏验证：去掉「缺交易清单必须拒绝」⇒ `slices_report_test.go:60` 红（证据 `reports/v2/E-V26-3/mutation.log`，基线 exit 0 / 改坏 exit 1）。**analytics 腿**；`I-V26.P6` 的 core 消费腿不在本条 | 缺清单 |
| E-V27-1 | 泄漏测试 | I-V27.P2/P3 | T | `go test ./pkg/backtest/walkforward -run TestPurgeEmbargo -v` + `go test ./pkg/backtest/walkforward -run TestLockedOOS -v` | 泄漏 |
| E-V27-2 | 逐折记录 | I-V27.P1/P4 | R | `go test ./pkg/backtest/walkforward -run TestBuildWindows -v`（折叠腿：rolling/expanding/不足天数三例）+ 报告 `reports/v2/E-V27-2/wfa.md`（实测产物名：与 E-V27-3 的汇总报告统一用 `wfa.md`，未单开 `folds.md`；2026-12-01 已收口）+ 逐折记录腿 analytics `TestWFARecord`（逐折参数/指标/交易/快照/hash，由 I-V27.P4 落地）+ `go test ./internal/repoguard -run TestV2Evidence -v`；建成前本条不得声称通过 | 缺参数/快照 |
| E-V27-3 | 汇总报告 | I-V27.P5/P6 | R | `go test ./internal/repoguard -run TestV2Evidence -v` + 报告 `reports/v2/E-V27-3/wfa.md`（实测产物名，与 E-V27-2 统一）+ analytics `TestWFADiff`（`wfa_summary.go` / `wfa_diff.go`，2026-12-01 已收口），建成前本条不得声称通过 | 缺分布/CI |
| E-V28-1 | 核心契约 | I-V28.P1/P4/P6 | T | `go test ./domain/market -run TestMarketBar -v`（contracts；依据：用例在 `domain/market/marketbar_test.go`，`./domain` 根包零匹配） | 字段可变/缺单位 |
| E-V28-2 | 动态键 | I-V28.P2/P5 | T | `go test ./domain -run TestFeatureKey -v` | 0 代缺失 |
| E-V28-3 | 版本迁移 | I-V28.P3 | T | `go test ./domain -run TestContractVersioning -v` | 不兼容未拒 |
| E-V29-1 | 缺特征启动失败 | I-V29.P1/P2/P5 | T | `go test ./run -run TestManifest -v` | 缺特征仍启动 |
| E-V29-2 | 参数校验 | I-V29.P3/P6 | T | `core: go test ./pkg/strategy -run TestFailFast -v`、`-run TestReadableError -v`；agent 腿见 `tellurion-agent:reports/v2/E-V29-2/mutation.log`；两腿各留「改坏 exit=1 → 还原 exit=0」。**2026-12-01 订正**：原写「无 `TestFailFast`」已过期 | 只给堆栈 |
| E-V29-3 | hash 复现 | I-V29.P4 | T | `go test ./pkg/backtest -run TestRunSpecHash -v` | 不可复现 |
| E-V30-1 | 注入测试 | I-V30.P5/P6 | X | core `pkg/sandbox` 根目录已无 Go 文件（实现迁至 `pkg/sandbox/{wasm,runner}`），无 `TestPITSandbox`，`e2e/v2` 也无注入用例；缺「沙箱产物未标 `pit_bypass` 即拒绝」与未来数据注入套件，由 I-V30.P5/P6 补：**门禁未建**，建成前本条不得声称通过 | 任一注入通过 |
| E-V30-2 | 审计记录 | I-V30.P3 | T | data `internal/evidence` 无 `TestPITAudit`（`TestConsistencyAudit*` 是对账审计）；缺「PIT 拒绝写审计（数据源/时间戳/上下文/调用方）」断言，由 I-V30.P3 补：**门禁未建**，建成前本条不得声称通过 | 缺审计 |
| E-V30-3 | 三环境同实现 | I-V30.P1/P2/P4 | T | `go test ./internal/store -run TestPITGate -v` | 两套实现 |
| E-V31-1 | 盘前扫描 | I-V31.P1/P2/P3 | T | `go test ./internal/ingest -run TestGovernanceSource -v` | 漏扫/失败未告警 |
| E-V31-2 | 订单拒绝 | I-V31.P4 | T | `go test ./pkg/risk -run TestBlacklistGate -v`（命中黑名单的买单被拒、卖出放行）；证据 `reports/v2/E-V31-2/mutation.log`。**2026-12-01 订正**：原写「`pkg/risk` 无黑名单闸门用例」已过期 | 命中仍买入 |
| E-V31-3 | PIT 回测 | I-V31.P5 | T | `go test ./pkg/backtest -run TestBlacklistPIT -v`（按公告时间生效、事后名单不回灌）；证据 `reports/v2/E-V31-3/mutation.log`。**2026-12-01 订正**：原写「无 `TestBlacklistPIT`」已过期 | 事后名单生效 |
| E-V31-4 | 复核流程 | I-V31.P6 | T | `risk: go test ./internal/httpapi -run TestBlacklistReview -v`（申诉 / 移除须理由 + 审批 + 历史）；证据 `reports/v2/E-V31-4/{review.md,mutation.log}`。**2026-12-01 订正**：原写「无 `TestBlacklistReview`」已过期 | 无审批移除 |
| E-V32-1 | 阈值校准 | I-V32.P2 | R | `reports/v2/E-V32-1/thresholds.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 未校准启用 |
| E-V32-2 | 盘前运行 | I-V32.P1/P3/P4 | T | `go test ./internal/ingest -run TestOvernightSource -v` | 未按时运行 |
| E-V32-3 | 缺数据降级 | I-V32.P5 | T | `go test ./pkg/risk -run TestOvernightDegrade -v`（盘前缺数据 → 保守降级而非放行）；证据 `reports/v2/E-V32-3/mutation.log`。**2026-12-01 订正**：原写「无 `TestOvernightDegrade`」已过期 | 缺数据放行 |
| E-V32-4 | 事件研究 | I-V32.P6 | R | `reports/v2/E-V32-4/event-study.md` + `go test ./internal/repoguard -run TestV2Evidence -v`（risk） | 缺审计 |
| E-V33-1 | 路径覆盖静态护栏 | I-V33.P1/P3 | T | `go test ./pkg/risk -run TestClipperExists -v` | 存在旁路 |
| E-V33-2 | 性质测试 | I-V33.P5 | T | `go test ./pkg/risk -run TestClipperProperties -v` | 性质破坏 |
| E-V33-3 | 裁剪审计 | I-V33.P4 | T | `go test ./pkg/risk -run TestClipAudit -v` | 缺版本审计 |
| E-V33-4 | 契约兼容 golden | I-V33.P2 | T | `go test ./risk -run TestParameterBounds -v`（contracts） | 旧读者破坏 |
| E-V33-5 | 部署顺序 | I-V33.P6 | R | `reports/v2/E-V33-5/rollout.md` + `go test ./internal/repoguard -run TestV2Evidence -v`（risk） | 先写后读 |
| E-V34-1 | ADT 口径 | I-V34.P1 | T | `go test ./pkg/backtest -run TestADT -v` | 口径不一致 |
| E-V34-2 | 事前/回测一致 | I-V34.P2/P3/P4 | T | `go test ./pkg/risk -run TestParticipationCap -v` | 两处不同 |
| E-V34-3 | 容量报告 | I-V34.P5/P6 | R | analytics `internal/analysis/capacity.go`（容量 = 净收益由正转负的过零点，区间内二分；网格未见顶 / ADT 不可判定两种出口均报不可判定）+ `reports/v2/E-V34-3/capacity.md` + metrics + 门禁；ADT 取数口在 core（`pkg/risk/liquidity_adt.go` 端口与口径校验、`pkg/backtest/adt_provider.go` 日线适配）。**边界**：`TestParticipationCap`（E-V34-2）只钉单笔截断，不顶替容量结论；`I-V34.P6` 的 risk 词典 / contracts 字段腿未发版 | 缺容量曲线（已补） |
| E-V35-1 | 冷静期状态机 | I-V35.P1/P2 | T | `go test ./pkg/risk -run TestCooldown -v` | 冷却中开仓 |
| E-V35-2 | 预算计量 | I-V35.P3/P4 | T | `go test ./pkg/risk -run TestTurnoverBudget -v` | 超预算 |
| E-V35-3 | 回测/实盘一致 | I-V35.P5/P6 | X | `go test ./e2e/v2 -run TestCooldownParity -count=1`（回测与实盘同一冷静期对拍）；证据 `reports/v2/E-V35-3/{parity.md,mutation.log}`。**2026-12-01 订正**：原写「门禁未建」已过期 | 回测绕过 |
| E-V35-4 | 换手日账面 | I-V35.P3 | T | core: `TEST_DATABASE_DSN=… go test ./pkg/storage -run TestTurnoverLedger -count=1` + `go test ./pkg/turnover -count=1` + `go test ./internal/repoguard -run TestV2Evidence -v`；破坏验证见 `reports/v2/E-V35-4/mutation.log` | 重启归零/跨日不重置/读不到当 0 |
| E-V36-1 | 注入测试 | I-V36.P2/P3 | T | `go test ./pkg/risk -run TestBreakerTakeover -v`（依据：`pkg/risk/breaker_takeover_test.go` 断言接管后禁开仓/加仓、允许减仓/平仓；contracts `risk` 无 `TestCircuitParams`，阈值承载见 `TestParameterBounds`） | 接管后加仓 |
| E-V36-2 | ACK 链路 | I-V36.P5 | T | core `pkg/ledger` 无 `TestAckChain`（broker `ackstore` 的 `TestMemoryAckStore*` 只测存储原子性）；缺「无 ACK 不得视为成交」断言，由 I-V36.P5 补：**门禁未建**，建成前本条不得声称通过 | 无 ACK 视为成交 |
| E-V36-3 | 恢复审计 | I-V36.P4/P6 | X | `go test ./e2e/v2 -run TestCircuitBreakerRecovery -v`（真实存在，已实跑 PASS）；动作级 `pkg/trading` 减仓/撤单/禁开仓**无用例**：**门禁未建**（由 I-V36.P4 补），建成前本条不得声称通过 | 无恢复证据解除 |
| E-V36-4 | 回撤单源校验 | I-V36.P1 | T | core `internal/repoguard` 无 `TestSingleEquitySource`；缺「risk 内重算净值即守卫红」断言，由 I-V36.P1（ADR-048 D1/D2）补：**门禁未建**，建成前本条不得声称通过 | 重算净值 |
| E-V37-1 | 分解报告 | I-V37.P1/P3 | R | `go test ./internal/analysis -run TestTCAPipeline -v` + `reports/v2/E-V37-1/tca.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 分解不平且无残差说明 |
| E-V37-2 | 高滑点定位 | I-V37.P2/P6 | R | `analytics: go test ./internal/analysis -run 'TestTCAAggregation\|TestTCAMonthly' -count=1` + `reports/v2/E-V37-2/tca.md`（逐字节比对）+ 破坏验证：分组 `Known` 恒真 ⇒ `tca_aggregate_test.go:69`「lunch 只有 1 笔必须不可判定」红 | 缺聚合 |
| E-V37-3 | 改进对照 | I-V37.P4/P5 | T | `analytics: go test ./internal/analysis -run TestTCAImprovement -count=1` + `reports/v2/E-V37-3/improvement.md`（逐字节比对）+ 破坏验证：`improved` 判定阈值改到 −1e9 ⇒ `tca_improvement_test.go:58`「verdict = flat, want improved」红（证据 `reports/v2/E-V37-3/mutation.log`，基线 exit 0 / 改坏 exit 1）。**analytics 腿**；`I-V37.P4` 的回灌审批腿归 core/risk | 无前后对照 |
| E-V38-1 | OOS 识别报告 | I-V38.P1/P2/P3 | R | `go test ./internal/analysis -run 'TestFailureRegimeStudy|TestFailureRegimeStudyEpisodes' -v`（逐期混淆矩阵 + 段级「特征→是否在 OOS 识别」）+ `go test ./internal/repoguard -run TestV2Evidence -v` + 报告 `reports/v2/E-V38-1/failure-regime.md` + core `go test ./pkg/risk -run TestFailureFeatures -v`（五种特征齐备、缺失标不可用） | 无 OOS/误报漏报 |
| E-V38-2 | 休眠/唤醒审计 | I-V38.P2/P6 | T | risk `go test ./internal/rule -run TestFailureRegimeRule -v`（阈值未登记 ⇒ 拒绝、不回落默认值；休眠/唤醒各一条可被 `internal/event` 校验的审计）+ `go test ./internal/event -run TestRegimeAudit -v`（审计落点 `I-V38.P6`，与本条同绑） | 无审计 |
| E-V38-3 | 影子记录 | I-V38.P4/P5/P6 | T | core `go test ./pkg/risk -run TestRegimeConfirmation -v`（连续 N 期确认；确认期只记录、生效值不动）+ `go test ./pkg/backtest -run TestDormancyShadow -v`（休眠期只记影子、真账为空）+ risk `go test ./internal/event -run TestRegimeAudit -v` | 缺影子 |
| E-V39-1 | 权限矩阵 | I-V39.P1/P3 | T | `agent: go test ./pkg/ai/mcp -run TestReadOnlyServer -v`、`-run TestCapability -v`（写能力拒绝而非降级）；证据 `reports/v2/E-V39-1/mutation.log` + 提交 `f201362`。**2026-12-01 订正**：原写「agent 无 `pkg/ai/mcp` 包」已过期 | 越权放行 |
| E-V39-2 | 越权与注入 | I-V39.P2/P6 | T | `agent: go test ./pkg/ai/tools -run TestSchemaValidation -v`（网络 / 副作用声明逐字段）；证据 `reports/v2/E-V39-2/{mutation.log,network-declaration.md}` + 提交 `c643e46`。**2026-12-01 订正**：原写「门禁未建」已过期 | 任一通过 |
| E-V39-3 | 沙箱资源限制 | I-V39.P4 | T | kit `go test ./sandbox/runner -run TestCapabilityDeclared -v`（逐平台字面值：`network`/`filesystem_chroot`/`syscall_filter` 全平台 `unsupported`，`partial`/`conditional` 必须写明偏差）+ `go test ./sandbox/runner -run TestCapabilityDeclarationMatchesRuntime -v`（声明与运行时派生一致；断开声明→运行时会红）；证据 `reports/v2/E-V39-3/{report.md,mutation.log}`（kit `bfeb944`，基线 exit 0 / 刀 1 exit 1 / 刀 2 exit 1 / 逐字节还原 exit 0），导出面 `docs/api-surface.txt` 311→330，应发 `v0.8.0`。**2026-12-04 订正**：原写「门禁未建」已过期 | 声明与实现不符 |
| E-V39-4 | 调用审计 | I-V39.P5 | T | `agent: go test ./pkg/ai -run TestMCPAudit -v`、`aistore: -run TestStore_RecordMCPToolCall_Integration -v`（调用审计落 `ai.mcp_tool_calls`）；证据 `reports/v2/E-V39-4/mutation.log` + 提交 `fabed94`。**2026-12-01 订正**：原写「门禁未建」已过期 | 缺审计 |
| E-V39-5 | 能力声明一致性 | I-V39.P4 | R | `reports/v2/E-V39-5/capabilities.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 网络隔离未标不支持 |
| E-V40-1 | 锁定测试 | I-V40.P2 | T | `core: go test ./cmd/analysis -run TestLockedParams -count=1`（两路写路径各带注解三态；去掉标注、或两路都报 verified 必红）+ agent 腿 `reports/v2/E-V40-1/real-stack.log`；证据 `reports/v2/E-V40-1/mutation.log`。**2026-12-01 订正**：原写「门禁未建」已过期 | 可覆盖锁定 |
| E-V40-2 | 产物 schema | I-V40.P1/P4 | T | agent 无 `pkg/ai/skill` 包；缺「`SkillSpec`/`SkillRun` 契约缺字段拒绝、产物不合 `SkillReport` schema 拒绝」断言，由 I-V40.P1/P4 补：**门禁未建**，建成前本条不得声称通过 | 不合 schema |
| E-V40-3 | 复现性 | I-V40.P3/P5 | T | orch `internal/queue` 无 `TestSkillExecution`；缺「宿主执行带方法版本、失败重试并告警」断言，由 I-V40.P3 补：**门禁未建**，建成前本条不得声称通过 | 版本缺失 |
| E-V40-4 | 审计 | I-V40.P6 | T | `agent: go test ./pkg/aistore -run TestSkillAudit -v`、`pkg/ai/skill -run TestSkillRunHost -v`（`ai.skill_runs` 成败都记）；证据 `reports/v2/E-V40-4/mutation.log` + 提交 `e78fd59` / `211903e`。**2026-12-01 订正**：原写「门禁未建」已过期 | 缺审计 |
| E-V41-1 | 辩论记录 | I-V41.P1/P2 | T | `agent: go test ./pkg/ai/debate -run TestRoles -count=1`、`-run TestProtocol -count=1`（无证据论点不进结论、执行类动作任何角色都越界）；证据 `reports/v2/E-V41-1/mutation.log` + 提交 `9e5c174`。**2026-12-01 订正**：原写「门禁未建」已过期 | 无记录/无证据 |
| E-V41-2 | 拒绝理由 | I-V41.P3/P6 | T | `agent: go test ./pkg/ai/loop -run TestDebateGate -count=1`（证据门槛三态：无证据拒开跑 / 角色越界即否 / 未解分歧不放行）；证据 `reports/v2/E-V41-2/mutation.log` + 提交 `9e5c174`。**2026-12-01 订正**：原写「门禁未建」已过期 | 无理由 |
| E-V41-3 | 经验库 provenance | I-V41.P4/P5 | T | `agent: go test ./pkg/ai/memory -run TestExperienceStore -count=1`（无 provenance 不入库、过期条目排除、重启后仍成立）；证据 `reports/v2/E-V41-3/mutation.log` + 提交 `9e5c174`。**2026-12-01 订正**：原写「门禁未建」已过期 | 缺 provenance |
| E-V42-1 | 校准报告 | I-V42.P2 | R | `reports/v2/E-V42-1/calibration.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 未校准参与决策 |
| E-V42-2 | 延迟实测 | I-V42.P5 | R | `reports/v2/E-V42-2/latency.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 超预算未回退 |
| E-V42-3 | 回退演练 | I-V42.P5 | R | `reports/v2/E-V42-3/fallback.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 无法回退规则基线 |
| E-V42-4 | OOS 增益 | I-V42.P3/P4 | T | `core: go test ./pkg/router -run TestEnablementRejectsNoGain -count=1`（门禁判定：无增益必须拒绝启用）+ `go test ./pkg/router -run 'TestBlendOOS' -count=1`（组前缀，实跑命中 `TestBlendOOSGain` / `WeightsIgnoreEvalRows` / `RejectsOverlap` / `NoGainRejected` / `RejectsBadSeries` / `ExplainRendering` 六条；**`TestBlendOOS` 不是函数名**）+ `reports/v2/E-V42-4/{blend-oos.md,mutation.log}`；破坏验证 M4：`gainOK := true`（门禁不看增益）⇒ `TestEnablementRejectsNoGain` / `TestEnablementComputedIsNotActive` 红，还原后 `ok`、exit 0。**类型订正（2026-12-01，第二次）**：原写不存在的 `TestBlendOOS`，按 `go test -list` 实名列对齐 §1/§3/测试后改 `[T]` | 无增益仍启用 |
| E-V42-5 | 生产端清单 | I-V42.P1 | A | `reports/v2/E-V42-5/production-models.md` | 载体/版本缺失 |
| E-V43-1 | 各级门禁报告 | I-V43.P1/P2/P3/P5 | T | **部分可判（2026-12-01，B4 落地）**：core 侧证据读面已建成（`496b102`，contracts `v0.19.0`），真判据 `go test ./cmd/analysis -run TestProductionStageSource_RealEvidenceStopsAtIdentityV1 -v` 今天 PASS——真实包形状下 `missing` 里**不再出现 shadow / oos**，只剩 `strategy_identity` + 4 条 `reproducibility.*` + 5 条 `v1_elements.*`，且 `allowed=false` 如实。**这只钉「证据面不再挡路」，不等于「已经能晋级」**：放行仍被 identity / v1 挡住（用例里有专门断言，不许为了本条放松它们）。**破坏验证留痕已补（2026-12-01，core `2a8d26f`）**：`reports/v2/E-V43-1/mutation.log` 两刀实测——M1 把 `unavailable` 降成 `absent`（含 503 分支返回 nil）⇒ 6 条断言红；M2 让缺席证据放行（`checkIdentity` / `checkV1Elements` 不记缺失）⇒ 5 条断言红；两刀各自 exit 1，逐字节还原后 exit 0。三条齐，按 `[T]` 登记 | 越级 |
| E-V43-2 | 回退演练 | I-V43.P4 | T | strategy `internal/asset` 无 `TestStagePromotion`（`TestMemoryPromotionLog_*`/`TestPG_RecordPromotionIsAppendOnly` 只测记录）；缺「回退演练不跳级/不绕过」断言，由 I-V43.P4 补：**门禁未建**，建成前本条不得声称通过 | 跳级/绕过 |
| E-V43-3 | 身份复现 | I-V43.P6 | T | core `internal/champion` 无 `TestFreezeIdentity`（`TestV1ChampionIdentityStable` 只是占位身份的可复算机制，用例自述「不宣告 V1 已冻结」）：**门禁未建**（缺真实 champion 身份复现，由 I-V43.P6 补），建成前本条不得声称通过 | 不可复现 |
| E-V44-1 | 五要素逐项 | I-V44.P1~P4 | R | `reports/v2/E-V44-1/`（湖/引擎/防火墙三项证据）+ `go test ./internal/repoguard -run TestV2Evidence -v`；**宽表腿 UNCOVERED**（`reports/v2/E-V44-1/UNCOVERED.md`，扩展/宽表证据未齐前不计入已覆盖，也不得用以宣称五要素全绿） | 任一要素缺证据；宽表腿未补齐即宣称全绿 |
| E-V44-2 | OOS 报告 | I-V44.P5 | R | `reports/v2/E-V44-2/oos.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 用单测宣称 OOS |
| E-V44-3 | 身份冻结与复现 | I-V44.P6 | T | core `internal/champion` 无 `TestV1Freeze`（`TestV1ChampionDocStaysUnfrozen` 反向断言 V1 尚未冻结）：**门禁未建**（缺冻结清单与复现，由 I-V44.P6 补），建成前本条不得声称通过 | 不能复现 |
| E-V44-4 | 回退演练 | I-V44.P6 | R | `reports/v2/E-V44-4/rollback.md` + `go test ./internal/repoguard -run TestV2Evidence -v` | 无回退步骤 |
| E-V44-5 | 排期门禁 | I-V44.P6 | A | `reports/v2/E-V44-5/schedule.md` | V1 未冻结即启动 V2 |
| E-V16-4 | 存量库约束回填 | I-V16.P7 | T | `go test ./internal/schema -run TestGuardedConstraints_RegisterIndexWeightCheck -v`（无库腿：钉建表定义与回填清单两处登记；真库腿 `TestApplyGuardedConstraints_WeightCheckSkipsDirtyData` 钉脏库只 WARN、不加约束） | 约束只在建表生效 / 脏库被强行加约束 |
| E-V42-6 | 门序身份接线自证 | I-V42.P7 | T | `go test ./pkg/backtest -run TestClipProvenanceRequireComparableIsWiredToRecomputeEntry -v`（只认调用形态、排除定义处、并自证扫描文件数） | 摘掉重算入口校验 / 零文件扫描变绿 |
| E-V42-7 | 输入新鲜度 as-of | I-V42.P4 | T | `go test ./pkg/risk -run TestTradingAge -count=1`、`-run TestSessionFreshness -count=1`、`-run TestReferenceQuote -count=1` 三条 + `go test ./cmd/analysis/wiring -run TestReferenceQuote -count=1`（参考价端口必须带 as-of；**交易龄 ≤ `MaxTradingAge` 且墙钟龄 ≤ `MaxWallAge` 两条上界同时满足才算新鲜** —— 节前收盘价在节后开市必须判陈旧；三个「不可判」哨兵全拒）；破坏验证三刀见 `reports/v2/E-V42-7/mutation.log`。**本条只证新鲜度判据，不证闸门顺序**（门序归 `E-V42-4`/`E-V42-6`，互不背书） | 缺时戳当新鲜 / 陈旧判新鲜 / 非交易时段算错 |
| E-V44-6 | 适用集与裁决三态 | I-V44.P7 | T | `go test ./pkg/risk -run TestGatePresetGolden -v`（逐门适用集与不适用原因；总体三值由 `TestOrderChainVerdict` 钉） | 未评估渲染成通过 / 空集渲染成正常 |

### 3.1 类型订正（2026-12-01）与「本该升级成真门禁」的条目

`E-V08-2` / `E-V24-4` / `E-V26-3` / `E-V37-3` 原标 `[R]`，本意是「拿报告当门禁用」，但实际形态一直是**可跑测试**。改标 `[T]` 前逐条核过三条：① 命令**今天实跑过**——`go test ./internal/analysis -run 'TestPlateauOOS|TestSliceReport|TestTCAImprovement'` = `ok`（analytics）、`go test ./statistics/process -run 'TestHMMStability$'` = `ok`（kit）；② 有「改坏 exit=1 → 还原 exit=0」的**已提交**留痕（`reports/v2/<E>/mutation*.log`）；③ 该测试名已出现在 §1 绑定行的验收列。**三条缺一不改**。首轮因此有 3 条保持 `[R]` 报红，第二轮逐个收口（2026-12-01）：

- `E-V05-3` → **已改 `[T]`**：差的只是 §1 绑定行没写命令；补 `go test ./internal/catalog -run TestCostLedger -count=1` 后三条齐（命令实跑 `ok`、`mutation.log` 两刀 exit 1→0、§1 已含该名）。
- `E-V42-4` → **已改 `[T]`**：问题在**命名**不在判据——`-run 'TestBlendOOS'` 是组前缀，`go test -list '.*'` 列出的真实用例里没有 `TestBlendOOS` 这个函数（实为 `TestBlendOOSGain` 等 6 条），而门禁本身由 `TestEnablementRejectsNoGain` 钉。按实名把 §1 / §3 / 测试三方对齐后三条齐（两条命令实跑 `ok`、`mutation.log` M4 exit 1→0）。**没有为此新写测试函数。**
- `E-V43-1` → **已改 `[T]`**：B4 已落地（`496b102`，contracts `v0.19.0`），① 命令实跑 PASS、③ 测试名已补进 §1 `I-V43.P5`，② 破坏验证两刀已进 `reports/v2/E-V43-1/mutation.log`——M1 `unavailable` 降成 `absent`（含 503 分支返回 nil）⇒ 6 条断言红（`TestOrchestrationEvidencePackReader/503`、`TestLedgerClassOf`、`TestFactorStageSource_EvidenceClasses` 四个子用例）；M2 让缺席证据放行（`checkIdentity` / `checkV1Elements` 不记缺失）⇒ 5 条断言红（`TestStageGate/证据缺失被拒`、`TestV1Gate` 两条、`TestProductionStageSource_*` 两条、`TestChampionHandlers/四类缺席`）；两刀各自 exit 1，逐字节还原（sha256 与 `git hash-object` 与改坏前同值）后 exit 0（core `2a8d26f`）。三条齐，改标 `[T]`。

**降级 ≠ 不需要门禁。** 下面这些条目的语义强度本该由真门禁兜住，现在只有测试或报告：

| E- | 判据 | 为什么该有真门禁 | 现状 |
|---|---|---|---|
| E-V43-1 | 晋级各级门禁报告 | 跨仓晋级闸，报告面缺读面即不可判 | B4 已落地（`496b102`），两刀破坏验证已进 `reports/v2/E-V43-1/mutation.log`（core `2a8d26f`），故已改标 `[T]`。**但它仍然只是测试**：`identity` / `v1_elements` 两类在生产读面上还是 `absent`（登记面缺 `run_spec_hash` / `seed` / 比较窗口；`E-V44-2` / `E-V44-3` 报告不存在），生产通路到不了 `allowed` —— 语义强度要等这些报告产出才算真有门禁 |

> 首轮本表还列过 `E-V42-4` / `E-V05-3` 两条「本该升级成真门禁」。第二轮按实名（`go test -list`）与命令对齐后，二者已是可跑判据并改标 `[T]`，故从本表移出；这条记录保留，避免以后误以为它们一直没问题。`E-V43-1` 第三轮（2026-12-01）补齐两刀破坏验证后同样改标 `[T]`，但它留在本表：改标只说明「判据是测试」，不说明「五要素已有验收证据」（`E-V44-2`/`E-V44-3` 仍不存在）。

## 4. 自检与完整性

### 4.1 计数核对（`python tools/check_design_trace.py` 输出）

| 项 | 期望 | 实测 | 结论 |
|---|---|---|---|
| 高层 `V-xx.Pn` 去重 | 263 | 263 | 通过 |
| 本文 `I-Vxx.Pn` 去重 | 263 | 263 | 通过 |
| 一一对应 | 差集为空 | 空 | 通过 |
| 高层 `E-Vxx-n` 去重 | 158 | 158 | 通过 |
| §3 覆盖的 E | 158 | 158 | 通过 |
| 每条 `I-` 四要素 | 缺 0 | 0 | 通过 |

### 4.2 红线逐条核对

1. **现状列可取证**：表 0-2 的 9 类反例全部改口；所有 `[复用]/[改造]` 均给出实测路径（关键锚点带行号）；`data/internal/{lake,timescale,catalog}`、`pkg/{decision,feature,state,router}`、`analytics/tca.go`、`contracts/domain/intent.go`、`agent/pkg/ai/{mcp,skill,debate,memory}` 全部标 `[新建]` 并给首个切片。
2. **波次成图**：§0.3 的 DAG + §2.1 边表 + §2.2 施工单；7 个审查环逐一给破环边；V1 五要素在 W1~W3，未压到 W5。
3. **验收绑 E**：§3 共 158 行；统计类判据（E-V01-3、E-V05-1/2/3、E-V06-2、E-V08-2/3、E-V09-4、E-V11-1、E-V14-1/2、E-V17-2、E-V22-3/5、E-V24-1~4、E-V25-2、E-V26-1/3、E-V27-2/3、E-V32-1、E-V34-3、E-V37-1~3、E-V38-1、E-V42-1/2/4、E-V44-1/2）均落「报告产物 + 门禁」；前端命令用真实脚本 `npm test`/`npm run test:coverage`，未出现 `test:unit`。
4. **ADR 不打架**：表 0-4 覆盖 ADR-044~049 全部 D 条目，并反向标注落点；表 0-5 覆盖七节重裁；V-13 生命周期改指 `pkg/mining`（ADR-045 D2）；V-17 逐笔分解归 core 账本（ADR-048 D4）；V-23/V-30 的 PIT 执行点归 data（ADR-049 D1）；V-33 裁剪器宿主为 core 进程内（ADR-046 D3）；V-36 ACK 不复用 `broker.order_acks`。
5. **点名的缺失补齐**：V-01 订单 `decision_id`（I-V01.P2 + 校验）、V-02 三条越权路径（I-V02.P5 + 三路径报告）、V-04 mmap（I-V04.P1 的 `reader_mmap.go` 与出口判据）、V-05 24 项矩阵（I-V05.P1 + `coverage-matrix.csv`）、V-09 批量生成（E-V09-4）、V-06 真实数据校准报告（I-V06/E-V06-2）。

### 4.3 已知边界（如实登记，不伪装为通过）

- `e2e/v2` 在 W0 建成前不存在：`[X]` 类验收一律「未覆盖」，建成后按 §0.5 命令执行。
- V-07、V-15、V-43.P3 挂起：对应 E 标「未覆盖」，重开条件见 §0.4 表 0-6。
- V-42 启用、V-43.P2 的「通过」在 V2 参数包不存在时**不可判**，不得写成绿。
- `data:internal/schema/visible_at.go` 的 `visible_at` 对海外 `ingest_time` 只表示「已知边界」，不表示「盘前可见」（ADR-049 D5）。
