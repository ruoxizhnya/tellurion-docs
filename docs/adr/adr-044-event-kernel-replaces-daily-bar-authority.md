# ADR-044 · 事件内核选型：替换日频 bar 引擎的权威地位（分阶段 parity，不并行两套权威）

- **Status**: **Accepted**（2026-12-01；主任指令「V2.0 设计链六条关键决策立 ADR，按 vision 优先裁决，状态 Accepted」，本记录按该授权落裁）
- **Date**: 2026-12-01
- **Deciders**: 主任（裁决口径与验收标准）；执行侧研究（代码取证与迁移拆单）
- **Related**: V-12 / V-18 / V-22 / V-44；`docs/design/v2-0-vision-register.md` §V-12、§V-44；`docs/design/v2-0-high-level-design.md` §0.6（V-03/V-04 恢复 vision）、§V-12；ADR-039（指标权威：core 运行时权威）；ADR-031（内核可插拔）；`tellurion:pkg/kernel`、`tellurion:pkg/backtest/engine_daily.go`
- **Supersedes**: n/a。本条不推翻 ADR-031：ADR-031 的「可插拔」指**模块装配**（`pkg/kernel` 的 `Module`/`BootOrder`），本条裁决的是**回测权威引擎**的形态，两者不是同一层。

---

## 1. 背景与问题

V-12 要求「严格单调逻辑时钟驱动 `MarketEvent → SignalEvent → OrderEvent → FillEvent` 事件队列；内嵌组合状态机；逐时间步模拟制度约束；产出权威指标」，V-44 又把「强类型 `MarketBar` 事件驱动引擎」列为 V1 五要素之一。设计链在 V-12 的实现层给了事件队列、状态机、撮合与对账六个设计点，但**没有裁决它与现有日频 bar 引擎的关系**——是替换、包装，还是并行第二套。

这个裁决不决，下游三条判据都无法成立：V-12 的「权威指标唯一来源」、V-22 的「制度对拍」、V-44 的「V1 身份可复现」，都会因为存在两个可出数的引擎而变成「各自有证据、合起来没有唯一权威」。

## 2. 事实与取证（2026-12-01 实测）

| 事实 | 证据 |
|---|---|
| 现有回测是**日频 bar 循环**，不是事件队列 | `tellurion:pkg/backtest/engine.go:1271-1426`（`for i, date := range tradingDays` → 取数 → 执行）；`pkg/backtest/engine_daily.go:78`（`fetchMarketDataForDay`）、`:366`（`processSignalsAndExecuteTrades`） |
| 全仓**没有** `MarketEvent` / `SignalEvent` / `OrderEvent` / `FillEvent` 类型 | 四段审查报告一致实测 0 命中；`tellurion-contracts/domain` 无事件类型 |
| `pkg/kernel` **存在**，但它是模块装配层（`Module` 生命周期 + `BootOrder`），不是回测事件循环 | `tellurion:pkg/kernel/interfaces.go:47-119`、`kernel.go:97`（`NewKernel` 注入 Clock/Bus/Store） |
| 设计里的 `pkg/strategy/kernel` **不存在**，与既有 `pkg/kernel` 重名且职责重叠 | 实现设计 V-03 落点；`pkg/kernel` 已占用该名字 |
| `pkg/msgbus` 有服务级业务 topic（`data.bar` / `exec.order_intent` / `exec.fill` 等），但**不是**回测逻辑时钟 | `tellurion:pkg/msgbus/topics.go:94-163`；回测引擎不订阅这些 topic |
| 现有引擎已具备 T+1、印花税分段、板块涨跌幅、整手、参与率截断、平方根冲击 | `pkg/backtest/tracker`、`pkg/settlement`、`pkg/backtest/pricelimit.go`、`pkg/marketimpact`（V-22 报告逐项取证） |
| 现有引擎的取数阶段是并发的 | `tellurion:pkg/backtest/engine_daily.go:113-156`（`stockWg` / `go func`）；这是「逐位一致」的真实风险源 |

**结论**：今天不是「已有事件循环、只需补强」，而是「要换内核」。把差异写成补丁会让 W2 同时存在日频循环与事件队列两条出数路径。

## 3. 候选与判定

| 候选 | 做法 | 与 vision 的关系 | 判定 |
|---|---|---|---|
| **A · 替换（replace）** | 事件内核成为 core 的**权威回测引擎**；旧日频循环在过渡期降为只读对照/海选，不再发布权威指标 | V-12「权威指标唯一来源」、V-44「V1 五要素之③」直接成立；V-22 的制度对拍有唯一被测对象 | **采纳**（分阶段 parity，见 §4-D5） |
| B · 包装（wrap） | 把日频 bar 包成事件，保留旧引擎语义 | 只能模拟日频；V-12 要求「日频/分钟/逐笔适配」，包装无法到达分钟/逐笔；「事件序严格单调」变成一层壳 | 否决（§5.1） |
| C · 并行（parallel） | 事件内核与日频引擎同时作为权威，按场景选一个出数 | 直接违反「权威指标唯一」；两套证据、两套对拍、两套 V1 身份；V-44 无法判定哪个是 V1 | 否决（§5.2） |

## 4. 决策

**D1 · 以事件内核替换日频 bar 引擎的权威地位。**

事件内核是 core 回测的**唯一权威引擎**：V-12/V-22/V-36 等依赖回测结果的指标、账本与证据，只能由事件内核产出。旧日频引擎在过渡期可以继续运行，但它的产物只能标注为 `reference` / `screening`，不得进入 `quant.run_provenance` 的权威指标字段，也不得作为 V1 验收证据。

**D2 · 一套事件词汇，一个市场数据契约。**

- 事件类型统一为一套（`MarketEvent` / `SignalEvent` / `OrderEvent` / `FillEvent`），放在跨仓纯形状层（`contracts/domain` 或 `contracts/engine`，以实现拆单落点为准），**禁止**同时保留 `MarketEvent` 与 `StandardMarketEvent` 两个名字（V-18 的 D-05 双命名）。
- 市场数据静态契约统一为 V-28 的 `MarketBar`；事件内核只消费 `MarketBar`，不直接消费 `domain.OHLCV`。
- `pkg/kernel` 继续只做模块装配；**不新建** `pkg/strategy/kernel`。事件内核使用独立包名（如 `pkg/event` + `pkg/backtest/event`），与装配内核在命名和职责上分开。

**D3 · 确定性是一等设计点，不是测试补丁。**

事件内核必须把以下四件事写进实现，而不是只写在验收里：

1. 逻辑时钟严格单调；同一时间戳按预定义优先级排序（事件类型 + 序号，不依赖 map 迭代）。
2. 并发取数不得决定事件归并序：取数可以并发，但进入事件队列前必须按稳定键（日期、标的、事件序号）归并排序。
3. 浮点累加序固定（同一账本字段的累加顺序写入契约，不允许由 goroutine 完成序决定）。
4. 账本守恒（现金 + 持仓市值 + 费用/税 = 权益）逐日校验，不守恒即阻断结果发布。

**D4 · 替换的是权威，不是一次性删除。**

过渡期允许旧引擎存在，但必须满足三条：

- 旧引擎的输出带 `engine=legacy_daily` 标记，只用于对照/海选，不进入权威指标。
- 事件内核带 `engine=event_kernel` 标记，只有它的 run 可以作为 V1 证据。
- 同一 run 不得混用两个引擎的指标（混用即视为证据无效）。

**D5 · 分阶段 parity 门禁（替换的施工顺序）。**

| 阶段 | 内容 | 出口判据 |
|---|---|---|
| K1 事件内核骨架 | 事件类型、逻辑时钟、组合状态机、日频适配器；`pkg/state` / `pkg/feature` 最小切片 | 同一冻结输入的两次 run 逐位一致；事件序可重放 |
| K2 制度对拍 | 涨跌停/停牌/T+1/tick/费用/参与率逐条对拍 | 规则对拍表逐条通过；差异可归因到成本、约束或时点 |
| K3 权威切换 | 事件内核发布权威指标；旧引擎降为 `reference` | 同一输入的权威指标只来自事件内核；旧引擎不再出现在权威字段 |
| K4 旧引擎退役 | 删除旧引擎的权威路径与相关证据入口 | 旧引擎删除后 `go build ./...` 与既有单测全绿；无生产引用 |

**D6 · 回退规则。**

parity 未通过时，权威地位回退到旧引擎（`engine=legacy_daily` 重新成为权威），事件内核继续修；**不允许**用「并行两套权威」作为回退形态。

**D7 · 性能与范围边界。**

V1 先做日频股票的完整闭环；分钟/逐笔适配是事件内核的能力边界，但**不要求** V1 一次接完，也不引入盘中实时交易循环（沿用 v2.0 non-goal）。

## 5. 被否决的方案与理由

### 5.1 否决「包装」

- **能力上限**：包装只能在日频 bar 上模拟事件，V-12 明确要求「日频/分钟/逐笔适配」；分钟/逐笔的事件序、部分成交与盘口约束无法由日频循环派生。
- **语义欺骗**：包装后仍叫「事件驱动」，但事件序由日频循环批量生成，V-12 判据①「严格单调且可重放」无法证明。
- **证据分裂**：包装层与旧引擎共享状态机，出问题时无法判断是事件语义错还是旧引擎错，V-22 的对拍失去定位能力。

### 5.2 否决「并行」

- **权威不唯一**：两套引擎都能出「权威指标」，V-12 的「唯一来源」与 V-44 的「V1 身份可复现」同时失效。
- **证据成本翻倍**：两套制度对拍、两套账本守恒、两套差异归因；审计无法判断哪套是基线。
- **与 v2.0 目标冲突**：目标要求「core 事件精验与权威指标」，不是「core 维护两套精验」。

### 5.3 否决「只保留日频引擎」

- V-44 把「强类型 MarketBar 事件驱动引擎」列为 V1 五要素之一；不建事件内核即 V1 不成立。

## 6. 后果与验收

- **解锁的**：V-12 的权威指标、V-18 的事件契约、V-22 的制度对拍、V-44 的 V1 身份都可以指向唯一引擎。
- **代价**：`pkg/state`、`pkg/feature`、事件类型与 `MarketBar` 需要独立切片与出口判据；旧引擎在过渡期仍需维护，但只作为 `reference`。
- **验收（可证伪）**：
  1. 同一 `dataset_snapshot_hash` + `run_spec_hash` + `seed` 的两次事件内核 run 逐位一致；把归并序改成 map 迭代 ⇒ 用例红。
  2. 规则对拍表逐条通过；摘掉一条制度规则 ⇒ 对应用例红。
  3. 权威指标字段只出现 `engine=event_kernel`；构造一个 `engine=legacy_daily` 的权威 run ⇒ 校验红。
- **不做**：本条不施工、不改设计文档；事件内核的包路径、字段与任务单由后续实现设计与工单承接。

## 7. 与既有决策的关系

- **ADR-031**：继续有效。`pkg/kernel` 的模块装配与 BootOrder 不变；本条只替换回测权威引擎。
- **ADR-039**：继续有效。无论哪个引擎出数，指标公式的权威仍在 core `pkg/backtest/metrics`；本条只决定「谁产生权威指标输入」。
- **ADR-037 / ADR-038**：因子按需求值与派生表归属不变；事件内核消费同一套因子求值结果。
- **V-18 / V-22**：本条为它们提供唯一被测引擎；V-18 的事件命名统一与 V-22 的 T+1 落点（tracker，不是 settlement/portfolio）在各自设计中落地。

## 8. References

- vision：`docs/design/v2-0-vision-register.md` §V-12（L254-263）、§V-44（L673-684）
- 高层：`docs/design/v2-0-high-level-design.md` §0.6（L76-95）、§V-12（L311-328）
- 代码：`tellurion:pkg/kernel/interfaces.go:47-119`、`pkg/kernel/kernel.go:97`、`pkg/backtest/engine.go:1271-1426`、`pkg/backtest/engine_daily.go:78,113-156,366`、`pkg/backtest/tracker/tracker.go:268-283`、`pkg/msgbus/topics.go:94-163`
- 审查：`tellurion/reports/v2-0-design-audit-V12-V22-2026-12-01.md` §2.1（V-12 A1/A2）、`v2-0-design-chain-master-verdict-2026-12-01.md` §5.5 A-06 / P0-3
