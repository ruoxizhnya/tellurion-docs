# ADR-048 · 指标权威与 TCA 回写边界（ADR-039 补充）

- **Status**: **Accepted**（2026-12-01；主任指令「V2.0 设计链六条关键决策立 ADR，按 vision 优先裁决，状态 Accepted」，本记录按该授权落裁）
- **Date**: 2026-12-01
- **Deciders**: 主任（裁决口径与验收标准）；执行侧研究（代码取证与迁移拆单）
- **Related**: V-12 / V-17 / V-36 / V-37；`docs/design/v2-0-vision-register.md` §V-12、§V-17、§V-36、§V-37；`v2-0-implementation-design.md` V-12.P5 / V-17.P3 / V-37.P1；ADR-039（指标权威与双实现）、analytics ADR-0005（独立只读参考实现）、ADR-036（analytics 只写 `analysis.*`）；`tellurion:pkg/backtest/metrics`、`tellurion-analytics:internal/analysis`
- **Supersedes**: n/a。本条是 ADR-039 的**补充**：不改变「core 权威、analytics 参考」的主裁决，只把「净值/回撤/Sharpe 的唯一定义落点」与「TCA 回写边界」写到可施工。

---

## 1. 背景与问题

ADR-039 已裁决「core `pkg/backtest/metrics` 是运行时权威，analytics 是只读参考」，并设了漂移阈值与 T3 冻结解冻条件。但设计链仍留三个未决口：

1. **净值/回撤/Sharpe 的唯一定义落点**没有指名到函数与输入源：V-12 的实现设计点 P5 要求「指标口径版本化」；V-36 的熔断要净值和回撤；如果熔断在 risk 里再算一遍，就会出现第二个回撤公式。
2. **TCA 回写**：V-37 的实现设计点 P1 让 analytics 产出 `tca.go` 与校准建议，V-17 的实现设计点 P3 又要求成交账本有 `arrival_price` 与滑点分解；同一份 `tca.go` 被两节同时拥有，且「回写」是否允许没有裁决。
3. **arrival price 的 owner**：broker/contracts 今天没有 `arrival_price` 字段（grep 0 命中）；没有它，TCA 的 arrival/impact/timing/fee 分解无法是权威账本的一部分。

## 2. 事实与取证（2026-12-01 实测）

| 事实 | 证据 |
|---|---|
| core 的权威指标函数集中在 `pkg/backtest/metrics` | `tellurion:pkg/backtest/metrics/performance.go:15`（`CalculateMetrics`）、`:119`（`CalculateMaxDrawdown`）、`:163`（`CalculateSharpeRatio`）、`:479`（`GenerateBacktestResult`） |
| 净值/权益的唯一产生点是 tracker 的组合状态机 | `tellurion:pkg/backtest/tracker/tracker.go:268-283`（`GetPortfolioValue`）、`:1002`（权益曲线 append）、`:1045-1051`（`GetEquityCurve`） |
| analytics 有同名指标实现，且被 ADR-039 限定为只读参考 | `tellurion-analytics:internal/analysis/metrics.go`；ADR-039 D1/D2/D3 |
| analytics 只写 `analysis.*`，core 对 analytics 零调用 | ADR-039 B1/B2；`tellurion-analytics:internal/analysis/g2_schema_write_guard_test.go:18-28` |
| 现有契约没有 `arrival_price` / 滑点分解字段 | `tellurion-contracts` grep `ArrivalPrice|arrival_price` 0 命中；`tellurion-broker` grep `arrival` 0 命中 |
| 设计让 analytics 的 `tca.go` 同时承接 V-17（账本）与 V-37（报告） | `v2-0-implementation-design.md` V-17.P3 / V-37.P1；审查 D-03 |
| 指标口径变更受 ADR-039 T3 约束：必须同时写「谁权威、另一侧如何跟随」 | ADR-039 D4-T3、D5 |

## 3. 候选与判定

| 候选 | 做法 | 判定 |
|---|---|---|
| A · core 唯一定义 + 权益单源 + TCA 分账本/报告 | 指标函数、权益输入、TCA 账本字段都在 core；analytics 只做报告与建议 | **采纳** |
| B · analytics 成为权威 | 迁移运行时指标到 analytics | 否决（ADR-039 已裁；且 core→analytics 零调用） |
| C · 两套定义 + 漂移容忍 | 各自计算，靠阈值报警 | 否决（阈值只能发现漂移，不能决定谁对；V-36 会出现两个回撤） |
| D · 允许 TCA 直接回写 core 成本参数 | analytics 写 core 表/配置 | 否决（违反 ADR-039 B1 与 ADR-036 写面隔离） |

## 4. 决策

### D1 · 净值 / 回撤 / Sharpe 的唯一定义落点 = core `pkg/backtest/metrics`

- 运行时权威公式就是 `CalculateMetrics` / `CalculateMaxDrawdown` / `CalculateSharpeRatio`（或它们重构后的同名纯函数），其他任何包不得复制公式。
- analytics 的同名实现是**参考实现**，只用于报告/导出与漂移检测；不一致时以 core 为准（ADR-039 B3）。
- 任何新增指标（Sortino/Calmar/换手/暴露等）先落 core `metrics`，再由 analytics 决定是否做参考实现；不得反向。

### D2 · 权益曲线单源：tracker 的状态机产出，metrics 消费，熔断复用

- 权益/净值曲线只能由核心组合状态机产出（`tracker.GetPortfolioValue` / 事件内核的同一职责），`metrics` 只消费该曲线，不自行重建持仓或现金流。
- V-36 的熔断若需要回撤，必须复用**同一个纯函数**（`CalculateMaxDrawdown` 或其重构后的单一实现），不得在 `pkg/risk` 里写第二套回撤/净值公式。
- 若 `pkg/risk → pkg/backtest/metrics` 的依赖方向不可接受，允许把纯指标函数抽到 core 的中性子包（如 `pkg/metrics`），但**函数体只能有一份**；抽取不得改变公式与 golden 值。

### D3 · 指标口径版本化（承接 V-12 实现设计 P5 与 ADR-039 T3）

- 每个权威指标带 `metric_caliber_id`（公式版本）；`metric_caliber_id` 进入 run provenance 与报告头。
- 公式变更 = 新 `metric_caliber_id`；历史 run 保留旧 id，跨版本比较必须显式标注「不可直接比较」。
- 改公式必须同时满足 ADR-039 T3：同一笔变更里写清「谁权威、另一侧如何跟随、漂移 golden 如何更新」；只改实现不改裁决 = 违反 ADR-039。
- 禁止用「浮点误差」解释口径差异；差异超过 ADR-039 T2 阈值即按漂移处理。

### D4 · TCA 边界：账本分解在 core，聚合报告在 analytics，回写走审批版本

- **逐笔分解**（arrival / impact / timing / fee）属于**权威执行账本**：字段与唯一分解契约由 core（订单/成交账本）持有；`tca.go` 中写账本字段的实现归 core。
- **聚合与报告**（按策略/标的/时段的 TCA 报表、归因图）归 analytics；`tca.go` 中做聚合与渲染的实现归 analytics。两边不得共用同一个文件/函数作为「既是账本又是报告」。
- analytics 可以产出**校准建议**，但不得直接写 core 的成本参数、配置或表。回写的合法路径是：建议 → **版本化成本假设包** → 按既有治理路径审批 → 进入 `run_spec`/provenance → core 读取。未审批的包不得影响任何 run。
- 回写必须可归因：成本假设包带版本、审批人、影响评估与回滚点；「改完参数再跑一遍看起来更好」不构成审批。

### D5 · arrival price 是账本必填，缺失即「未覆盖」

- `arrival_price` 在决策时点捕获，属于订单/成交账本；broker/contracts 需要补该字段（形状由 core 账本定义，broker 只回传）。
- 缺失 arrival price 时，TCA 分解记为「未覆盖」，**不得填 0**、不得用收盘价替代后宣称已覆盖。
- arrival price 的 PIT 语义与 ADR-049 一致：只能用决策时点可见的价格。

### D6 · 熔断与归因不得另立指标口径

- V-36 的净值/回撤、V-37 的归因指标，引用 D1 的定义；如果分析需要新指标，先在 core 定义，再由 analytics 参考。
- 任何「为了熔断方便」在 risk 内重算净值的实现，视为 D2 的破坏。

## 5. 被否决的方案与理由

### 5.1 否决「analytics 成为权威」

- ADR-039 已裁：analytics 只覆盖子集，切换会让回测口径不可逆变化；core 对 analytics 零调用是既有红线。
- 运行时承重路径（每次 run）依赖一个只读参考面，会把可用性与口径风险同时放大。

### 5.2 否决「两套定义 + 漂移容忍」

- 阈值只能回答「有没有漂移」，不能回答「哪个对」；V-36 的熔断会在两套回撤之间摇摆。
- 与 ADR-039 B3「以 core 为准」冲突；容忍等于默认允许第二套公式长期存在。

### 5.3 否决「TCA 直接回写」

- 违反 ADR-039 B1（analytics 只写 `analysis.*`）与 ADR-036 的写面隔离。
- 成本参数影响所有后续 run；无审批、无版本、无影响评估的回写不可审计，也无法回滚。

### 5.4 否决「把 `tca.go` 整体放 analytics 或整体放 core」

- 整体放 analytics：账本字段（arrival/impact）变成分析侧产物，权威执行账本不完整，V-17 的「成交账本」判据失效。
- 整体放 core：报表聚合与渲染进入运行时承重路径，违反 analytics 的报告定位，也让 core 背 UI/导出职责。

## 6. 后果与验收

- **解锁的**：V-12 实现设计 P5 的口径版本化有落点；V-36 的熔断有唯一净值/回撤；V-17 实现设计 P3 与 V-37 实现设计 P1 的 `tca.go` 双归属被拆开；arrival price 的 owner 明确。
- **代价**：core 账本需补 `arrival_price` 与分解字段；`metrics` 可能需抽取中性子包以避免依赖环；成本假设回写要经过治理路径，TCA 建议不能即时生效。
- **验收（可证伪）**：
  1. golden fixture：core 的净值/回撤/Sharpe 与固定期望逐位一致；改公式不改 `metric_caliber_id` ⇒ 用例红。
  2. 同一权益曲线，熔断回撤 = `CalculateMaxDrawdown` 结果；在 risk 内另写一套 ⇒ 用例红。
  3. 未审批的成本假设包不得进入 run_spec；构造直接写 core 参数的路径 ⇒ 护栏红。
  4. 缺 `arrival_price` 的成交，TCA 报告状态为「未覆盖」；填 0 被拒。
- **不做**：本条不施工、不改设计文档；字段、重构与工单由后续实现设计承接。

## 7. 与既有决策的关系

- **ADR-039**：继续有效；本条补充落点、权益单源、口径版本与 TCA 边界，不改变「core 权威、analytics 参考」。
- **analytics ADR-0005**：独立只读参考实现继续有效；本条只把账本分解与报告聚合分开。
- **ADR-036**：analytics 只写 `analysis.*` 不变；TCA 回写必须走审批包，不直接写 core。
- **ADR-047**：存储形态不影响指标公式；hypertable 迁移后 golden 值不变。

## 8. References

- vision：`docs/design/v2-0-vision-register.md` §V-12（L254-263）、§V-17（L325-334）、§V-36（L566-577）、§V-37（L579-591）
- 高层：`docs/design/v2-0-high-level-design.md` §V-17（L406-420）、§V-36（L767-780）、§V-37（L786-800）；`docs/design/v2-0-implementation-design.md` V-12.P5 / V-17.P3 / V-37.P1
- 代码：`tellurion:pkg/backtest/metrics/performance.go:15,119,163,479`、`pkg/backtest/tracker/tracker.go:268-283,1002,1045-1051`、`tellurion-analytics:internal/analysis/metrics.go`
- 既有决策：`adr-039-metric-authority-and-dual-implementation.md:26-57`、`tellurion-analytics:docs/adr/0005-独立只读参考实现-core不迁移.md`、`adr-036-service-topology-and-readiness-gate.md`
- 审查：`tellurion/reports/v2-0-design-audit-V12-V22-2026-12-01.md` §2.1（V-12.P5）、`v2-0-solidity-review-v34-v44-2026-12-01.md` §V-36/§V-37、`v2-0-design-chain-master-verdict-2026-12-01.md` §5.5 A-02 / P0-7
