---
status: active
type: design
last-verified: 2026-12-07
verified-by: "2026-12-07 C4 第四版：只读核对 orchestration fa496b5（阶段门 #6 六条 registration mutation + Staticcheck 修复）的 3 文件与 mutation-registration.log；在 fa496b5 临时快照实跑 gofmt/build/vet/全量 test/-race、Registration/PG 测试与 staticcheck v0.8.2；补记 §14.9，更新 §14.4 / §14.8；未改业务仓"
---

# Tellurion V3.0 M0 实现设计：协议化研究的最小纵向切片

> **本文是 M0 的实施设计，不是完成报告。** 它定义「协议化研究」最小切片的字段、身份、存储、API 与验收；**没有一项因为本文而变成已实现**。
> **只做 M0-01。** 不做 `StrategyDefinition` / `PortfolioPolicy`（M1）、`ForwardPaper` / 双重复核（M2）、双跑与退役（M3）、路由/蒸馏（M4）、真钱、S1 百轮、V2 真栈 V1 补洞。
> **不改 V2 计数、不改旧报告结论。** 旧 `E-V44-2` 报告保持原样，标 `legacy/unfrozen`，不得回填成预注册证据。

## 1. 授权、范围与诚实口径

### 1.1 授权边界

- **已确认**：ADR-053 的 owner/身份边界（Accepted，非亲签）；M0 设计、契约、存储/API 与验收。
- **未授权**：M1–M4 代码工单、真钱/XTP、V-42 路由、V3 蒸馏、Hawkes/TSFM、`StrategyDefinition`、`PortfolioPolicy`、`ForwardPaper`。
- **不改其他仓**：本文只落在 docs；业务仓的实现与发版由各自会话按本设计执行。core 不派 M0 施工会话，orchestration 复用既有 core WFA API。

### 1.2 首个切片：历史结果的协议化重放

复用 `E-V44-2` 的研究夹具：

| 项 | 冻结值 |
|---|---|
| 票池 | 50 只（20 只退市 + 30 只存续），逐票来源与上市/退市窗口进 `UniverseSpec` |
| 策略 | `momentum`，`top_n=5`，`lookback_days=10` |
| 折数 | 3（train 90 / test 90 / step 90） |
| 隔离带 | `purge=2` + `embargo=2` |
| 成交/成本 | `fill_timing=next_open`，`commission=0.0003`，`slippage=0.001` |
| 区间 | 2025-01-02 .. 2026-11-13 |

**它是历史结果的协议化重放，不是事前预注册**：

- 旧报告标 `legacy/unfrozen`；新协议标 `registration_mode=retrospective_replay`、`evidence_eligibility=research_only`。
- 可以验证冻结、身份、重放、三态结论、试验计数。
- **不得声称**事前预注册、全市场代表性、champion 晋级资格、V1 冻结或平台全面验收。
- 50 票是事后构造的研究夹具；`UniverseSpec.pit_assertion=not_asserted`，不得因显式 symbols 就宣称历史 Universe PIT 合格。bar 读取仍走 data `ReadBarsAsOf`（ADR-049）。

### 1.3 状态词与不变量

| 词 | 含义 | 不得写成 |
|---|---|---|
| `legacy/unfrozen` | 旧探索/旧报告；只读、可复核、不可晋级 | 预注册、已通过 |
| `retrospective_replay` | 协议在已知结果之后建立，用于验证链路 | 事前预注册 |
| `research_only` | 结论只作研究证据，不具备 champion 资格 | 平台验收通过、可晋级 |
| `present/absent/unavailable` | 证据账本三态（ADR-043/048 现有语义） | 三态互借或补默认值 |
| `passed/failed/inconclusive/environment_failed/uncovered` | 阶段结论 | 把 `inconclusive` 当通过 |

**硬不变量**：

1. 协议创建即冻结；修订只能新版本，旧版本与旧 trial 永久可读。
2. 失败、人工重试、Agent 重试、参数扰动都产生新 trial/attempt，计数只增不减。
3. OOS 证据仍写 `run.run_evidence(kind=oos)`；research trial 只存坐标，不建第二证据账。
4. 缺锁、缺数据、零成交 ⇒ `inconclusive`；依赖故障 ⇒ `environment_failed`；未执行 ⇒ `uncovered`。
5. 任何 hash 缺失/不匹配 ⇒ 拒绝；不得用「最新版本」或空串补齐。

## 2. M0-01 四类契约最小字段

> 字段是**最小集**；新增字段必须升版本并重算 hash。引用分两类，校验规则不同：
> - **对象引用**（`research_ref` / `universe_ref` / `label_ref` / `protocol_ref`）：`{id, version, content_hash}` 三元组，缺一即拒绝，必须能在 owner 仓读回。
> - **版本化外部引用**（`snapshot_ref` / `return_definition_ref` / `metric_caliber_ref` / `cost_model_ref`）：非空、带命名空间/版本的字符串，由 owner 校验其可解析性；不要求三元组，也不当作对象读回。
> - **可空外部引用**（`baseline_ref` / `benchmark_ref`）：允许 `null`；`null` 有明确语义（无基线/无基准），**不得用空串代替**。非 null 时按版本化外部引用校验。
> - **来源引用**（`members.source_ref`）：非空 URI/文本，指向逐票来源，不参与 hash 作为对象身份。

### 2.1 `ResearchSpec`

| 字段 | 类型/取值 | 必填 | 说明 |
|---|---|---|---|
| `research_id` | 稳定 ID（`[a-z0-9][a-z0-9._-]{2,63}`） | 是 | 研究课题身份，不随版本变 |
| `version` | `v1` 起 | 是 | 修改授权/问题即新版本 |
| `owner` | 主体标识 | 是 | 人/角色，不是 Agent 自述 |
| `investment_question` | 文本 | 是 | 要回答什么 |
| `economic_hypothesis` | 文本 | 是 | 经济/行为机制 |
| `counter_hypotheses` | 文本数组（≥1，按字典序） | 是 | 反例与替代解释 |
| `asset_scope` | 字符串数组 | 是 | 如 `a_share` |
| `account_scope` | 字符串 | 是 | 账户/组合边界 |
| `benchmark` | 字符串 | 是 | 基准 |
| `prediction_horizon_days` | 正整数 | 是 | 预测期 |
| `holding_horizon_days` | 正整数 | 是 | 持有期 |
| `capacity_budget` | 非负数字 | 是 | 容量上限 |
| `risk_budget` | 非负数字 | 是 | 风险预算 |
| `forbidden_scope` | 字符串数组（可空） | 是 | 禁止范围 |
| `data_rights` | 文本 | 是 | 数据使用权 |
| `decision_rights` | 文本 | 是 | 谁可决定推进 |
| `approval_policy` | 文本 | 是 | 审批规则 |
| `registration_mode` | `retrospective_replay` | 是 | M0 只允许此值 |
| `evidence_eligibility` | `research_only` | 是 | M0 只允许此值 |
| `content_hash` | 64 位小写 hex | 是 | 见 §3 |

### 2.2 `UniverseSpec`

| 字段 | 类型/取值 | 必填 | 说明 |
|---|---|---|---|
| `universe_id` / `version` | 同 ResearchSpec 规则 | 是 | 版本化身份 |
| `membership_rule` | `explicit_symbols`（M0 唯一值） | 是 | 不做动态筛选 |
| `effective_start` / `effective_end` | `YYYY-MM-DD` | 是 | 区间；结束不得早于开始 |
| `symbols` | 字符串数组，**升序去重** | 是 | 显式成员 |
| `listing_age_rule` | 文本 | 是 | 上市年龄规则 |
| `suspension_rule` | 文本 | 是 | 停牌处理 |
| `st_rule` | 文本 | 是 | ST 处理 |
| `liquidity_rule` | 文本 | 是 | 流动性规则 |
| `price_rule` | 文本 | 是 | 价格规则 |
| `delisting_rule` | 文本 | 是 | 退市处理 |
| `corporate_action_rule` | 文本 | 是 | 公司行动 |
| `members` | 对象数组，**按 `symbol` 升序**：`symbol`、`inclusion_reason`、`source_ref`、`listed_on`、`delisted_on`（在市票为 `null`） | 是 | 逐票原因/来源；与 `symbols` 一一对应；`listed_on` 必填日期，`delisted_on` 可空 |
| `pit_assertion` | `not_asserted`（M0 唯一值） | 是 | 不得冒充历史 PIT 合格 |
| `registration_mode` / `evidence_eligibility` | 同 ResearchSpec | 是 | 透传 |
| `content_hash` | hex | 是 | |

### 2.3 `LabelSpec`

| 字段 | 类型/取值 | 必填 | 说明 |
|---|---|---|---|
| `label_id` / `version` | 同规则 | 是 | |
| `label_type` | `rule_strategy_evaluation` | 是 | **评估标签，不是训练标签** |
| `return_definition_ref` | `ashare-metric-v1`（core 现有指标口径 ID） | 是 | 引用 core 指标口径，不复制算法；不得自造新 ID |
| `metric_caliber_ref` | 版本化字符串 | 是 | 显式主指标口径版本；必须与 `return_definition_ref` 可对账 |
| `primary_metrics` | 字符串数组（升序） | 是 | `avg_test_sharpe` / `avg_test_return` / `avg_degradation` / `overall_pass` 的子集；`undefined` 保留为 undefined，不折成 0 |
| `benchmark_ref` | 可空版本化外部引用（`null`=无基准） | 是 | 空串拒绝；不猜基准 |
| `prediction_horizon_days` / `holding_horizon_days` | 正整数 | 是 | 与协议一致 |
| `signal_time` / `execution_time` | `same_close` / `next_open`（现有 `contracts/engine` 成交时点词表） | 是 | 不新增 `close` 等未登记值 |
| `label_window` | `train_test_fold` | 是 | M0 语义：逐折 test 窗 |
| `suspension_policy` / `delisting_policy` / `tradability_policy` | 文本 | 是 | |
| `cost_treatment` | 文本 | 是 | 扣费口径引用 |
| `overlap_policy` | 文本 | 是 | 重叠标签处理；M0 无训练标签也要写明 |
| `registration_mode` / `evidence_eligibility` | 同 ResearchSpec | 是 | |
| `content_hash` | hex | 是 | |

**明确不做**：标签生成、训练/验证切分、purge/embargo 计算、任何模型训练。purge/embargo 是协议字段。

### 2.4 `ResearchProtocol`

| 字段 | 类型/取值 | 必填 | 说明 |
|---|---|---|---|
| `protocol_id` / `version` | 同规则 | 是 | |
| `research_ref` | `ResearchSpec` 三元组 | 是 | |
| `snapshot_ref` | 数据集身份 + `data_version`（若有）+ 来源 | 是 | 逐窗实际快照 hash 仍由 run provenance / OOS 证据记录；协议不伪造单一逐窗 hash |
| `universe_ref` | `UniverseSpec` 三元组 | 是 | |
| `label_ref` | `LabelSpec` 三元组 | 是 | |
| `baseline_ref` | 可空版本化外部引用（`null`=无基线） | 是 | 基线；非 null 时按外部引用校验 |
| `base_run_spec` | 冻结对象：`strategy`、`strategy_params`（升序键/标量）、`start_date`、`end_date`、`initial_capital`、`commission_rate`、`slippage_rate`、`fill_timing`、`seed` | 是 | 重放唯一来源；不得从 replay 请求覆盖 |
| `wfa_plan` | `train_days/test_days/step_days/min_train_days`：四个**正整数、全部必填**（不是 `domain.WalkForwardParams` 的 `*int` 请求形态） | 是 | 冻结生效值；不得让 core 用默认 250/60/60 补齐 |
| `purge_embargo` | `{purge_days,embargo_days}`，合计 ≥1 | 是 | 复用 `contracts/run.PurgeEmbargoSpec` 的语义，但协议侧为必填整数 |
| `parameter_space` | 冻结键值集合（升序键、标量值） | 是 | 重放不得扩张；任何变化必须新协议版本 |
| `trial_budget` | `{max_trials, counting_rule}`；`max_trials` 计入 **attempt/提交次数**（含失败与重试），不是仅 `trial_id` 去重数 | 是 | 见 §5 |
| `primary_metric` / `secondary_metrics` | 字符串/升序数组 | 是 | 预注册 |
| `risk_constraints` | 文本 | 是 | |
| `cost_model_ref` / `execution_assumptions` | 版本化引用/文本 | 是 | |
| `random_seeds` | 整数数组（升序） | 是 | |
| `stopping_rules` | 文本数组（≥1） | 是 | |
| `pass_fail_inconclusive_rules` | 文本（三态映射） | 是 | 见 §6 |
| `registration_mode` / `evidence_eligibility` | M0 只允许 retrospective/research_only | 是 | |
| `frozen_at` | 服务端时间 | 是 | 创建即冻结 |
| `content_hash` | hex | 是 | |

### 2.5 `ProtocolRef` 与 `ResearchContext`

```text
ProtocolRef { protocol_id, version, content_hash }
ResearchContext { protocol_ref, trial_id, registration_mode, evidence_eligibility }
```

- `ProtocolRef` 供 agent/orchestration 读取与校验；`content_hash` 必须与已登记协议一致。
- `ResearchContext` 写入 agent 每次 experiment 的 `params`；只作坐标，不改既有 `NumTrials` 语义。
- 两者不承载结论、不承载订单、不承载审批。

## 3. canonical、域标签与 hash

### 3.1 域标签与算法

每个对象一个版本化域标签：

| 对象 | 域标签 |
|---|---|
| ResearchSpec | `tellurion.research.research_spec/v1` |
| UniverseSpec | `tellurion.research.universe_spec/v1` |
| LabelSpec | `tellurion.research.label_spec/v1` |
| ResearchProtocol | `tellurion.research.research_protocol/v1` |
| ProtocolRef | `tellurion.research.protocol_ref/v1` |

```text
content_hash = lower_hex(sha256(domain_tag + "\n" + canonical_bytes))
```

- **hash 排除字段**：`content_hash` 自身与服务端生成的时间字段（`frozen_at`、`created_at`）**不进入 canonical_bytes**。客户端计算 hash 时按同一排除规则；服务端重算并比对。
- 算法版本随域标签；换编码 = 换标签 = 新 hash 语义。
- hash 不跨对象复用；同一字节在不同对象下因域标签不同而不同。

### 3.2 canonical bytes 规则

1. UTF-8、无 BOM；只允许 `\n` 换行，不允许 `\r`。
2. JSON 对象字段**按契约声明顺序**编码；不允许依赖 map 遍历序。
3. 无多余空白；字符串按 JSON 标准转义；不做 HTML 转义。
4. 数字只允许整数或十进制定点（禁止科学计数法、NaN、Infinity）。十进制定点统一：**最多 6 位小数，超出即拒绝（不四舍五入）**，去掉末尾 0，去掉前导 0（`0` 除外），不允许 `+` 号与 `-0`。`0.00030` 与 `0.0003` 必须归一成同一字节。
5. 数组排序规则逐字段定义：`symbols`、`members`（按 `symbol`）、`counter_hypotheses`、`forbidden_scope`、`primary_metrics`、`secondary_metrics`、`random_seeds` 一律升序；`parameter_space` 是字符串→标量的冻结映射，键升序、值只允许标量；其余数组保持声明顺序。
6. 时间只允许 `YYYY-MM-DD`（日期）或 RFC3339 UTC、**秒级精度、`Z` 结尾**（时间戳，不带小数秒）；不存本地时区。
7. 空值与缺省：必填字段不得为空；可空字段统一写 `null`（不省略）。数组为空写 `[]`，不写 `null`。

### 3.3 版本与未知字段

- `version` 只接受 `v1`（M0）；未知版本拒绝。
- 解码一律 `DisallowUnknownFields`；未知字段 → 400 `unknown_field` 并点名。
- 枚举只接受冻结词表；未知值 → 400 `unknown_enum`。
- 客户端提交的 `content_hash` 必须与服务器重算值一致；不一致 → 400 `hash_mismatch`。
- 服务端不让客户端「自报通过」：hash 是派生值，不是声明值。

### 3.4 引用校验

- **对象引用**的 `id/version/content_hash` 必须能在 owner 仓读回；不存在 → 404/422 `ref_not_found`；hash 不匹配 → 409 `ref_hash_mismatch`。
- **版本化外部引用**必须非空、带命名空间/版本；owner 不认识该 ID/版本 → 400 `unknown_ref`。不按对象读回，也不要求 content_hash。
- **可空外部引用**（`baseline_ref` / `benchmark_ref`）为 `null` 时跳过解析；非 null 时按上一条校验。空串一律拒绝。
- **来源引用**只要求非空且是合法 URI/文本；不参与对象身份校验。
- 不得用「最新版本」隐式解析引用。

## 4. 存储设计

### 4.1 orchestration（协议主账）

| 表 | 主键/唯一 | 字段 | 纪律 |
|---|---|---|---|
| `run.research_specs` | PK `(research_id, version)`；UNIQUE `content_hash` | `research_id, version, content_hash, canonical TEXT, owner, created_at` | 不可变；只插不改 |
| `run.research_protocols` | PK `(protocol_id, version)`；UNIQUE `content_hash` | `protocol_id, version, content_hash, canonical TEXT, registration_mode, evidence_eligibility, frozen_at` | 创建即冻结；无 UPDATE 端点；**不含 parent_job_id** |
| `run.research_trials` | PK `(protocol_hash, trial_id, attempt)` | `protocol_hash, trial_id, attempt, parent_job_id, agent_run_id, run_id, status, reason, created_at` | 只追加；重试 = 新 `attempt` |

- 迁移前滚、幂等；不改既有 `run.*` 表的语义。
- OOS 结论仍写 `run.run_evidence(kind=oos)`；`research_trials` 只存坐标，**不是第二证据账**。
- `parent_job_id` 只出现在 trial 行（replay 时才产生），指向既有 walk-forward 父作业；不复制切窗/锁算法。
- `run_id` 可空：指向该 trial 读取 OOS 的具体 run（WFA 子腿）；为空时用 `parent_job_id` + 既有父作业汇总定位，不伪造 run 身份。

### 4.2 data（UniverseSpec 版本）

- data-owned 的不可变版本表（schema 名由 data owner 定），至少含：`universe_id, version, content_hash, canonical TEXT, registration_mode, evidence_eligibility, created_at`。
- 唯一键 `(universe_id, version)` 与 `content_hash`；只插不改。
- 不建通用研究平台；不复制 PIT 规则；bar 读取仍 `ReadBarsAsOf`。
- 50 票夹具登记逐票来源/上市/退市窗口/选择原因。

### 4.3 analytics（LabelSpec 版本）

- analytics-owned 的不可变版本表，至少含：`label_id, version, content_hash, canonical TEXT, label_type, metric_caliber_ref, created_at`。
- 唯一键同上；只插不改。
- 不建训练/标签生成链路；不接管 core 指标。

## 5. trial identity 与重试计数

### 5.1 identity

- `trial_id`：32 位小写 hex（orchestration 生成）；同一协议下唯一，表示一次**逻辑实验**。
- `(protocol_hash, trial_id)` 唯一；`attempt` 从 1 单调递增。
- 重试 = 同 `trial_id` 新 `attempt`；换窗口/换参数 = **新协议版本 + 新 `trial_id`**（协议内字段已冻结，不能靠新 `trial_id` 绕开）。
- Agent 侧 `NumTrials` 继续累计；orchestration 的 `research_trials` 是操作计数，不替代 `ai.ai_costs` 或 `ai.experiments`。

### 5.2 计数规则

`trial_budget.counting_rule` 固定为 `attempts`，至少覆盖：

1. 每次 replay 提交 = 1 个 attempt；
2. 失败、人工重试、Agent 重试 = 新 attempt，不覆盖旧行；**重试也占预算**；
3. `base_run_spec`、`wfa_plan`、`parameter_space` 的任何变化都必须新协议版本；新 `trial_id` 不能绕过冻结；
4. 同一幂等键重复提交 = 幂等返回，不增加 attempt；
5. 计数只增不减；删除/隐藏 trial/attempt 不允许。

### 5.3 预算执行

- 提交前按 `count(attempt) + 1` 检查 `max_trials`；超预算 → 409 `trial_budget_exhausted`。
- 预算耗尽不自动放宽；只能新协议版本（会重算 hash 并保留旧计数）。

## 6. 三态结论映射

### 6.1 输入与判据

以一次 replay 的 OOS 报告为输入，**原样消费 core 的 `overall_pass` 与指标**。`overall_pass` 从 core 现有 `POST /api/walkforward/metrics` 读取（或同一次 `POST /api/walkforward` 响应中的等价值）；**逐折成交数从 `POST /api/walkforward` 的逐窗 `test_result.total_trades`（或子 run 结果）读取**。orchestration 不重算、不推导，也不把 metrics 端点当作成交数来源：

| 条件 | 结论 | 说明 |
|---|---|---|
| `oos_status=locked` + `oos_valid=true` + 样本外成交 >0 + `overall_pass=true` | `passed` | 只表示本协议口径下通过；不自动晋级 |
| `oos_status=locked` + `oos_valid=true` + 样本外成交 >0 + `overall_pass=false` | `failed` | 策略失败，不是平台失败；保留负结论 |
| 缺锁（`oos_status!=locked` / `oos_valid=false`） | `inconclusive` | 锁不完整不算失败，也不算通过 |
| 数据覆盖不足 / 票池为空 / 窗口不可判 | `inconclusive` | 缺数据不是策略失败 |
| 样本外成交 = 0（锁签齐全） | `inconclusive` | 与旧 `E-V44-2` 的 20 天窗反例同口径 |
| core 不可达 / data 不可达 / DB 故障 / 账本连接失败 | `environment_failed` | 单列，不计入策略失败或成功率；**优先级高于 `inconclusive`** |
| 账本可达但该行缺失（`absent`）或行存在但坐标残缺（`unavailable`） | `inconclusive` | 缺证据不能当 pass；也不得借 `absent` 冒充环境失败 |
| 未执行 | `uncovered` | 不得写成 passed |

**优先级**：先判环境/依赖是否可用；不可用 ⇒ `environment_failed`。只有依赖可用、但证据缺失或不可读时，才落 `inconclusive`。`failed` 一旦成立不得被后续环境故障改判。

**`unavailable` 的边界**：整请求连不上账本/DB（连接失败、超时、5xx）⇒ `environment_failed`；账本可达、但单条证据行存在且坐标残缺、或该类证据读不出结论 ⇒ 条目级 `unavailable` ⇒ `inconclusive`。两者不得互借，也不得把连接失败写进条目级 `unavailable`。

### 6.2 结论对象

- `conclusion` 只作读面字段：`status`、`reason`、`report_ref`、`report_hash`、`protocol_ref`、`trial_ref`。
- 不新建第二证据账；结论引用既有 OOS 证据行。
- `failed` 必须保留 `overall_pass=false` 与原始指标；不得改写为 `environment_failed`。

### 6.3 与平台/策略分离

- 本切片是 `research_only`：`passed` 也不产生 champion 资格（ADR-052）。
- `failed` 是策略结论；平台侧可据此完成「能诚实产出负结论」的验收。
- `inconclusive` 必须写原因，不能折算成 `passed` 或 `failed`。

## 7. API 最小面

### 7.1 orchestration

| 方法/路径 | 用途 | 纪律 |
|---|---|---|
| `POST /api/research/specs` | 登记 ResearchSpec | 内部写；校验 hash；幂等键 |
| `GET /api/research/specs/{id}/{version}` | 读回 | 只读 |
| `POST /api/research/protocols` | 登记协议 | 创建即冻结；校验全部 refs |
| `GET /api/research/protocols/{id}/{version}` | 读回 | 只读 |
| `POST /api/research/protocols/{id}/{version}/replay` | 按冻结协议启动 replay | 只接受幂等键；拒绝覆盖字段 |
| `GET /api/research/protocols/{id}/{version}/trials` | trial/attempt/计数 | 只读；按创建时间升序 |
| `GET /api/research/trials/{trial_id}` | 单 trial 坐标与状态 | 只读 |

错误码：`unknown_field`、`unknown_enum`、`hash_mismatch`、`ref_not_found`、`ref_hash_mismatch`、`protocol_frozen`、`protocol_version_mismatch`、`trial_budget_exhausted`、`legacy_unfrozen`。

**鉴权**：与既有服务同口径——写端点 `requireAuth`/service token，读端点按现有公开/受保护策略；不新增匿名写面，不把 MCP/Skill 当授权边界。

### 7.2 data

| 方法/路径 | 用途 | 纪律 |
|---|---|---|
| `POST /internal/research/universes` | 登记 UniverseSpec | 内部写；hash 校验 |
| `GET /internal/research/universes/{id}/{version}` | 读回 | 只读 |
| `POST /internal/research/universes/{id}/{version}/resolve` | 解析成员 | 必须带 `as_of`；返回 `retrospective_replay/research_only`、`pit_assertion=not_asserted` |

- **不得复用现有显式 symbols 的 `ResolveUniverse` 结果**：现有路径对显式 symbols 恒返回 `PITEligible=true`（`tellurion-data:internal/store/universe.go`）。研究端点必须走独立的 research-only 分支，返回 `pit_eligible=false`、`pit_assertion=not_asserted`、`registration_mode=retrospective_replay`、`evidence_eligibility=research_only`。
- bar 数据仍由 `ReadBarsAsOf` 执行 PIT；研究端点不新建第二 PIT。
- 缺 listing 数据 → `unavailable`/`inconclusive`，不得默认放行。

### 7.3 analytics

| 方法/路径 | 用途 | 纪律 |
|---|---|---|
| `POST /internal/research/labels` | 登记 LabelSpec | 内部写；hash 校验 |
| `GET /internal/research/labels/{id}/{version}` | 读回 | 只读 |
| `GET /internal/research/labels/{id}/{version}/caliber` | 指标口径引用 | 只回引用，不重算指标 |

### 7.4 agent 消费面

- 复用既有 HTTP 客户端（服务凭证、超时、fail-closed）；不新建跨仓 SDK。
- Agent **只读** orchestration 的 `ResearchSpec` 与 `ResearchProtocol`（按 `protocol_ref` 读取并校验 `content_hash`），用于确认授权、预算与冻结字段；不写研究对象。
- `StartExploreRequest` 增可选 `protocol_ref`；提供时：
  - 协议必须存在且 `content_hash` 一致；
  - 禁止请求里的日期、票池、成本、参数覆盖冻结值；
  - `MaxTries` 受 `trial_budget` 约束。
- 每次 experiment 在 `params` 写 `research_context`；写回失败显式降级/失败，不吞错。
- 无 `protocol_ref` 的旧请求标 `legacy/unfrozen`，保持现有行为但不可晋级。

## 8. 顺次、依赖与发版

| 顺序 | 仓 | 工作 | 门禁 |
|---|---|---|---|
| 0 | contracts | 新增 `research` 纯形状包：四对象 + refs + canonical/hash + Validate + golden（四对象均至少两仓共享：orchestration 生产/读取、agent 读取协议/授权、data/analytics 读取外部引用；ADR-053 D1 的 ≥2 使用方条件成立） | 全量测试、shape/wire 守卫、破坏验证；发 MINOR（预计 `v0.25.0`，以实际 latest tag 为准） |
| 1 | data / analytics（并行） | UniverseSpec / LabelSpec owner 实现 | 全量 build/vet/test；PG 迁移 + 重启读；hash/缺字段/未知键破坏验证 |
| 2 | orchestration | 协议主账 + replay + trial 计数 | 全量测试；PG 腿有 DSN 必跑；复用 `SubmitWalkForward`、core 窗锁；`overall_pass`/成交数从 core `POST /api/walkforward/metrics`（或同一次 WFA 响应）原样读取，不重算指标 |
| 3 | agent | 最小消费 + legacy 适配 | 全量测试 + wire guard；无凭证 fail-closed |
| 4 | core | **不改代码** | 既有 WFA/OOS 端点被 orchestration 复用；e2e 只读 core 指标 |

- 消费者必须使用已发布 tag；**不得用本地 `replace` 冒充已发布依赖**。
- contracts 发版失败或 tag 未推：下游停在「未升级」，不伪造完成；其他独立工作继续。
- 发版由 contracts（及后续 owner 仓）按本设计与自身纪律执行；发版前必须通过 §9 对应验收，tag 未推或仓外 `go get` 失败时如实登记，不得伪造「已发布」。

## 9. 验收

### 9.1 各仓最小验收

| 仓 | 验收 | 破坏验证（必须红） |
|---|---|---|
| contracts | `go test ./...`；四对象 golden（固定 canonical bytes + hash）；未知字段/未知枚举拒绝；数组排序稳定；ref 校验 | 改一个字段但不改 hash ⇒ `TestHashMismatch` 红；去掉未知字段拒绝 ⇒ 红 |
| data | `TestUniverseSpecRegister`、`TestUniverseSpecHashMismatch`、`TestUniverseResolutionRetrospectiveNotPIT`（显式 symbols 也必须是 `pit_eligible=false`/`not_asserted`）、`TestDelistedMembership`、`TestRestartRead`（PG） | 接受 hash 不匹配 ⇒ 红；复用显式 symbols 的 `PITEligible=true` ⇒ 红；去掉 listing 校验 ⇒ 退市后仍入选 ⇒ 红 |
| analytics | `TestLabelSpecRegister`、`TestLabelSpecUnknownReturnDefinition`、`TestLabelSpecHashMismatch`、`TestRestartRead`（PG） | 未知 return definition 放行 ⇒ 红；hash 不匹配放行 ⇒ 红 |
| orchestration | `TestProtocolFrozen`、`TestProtocolHashMismatch`、`TestReplayIdempotent`、`TestTrialRetryCounts`、`TestReplayUsesFrozenPlan`、`TestOOSEvidenceNotDuplicated`、`TestTrialBudgetExhausted` | 重试覆盖旧 attempt ⇒ 计数不增 ⇒ 红；replay 用请求日期覆盖协议 ⇒ 红 |
| agent | `TestExploreProtocolRef`、`TestExploreRejectsProtocolOverrides`、`TestExploreLegacyUnfrozen`、`TestResearchContextInParams`、`TestTrialWritebackFailureVisible` | 旧请求写成 `frozen`/`retrospective` ⇒ 红；覆盖冻结字段仍提交 ⇒ 红 |
| core | 不改代码；e2e 只读 | 不适用（core 不在本切片施工） |

### 9.2 跨仓 e2e

1. 登记 `ResearchSpec` → `UniverseSpec`（50 票，含 20 只退市）→ `LabelSpec` → `ResearchProtocol`，全部 hash 一致。
2. 用协议冻结值重放；`POST /api/research/protocols/{id}/{version}/replay` 返回 `trial_id`/`parent_job_id`。
3. OOS 报告落到既有 `run.run_evidence(kind=oos)`；三态映射读出 `passed` / `failed` / `inconclusive` / `environment_failed`。
4. 重试一次：新 attempt 可见，旧 attempt 保留，预算计数 +1。
5. 旧探索/旧报告读面：标 `legacy/unfrozen`，不可晋级。
6. 在可用隔离栈做一次真实重放；旧 `E-V44-2` 只作基线，**不得冒充本次输出**。缺依赖 ⇒ `environment_failed` 并保留未完成项。

### 9.3 四类破坏验证（与计划对齐）

| # | 破坏 | 必须 |
|---|---|---|
| 1 | 协议字节改动但不换 hash | 提交拒绝（`hash_mismatch`）|
| 2 | 重试不计数 / 覆盖旧 attempt | 计数用例红 |
| 3 | legacy 请求伪装 `frozen`/`retrospective` | 拒绝并保留 `legacy/unfrozen` |
| 4 | OOS 证据 `unavailable` 仍放行 | 结论为 `inconclusive`，不得 `passed` |

## 10. 兼容、回退与风险

### 10.1 兼容

- 旧 run/artifact/evidence 永久可读；新增 `legacy/unfrozen` 标记，不改旧字段语义。
- 旧 `E-V44-2` 报告不改结论、不改数字；新协议只引用它作为研究夹具来源。
- 既有 WFA/窗锁/证据三态/指标权威不变；不建第二 PIT、第二指标、第二证据账。
- 既有 `ai.experiments` / `NumTrials` 语义不变；`research_context` 只作附加坐标。

### 10.2 回退

- 协议登记或 replay 失败 ⇒ 旧路径继续；不切权威、不改旧数据。
- contracts 未发版/未升级 ⇒ 下游停在旧 pin；不伪造「已集成」。
- e2e 缺依赖 ⇒ `environment_failed`；不把未执行写成通过。

### 10.3 风险

| 风险 | 表现 | 防范 |
|---|---|---|
| 回填预注册 | 旧报告被标成 `retrospective` 甚至预注册 | `legacy/unfrozen` 永久可见；四类破坏验证第 3 条 |
| 双账本 | 另建 research evidence 表 | trial 只存坐标；OOS 仍写 `run.run_evidence` |
| 计数造假 | 重试覆盖/隐藏失败 | attempt 只追加；预算只增不减 |
| 结论洗白 | `inconclusive` 当 pass，`failed` 当环境失败 | 三态映射固定；结论对象只读 |
| 依赖冒充 | 本地 `replace` 当已发版 | 只用 tag；发版失败如实登记 |
| 范围膨胀 | M0 顺手做 M1/M2 | 本文不做 `StrategyDefinition`/`PortfolioPolicy`/`ForwardPaper` |

## 11. 明确不做

- 不做 `StrategyDefinition` / `PortfolioPolicy` / `TargetPortfolio`→`RebalanceDecision`→`OrderIntent`（M1）。
- 不做双重复核 / `EvidenceBundle` 完整聚合 / `ForwardPaper` / 自动晋级（M2）。
- 不做双跑切换 / 实际 vs 预期监控 / 再验证 / 退役（M3）。
- 不做 GBDT/DL / 生成式特征 / 路由 / 蒸馏（M4）。
- 不做真钱/XTP、S1 百轮、V2 真栈 V1 补洞；其余五支 V2 分支合并与 kit `v0.8.0` 发版属基线整合会话，不属于 M0 设计范围。
- 不改 V2 计数、不改旧报告结论、不改 Accepted ADR-044~049。

## 12. 跨仓入口

| 仓 | 入口 |
|---|---|
| contracts | [tellurion-contracts](https://github.com/ruoxizhnya/tellurion-contracts) |
| data | [tellurion-data](https://github.com/ruoxizhnya/tellurion-data) |
| analytics | [tellurion-analytics](https://github.com/ruoxizhnya/tellurion-analytics) |
| orchestration | [tellurion-orchestration](https://github.com/ruoxizhnya/tellurion-orchestration) |
| agent | [tellurion-agent](https://github.com/ruoxizhnya/tellurion-agent) |
| core WFA/窗锁 | [tellurion `pkg/backtest/walkforward`](https://github.com/ruoxizhnya/tellurion/tree/main/pkg/backtest/walkforward) |

- 契约形状以 [contracts `run/windowlock.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/run/windowlock.go) 与 [evidence `pack.go`](https://github.com/ruoxizhnya/tellurion-contracts/blob/main/evidence/pack.go) 为准，不复制。
- data PIT 以 ADR-049 与 [data `store/bars.go`](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/store/bars.go) 为准。
- 本文不复制任何 owner 仓的表结构或端点正文。

## 13. 与其它文档

- owner/身份边界：[ADR-053](../adr/adr-053-v3-domain-ownership-and-identity.md)（Accepted，非亲签）
- 平台/策略分离：[ADR-052](../adr/adr-052-platform-acceptance-vs-strategy-promotion.md)
- 阶段进入/出口：[v3-0-migration-plan.md](v3-0-migration-plan.md)
- V3 目标架构：[v3-0-target-architecture.md](v3-0-target-architecture.md)
- V2 基线审查：[V2 进度与 V3 对齐](../reviews/2026-12-06/v2-progress-v3-alignment.md)

## 14. 实施回写（C4，2026-12-07）

> 本节只记录 C1–C4 真实验收暴露的**实施口径差异**，不改变 §2–§9 的契约字段与验收定义。完整结果报告见 [V3 M0 实施结果](../reviews/2026-12-07/v3-m0-result.md)。

### 14.1 真实 replay 的票池口径（与 E-V44-2 夹具不同）

- §1.2 / §9.2 规定首个切片使用 E-V44-2 夹具（50 票：20 退市 / 30 存续）。
- C3 真栈使用 `c3-replay-50-real`（v1，hash `d679161f…`），按真实 `market.stocks` 上市/退市窗口重生成：**50 成员**（按 `delisted_on` 统计：19 退市 / 31 存续；与 E-V44-2 夹具 20 / 30 不一致，未硬凑）。
- C4 首版只读核对：`resolve(as_of=2025-01-02)` 返回 50 成员，其中 **33 `included` / 17 已退市**，`status=ok`、`unavailable_count=0`、四个 research 旗标正确；实际 replay 父作业的 6 个子请求 `stock_pool` 均为 **33** 只。即 **50 票 spec / 33 票当日可用成员**，不是 50 票全部有 bar。
- 因此 C3 的 `avg_test_sharpe=-1.7000` 与 E-V44-2 的 `-1.3683` **不可直接比较**；E-V44-2 仍只作基线，不冒充本次输出。

### 14.2 成本与 seed 未被协议强制

- §2.4 把 `commission_rate` / `slippage_rate` / `seed` 放在 `base_run_spec`，§9.2 要求按冻结值重放。
- C3 真跑发现：orchestration 下发后，core worker 的 `specEnvelope`（`tellurion:internal/orchestrationworker/spec.go`）不接这三个字段，`json.Unmarshal` 静默丢弃；引擎实际取值来自部署配置（`config/analysis-service.yaml` 的 `backtest.commission_rate=0.0003` + contracts `fees.DefaultSlippageRate=0.001`）。
- agent 补做（`603c10e`）把协议冻结的 `commission_rate` / `slippage_rate` **声明进** `locked_params`，但 core 的 `POST /api/backtest` 契约**没有成本字段**，实际生效值仍从 core 部署配置读取；`seed` 在请求体里同样无处可发。这不等于协议强制了成本 / 种子。
- C3 本次数值恰好等于冻结值，但属**部署配置巧合，协议未强制**。重开条件：core 接住三字段（或编排下发 `kind=shadow_spec` 复核实际生效值）。归属 core / C4 交接，不在本设计内改契约。

### 14.3 `environment_failed` 的读面边界

- §6.1 把「DB 故障 / 账本连接失败」列为 `environment_failed`，优先级高于 `inconclusive`。
- C3 真栈实测：停 core 或把 `run.run_evidence` 改名（trial 行可读、账本不可读）时，`GET /api/research/trials/{id}` 返回 HTTP 200 + `environment_failed`，且优先于已成立的 `failed`；但**整库不可达**（停 PG）时该端点先崩在 trial 行读取，返回 HTTP 500 `internal`（`/readyz` 503），不返回结论对象。
- 结论：「账本故障优先」成立的前提是 trial 行可读、账本不可读；整库不可用应按 500 如实暴露，不是 `environment_failed`。已登记在 orchestration `api-schema.md` §9 / `dataflow.md` §9.1。

### 14.4 验收状态（M0 完成；边界不消失）

- 三态中 `failed` / `inconclusive` / `environment_failed` 均有真栈真实触发；`passed` **未取得真实触发**（C3 + 3 条探针共 4 次真跑全 `overall_pass=false`，未继续搜策略；`TestConclusionMapping` 覆盖代码映射）。
- `-race` / 覆盖率已补做：orchestration 全仓无 DSN **55.6%** / 带 DSN **69.0%**（门 51%），两档 `-race` exit 0；`fa496b5` 的 CI Test（真库 + 覆盖率门）/ `-race` / Staticcheck 全绿。agent 全仓 **68.9%**（门 60%），无 DSN `-race` exit 0；但 agent 的 CI Test 在真库腿红，Coverage gate / `-race` 被 skipped；不能把 agent 本机数写成 CI 通过。
- M0 出口 #4（旧 run / artifact / evidence 读面）已由 `7bf832a` 补实现：七处旧读面新增 additive `registration`，旧对象 `legacy_unfrozen` / `legacy=true` / `unfrozen=true` / `promotion_eligible=false`，research 对象取冻结协议原值；`7cd5a0b` 的可读 / 404 / 未回填事实仍成立。详见 §14.8。真栈响应字段因当前栈已回滚未被本轮复验，数据层 43 = 36 research / 7 legacy 已只读 SQL 复核。
- agent 侧 `ResearchContext` 消费已实现（`603c10e`）：`GET /api/explore/runs/{runID}/research-contexts` 真栈覆盖 present / legacy_unfrozen（旧 exp 4 `legacy_unfrozen`、不可晋级；未知 run 返回空集）；`invalid` 与未装配 / 读库失败两条 503 仍只有单测。
- 结论：M0 出口 5 条均 done（#1 带边界）；阶段门 #6 由 `fa496b5` 六条 registration mutation + Staticcheck 转绿补齐（§14.9），7 条全部 done，按 `05` §8 **M0 完成**。M0 完成不自动授权 M1；§14.5 / §14.6 的 legacy 锁来源与冻结策略消费仍是 M1 前置。

### 14.5 legacy 回测的锁值来源未裁决

- `603c10e` 真栈发现：core 自 V-40.P2 起缺 `locked_params` 即 400 `params_unlocked`；协议轮次可原样声明冻结的 `fill_timing` / `slippage_rate` / `commission_rate`，但 **legacy 轮次没有冻结口径可声明**，agent 不代填，因此 legacy 回测仍跑不通。
- 处置未定：legacy 锁值只能来自①部署配置声明、②技能显式声明、③显式拒绝（让 legacy 回测保持不可执行）。这是产品/契约裁决，不是 agent 单侧能自补的默认值。
- 在裁决前，报告只能写「协议轮次回测已真跑通；legacy 轮次未跑通」，不得写成全部回测可用。

### 14.6 冻结策略标识未被 agent 消费

- §2.4 / §7.4 要求 agent 按冻结 `base_run_spec.strategy=momentum` 重放；实跑 `603c10e` 的 core 日志显示 `strategy=expression_template`，即 **冻结的策略标识在 agent 侧未被消费**。
- agent 的 `CheckOverrides` 只覆盖日期 / 票池 / lookback / 预算，不校验 `strategy`；这不是「参数一致」就能替代的，因为实际执行策略与冻结协议不同。
- 与 M1 入口「策略身份缺口有解」相关：在 M1 之前，agent 要么消费冻结策略，要么显式拒绝不支持的策略，二选一；不得用 `expression_template` 的结果冒充 `momentum` 重放。

### 14.7 core 路由能力表缺口

- core 开全闸（真 `JWT_SECRET` + 服务令牌）后，orchestration 的 OOS 证据腿读 `GET /api/backtest/{id}/report` 被能力闸拒：`no_capability_for_route`。该路由不在 core 分析面能力表内。
- 这不是 orchestration 的鉴权错误；是 core 路由能力表 / 服务令牌 capability 的登记缺口。需 core 补表（或给出替代端点）后重验该腿；补前不能把全闸下的 OOS 证据腿写成通过。
- 归属 core，本设计不改 core 能力表；C4 只登记。

### 14.8 旧读面 registration 标记（M0 出口 #4 补实现，`7bf832a`；证据 `fa496b5`）

- `7bf832a`（15 文件 / 5 新增）在七处旧读面新增 additive `registration`：`GET /api/runs/jobs`（列表逐行）、`/api/runs/jobs/{id}`、`/{id}/provenance`（`ProvenanceView` 原样内嵌 + 新键）、`/{id}/evidence`、`/{id}/evidence-attempts`、`/{id}/evidence-pack`（200 / 503 都带）、`GET /api/runs/parents/{id}`。
- 判据只有一条：`run.research_trials` 是否命中对象坐标（`run_id` 或 `parent_job_id`）；命中取该坐标最新 attempt 的 trial，并读冻结协议原值；不靠证据 `kind` 或时间猜。
- 旧对象：`registration_mode=legacy_unfrozen`、`legacy=true`、`unfrozen=true`、`promotion_eligible=false`、`reason=no_research_registration`，`evidence_eligibility` 省略；research 对象：`registration_mode` / `evidence_eligibility` 取协议原值（本次 `retrospective_replay` / `research_only`），`legacy=false`，`trial_id` 指向最新 attempt，`reason=not_promotion_eligible`。
- 判不出来（store 未实现坐标查询 / research 未装配 / 账本读失败 / 协议读不回）一律保守 legacy + 可区分 `reason`（`research_ledger_unconfigured` / `research_ledger_unreachable` / `research_protocol_unreachable`），旧读面仍 200；代价是账本不可达期间 research 对象会被误标 legacy，不反向洗白。
- 真栈数据层：旧 run `59c65db6…` / 旧父 `1354572c…` 无 trial；研究 run `7eaeb615…` / 研究父 `6333e5fb…` 有 trial；43 jobs = 36 research / 7 legacy。施工时 true stack 使用 `m0-legacy` 覆盖层；当前 18308 已回滚基线，响应字段未复验。
- 测试：`internal/research` 7 条 `TestRegistration_*`、`internal/httpapi` 4 条 `TestRegistration_*`、`internal/pgstore` 的 `TestPGResearchTrialsByCoordinates`；C4 第三版在 `7bf832a`、第四版在 `fa496b5` 的临时快照实跑全量 test / `-race`（无 DSN）与 PG 腿均通过。CI `fa496b5` 的 Test / 覆盖率门 / `-race` / Staticcheck 全绿；`7bf832a` 的 Staticcheck 红已由 `fa496b5` 清除。
- **边界（不推翻 M0 完成）**：`evidence-pack` 503 分支的 `registration` 未单独断言；当前 18308 已回滚基线，响应字段未复验；worker claim / skills 读面不在本集合。

### 14.9 阶段门 #6 破坏验证与 Staticcheck（`fa496b5`）

- `fa496b5`（`origin/main`，3 文件 / +173−11）是 `7bf832a` 的 fast-forward：只删除两处 Staticcheck U1000 测试帮助符号（`stringScalar` / `testLockedParams`），并新增 [`mutation-registration.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/mutation-registration.log)。
- 六条破坏验证均在独立 detached worktree 执行「基线 SHA256 → 改坏 → 真红 `exit 1` + FAIL → 逐字节还原 → 基线 SHA256」；还原后四文件 `sha256` / `git hash-object` 与基线一致，worktree `git status` 空，共享 checkout 未触碰。

| 编号 | 改坏点 | 红用例（摘要） | 改坏态 SHA256 | 还原后 = 基线 |
|---|---|---|---|---|
| M1 | `Registrations` 的 `if !hit` → `if hit` | research 5 条；httpapi 六读面 + research 对象误标 | `38b20441…dffa4` | `7d2e7033…07bd7` |
| M2 | `LegacyRegistration` 的 `Legacy` / `Unfrozen` 翻 `false` | research 5 条；httpapi 3 条（含六读面） | `535d3a61…add9b5` | `7d2e7033…07bd7` |
| M3 | `CheckPromotionEligibility` 开头 `if true { return nil }` | 读面 `promotion_eligible` + `TestLegacyUnfrozenCannotBePromoted` 同红 | `f6dbd8a5…a57222` | `b0826be5…39d4d3` |
| M4 | 账本读失败不再保守 legacy | research / httpapi 各 1 条；GET 仍 200，标记红 | `db323aaa…bc1112` | `7d2e7033…07bd7` |
| M5 | `registrationOf` 的 `s.rsvc == nil` 不再保守 | `TestRegistration_WithoutResearchStoreIsConservative` | `f51983c0…98ab5e` | `5ca2a78a…77056d` |
| M6 | PG `TrialsByCoordinates` 的 run 轴改恒假 | `TestPGResearchTrialsByCoordinates`（真库腿） | `acd9f061…f17afca` | `3b4ef937…603da0` |

- M3 的同一改坏同时打红读面 `promotion_eligible` 与 409 `legacy_unfrozen` 的判据 `TestLegacyUnfrozenCannotBePromoted`，证明两者同源；M4 的红的是标记而非状态码（GET 仍 200），符合「账本坏了读面不塌」。
- 破坏项 M1 还原时曾 `cp` 同名 basename 的错备份，被编译错误当场拦下，随即在验证专用 detached worktree 用 `git checkout` 纠正并 hash 核回基线；共享 checkout 未受影响，log 已如实记录。
- **Staticcheck**：删除的两个符号在仓内零残留引用；`NewStringScalar` 生产函数未动。C4 第四版在 `fa496b5` 临时快照跑 `staticcheck` v0.8.2 EXIT=0；CI [run 47850192948](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47850192948) completed / success，所有步骤（含 Staticcheck）全绿。
- 结论：阶段门 #6 转 **done**；M0 出口 5 条 + 阶段门 7 条全部 done，M0 完成。M1 仍需单独授权。
