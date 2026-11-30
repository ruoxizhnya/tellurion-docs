# ADR-050 · 合约与数据模型：`Instrument` / `Contract` / `TermStructure` / `ClauseState`

- **Status**: **Draft（待主任签）** —— 本条是 `I-V16.P6` 的 ADR 门禁：**未 Accepted 不施工**（D-14/D-15/D-16/D-20 的实施以本条 Accepted 为前提）
- **Date**: 2026-12-01
- **Deciders**: 主任（四类型字段集与冲突判定口径的最终裁决）；执行侧取证（现有 schema 与代码实测）
- **Related**: V-16；`docs/design/v2-0-vision-register.md` §V-16；`docs/design/v2-0-high-level-design.md` §V-16（P1 统一数据模型、P2 现有资产补项、P3 新资产类别、P6 ADR 门禁）；`docs/design/v2-0-implementation-design.md` `I-V16.P1` / `I-V16.P2` / `I-V16.P3` / `I-V16.P6`；ADR-047（存储拓扑，物理落点归它）；ADR-043（provenance 与数据集身份）；ADR-049（PIT 单一实现）；ADR-051（文件湖列式依赖）
- **Supersedes**: n/a。本条不推翻任何既有 ADR；只把「数据模型从『标的 + 日频 OHLCV』扩成含合约/条款/期限结构」这件事的形状、冲突口径与落库映射写死。

---

## 1. 背景与问题

今天的 data 模型只有「标的 + 日频 OHLCV」：`market.stocks` 承载标的（`symbol` 主键、`exchange`、`list_date`、`delist_date`、`status`），`market.ohlcv_daily_qfq` / `market.ohlcv_minute` 承载价量，财报/估值/分红等按表平铺。**没有任何合约、条款或期限结构的表达**：

| 事实（2026-12-01 实测） | 证据 |
|---|---|
| data 与 contracts 两仓都没有 `Instrument` / `Contract` / `TermStructure` / `ClauseState` 类型 | `tellurion-data`、`tellurion-contracts` 全仓 grep 四类型 0 命中 |
| 标的表无 `asset_class` / `board` / `currency` / `lot_size`，只有 `symbol`+`exchange`+`industry`+`status` | `tellurion-data:internal/schema/market.go:17-31` |
| 期权/可转债/国债期货三类新资产在 V-16.P3 被点名，但当前无任何声明文件 | `tellurion-data:internal/ingest/declarations_*.go` 12 个声明文件无 options/convertible/futures |
| 设计明确「新资产类别先立数据模型 ADR，再做采集与回填；禁止用宽表硬塞」 | `v2-0-high-level-design.md:504`（V-16.P6） |

若直接把期权链路塞进宽表（或给 `market.stocks` 加一堆可空列），后果是：合约到期/行权/条款状态只能用静态字段近似，事件时点无法表达，PIT 无法判定，回测会把「当时不存在的合约」放进池子。这正是 V-16.P6 要求先立 ADR 的原因。

## 2. 决策

### D1 · 四类型是唯一逻辑模型；`Event` 不新立第五类型

数据模型由四个结构承载：

- **`Instrument`（标的）**：基础身份与可交易窗口；
- **`Contract`（合约）**：从标的派生的、有到期与乘数的可交易对象；
- **`TermStructure`（期限结构）**：某一时点上「期限 → 值」的曲线点；
- **`ClauseState`（条款状态机）**：合约条款在时间轴上的状态与证据。

`Event`（公告/日历）在 V-16.P1 里同列，但**不新立第五类型**：公告落 `market.announcements`、交易日历落 `market.trading_calendar`，两者已是现行 A 集表且带独立可见时点；把 Event 抽象成第五类型只会造出第二套写面（与 ADR-037「不设跨上下文写者」同向的纪律）。`ClauseState` 与 `Contract` 通过 `evidence_ref` 指向公告行来建立事件证据链。

### D2 · 字段集（逐类型）

字段集的约束：**必填字段缺失即拒绝构造**；可空字段缺失必须以 `NULL` 落库，不得用 0 / 空串近似（与 `internal/schema/market.go` 现有口径一致）。

**`Instrument`**

| 字段 | 必填 | 语义 |
|---|---|---|
| `instrument_id` | 是 | 稳定身份（建议 `exchange:symbol`，与 `market.stocks` 的 `symbol` 建立一一映射） |
| `symbol` / `name` | 是 | 交易代码与名称 |
| `exchange` | 是 | SSE / SZSE / BSE / 境外交易所代码 |
| `asset_class` | 是 | `equity` / `etf` / `index` / `option` / `convertible_bond` / `treasury_future` / `overseas_index` |
| `currency` | 是 | ISO 4217（CNY / USD / HKD） |
| `status` | 是 | `active` / `suspended` / `delisted` |
| `board` | 否 | 主板 / 创业板 / 科创板 / 北交所 |
| `lot_size` | 否 | 最小交易单位 |
| `industry` | 否 | 沿用现行 `market.stocks.industry` |
| `list_date` / `delist_date` | 否 | 可交易窗口（界定 as-of 池子） |

**`Contract`**

| 字段 | 必填 | 语义 |
|---|---|---|
| `contract_id` | 是 | 合约身份（交易所内唯一） |
| `instrument_id` | 是 | 标的引用（指向 `Instrument`） |
| `contract_type` | 是 | `option` / `convertible_bond` / `treasury_future` |
| `multiplier` | 是 | 合约乘数（>0） |
| `currency` | 是 | 结算币种 |
| `maturity_date` | 是 | 到期日 |
| `strike` / `exercise_style` | 否 | 行权价与欧式/美式（仅期权） |
| `settlement` | 否 | 实物 / 现金交割 |
| `issue_date` / `last_trade_date` | 否 | 发行日与最后交易日 |
| `terms_version` | 否 | 条款版本（条款变更时递增） |

**`TermStructure`**

| 字段 | 必填 | 语义 |
|---|---|---|
| `curve_id` | 是 | 曲线身份（如 `treasury_cn_ytm`、`option_iv_50etf`） |
| `instrument_id` | 是 | 曲线所属标的/合约 |
| `as_of` | 是 | 观测时点（PIT 锚点） |
| `tenor` | 是 | 期限（`1M`/`3M`/到期日等，口径由 `curve_id` 声明） |
| `value_kind` | 是 | `yield` / `price` / `iv` |
| `value` | 是 | 曲线值 |
| `source` | 是 | 数据来源 |

**`ClauseState`**

| 字段 | 必填 | 语义 |
|---|---|---|
| `contract_id` | 是 | 条款所属合约 |
| `clause_type` | 是 | `downward_revision`（下修）/ `forced_redemption`（强赎）/ `put_back`（回售）/ `conversion`（转股） |
| `state` | 是 | `pending` / `triggered` / `exercised` / `expired` |
| `as_of` | 是 | 状态生效时点（PIT 锚点） |
| `version` | 是 | 同一条款的修订版本（递增，不覆盖历史） |
| `trigger_rule_id` | 否 | 触发规则标识（阈值口径版本化） |
| `evidence_ref` | 否 | 公告/事件行引用（`market.announcements.ann_id`） |

`state` 只允许通过**带 `evidence_ref` 的迁移**推进到 `triggered` / `exercised`；没有证据的状态变更拒绝入库（「静态字段近似」是本 ADR 要消灭的形态）。

### D3 · 冲突判定：同 ID 不同语义一律拒绝迁移

| 冲突 | 判定 |
|---|---|
| 同一 `instrument_id` 的 `asset_class` / `currency` / `exchange` 与既存行不同 | 拒绝迁移（需人工裁决：新 ID 或更正源） |
| 同一 `contract_id` 的 `contract_type` / `multiplier` / `maturity_date` 与既存行不同 | 拒绝迁移 |
| `ClauseState` 同 `(contract_id, clause_type, as_of)` 但 `state` 不同 | 拒绝迁移（修订必须递增 `version`，不得改写同一时点） |
| `TermStructure` 同 `(curve_id, instrument_id, as_of, tenor)` 但 `value` 不同 | 拒绝迁移（跨源差异由 `source` 参与身份，不做后者覆盖前者） |

拒绝迁移 = 返回错误并保留既有行，**不做 upsert 覆盖**：模型冲突是数据事故，不是更新。

### D4 · 与 `market.*` 表的映射

| 类型 | 落点 | 方式 |
|---|---|---|
| `Instrument` | `market.stocks` | **扩列**：`asset_class` / `currency` / `board` / `lot_size`（`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`，沿用 `market.go:31` 的 `delist_date` 前滚先例）；`instrument_id` 与 `symbol` 一一映射，不新增第二张标的主表 |
| `Contract` | `market.contracts`（新表） | 新增；`contract_id` 主键，`instrument_id` 外键语义（不建 FK 约束，写侧校验） |
| `TermStructure` | `market.term_structure_points`（新表） | 新增；主键 `(curve_id, instrument_id, as_of, tenor, source)`；是否建 hypertable 由 ADR-047 的判据决定，**本条不裁** |
| `ClauseState` | `market.clause_states`（新表） | 新增；主键 `(contract_id, clause_type, version)`，`as_of` 建索引 |
| `Event` | `market.announcements` / `market.trading_calendar` | 复用，不新建 |

全部 DDL 必须走 `internal/schema/market.go:12 MarketStatements()` 唯一出口并保持「两次调用逐字节相同」的有序幂等（`I-V16.P1` 的验收口径）。

### D5 · 与 ADR-047 的边界

- 本条只定**逻辑模型**（类型、字段、冲突、映射关系），**不裁物理存储形态**；
- `market.term_structure_points` 是否建 hypertable、是否进 Parquet 文件湖，由 ADR-047 与 `I-V04.P2` 的判据决定；
- 本条不得被解读为「宽表硬塞」的许可：四类型各自成表，禁止把期权/可转债字段平铺进 `market.ohlcv_*`。

### D6 · 门禁

- 本条 **Accepted 之前，D-14/D-15/D-16/D-20 一律不施工**（V-16.P6 原文「未 Accepted 不施工」）；
- D-14 的 Go 类型落 `tellurion-data:internal/schema/contract.go`，四类型字段集必须与本 ADR §D2 **逐字段一致**；不一致时先改 ADR（或走新 ADR），不许「代码先行、文档后补」；
- 新资产类别的具体采集与回填（期权 IV 曲面、可转债条款源、国债期货）仍各归其任务单，本条只提供模型前提。

## 3. 可证伪验收（D-14 落地时执行）

| 判据 | 失败含义 |
|---|---|
| 四类型可构造且必填字段校验生效（缺必填即拒绝） | 字段集未落实 |
| 同 ID 不同语义迁移返回错误（四条冲突各一例） | 冲突判定未落实 |
| `MarketStatements()` 两次调用逐字节相同，且包含四类新表/新列 | DDL 出口漂移 |
| 四类型 Go 字段与本 ADR §D2 逐字段对应（评审逐条对表） | 文档与实现不一致 |

## 4. 后果与风险

- **正面**：期权/可转债/国债期货有了可落库的形状，条款状态可审计，PIT 有锚点；`market.stocks` 扩列而不新建第二张主表，避免标的身份双真相。
- **代价**：`market.stocks` 扩列需要既有库前滚（无通用 ALTER 通道，沿用幂等 ADD COLUMN）；四张新表带来迁移与写侧校验成本。
- **风险**：`strike`/`exercise_style` 等期权专属字段留在 `Contract` 上会让可转债/国债期货行出现恒空列。本条接受该代价（保持四类型口径、避免三套合约表）；若未来期权条款显著膨胀，另立 ADR 拆子表。

## 5. 待主任裁决的开放项（本 ADR 保持 Draft 的原因）

1. **状态签署**：本条需主任签后才转 Accepted；转 Accepted 只需把文首 `Status` 改为 `Accepted` 并在 `docs/ADR.md` 索引行同步（不改正文）。
2. **`contract_id` 是否包含 `exchange` 前缀**：当前建议「交易所内唯一、跨所不保证唯一」；若要求全局唯一，需在 D2 明确拼接规则。
3. **`TermStructure.tenor` 的表示**：字符串（`1M`/`3M`）还是到期日；两者对曲线插值的影响不同，需在施工前定口径。
4. **`ClauseState` 的 `state` 枚举是否够用**：下修/强赎/回售/转股四类条款是否还需要 `announced`（已公告未触发）态。
5. **`asset_class` 与 `board` 的取值集**是否要并入 `tellurion-contracts` 的跨仓枚举（当前只落 data 仓内部）。

> 以上五项不阻塞本条立案，但**阻塞 D-14 的施工**：D-14 开工前五项必须有结论（裁决入本条正文或另立 ADR）。
