---
status: evergreen
type: design
last-verified: 2026-12-07
verified-by: "M1 已施工完成（带边界），实现偏差见 docs/reviews/2026-12-07/v3-m1-result.md §6；字段契约以 contracts v0.26.1 实现为准"
---

# Tellurion V3.0 M1 实现设计：策略聚合、确定性组合与订单意图身份链

> **本文是设计，不是施工台账。** 施工单在 core `docs/TASKS.md`；本文只定义字段、身份、canonical、fail-closed 与验收。
> **已施工完成（带边界）**：2026-12-07 用户授权 M1 施工并同日收口；`status: evergreen` 表示已按施工结果回写，字段契约以 contracts `v0.26.1` 实现为准。
> **M2–M4 仍未授权**：本文不为 `EvidenceBundle`、`ForwardPaper`、双跑、退役、路由/蒸馏/GBDT 写任何字段。
> **不新建仓、不新建库、不建第二本账、不复制服务仓契约正文**；跨仓引用一律完整 GitHub URL。
> **施工结果与偏差**：[`v3-m1-result.md` §6](../reviews/2026-12-07/v3-m1-result.md)（10 条偏差）、§5（未做/未验证）。本文正文保留施工期写法，偏差不在正文改写，只在报告登记。

## 0 状态与授权

| 项 | 状态（2026-12-07） |
|---|---|
| 用户授权 | **已授权 M1 施工**（本仓看板 §5 变更记录：「M1 启动（用户授权）」） |
| 本文状态 | `evergreen`（已施工完成，带边界）；字段契约在 contracts `v0.26.0` 冻结，`v0.26.1` 补两项输入身份 |
| M1 出口 | 以 [V2-V3 全盘计划 §5.3](../V3-HANDOFF/01-V2-V3-全盘计划.md) 五条为准，不以「代码写完」为准 |
| M2 / M3 / M4 | **未授权**：不得写 `EvidenceBundle` 聚合写账、`ForwardPaper` 控制面、双跑切换、晋级阶梯、模型路由 |
| 真钱 / XTP | **未授权**（ADR-044 K2–K4 与真钱解冻都不在本文范围） |

**授权不改变的事实**：本文只能证明「设计可施工」，不能证明「已实现」。任何一条验收未跑，就按 [约束验收与验证口径 §7](../V3-HANDOFF/05-约束验收与验证口径.md) 写「未跑」，不得写「通过」。

## 1 范围

### 1.1 M1 五类工作（与 `01` §5.2 逐条对应）

1. **`StrategyDefinition` 聚合**：引用既有 artifact/version 与各 policy；独立 `definition_hash`；**不改义** `asset.Definition`。
2. **`PortfolioPolicy`**：确定性目标权重规则、现金、集中度、波动目标、换手/成本、缓冲带、确定性兜底。**相关性约束 M1 不实现（`uncovered`）**。
3. **三跳链**：`TargetPortfolio` → `RebalanceDecision` → `OrderIntent`，每跳有身份与失败原因；复用 core `pkg/decision` 账本与 `risk.OrderIntent`。
4. **Batch/Event 共享同一 `StrategyDefinition` 版本**：装配层绑定 + 进程内双入口；差异按四类归因。
5. **风控顺序**：组合构建不绕过风控；`GateOrderSteps()` 顺序**不动**，风控保留最终否决/收紧。

### 1.2 明确不做

- 学习型 / 可微 / 在线优化型组合；任何参数搜索、超参优化、自动晋级、自动放量。
- `ForwardPaper`、双跑切换、退役状态机、`EvidenceBundle` 物化、晋级阶梯（M2/M3）。
- 事件内核 K2–K4（撮合、组合状态机、真栈 Event 权威）；`event_kernel` 的注册与实现**不在本文范围**。
- 相关性/协方差约束、风险模型估计、因子生命周期（后者归 core `pkg/mining`）。
- 真钱、XTP、broker 通道改造、V2 台账数字刷新。
- 新建数据库/新表承载决策账（决策仍走 `pkg/decision` 既有账本）。

### 1.3 复用而不新建（已核对的既有落点）

| 能力 | 既有落点（不复写实现） | 本文如何用 |
|---|---|---|
| 日内换手预算/账 | core [`pkg/turnover/ledger.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/turnover/ledger.go) | `PortfolioPolicy.max_turnover` 的**估计**在构建期算，**执行期**仍由该账与风控闸门裁决；构建不得代替风控 |
| 费用口径 | contracts [`fees/ashare.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/fees/ashare.go) + core [`pkg/execution/cost.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/execution/cost.go) | `cost_aware` 的确定性惩罚项只调用既有费用函数，不自造费率 |
| 冲击/容量 | core [`pkg/marketimpact/market_impact.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/marketimpact/market_impact.go) | 作为 `cost_aware` 的可选分量；不可用时**不假装为 0**（见 §4） |
| 闸门顺序 | core [`pkg/risk/gate_order.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/gate_order.go)（`GateOrderSteps()` / `GateOrderVersion`）与 [`pkg/risk/order_chain.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/order_chain.go) | **唯一顺序源**，M1 只读不改；风控回写复用 `OrderChainDecision` 的 Gate/Reason |
| 决策账本 | core [`pkg/decision/model.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/decision/model.go)（`NewDecisionID`）、[`pkg/decision/ledger.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/decision/ledger.go) | `RebalanceDecision.decision_id` 复用 16 字节随机 → 32 位小写 hex；决策记录追加到既有账本 |
| 目标权重载体 | contracts [`domain/intent.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/domain/intent.go)（`TargetHolding` / `IntentEnvelope`） | `TargetPortfolio` = `[]domain.TargetHolding` + 组合身份，不新增平行权重类型 |
| 单标的 sizing | core [`pkg/backtest/engine.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/engine.go)（`applyTargetWeightSizing`） | **现状只有单标的**；M1 的组合级 policy 是新增层，不改该函数语义 |

> 任务清单曾写「费用 `pkg/fees`」。实测 `tellurion/pkg/fees` **不存在**，费用真相在上表两处；本文按实测写，不按名字写。

## 2 三形状字段级契约

### 2.0 位置与引用形状

- 包：`contracts/strategy`（`StrategyDefinition`、`SignalRef`、`PolicyRef`）、`contracts/portfolio`（`PortfolioPolicy`、`RebalanceDecision` + 腿/原因/拒绝/四词表），与 `research/` 同级，只放纯形状 + `Validate`，不引业务依赖、不持状态。
  - **`PolicyRef` 归位说明（与初稿的偏差，2026-12-07 施工回写）**：初稿把 `PolicyRef` 放在 `portfolio/`；实现时按「唯一使用方归位」放进 `strategy/`（当前只有 `StrategyDefinition.portfolio_ref` 用它）。语义无差（同为三元组形状），但**这是一次显式的跨包归位**：若 M2 的 `EvidenceBundle` 或 orchestration 需要独立引用 policy，`PolicyRef` 应搬去 `portfolio/`，届时按「加类型 + 旧类型保留为别名」处理，不做破坏性移动。
- 引用形状**复用 M0，不复制**：`research.ProtocolRef`、`research.SpecRef` 见 [contracts `research/refs.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/research/refs.go)；形状与校验口径见 [M0 实现设计 §2.5](v3-0-m0-implementation-design.md)。
- 新增 `PolicyRef{policy_id, version, content_hash}`：与 `SpecRef` 同构（三元组，缺一即拒），单独成类型是为了 domain tag 与错误码能区分「引用的是 policy 而非 spec」。
- 字段契约**逐字钉死**：实现不得增删字段；确需新字段 ⇒ 升 `version` 到 `v2` 并作废本文对应表。

### 2.1 `StrategyDefinition`（`contracts/strategy`）

| 字段（JSON 名） | Go 类型 | 必填 | 取值域 / 语义 |
|---|---|---|---|
| `strategy_id` | `string` | 是 | 稳定 ID，非空 |
| `version` | `string` | 是 | `"v1"`（M1 唯一值；其它版本拒） |
| `protocol_ref` | `research.ProtocolRef` | 是 | 复用 M0 形状（`protocol_id`/`version`/`content_hash`），三元组缺一即拒 |
| `universe_ref` | `research.SpecRef` | 是 | 复用 M0 形状（`id`/`version`/`content_hash`） |
| `label_ref` | `research.SpecRef` | 是 | 复用 M0 形状 |
| `signal_refs` | `[]SignalRef{factor_id, version}` | 是（≥1） | 按 `factor_id` 升序去重后入 canonical；重复 `factor_id` 不同 `version` 即拒（不做「最新版本」解析） |
| `portfolio_ref` | `PolicyRef{policy_id, version, content_hash}` | 是 | 三元组，缺一即拒 |
| `risk_policy_ref` | `*string` | 否 | `nil` = 未绑定风控规则（canonical 写 `null`）；非 nil 时不得为空串 |
| `execution_ref` | `string` | 是 | 如 `next_open`；取值必须落在既有成交时点词表内（不新增 `close` 等未登记值） |
| `cost_model_ref` | `string` | 是 | 版本化外部引用（带命名空间/版本，owner 校验可解析性，不按对象读回） |
| `code_artifact_hash` | `string` | 否 | 空串 = builtin 无独立字节码；非空必须 64 位小写 hex |
| `version_hash` | `string` | 是 | strategy 资产 `version_hash`（64 位小写 hex）；builtin 由 `git:<commit>` / `exe-sha256:<sha>` 派生，不填假值 |
| `config_hash` | `string` | 是 | 参数包 hash（64 位小写 hex） |
| `definition_hash` | `string` | 是（派生） | 本聚合身份；**不入自身 canonical** |

- 域标签：`tellurion.strategy.definition/v1`。
- `version_hash` 的来源是既有事实，非本文新造：[strategy `internal/asset/hash.go`](https://github.com/ruoxizhnya/tellurion-strategy/blob/main/internal/asset/hash.go) 的域标签 `tellurion.strategy_version_hash.v1` 与 [core `pkg/backtest/strategy_source_identity.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/strategy_source_identity.go)（`git:` / `exe-sha256:`）同源。**本文不改该编码，只引用。**
- 空 `version_hash` 即拒：`ad2fc53`（2026-12-01）之前 builtin 身份为空的历史事实不构成放行理由。

### 2.2 `PortfolioPolicy`（`contracts/portfolio`）

| 字段（JSON 名） | Go 类型 | 必填 | 取值域 / 语义 |
|---|---|---|---|
| `policy_id` | `string` | 是 | 非空稳定 ID |
| `version` | `string` | 是 | `"v1"` |
| `weight_rule` | enum | 是 | `equal` / `score_proportional` / `risk_budget` |
| `score_transform` | enum | 是 | `none` / `rank` / `zscore`；`weight_rule=equal` 时**必须**为 `none`，否则拒 |
| `max_positions` | `int` | 否 | `0` = 不限；`>0` 时取分数最高的前 N（按确定性排序） |
| `min_cash_ratio` | `float` | 是 | `[0,1]` |
| `max_single_weight` | `float` | 是 | `(0,1]` |
| `top_n` + `max_top_n_weight` | `int` + `float` | 否 | 集中度：前 N 权重和上限；`0` = 不限。两者同为 `0` 表示不设；`top_n>0` 时 `max_top_n_weight ∈ (0,1]`，`top_n<0` 或单边为 0 即拒 |
| `sector_cap` | `*float64` | 否 | 单一板块总权重上限；`nil` = 不限（板块映射由调用方输入，本策略**不读库**）；非 nil 时 `∈ (0,1]` |
| `vol_target` | `*float64` | 否 | 年化波动目标；`nil` = 不设；非 nil 时 `>0`，缩放为确定性线性缩放（无随机、无迭代拟合） |
| `buffer_band` | `float` | 是 | `≥0`；`\|Δw\| < band` 不调仓（`Δw` = 目标 − 当前） |
| `max_turnover` | `float` | 是 | `(0,1]`；单次调仓名义额 / 总资产上限 |
| `cost_aware` | `bool` | 是 | `true` 时构建需把预期成本计入排序（确定性惩罚项，不加随机） |
| `fallback` | enum | 是 | `hold_cash` / `hold_current` / `equal_weight`（约束不可行时的确定性兜底） |
| `content_hash` | `string` | 是（派生） | 不入自身 canonical |

- 域标签：`tellurion.portfolio.policy/v1`。
- **相关性约束：`uncovered`。** 本文不实现相关性/协方差约束，也不把「没做」写成「已覆盖」。按 [口径 §3](../V3-HANDOFF/05-约束验收与验证口径.md)，该状态只能写 `uncovered`，不得计入分母冒充通过。目标架构 §2.5 里 `PortfolioPolicy` 的「相关性」一项在 M1 保持未实现。
- 排序的确定性来源必须显式：`score_proportional` 的分数向量由调用方给定（信号模型产出），策略只做变换与归一；**任何 map 遍历都不得参与排序**（见 §10）。

### 2.3 `RebalanceDecision`（`contracts/portfolio`）

| 字段（JSON 名） | Go 类型 | 必填 | 语义 |
|---|---|---|---|
| `decision_id` | `string` | 是 | 32 位小写 hex，**内容派生**：`canonical.Hash("tellurion.portfolio.decision_id/v1", {run_id, definition_hash, policy_hash, dataset_snapshot_hash, info_set_hash, as_of, from_portfolio_hash, target_portfolio_hash})` 的前 32 字符（共 8 项，含两项输入身份）。**不用随机数**（`pkg/decision.NewDecisionID` 的随机口径不适用于本对象）：M1 出口 #1 要求「可重放」，随机 ID 会让同一次决策在重放时换身份，幂等也随之失效。**为什么把两项输入身份也纳入**：同 run / 同 definition / 同 policy / 同 as_of / 同组合身份但**数据快照不同**，是两条不同的决策；不纳入会让幂等键吞掉后一条（T4 实测修正） |
| `run_id` | `string` | 是 | 归属 run |
| `definition_hash` | `string` | 是 | 64 位 hex；缺失即失败（fail-closed），不得回退到「最新定义」；`failure_reason == missing_definition` 时允许为空（见下方「条件耦合」） |
| `policy_hash` | `string` | 是 | 64 位 hex（= `PortfolioPolicy.content_hash`）；`failure_reason == missing_policy` 时允许为空 |
| `dataset_snapshot_hash` | `string` | 是 | 64 位 hex，**输入数据快照身份**（`failure_reason != ""` 时允许为空）。此前版本缺此项，导致落账时只能拿组合 hash 顶替 —— 那是把「哪份数据」写成「哪个组合」，属伪造身份，禁止 |
| `info_set_hash` | `string` | 是 | 64 位 hex，**信息集身份**（同上条件） |
| `as_of` | `string` | 是 | RFC3339 UTC（`Z` 结尾，秒级） |
| `from_portfolio_hash` | `string` | 是 | 当前组合身份（持仓 + 现金的 canonical，口径见 §3.3） |
| `target_portfolio_hash` | `string` | 是 | 目标组合身份（同口径） |
| `orders` | `[]OrderLeg{symbol, side, delta_weight, to_weight}` | 否 | `side ∈ {buy, sell}`；按 `symbol` 升序入 canonical；`delta_weight` = `to_weight` − 当前权重，符号必须与 `side` 一致 |
| `reasons` | `[]LegReason{symbol, reason}` | 决策成立时每标的必有；失败决策允许 `[]` | `reason ∈ {open, increase, reduce, close, hold_in_band, excluded_not_in_universe, excluded_no_price, excluded_rank}`；按 `symbol` 升序 |
| `rejected` | `[]RiskRejection{leg_index, gate, reason}` | 否 | 风控回写；按 `leg_index` 升序；`gate` 取 `GateOrderSteps()` 的既有 Gate 值 |
| `est_cost` | `float` | 是 | 预期成本占名义额比例（6 位小数内） |
| `est_turnover` | `float` | 是 | 预期换手（占总资产） |
| `failure_reason` | enum | 是 | `""`（成功）/ `missing_policy` / `missing_definition` / `empty_target` / `weight_sum_exceeds_one` / `no_price` / `turnover_exceeded` / `universe_empty` |
| `content_hash` | `string` | 是（派生） | 不入自身 canonical |

- 域标签：`tellurion.portfolio.rebalance/v1`。
- **`failure_reason != ""` 时 `orders` 必须为空**：只允许「整笔成立」或「整笔不成立」，不做部分执行（部分执行会把失败原因藏在半个组合里）。
- **条件耦合（`Validate` 必须实现，2026-12-07 施工期修正）**：
  - `failure_reason == ""` ⇒ `definition_hash` / `policy_hash` / `dataset_snapshot_hash` / `info_set_hash` / `from_portfolio_hash` / `target_portfolio_hash` 六项**全部**为 64 位 hex；
  - `failure_reason == missing_definition` ⇒ 允许 `definition_hash` 空；
  - `failure_reason == missing_policy` ⇒ 允许 `policy_hash` 空；
  - **其余任何** `failure_reason` 非空时，上述六项的身份项仍必须合法（失败原因不能成为「跳过身份校验」的后门）；
  - 不满足 ⇒ `Validate` 直接拒。没有这条耦合，`missing_definition` 这种失败决策根本表示不出来 —— 这是形状刚落地就暴露的缺陷（core T4 实测）。
- **失败决策的 `reasons` 允许为空数组**：`reasons` 是「逐标的处置」，仅在决策成立时有意义；失败原因由 `failure_reason` 唯一承载，**不得**用 `reasons` 复述（那也是第二份原因）。
- **`reasons` 三桶一致性（单一产者 = 重算，policy 的只作交叉校验）**：
  1. 持有且不在 target ⇒ `close`（policy 侧可能是 `excluded_rank` / `excluded_not_in_universe`，允许不一致，这类跨桶差异不算冲突）；
  2. 不持有且不在 target ⇒ policy 必须给 `excluded_rank` / `excluded_no_price` / `excluded_not_in_universe` 之一；
  3. 在 target ⇒ 按 `Δ` 判定 `open` / `increase` / `reduce` / `hold_in_band`；policy 给 `hold_in_band` 时 `|Δ|` 必须 ≤ 1e-9。
  - 第 2、3 桶不一致 ⇒ `ErrReasonsInconsistent`；第 1 桶不校验 policy 值（防止把「持有却被淘汰」误判成冲突）。
- `reasons` 的枚举**没有**「换手超限」「权重和超限」这类项，因此这些失败只能用 `failure_reason` 承载；`reasons` 期间按 §4 的规则填既有枚举，**不得自造新枚举值**（`05` §3 禁止把未覆盖写成通过）。

### 2.4 `TargetPortfolio` 与 `OrderIntent` 的处置（不新增第四形状）

- `TargetPortfolio` **不新增 contracts 形状**：按 [目标架构 §2.5](v3-0-target-architecture.md) 它本就是「目标权重集合（`domain.TargetHolding`）」且 owner 为 core。M1 的实现是 core 内聚合（`[]domain.TargetHolding` + `policy_hash` + `as_of` + 组合身份 hash），其身份以 `RebalanceDecision.target_portfolio_hash` 承载。
- 理由：再定义一套 `{symbol, weight}` 形状，等于给权重造第二个权威（违反 ADR-053 单一权威）。本文因此**收窄** `01` §5.5 对 contracts 的预期清单（少 `TargetPortfolio` 一个形状），此为结构性收敛，不是契约变更；如需显式 wire 形状，须另立条目并重算 hash。
- `OrderIntent` 沿用 core [`pkg/risk/interfaces.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/interfaces.go) 的既有类型，只按 §5.3 增字段，不新建平行类型。

## 3 canonical 与 hash

### 3.1 算法（唯一）

```text
content_hash = lower_hex(sha256(domain_tag + "\n" + canonical_bytes))
```

与 [口径 §2](../V3-HANDOFF/05-约束验收与验证口径.md) 同一算法；`canonical_bytes` 是**按结构体声明序**写出的无空白 JSON 对象。

### 3.2 规则（逐条，违反即拒）

| # | 规则 |
|---|---|
| 1 | 对象字段按**结构体声明序**；不依赖 map 遍历序；不排序键名 |
| 2 | 浮点最多 **6 位小数**；超出即拒，**不四舍五入**；`-0` 归一为 `0`；`0.000300` 与 `0.0003` 必须同字节 |
| 3 | 禁止科学计数法、NaN、Inf；`+` 号与前导 0（`0` 除外）不出现 |
| 4 | `signal_refs` 按 `factor_id` 升序去重；`orders` 按 `symbol` 升序；`reasons` 按 `symbol` 升序；`rejected` 按 `leg_index` 升序 |
| 5 | 时间：`as_of` 为 RFC3339 UTC、秒级、`Z` 结尾；不带小数秒、不带本地时区 |
| 6 | 可空字段（`risk_policy_ref`、`sector_cap`、`vol_target`、`orders`、`rejected`）写 `null` 或 `[]` **不省键**；`nil` 指针写 `null`，空数组写 `[]` |
| 7 | 派生 hash 字段（`definition_hash`、`content_hash`）**不入自身 canonical**；写进去立刻自指 |
| 8 | 字符串按 JSON 标准转义、不做 HTML 转义；键名只来自编译期常量（`[a-z0-9_]`） |

### 3.3 域标签与组合身份

| 对象 | 域标签 |
|---|---|
| `StrategyDefinition` | `tellurion.strategy.definition/v1` |
| `PortfolioPolicy` | `tellurion.portfolio.policy/v1` |
| `RebalanceDecision` | `tellurion.portfolio.rebalance/v1` |
| 组合身份（内部派生，无 wire 形状） | `tellurion.portfolio.snapshot/v1` |

**组合身份口径**（`from_portfolio_hash` / `target_portfolio_hash` 的唯一算法）：

```text
canonical = {"cash_ratio":<float>,"holdings":[{"symbol":"...","weight":<float>},...]}
           # holdings 按 symbol 升序；空组合写 []
hash      = lower_hex(sha256("tellurion.portfolio.snapshot/v1" + "\n" + canonical))
```

- 用 `cash_ratio`（= 现金/总资产）而不是现金绝对值：绝对值随 NAV 变，跨 run 不可比；且换手约束本来就按占比定义。
- 该口径**只有一个实现**：字节原语来自 contracts 共享包，**字段序与域标签只在 core 一处**（见 §3.4）。消费仓不得重写字节规则，也不得在别处复制字段序。golden 必须钉死一条固定输入输出的 hash。
- 若实现方另选口径（例如把 NAV 也纳入），必须同时改本文与 golden，且**不得两种口径并存**。

### 3.4 唯一实现：字节原语下沉 + 算法归 owner（ADR-053 D4 裁定）

- 现状：canonical 编码器住在 [contracts `research/canonical.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/research/canonical.go)，函数全部未导出，只有研究包能用。
- **裁定（2026-12-07，M1 施工会话）：ADR-053 D4「`definition_hash` 编码归 strategy」按字面执行，并统一推广到三个新对象。**
  - **contracts 只持字节原语与形状**：新增导出包 `canonical/`（`Object` / `String` / `Float` / `Number` / `Hash` / `SortStrings` / `SortInt64`），`research` 改为**委托调用**（薄封装、不改语义）；`strategy/` 与 `portfolio/` 只放**纯形状**，**不含** `ContentHash()` / `DefinitionHash()` 之类的派生方法。
  - **算法归 owner**：`strategy` 持 `definition_hash`（字段集合 + 域标签 + 派生时机）；`core` 持 `policy_hash` / `rebalance_hash` / `portfolio_snapshot_hash`。
  - **理由**：D4 的意图是「contracts 不放业务算法」。把派生方法放进形状包，等于让 contracts 替 owner 决定「哪些字段入 hash」——既越了 owner 边界，也让「改字段必换 hash」这条判据失去唯一归属。
  - **代价（已知）**：三处 owner 各写一段「组装字段序 + 调原语」的代码，字节规则仍是唯一一份（原语），但字段序分散在三个仓。为此每条字段序都必须有 owner 侧 golden，且 `definition_hash` / `policy_hash` 的字段集合在本文 §2 冻结，改字段 = 改本文 = 换 hash。
- **不改既有 hash 的证据**：`research` 的 5 条 golden（`research_spec` / `universe_spec` / `label_spec` / `research_protocol` / `protocol_ref`）改前改后必须**逐字节相同**；`canonical` 原语包自带 golden（对象 / 数字 / 字符串 / 排序四组），并自证「超过 6 位小数报错」「`-0` 归一为 `0`」。
- 消费仓**不得重写字节规则**（手写一份即第二权威，`05` §8 第 5 条判红）；字段序与域标签**不得在 owner 之外复制**。

### 3.5 legacy 编码边界（C-2 裁决，登记不改）

- core [`pkg/decision/intent.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/decision/intent.go) 的 `Intent.Hash = sha256(json.Marshal(env))`（`NewIntent`）是 **legacy 编码**：无域标签、浮点不归一、`TargetPortfolio` 顺序敏感，与 §3.1 口径不一致。
- **不改算法**（改了会让历史决策 hash 全部失效）。
- **不得用于 M1 身份链**：`definition_hash` / `policy_hash` / `content_hash` 不得由它派生。
- **不得与新 canonical 互相顶替**：同一对象不得出现「旧 hash 当新 hash 用」或「新 hash 回填旧字段」。
- **读面**：如需展示意图 hash，必须**并列标注来源**（`legacy:sha256(json)` vs `canonical:v1`），不得只显示一串 hex 让人误判口径。
- **登记动作（本文只登记，不执行）**：该边界声明必须写进 core [`docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md) 的 M1 任务条目，由后续 core 会话在其仓内落笔。

## 4 fail-closed 矩阵

### 4.1 四级拒绝（互不替代）

| 级 | 语义 | 落点 |
|---|---|---|
| 请求级 | 输入形状/枚举/范围非法，**根本没资格生成决策** | 400 `invalid_policy` / `invalid_as_of` / `unknown_enum` / `policy_invariant_violation` |
| 决策级 | 有资格算，但算不出合法目标 ⇒ 产出**带 `failure_reason` 的决策**（`orders` 空） | `RebalanceDecision.failure_reason` |
| 订单级 | 决策成立，个别腿在风控被拒/裁剪 | `RebalanceDecision.rejected[]` + `Verdict` |
| 系统级 | 依赖不可用（价格源/费用模型/账本） | 503 `cost_model_unavailable` / `price_source_unavailable`；**不得**塞进 `failure_reason` 冒充策略结论 |

### 4.2 条件 → 拒绝 → 枚举

| # | 触发条件 | 拒什么 | 报什么 |
|---|---|---|---|
| 1 | `definition_hash` 缺失/空/非 64 hex | 整笔决策不产出；`OrderIntent` 也不得生成 | `failure_reason=missing_definition`（决策级）；`OrderIntent` 侧另有硬拒见 §5.3 |
| 2 | policy 读不回 / `policy_hash` 空 / 与 `PortfolioPolicy.content_hash` 不一致 | 整笔决策不产出 | `failure_reason=missing_policy`；hash 不一致另报 409 `policy_hash_mismatch` |
| 3 | Σ 目标权重 > 1（容差 1e-6，超容差即拒，不夹紧） | 整笔决策不产出 | `weight_sum_exceeds_one` |
| 4 | 任一目标标的无当日价格/停牌不可交易 | 该标的入 `reasons` 为 `excluded_no_price`；若过滤后无可执行腿 | 决策级 `no_price`（有剩余腿则决策成立，`failure_reason=""`） |
| 5 | `est_turnover` > `max_turnover` | **整笔不执行**（不做部分/降规模执行） | `turnover_exceeded`；`orders=[]`，每标的 `reasons=hold_in_band`（枚举无换手项，见 §2.3） |
| 6 | `universe_ref` 解析为空集 | 整笔决策不产出 | `universe_empty`；`orders=[]`、`reasons=[]` |
| 7 | 规则选不出任何标的（全被 `excluded_rank` / 分数为空） | 整笔决策不产出 | `empty_target`；`reasons` 逐标的写 `excluded_rank` |
| 8 | `weight_rule=equal` 且 `score_transform≠none` | **请求级**拒绝（在 `PortfolioPolicy.Validate` 拦，不进决策） | 400 `policy_invariant_violation` |
| 9 | `min_cash_ratio ∉ [0,1]`、`max_single_weight ∉ (0,1]`、`max_turnover ∉ (0,1]`、`buffer_band < 0`、`top_n<0`、`top_n>0 且 max_top_n_weight∉(0,1]` | 请求级拒绝 | 400 `invalid_policy` |
| 10 | 目标权重为负 / `>1` / NaN / Inf / 超 6 位小数 | 请求级拒绝（值不可表达即不可冻结） | 400 `invalid_policy`（浮点位数另报 `float_precision_exceeded`） |
| 11 | `as_of` 非 RFC3339 UTC | 请求级拒绝 | 400 `invalid_as_of` |
| 12 | `orders` 与 `target_portfolio_hash` 重算不一致 | 请求级拒绝（写入前自校验） | 400 `hash_mismatch` |
| 13 | `est_cost` / `est_turnover` 算不出（费用模型或冲击模型不可达） | 整笔决策不产出 | 503 `cost_model_unavailable`（系统级，不得写 `failure_reason`） |
| 14 | 兜底触发（约束不可行） | 按 `fallback` 走确定性路径：`hold_cash`（目标=全现金）/ `hold_current`（目标=当前）/ `equal_weight`（等权） | `failure_reason=""` + `reasons` 逐标的写明；兜底**不等于**静默成功，须可审计 |

### 4.3 优先级

`系统级` > `请求级` > `决策级`。理由：依赖已坏时，任何 `failure_reason` 都会被误读成策略结论（`05` §3 的 `environment_failed` 优先级同源）。已成立的 `failed` 类结论不得被后续环境故障改判。

## 5 身份链与不变量

### 5.1 链

```text
OrderIntent.decision_id
  → RebalanceDecision.decision_id
  → definition_hash            （StrategyDefinition 聚合身份）
  → protocol_ref               （M0 ResearchProtocol 三元组）
  → 快照 / UniverseSpec / LabelSpec   （M0 三引用）
```

- 每一跳都必须是**已存在的值**，不得用空串、默认值或「最新版本」补齐（[目标架构 §4.2](v3-0-target-architecture.md) 不变量 3）。
- `orders` 的每条腿 `symbol` 必须同时出现在 `reasons` 与目标组合里；断链即视为决策非法。

### 5.2 `definition_hash` 与 `run_spec_hash` 并列不替代

| hash | 管什么 | 谁生成 | 变化触发 | 不得声称 |
|---|---|---|---|---|
| `definition_hash` | **策略身份**：用哪些协议/股票池/标签/信号/组合策略/成本/执行口径 | strategy 装配 | 任一引用或 `config_hash` 变化 | 不等于某次运行；不替代 `run_spec_hash` |
| `run_spec_hash` | **运行身份**：某次运行的窗口、参数生效值、成本、时点等运行规格 | core 既有 run 规格 | 窗口/参数/成本/时点变化 | 不等于策略版本；相同 run_spec 可对应不同定义 |

两者**并列写进 provenance**：`definition_hash` 回答「这是哪个策略」，`run_spec_hash` 回答「这是哪次运行」。用其中一个冒充另一个，就是 `01` §10 记过的「对象错配」。

### 5.3 `OrderIntent.DecisionID` 必填（C-3 实施）

- 现状：core [`pkg/trading/order_store.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/trading/order_store.go) 的 `OrderRecord.DecisionID` **已必填 fail-closed**（空即拒），但 [`pkg/risk/interfaces.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/interfaces.go) 的 `risk.OrderIntent` **没有** `DecisionID` —— 于是「订单→决策」这条边的上游是断的。
- M1 实施：`risk.OrderIntent` 增 `DecisionID string`（JSON `decision_id`），**空即拒**（在 `CheckOrder` 入口与 `exec-engine.Submit` 入口各拒一次，不靠调用方自觉）。
- 只增字段、不改既有字段语义；`OrderID` 仍是幂等键，`DecisionID` 是决策身份，两者不得互相顶替（`decision_id` 不是订单号）。
- 生成点唯一：`decision_id` 由 core 在产出 `RebalanceDecision` 时生成一次，`OrderIntent` 原样携带；**不得在装配层或执行层再生成一次**。

### 5.4 `Verdict` 扩展与审计闭环（施工期修正：不写 `risk.risk_events`）

- `Verdict` 增 `DecisionID` / `Gate` 两项；`Reason` 既有。`Allowed` 语义不变（零值仍为拒绝，[`interfaces.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/interfaces.go) 的 fail-closed 冻结语义不动）。
- `Gate` 取值必须是 [`gate_order.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/gate_order.go) 里登记过的 Gate 常量；不在登记表里的字符串一律不合法。
- **`GateOrderSteps()` 顺序不动**（C-3 明文）：只加「裁决携带的身份」，不改「谁先谁后」。`GateOrderVersion` / `GateOrderHash` 必须保持不变，并有测试钉住（§8 T5）。
- **审计闭环不走 `risk.risk_events`（2026-12-07 施工期修正）**：该表 owner 是 risk 仓（schema `risk`），core 全仓**没有任何 `INSERT INTO risk.*` 先例**，`pkg/risk` 只读不写。让 core 在 M1 里新增这个写入面，等于给 risk 仓的表造第二个写者，违反 ADR-053 owner 边界。M1 的审计闭环因此落在 core 自有账本：
  - `RebalanceDecision.rejected[]{leg_index, gate, reason}`（§2.3，由 T4 回写）；
  - `pkg/decision` 既有决策账本（`quant.decision_ledger`，只追加）。
  - `risk.risk_events` 的 `decision_id` / `gate` 写入面**登记为 M1 边界**：需要 risk 仓先裁决「谁写、写哪列、payload 契约」，另立任务（`RISK-V3-M1-RISK-EVENTS-DECISION-ID`），**不并入 M1 出口**。
- risk 仓侧读面（`MonitorSource = risk.risk_events`）能否看到 `decision_id` 同理未验证，如实登记。

### 5.5 不变量

1. 任何 `OrderIntent` 必须能回溯到 `decision_id` → `definition_hash` → `protocol_ref` → 快照/Universe/Label；缺一环即拒。
2. `definition_hash` 与 `run_spec_hash` 同时存在、各自独立、不得互借。
3. 同一 `decision_id` 只对应一个 `(definition_hash, policy_hash, as_of)` 三元组；重复提交 = 幂等返回，不产生第二条决策记录。
4. `RebalanceDecision` 一旦写入账本即不可变；修订 = 新 `decision_id`。
5. 风控在订单意图**之后**裁决；组合构建不得读风控结论再反推目标（否则风控被前置成优化器约束）。
6. 决策账本仍写既有 `pkg/decision` 账本（`quant.*` 既有表），**不新建决策表、不建第二本账**。

## 6 Batch/Event 同版本校验点（C-1 裁决：装配层绑定 + 进程内双入口）

### 6.1 装配层绑定（唯一强校验）

- run 启动时，装配层把**一个** `definition_hash` 同时写入两处：本次 run 的规格（`run_spec_hash` 的输入之一）与 provenance。
- Batch 入口与 Event 入口**从同一装配对象读同一值**；任一侧拿到不同的 `definition_hash` ⇒ 拒绝启动，401/422 `definition_binding_mismatch`。不允许「各自装配、事后比对」。
- 绑定值随每个 `RebalanceDecision` 与每条 `OrderIntent` 落库，事后可核（`definition_hash` + `run_spec_hash` 并存）。

### 6.2 进程内双入口（同版本的行为证据）

- 同一进程内两条入口（批量撮合入口、事件入口）喂**同一** `definition_hash`、同一 `as_of`、同一行情快照；产出的 `TargetPortfolio` 与 `orders` 必须逐字节一致（除 §7 声明的归因项）。
- 校验点：①构建期断言（同输入同输出，两次运行逐位一致）；②进程内双入口对比用例（§8 T6）；③不一致且无法归因 ⇒ 判 `inconclusive`，**不得**判「一致」或「通过」。

### 6.3 `event_kernel = absent`（现状，不得含糊）

- 实测：`kernel:"event_kernel"` 请求返回 **400 `kernel not registered`（`registered kernels: [go]`）**，证据见 core [`cmd/analysis/champion_evidence.go`](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/analysis/champion_evidence.go) 中 V1 真栈结论条目。
- core [`pkg/event/engine.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/event/engine.go) 只有 **K1 骨架**：事件归并 + 摘要，**没有撮合、没有组合状态机**。它不能作为 Event 侧权威的证据。
- 真栈的 Event 权威归 **M3 / ADR-044 K2–K4**；M1 不实现、不注册、不冒充。

### 6.4 出口 #2 的允许措辞

- 只能说：**「装配层绑定 + 进程内同版本」**。
- 禁止说：真栈双引擎一致、Event 权威已验证、Batch/Event 已在生产栈对齐、`event_kernel` 已可用。
- `01` §5.3 第 2 条（Batch 与 Event 使用同一 `StrategyDefinition` 版本）在 M1 的成立范围就是 §6.1 + §6.2；第 3 条（差异归因）按 §7 判据，未归因不得宣称一致。

## 7 差异归因

| 类别 | 典型来源 | 允许的归因证据 | 禁止 |
|---|---|---|---|
| `cost` | 费用/滑点/冲击模型版本或参数不同 | 两侧 `cost_model_ref` + 实际扣费记录 + `est_cost` 对比 | 用「可忽略」代替数字 |
| `timing` | `fill_timing`（`next_open` vs 当根收盘）、`as_of` 对齐差异 | 两侧执行时点字段 + 成交时刻 | 把时点差异算成策略差异 |
| `constraints` | 涨跌停/停牌/流动性/最小手数/集中度裁剪 | 逐腿 `rejected[]` 的 Gate + Reason | 把被裁掉的腿当作「本来就不想买」 |
| `approximation` | 浮点 6 位归一、权重离散化、线性缩放的近似 | canonical 与取整规则版本 | 用近似掩盖两类实现差异 |

**判据（硬）**：`delta != 0` 且 `attribution` 为空 ⇒ 结论 `inconclusive`，**不得宣称一致**（`01` §5.3 第 3 条）。归因必须指名类别 + 带证据引用（`content_hash`）；归因记录由 analytics 只读产出（ADR-048：不重算、不写回 core 指标），orchestration 只引用，不建第二本账。

## 8 各仓落点与验收（T1–T8）

### 8.1 落点表

| # | 仓 | 产出 | 可执行验收（命令或测试名） | 破坏验证条数 |
|---|---|---|---|---|
| T1 | contracts | **只放字节原语与形状**：新增导出包 `canonical/`（`Object/String/Float/Number/Hash/SortStrings/SortInt64`）；`research` 委托化；`strategy`/`portfolio` 三形状 + `PolicyRef` + `SignalRef`，**无派生方法** | `go build ./... && go vet ./... && gofmt -l .`（须空）；`go test ./... -count=1 -p 1`；`TestCanonicalGoldenResearchUnchanged`（5 条 golden）、`TestCanonicalPrimitiveGolden`（对象/数字/字符串/排序）、`TestFloatSixDecimalReject`、`TestNegativeZeroNormalized`、`TestPolicyRefTripleRequired`、`TestSignalRefsShapeSorted`、`TestShapeHasNoHashMethod`（反射断言三形状无 `*Hash()` 方法） | 4 |
| T2 | strategy | `StrategyDefinition` 装配 + **`definition_hash` 算法归本仓**：从既有 artifact/version 派生 `version_hash`，`code_artifact_hash` 空串=builtin；**不改 `asset.Definition`** | `go test ./... -count=1 -p 1`；`TestDefinitionAssemblyFromAsset`、`TestDefinitionHashDeterministic`（同输入两次同 hash）、`TestDefinitionGolden`（固定输入 → 固定 hash 字面量）、`TestDefinitionRejectsEmptyVersionHash`、`TestAssetDefinitionUnchanged` | 2 |
| T3 | core | `PortfolioPolicy` 执行：权重规则/变换/集中度/现金/波动缩放/缓冲带/成本感知/兜底；**`policy_hash` 算法归本仓** | `go test ./pkg/portfolio/... -count=1`；`TestWeightRuleEqual`、`TestWeightRuleScoreProportional`、`TestWeightRuleRiskBudget`、`TestScoreTransformMismatchRejected`、`TestMaxPositionsAndTopN`、`TestMinCashAndMaxSingleWeight`、`TestBufferBandNoTrade`、`TestCostAwareOrderingDeterministic`、`TestFallbackHoldCashOnInfeasible`、`TestPolicyDeterministicRepeat`、`TestPolicyGolden`（固定输入 → 固定 hash 字面量） | 4 |
| T4 | core | 三跳链：`RebalanceDecision` 身份与 `failure_reason`、`orders` 派生、写既有决策账本；**`rebalance_hash` / `portfolio_snapshot_hash` 算法归本仓**；账本六项身份原样落库（禁止投影） | `go test ./pkg/decision/... ./pkg/portfolio/... -count=1`；`TestRebalanceIdentity`（32 hex + 内容派生幂等）、`TestRebalanceMissingDefinition`、`TestRebalanceWeightSumExceedsOne`、`TestRebalanceNoPrice`、`TestRebalanceTurnoverExceededNoPartial`、`TestRebalanceOrdersSorted`、`TestRebalanceGolden`、`TestPortfolioSnapshotGolden`、`TestDecisionLedgerAppendOnly`、`TestRebalanceLedgerCarriesInputIdentity`（六项身份逐字落账、无投影）、`TestRebalanceReasonsBuckets`（三桶一致性）、`TestOrderIntentCarriesDecisionID` | 3 |
| T5 | core（`pkg/risk`） | `OrderIntent.DecisionID` 必填（空即拒）；`Verdict{DecisionID,Gate}`；**不写 `risk.risk_events`**（§5.4 修正）；**`GateOrderSteps()` 不动** | `go test ./pkg/risk/... -count=1`；`TestOrderIntentRequiresDecisionID`、`TestVerdictCarriesDecisionIDGateReason`、`TestGateOrderIdentityUnchanged`（`gate-order-v1` + 既有 hash 逐字节）、`TestGateMustBeRegisteredConstant` | 2 |
| T6 | orchestration | 同版本校验：装配层绑定 + 进程内双入口 + `event_kernel` 缺失如实报 `absent` | `go test ./... -count=1 -p 1`；`TestBindingSameDefinitionHash`、`TestBindingMismatchRejected`、`TestDualEntrySameVersionInProcess`、`TestEventKernelAbsentNotPass` | 2 |
| T7 | analytics | 四类差异归因（只读） | `go test ./... -count=1 -p 1`；`TestAttributionFourClasses`、`TestDeltaWithoutAttributionInconclusive` | 2 |
| T8 | docs | 本文 + 看板回写 + 台账口径 | `python tools/check_doc_links.py`、`check_doc_counts.py`、`check_archive_index.py`、`check_guide_refs.py` 均 EXIT=0 | 1 |

- 合计破坏验证 **20 条**（§9 逐条列出）。
- T5 备注：`01` §5.5 把 `tellurion-risk` 列为落点；实测 `risk.OrderIntent` / `Verdict` 定义在 core `pkg/risk`，risk 仓是 `risk_events` 只读监控面。因此 T5 的实施仓是 **core**；risk 仓的 payload 读面（是否显示 `decision_id`/`gate`）**未纳入 M1 出口**，需要在 risk 会话里单独确认读口径后再补验收。

### 8.2 发版与 pin

- contracts 形状属 MINOR 变更，目标版本 **`v0.26.0`**（以发版时实测 latest tag 为准）。
- 下游只用**已发布 tag**；**禁止**提交 `replace` / `go.work` / 伪版本（`05` §1 约束 6）。
- tag 未推或仓外 `go get` 失败 ⇒ 下游停在旧 pin 并如实登记，**不得**伪造成已集成；其他腿继续。
- `04`（T4 与 T5 都落 core `pkg/decision` / `pkg/portfolio` / `pkg/risk`）在同一仓同一 tag 内交付；orchestration/analytics 跟随各自发版节奏。

## 9 破坏验证清单（20 条）

每条统一动作：**基线 SHA256 → 最小改坏 → 预期红（记录失败输出 + exit 1）→ 逐字节还原 → SHA256 与基线一致 → 复绿**（`05` §5.1）。日志写进各仓 `reports/v2/M1-01/mutation.log`。

| 编号 | 改坏点 | 预期红 | 还原记录 |
|---|---|---|---|
| T1-1 | `research` 委托化时把 `canonString` 的 `SetEscapeHTML(false)` 去掉 | `TestCanonicalGoldenResearchUnchanged` 5 条全红 | 文件 SHA256 前后一致 |
| T1-2 | `canonFloat` 的 6 位小数校验改成静默取整 | `TestFloatSixDecimalReject` 红 | 同上 |
| T1-3 | `-0` 归一分支删掉 | `TestNegativeZeroNormalized` 红（同值不同 hash） | 同上 |
| T1-4 | `signal_refs` 排序去掉（改回声明序） | `TestSignalRefsSortedDedup` 红（两次输入序不同即 hash 不同） | 同上 |
| T2-1 | `version_hash` 为空时回退成伪造的 `exe-sha256:` 常量 | `TestDefinitionRejectsEmptyVersionHash` 红 | strategy 仓两文件 SHA256 一致 |
| T2-2 | `definition_hash` 的 canonical 里塞进自身 | `TestDefinitionHashDeterministic` 红（两次不同） | 同上 |
| T3-1 | `weight_rule=equal` 时放过 `score_transform=rank` | `TestScoreTransformMismatchRejected` 红 | core 两文件 SHA256 一致 |
| T3-2 | 缓冲带比较从 `\|Δw\| < band` 改成 `Δw < band` | `TestBufferBandNoTrade` 红（减仓被误执行） | 同上 |
| T3-3 | 兜底改成 `hold_current` 恒定 | `TestFallbackHoldCashOnInfeasible` 红 | 同上 |
| T3-4 | 排序前用 map 遍历取值（不打散） | `TestPolicyDeterministicRepeat` 红（多次运行不逐位一致） | 同上 |
| T4-1 | `decision_id` 改用自己的格式（非 32 hex） | `TestRebalanceIdentity` 红 | core 两文件 SHA256 一致 |
| T4-2 | 换手超限时改成部分执行（只发前半 part 腿） | `TestRebalanceTurnoverExceededNoPartial` 红 | 同上 |
| T4-3 | `definition_hash` 缺失时回退到「最新定义」 | `TestRebalanceMissingDefinition` 红 | 同上 |
| T5-1 | `OrderIntent.DecisionID` 空值时放行 | `TestOrderIntentRequiresDecisionID` 红 | core `pkg/risk` 两文件 SHA256 一致 |
| T5-2 | 在 `GateOrderSteps()` 里交换两道闸门 | `TestGateOrderIdentityUnchanged` 红（hash 变） | 同上 |
| T6-1 | 装配层绑定改成「两侧各自装配、事后不比对」 | `TestBindingMismatchRejected` 红 | orchestration 两文件 SHA256 一致 |
| T6-2 | `event_kernel` 缺失时返回 `passed` 而不是 `absent` | `TestEventKernelAbsentNotPass` 红 | 同上 |
| T7-1 | `delta != 0` 且无归因时判 `passed` | `TestDeltaWithoutAttributionInconclusive` 红 | analytics 两文件 SHA256 一致 |
| T7-2 | 归因类别硬编码成 `cost` | `TestAttributionFourClasses` 红 | 同上 |
| T8-1 | 把本文一条跨仓引用从完整 GitHub URL 改成指向兄弟仓的仓外相对路径（上跳两级再进 `tellurion/`） | `python tools/check_doc_links.py` exit 1（活跃层断链：目标逃出本仓根） | 本文 SHA256 前后一致 |

**反作弊**：`go test -run` 零匹配不算红；放宽阈值不算还原；只 `go build` 不算验收（`05` §5.2）。

## 10 风险与回退

| 风险 | 表现 | 防范 |
|---|---|---|
| Go map 迭代序 | 同一输入两次得到不同 `orders`/hash；测试偶绿偶红 | 所有输出**显式排序**；禁止 map 直接参与 canonical/排序；`TestPolicyDeterministicRepeat` 连跑多次 |
| 浮点归一 | 0.30000000000000004 / `-0` 造出两个 hash；四舍五入让两个冻结值撞车 | 6 位小数超出即拒、不四舍五入；`-0`→`0`；golden 固定字节 |
| 双权威（`definition_hash` vs `run_spec_hash`） | 有人用其中一个代替另一个，事后无法判断「策略变了还是只是重跑」 | 两者并列落 provenance；`05` §8 第 5 条判据；§5.2 表写清各自管什么 |
| Event 口径被放大 | 「进程内一致」被写成「真栈双引擎一致」，`01` 出口 #2 被虚报 | §6.3 现状证据（400 + `[go]`）+ §6.4 允许措辞；`event_kernel` 缺失必须报 `absent` |
| 学习型组合偷跑 | 以「优化」为名引入拟合/搜索/随机 | §1.2 明文禁止；`fallback`/`vol_target` 只允许确定性线性/规则运算；评审看是否出现随机源或迭代拟合 |
| contracts 发版与 pin 同步 | tag 未推、下游用本地 `replace` 冒充已发布 | 只用 tag；未发版即停 pin 并登记；收尾删 `go.work` 复验 |

**回退**：

- 新聚合不可用 ⇒ 旧 `asset.Definition` 路径继续（`PaperSession`、`pkg/mining` 语义不变）；**不得双权威并存**。
- contracts 未发版 ⇒ 下游停在旧 pin，T2–T7 标「未开始」，不伪造。
- 任一验收未通过 ⇒ 该腿停在该腿，不影响其它腿；M1 出口按 `01` §5.3 逐条判，不留「部分通过」的模糊结论。

## 11 ADR 合规声明

| ADR | 关系 | 本文如何遵守 |
|---|---|---|
| [ADR-044](../adr/adr-044-event-kernel-replaces-daily-bar-authority.md) | 事件内核替换日频 bar 权威，K1~K4，不并行两套权威 | M1 只做装配层绑定 + 进程内双入口；`event_kernel=absent` 如实登记；Event 权威留给 M3/K2–K4；不新建第二事件权威 |
| [ADR-045](../adr/adr-045-factor-ledger-single-authority.md) | 因子账本唯一权威 = core `pkg/mining` | `signal_refs` 只引用 `factor_id`/`version`，不承载因子生命周期、不改 mining 语义 |
| [ADR-046](../adr/adr-046-risk-rule-contract-extension-and-clipper-host.md) | 风控规则扩三族；裁剪器宿主 = core 进程内 | 组合构建不绕过裁剪器；`GateOrderSteps()` 顺序不动（C-3）；风控最终否决不变 |
| [ADR-047](../adr/adr-047-storage-topology-timescaledb-v1-gate.md) | hypertable 为 V1 唯一宽表形态；扩展缺失 fail-closed | 不新建存储权威；决策仍写既有 `pkg/decision` 账本与 `quant.*` 表；不新建决策表 |
| [ADR-048](../adr/adr-048-metric-authority-and-tca-writeback-boundary.md) | core 运行时指标权威；TCA 回写边界 | analytics 只读产出归因；不重算 core 指标、不写回；不建第二本证据账 |
| [ADR-049](../adr/adr-049-pit-single-implementation-and-infoset-guard.md) | data 唯一 PIT 执行；core `InfoSet` 断言 | `universe_ref` 引用 M0 `UniverseSpec`；M1 不建第二套 PIT，不复制 `ResolveUniverse` 显式 symbols 路径 |
| [ADR-052](../adr/adr-052-platform-acceptance-vs-strategy-promotion.md) | 平台验收与策略晋级分离；champion 仍需预注册 OOS | M1 任何「通过」都不产生 champion 资格；平台可在负结论下通过 |
| [ADR-053](../adr/adr-053-v3-domain-ownership-and-identity.md) | V3 对象 owner 与身份边界（**Accepted**，非亲签） | owner 按本文：形状在 contracts、装配归 strategy、组合/决策/订单归 core、规则真相归 risk、编排归 orchestration；`definition_hash` 不替代旧 hash |

**两处需要明说的边界（不改 Accepted ADR，只作解释/收窄）**：

1. **ADR-053「`definition_hash` 编码归 strategy」——已裁定，按字面执行**：contracts 只出**字节原语**（`canonical/` 包）与**纯形状**；`definition_hash` 的字段集合、域标签、派生方法与派生时机**全部归 strategy**；相应地 `policy_hash` / `rebalance_hash` / `portfolio_snapshot_hash` 归 core。本文 §3.4 为裁定正文，§2 冻结字段集合，改字段即改本文、即换 hash。**不留待评审。**
2. **`01` §5.5 预期 contracts 含 `TargetPortfolio`**：本文按[目标架构 §2.5](v3-0-target-architecture.md) 裁定**不新增**该形状（复用 `domain.TargetHolding`），理由见 §2.4。此为对预期清单的收窄，不涉及任何 Accepted ADR。

## 附录 A 关联文档与跨仓入口

- 阶段路线：[V2-V3 全盘计划 §5](../V3-HANDOFF/01-V2-V3-全盘计划.md)、[迁移计划 §5](v3-0-migration-plan.md)
- 验收口径：[约束验收与验证口径](../V3-HANDOFF/05-约束验收与验证口径.md)（canonical/三态/破坏验证/报告模板）
- owner 与身份：[V3 目标架构](v3-0-target-architecture.md)、[ADR-053](../adr/adr-053-v3-domain-ownership-and-identity.md)
- M0 前置：[M0 实现设计](v3-0-m0-implementation-design.md)、[M0 结果报告](../reviews/2026-12-07/v3-m0-result.md)
- 状态台账：[阶段进度看板](../V3-HANDOFF/07-阶段进度看板.md)

| 仓 | 入口 |
|---|---|
| contracts | [tellurion-contracts](https://github.com/ruoxizhnya/tellurion-contracts) |
| strategy | [tellurion-strategy](https://github.com/ruoxizhnya/tellurion-strategy) |
| core | [tellurion](https://github.com/ruoxizhnya/tellurion) |
| risk | [tellurion-risk](https://github.com/ruoxizhnya/tellurion-risk) |
| analytics | [tellurion-analytics](https://github.com/ruoxizhnya/tellurion-analytics) |
| orchestration | [tellurion-orchestration](https://github.com/ruoxizhnya/tellurion-orchestration) |

> 本文不复制任何 owner 仓的表结构、端点正文或契约正文；字段以 contracts `v0.26.0` 实现为准，收口时回写差异。
