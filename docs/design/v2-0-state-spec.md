# V2.0 状态机规格（V-10.P4：公式 ↔ 类型/函数一一对应）

> 依据：`docs/design/v2-0-high-level-design.md` V-10、`docs/design/v2-0-implementation-design.md` §1 的 V-10 行。
> 交付物编号：**I-V10.P4**；验收条目 **E-V10-2**（`python tools/check_design_trace.py` + 本表人工对照）。
> 代码落点：`tellurion:pkg/state`（`model.go` / `transition.go` / `infoset.go` / `invariants_test.go`）。
> 纪律：本表每行必须在代码里有**同名**符号。改名或删符号必须先改本表；反之，改本表必须同批改代码与判据。

## 1. 状态的数学形式

```
s = (RunPhase, DecisionPhase, M, P, R)
M = MarketState      P = PortfolioState      R = RiskState
as_of(s) = M.AsOf    且 M.AsOf = P.AsOf = R.AsOf（跨态同点，见 I0）
```

- 三个状态分量各自带 `AsOf`；缺时点 ⇒ `ErrMissingTimestamp`，三分量不同点 ⇒ `ErrAsOfMismatch`。
- `RunPhase` / `DecisionPhase` / `Session` 都是**闭词表**，零值非法。

## 2. 转移的数学形式

```
apply : (s, a, p) → s' ∪ error
apply(s,a,p) 有定义 ⇔ 可能(s,a) ∧ p 合法
possible(s,a) := edge(s.RunPhase, a)        ∨ （决策动作：edge(s.DecisionPhase, a) ∧ s.RunPhase=running）
```

`s'` 的构造规则：先 `s.Clone()`，再把 `p.Now` 盖到三个分量的 `AsOf` 上（时间只前进，见 I5），
最后按下表更新对应分量。**失败时原样返回入参 `s`**（不返回「做了一半」的状态）。

三条硬约束（V-10.P2）：

| 约束 | 形式化 | 代码执法 |
|---|---|---|
| 无 I/O | `apply` 签名无 `io`/`context`/`*sql.DB` 形参，函数体无 I/O 调用 | `transition_test.go` 的 AST 判据（解析 `transition.go` 的 import 与选择表达式） |
| 无隐式时钟 | 时间只来自 `p.Now`；函数体不得出现 `time.Now` | 同一 AST 判据 + `p.Now` 零值 ⇒ `ErrMissingTimestamp` |
| 随机可复现 | 随机性只来自 `p.RNG`（`*rand.Rand`）；缺失 ⇒ `ErrMissingRandomSource`，**不退回全局 rand** | 同一 AST 判据（禁止 `rand.` 顶层调用）+ 定向用例 |

## 3. 公式 ↔ 代码符号对照表（V-10.P1 / P2 / P5）

| 概念/公式 | 代码符号 | 文件 |
|---|---|---|
| `s` | `state.State{RunPhase, DecisionPhase, Market, Portfolio, Risk}` | `pkg/state/model.go` |
| `as_of(s)` | `State.AsOf()` | `pkg/state/model.go` |
| 深拷贝（转移不共享可变部分） | `State.Clone()` / `PortfolioState.Clone()` | `pkg/state/model.go` |
| `M` | `state.MarketState`（含 `AsOf`） | `pkg/state/model.go` |
| `P` | `state.PortfolioState`（含 `AsOf`）；`GrossWeight()` 给总敞口 | `pkg/state/model.go` |
| `R` | `state.RiskState`（含 `AsOf`、`Halted`、`Reason`） | `pkg/state/model.go` |
| 三态同点 | `State.Validate()` | `pkg/state/model.go` |
| 运行态词表 | `RunPhase`：`initializing` / `running` / `halted` / `closed` | `pkg/state/model.go` |
| 决策态词表 | `DecisionPhase`：`idle` / `proposed` / `committed` / `rejected` | `pkg/state/model.go` |
| 时段词表 | `Session`：`pre_open` / `open` / `closed` | `pkg/state/model.go` |
| `a` | `state.StateAction{Kind, Symbol, Weight, Reason}` | `pkg/state/transition.go` |
| `a.kind` | `state.ActionKind`：`start_run`/`halt_run`/`resume_run`/`close_run`/`propose_decision`/`commit_decision`/`reject_decision`/`submit_order`/`close_position` | `pkg/state/transition.go` |
| `p` | `state.TransitionParams{Now, FillProbability, RNG}` | `pkg/state/transition.go` |
| `apply` | `state.Apply(s State, a StateAction, p TransitionParams) (State, error)` | `pkg/state/transition.go` |
| `edge(RunPhase, a)` | `runTransitionMatrix` | `pkg/state/transition.go` |
| `edge(DecisionPhase, a)` | `decisionTransitionMatrix` | `pkg/state/transition.go` |
| 拒绝归类 | `ErrIllegalTransition` / `ErrMissingTimestamp` / `ErrNonMonotonicTime` / `ErrMissingRandomSource` / `ErrInvalidState` / `ErrAsOfMismatch` | `pkg/state/model.go`、`pkg/state/transition.go` |
| 信息集 | `state.InfoSet[T]` + `state.NewInfoSet[T](name, series)` | `pkg/state/infoset.go` |

## 4. 转移矩阵（`possible(s,a)` 的真值来源）

运行态 `runTransitionMatrix`（缺边 = 拒绝）：

| from \ action | start_run | halt_run | resume_run | close_run |
|---|---|---|---|---|
| initializing | running | — | — | **closed** |
| running | — | halted | — | **closed** |
| halted | — | — | running | **closed** |
| closed | — | — | — | —（终态：任何动作都拒绝） |

决策态 `decisionTransitionMatrix`（仅当 `RunPhase == running` 才可达）：

| from \ action | propose_decision | commit_decision | reject_decision | submit_order |
|---|---|---|---|---|
| idle | proposed | — | — | — |
| proposed | — | committed | rejected | — |
| committed | — | — | rejected | idle（矩阵边；实际落点取决于是否成交） |
| rejected | proposed | — | — | — |

附加前置条件（不满足即 `ErrIllegalTransition` 或 `ErrInvalidState`）：
`halt_run` 必须带非空 `Reason`；`submit_order` 要求 `Symbol` 非空、`Weight ∈ (0,1]` 且有限、
`FillProbability ∈ [0,1]`，并要求 `Risk.Halted == false`；`close_position` 允许在熔断中执行。

## 5. 不变量（V-10.P3）与执法点

| # | 不变量 | 形式化 | 执法测试 |
|---|---|---|---|
| I0 | 三态同点 | `M.AsOf = P.AsOf = R.AsOf ∧ as_of ≠ 0` | `TestStateModel` |
| I1 | 账本守恒 | 成交数量与现金变动成对（现金 = −Σ价格×数量−费用） | `TestInvariants` |
| I2 | 仓位上下限 | `0 ≤ GrossWeight ≤ 风险态给出的上限`（状态机不自设上限） | `TestInvariants` |
| I3 | 现金非负 | `P.Cash ≥ 0` | `TestInvariants` |
| I4 | 信息集单调 | `t1 ≤ t2 ⇒ visible(t1) ⊆ visible(t2)` | `TestInfoSet` + `TestInvariants` |
| I5 | 时间单调 | `p.Now ≥ as_of(s)`，否则 `ErrNonMonotonicTime` | `TestInvariants` |
| I6 | 转移确定性 | 同 `(s,a,p)`（同 RNG 种子）⇒ 逐字段相同的 `s'` | `TestPureTransition` |
| I7 | 拒绝无副作用 | 返回 error 时入参 `s` 与 `s.Clone()` 逐字段相等 | `TestInvariants` |

反空转（防止「全拒绝」让 I1–I7 全绿）：`TestInvariants` 的 40 条随机游走（每条 ≤60 步）
必须**成功 ≥60 次、拒绝 ≥30 次**，且 `TestInvariantsRejectionIsObservable` 断言拒绝可观测。

## 6. 新字段准入（E-V10-3 的人工判据）

给 `MarketState` / `PortfolioState` / `RiskState` 增字段必须同时满足：

1. 字段带**信息时点**（自身参与 `AsOf` 一致性，或经 `InfoSet` 承载）——否则「这个数是什么时候的」无法回答，PIT 判定失效；
2. 类型注释写明「缺失语义」（缺失 ⇒ 拒绝，还是缺失 ⇒ 显式 Unknown 态）；
3. `Validate` 里加对应拒绝分支，并在 `TestInvariants` 加一条性质或定向用例。

未按此声明的字段会让 `TestInvariants` 的反射段红 —— 这条测试是 V-10.P4「新增字段必须声明信息时点」的执法点。

## 7. 与实盘/回测的复用（V-10.P5）

`Apply` 是**同一份**纯函数，回测与实盘只换外部输入：

| 运行形态 | `Now` 来源 | `RNG` 来源 | 外部事件来源 |
|---|---|---|---|
| 回测 | bar 时间戳（由回测循环填入 `TransitionParams.Now`） | run_spec 固定种子 | 数据快照 |
| 实盘 | 事件到达时刻（由适配器给，状态机不读钟） | run 级种子（可复现） | 行情 / 成交回报 |

适配器只提供外部事件；状态机不感知「现在是不是实盘」——这是 I-V03.P1 Kernel 纯度在本节的投影。
