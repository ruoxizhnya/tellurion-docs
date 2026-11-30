# ADR-050 · 合约与数据模型：`Instrument` / `Contract` / `TermStructure` / `ClauseState`

- **Status**: **Accepted**（2026-12-01；**经主任授权本轮代裁、非亲签** —— 授权来源与五项裁决见 §5·R1~R5）
- **Date**: 2026-12-01
- **Deciders**: 主任（本条授权代裁，并为四类型字段集与冲突判定口径的最终裁决方）；**本轮五项开放口径由执行侧按该授权代为裁决**（授权来源：主任 2026-12-01 会话指令「ADR-050 我来授权定案，按这个落」）。**本记录不是主任亲签**，代裁结论与理由见 §5，主任可随时以新 ADR/ODR 修订。
- **Related**: V-16；`docs/design/v2-0-vision-register.md` §V-16；`docs/design/v2-0-high-level-design.md` §V-16（P1 统一数据模型、P2 现有资产补项、P3 新资产类别、P6 ADR 门禁）；`docs/design/v2-0-implementation-design.md` `I-V16.P1` / `I-V16.P2` / `I-V16.P3` / `I-V16.P6`；ADR-047（存储拓扑，物理落点归它）；ADR-043（provenance 与数据集身份）；ADR-049（PIT 单一实现）；ADR-051（文件湖列式依赖）
- **Supersedes**: n/a。本条不推翻任何既有 ADR；只把「数据模型从『标的 + 日频 OHLCV』扩成含合约/条款/期限结构」这件事的形状、冲突口径与落库映射写死。

---

> **状态说明（2026-12-01）**：本条已生效。`I-V16.P6` 的 ADR 门禁对 D-14/D-15/D-16/D-20 的阻塞状态改为「**已裁决、可施工**」，施工以 §2 的字段集与冲突判定、§5 的五项裁决为准；实施若与本条不符，先改 ADR（或另立 ADR），不许代码先行。数据清单的定案程度见 §6（**尚未定案**，待 W3 逐条对表）。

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

- 本条已 **Accepted**（2026-12-01，授权代裁）：D-14/D-15/D-16/D-20 的施工阻塞状态为「已裁决、可施工」，以 §2 + §5 的口径为准；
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

## 5. 五项开放口径的裁决（授权代裁，非主任亲签）

> 裁决时间 2026-12-01。每条写「裁决 / 依据 / 被否方案」，依据只认四条：内容寻址身份、PIT 可见性、fail-closed、不为迁就实现改目标。主任可随时以新 ADR/ODR 修订，修订须逐条对表。

**R1 · 状态与授权：转 `Accepted`，注明授权代裁、非亲签**

- **裁决**：文首 `Status` 记为 `Accepted`，并写明「经主任授权本轮代裁、非亲签」（同 ADR-042 口径），同步 `docs/ADR.md` 索引行。
- **依据**：主任 2026-12-01 会话指令明确授权定案；`I-V16.P6` 的门禁目的是「无模型先采集」而不是签字仪式，保持 Draft 只会继续阻塞 D-14/D-15/D-16/D-20。
- **被否**：保持 Draft 等亲签 —— 阻塞面无实际收益，且与 ADR-042 已确立的「授权代裁 + 注明来源」先例不一致。

**R2 · `contract_id` 的全局性：`<exchange>:<symbol>` 全局唯一**

- **裁决**：`contract_id` 必带交易所前缀，格式 `<exchange>:<symbol>`，**全局唯一**；D2 的 `contract_id` 语义按此落地，跨所同名不冲突。
- **依据**：内容寻址身份 —— id 一旦进主键与冲突判定，就必须自足；fail-closed —— 只在所内唯一时，任何漏带 `exchange` 的读面都会静默取到另一交易所的同名合约，属于「错了也不报」。
- **被否**：「交易所内唯一、跨所不保证」—— 把消歧责任推给每个调用方，冲突判定 D3 也会因缺维度而失效；跨境/跨所合并时无法回溯。

**R3 · `TermStructure.tenor` 的表示：固定词表 + `expiry:` 到期形式**

- **裁决**：`tenor` 用固定词表 `1M/3M/6M/1Y/2Y/5Y/10Y/30Y`；到期型曲线用 `expiry:<YYYY-MM-DD>`；禁止自由文本。曲线插值只在读面做，存储层不插值。
- **依据**：PIT 与可复现 —— 同一 `(curve_id, instrument_id, as_of, tenor)` 必须能逐点比对；内容寻址 —— 字符串进主键，同义不同写会造出重复点；fail-closed —— 词表外取值拒绝入库。
- **被否**：纯到期日 —— 到期日随合约滚动，主键随时间漂移，历史点不可比；自由文本 —— `3M`/`3m`/`0.25Y` 等价异写无法归一（归一就要在存储层写映射，等于第二套词表）。

**R4 · `ClauseState.state` 是否加 `announced`：加，四态扩五态**

- **裁决**：枚举扩为 `announced`（已公告未触发）/ `pending` / `triggered` / `exercised` / `expired`；迁移路径 `announced → pending|triggered → exercised|expired`，迁到 `triggered` 及之后必须带 `evidence_ref`。
- **依据**：PIT —— 强赎/下修的「公告日」与「触发日」之间正是前视高发窗口，缺这一态就只能把公告日信息塞进 `triggered`，等于把未来信息提前；fail-closed —— 无证据不得推进状态。
- **被否**：维持四态、靠 `evidence_ref` 粗表 —— 无法区分「已公告未触发」与「已触发」，回测会把公告当触发。

**R5 · `asset_class` / `board` 是否并入 contracts 跨仓枚举：本轮不并入**

- **裁决**：先落 data 仓内部词表（`internal/schema/contract.go`）；只有当 core/risk 的读面真实消费这两个字段时才升为 `tellurion-contracts` 契约（届时另立 ADR + 发版）。
- **依据**：最小复杂度（不为假设的未来需求造抽象）；跨仓契约一改就要 tag + 7 仓 bump，而当前无消费方；与 ADR-043/ADR-046「先升读者」的边界一致。
- **被否**：现在就并入 —— 空转的跨仓枚举会锁死词表，每次增补都要全链升版，且没有任何用例能证明它必要。

**D-14 阻塞状态**：以上五条裁决落地后，D-14/D-15/D-16/D-20 的阻塞状态为「**已裁决、可施工**」；施工侧对 R2/R3/R4 的落地点分别是 `Contract.contract_id` 拼接、`TermStructure.tenor` 词表校验、`ClauseState.state` 五态迁移校验。

## 6. 数据清单的定案程度（不得读作已定案）

本条涉及的 24 项数据清单（`internal/catalog` 的目录矩阵）是**可取证构造**，不是已定案的国标口径：

- 构造口径写在 data 仓 `reports/v2/E-V05-1/report.md` §1：已接入项取自现网实测的 wire 数据类型与 `market.*` 表，未接入项取设计文档点名的缺口（V-16.P2/P3、V-31.P1、V-32.P1）；
- **待 W3 数据宽度评审逐条对表**后才算定案；对表结论回写 `report.md` 与目录矩阵，不回改本条 §2 的四类型字段集（那是模型，不是清单）；
- 本条只保证「模型能承载清单里的每一类」，不保证「清单里的 24 项就是最终 24 项」。
