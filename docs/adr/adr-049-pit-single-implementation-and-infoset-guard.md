# ADR-049 · PIT 单一实现与信息集类型约束：data 读面执行，core 只做 fail-closed 断言

- **Status**: **Accepted**（2026-12-01；主任指令「V2.0 设计链六条关键决策立 ADR，按 vision 优先裁决，状态 Accepted」，本记录按该授权落裁）
- **Date**: 2026-12-01
- **Deciders**: 主任（裁决口径与验收标准）；执行侧研究（代码取证与迁移拆单）
- **Related**: V-23 / V-30 / V-32 / V-40；`docs/design/v2-0-vision-register.md` §V-23、§V-30；ADR-042（只读快照与粗筛边界，D10 已裁「导出即 PIT 快照」）、ADR-043（provenance）；`tellurion-data:internal/schema/visible_at.go`、`tellurion:cmd/analysis/p1a_visible_at_test.go`
- **Supersedes**: n/a。不推翻 ADR-042 D10；本条把「PIT 的唯一执行点」与「core 的类型约束」写死。

---

## 1. 背景与问题

V-23 要求「可见性口径只定义一次，回测与实盘走同一个 PIT 闸门；闸门不能被普通配置关闭」；V-30 又要求「缺数据时保守降级，且降级显式可观测」。设计链把 `PitGate` 同时写成 core 的组件与 data 读面的能力，但没有裁决**谁是唯一执行点**。如果 core 再实现一遍三套 `visible_at` 规则，就会出现两个闸门、两套默认值，回测与实盘各走一套——这正是 V-23 判据③要禁止的。

## 2. 事实与取证（2026-12-01 实测）

| 事实 | 证据 |
|---|---|
| `visible_at` 的三套规则与全局兜底**只在 data** 实现 | `tellurion-data:internal/schema/visible_at.go:12-27`（A 集 12 张：加 `visible_at` 列）、`:35-44`（B 集 2 张：`market_activity` / `quant.macro_series` 承认现成 `as_of`）、`:49-64`（C 集：明确在门外的表；`stock_fundamentals` 用生成列 `available_date = COALESCE(ann_date, trade_date)`）、`:230`（`global_ohlcv` 用 `ingest_time`） |
| 现行口径已明确「core 不判 `visible_at`，委托给 data 读面」 | `tellurion:cmd/analysis/p1a_visible_at_test.go:4-33`（注释与断言逐字写明） |
| core 代码里**没有** `PitGate` / `pitGate` 实现 | `tellurion` grep 0 命中 |
| ADR-042 D10 已裁「导出即 PIT 快照」并「复用 data 的 visible_at，不另造框架」 | `adr-042-readonly-snapshot-and-coarse-screening-boundary.md:93-103` |
| core 不持有股票行情原始表（`market.ohlcv_*` / 分钟 / 实时行情等 owner=data；core 仅自持 `market.index_daily` 指数表） | `tellurion:docs/ARCHITECTURE.md:157,172-176` |
| 设计让 `PitGate` 既出现在 core 组件清单，又要求 data 读面过滤 | `v2-0-implementation-design.md` V-23.P2/P4；审查 D-04 |

## 3. 候选与判定

| 候选 | 做法 | 判定 |
|---|---|---|
| A · data 读面唯一执行 + core 类型约束/失败断言 | 过滤在 data（SQL/读 API）；core 的 `InfoSet` 只接受带 `visible_at` 的值，边界断言违规即失败 | **采纳** |
| B · core 成为主闸门 | core 拿原始数据，自己应用三套规则 | 否决（§5.1） |
| C · data 与 core 各一套闸门 | 两边都过滤，互为兜底 | 否决（§5.2） |
| D · 只保留 data 过滤，core 无类型约束 | 今天能跑，但未来新增原始表访问/旁路无法在边界发现 | 否决（§5.3） |

## 4. 决策

**D1 · PIT 的唯一执行点是 data 读面。**

所有行情/财务/治理数据的可见性过滤在 data 的读面完成（SQL 或读 API）；core 不持有原始表、不在 core 内重写三套规则。`PitGate` 作为**执行组件**属于 data，不属于 core。

**D2 · core 侧只保留 `InfoSet` 类型约束与 fail-closed 断言，不保留第二套过滤器。**

- core 的 `InfoSet` / 因子求值输入只接受带 `visible_at` 的值；没有 `visible_at` 的值在类型层不可构造。
- core 在边界做**后置断言**：若 data 返回了 `visible_at > decision_time` 的行，run/决策**失败**（fail-closed），不得静默过滤、不得 clamp、不得用默认值。
- 断言的谓词与 data 的过滤谓词同源：`visible_at <= as_of` 的语义只定义一次（contracts 的纯形状/常量或 data 的 schema 契约），data 的 SQL 必须用该谓词的测试向量验证；core 不引入第二套默认值或容差。
- 为避免名字误导，core 侧不新建叫 `PitGate` 的过滤器；core 的类型/断言按 `InfoSet` 命名。`PitGate` 专指 data 的执行组件。

**D3 · 回测与实盘走同一个读面、同一个谓词，闸门不可配置关闭。**

- 回测与实盘的取数都必须经过 data 读面；不得为实盘另开一条「已知可见」的旁路。
- 不提供「关闭 PIT」的普通配置项；研究沙箱若需要显式绕过，必须是独立进程/独立数据集，并在 provenance 标注 `pit_bypass=research_sandbox`，不得与 V1 回测/生产共用同一路径（V-30 判据 3）。

**D4 · 缺失与降级必须显式。**

- data 读面不可用、`visible_at` 缺失/非法、时钟无法判定：一律 fail-closed 或按 V-30 的保守降级显式记录；不得静默返回空集当作「没有数据」。
- 降级必须出现在 run provenance 与告警中；「未覆盖」不得写成「通过」。

**D5 · 海外数据的 `ingest_time` 是「已知边界」，不是「盘前可见」。**

- `global_ohlcv.visible_at = ingest_time` 是 data 侧的显式声明：它满足「摄取后可见」，不满足「公告/盘前可见」。
- V-32 的「盘前可见」判据在海外数据上标为**未覆盖**，直到 data 提供真实的公告/可见时间；不得用 `ingest_time` 冒充盘前可见。

**D6 · 与 ADR-042 D10 的关系。**

导出/快照继续复用 data 的 `visible_at`，不另造 PIT 框架；本条的「data 唯一执行 + core 断言」是 D10 的施工化，不改变其语义。

## 5. 被否决的方案与理由

### 5.1 否决「core 成为主闸门」

- core 不持有股票行情原始表（`market.ohlcv_*` 等 owner=data，core 仅自持 `market.index_daily`），要成为主闸门就得把数据所有权搬回 core，或让 core 复制三套规则；前者违反 schema 单写者，后者是第二套实现。
- 与现行已验收行为相反（`p1a_visible_at_test.go` 明写 core 不判 `visible_at`）；改主闸门等于推翻既有验收基线。

### 5.2 否决「data 与 core 各一套闸门」

- 两套规则会漂移：同一行可能 data 放行、core 拒绝（或反之），回测与实盘各走一套，V-23 判据③失效。
- 两套默认值/容差会让「哪套算数」不可判定；审计无法定位是数据侧还是 core 侧放过了未来数据。

### 5.3 否决「只保留 data 过滤、core 无类型约束」

- 今天没有 core 原始表访问，不代表明天没有；没有类型约束，新增旁路不会被发现。
- V-23 要求「闸门不能被普通配置关闭」；core 侧的 fail-closed 断言是这条要求的边界证据，不是重复过滤。

### 5.4 否决「提供 PIT 开关」

- 普通配置能关闸门 = 直接违反 V-23 判据③；研究沙箱只能走显式隔离路径，不能共用生产/回测路径。

## 6. 后果与验收

- **解锁的**：V-23 的「唯一口径 + 同一闸门」有唯一执行点；V-30 的降级可观测有边界；V-32 的海外盘前可见有诚实的「未覆盖」口径。
- **代价**：core 需补 `InfoSet` 类型与边界断言；data 读面需提供可测试的谓词向量；研究沙箱需要独立路径与 provenance 标记。
- **验收（可证伪）**：
  1. 同一 `as_of` 下，回测与实盘从 data 读面拿到同一可见集；改任一侧的谓词 ⇒ 用例红。
  2. core 构造一行 `visible_at > decision_time` ⇒ run 失败；把断言改成静默过滤 ⇒ 用例红。
  3. 去掉 data 的 `visible_at` 过滤（返回全量）⇒ core 边界断言命中，run 失败。
  4. 海外 `global_ohlcv` 的 V-32 盘前判据为「未覆盖」；把它标成「通过」⇒ 验收红。
- **不做**：本条不施工、不改设计文档；`InfoSet` 类型、data 谓词向量与工单由后续实现设计承接。

## 7. 与既有决策的关系

- **ADR-042**：D10 的「导出即 PIT 快照、复用 visible_at」不变；本条把它落到「data 执行、core 断言」。
- **ADR-043**：provenance 需记录 `pit_bypass=research_sandbox`（若发生）与数据可见性声明；不影响 `dataset_snapshot_hash`。
- **ADR-046**：黑名单/隔夜规则若引用可见性，复用本条谓词，不新建 PIT 框架。
- **V-23 / V-30 / V-32**：本条只裁执行点与类型约束；三套规则的具体口径、海外公告时间等实现细节仍在各自设计节。

## 8. References

- vision：`docs/design/v2-0-vision-register.md` §V-23（L400-411）、§V-30（L491-503）、§V-32（L514-526）
- 高层：`docs/design/v2-0-high-level-design.md` §V-23（L520）、§V-30（L653）
- 代码：`tellurion-data:internal/schema/visible_at.go:12-27,35-44,49-64,230`、`tellurion:cmd/analysis/p1a_visible_at_test.go:4-33`、`tellurion:docs/ARCHITECTURE.md:172-176`
- 既有决策：`adr-042-readonly-snapshot-and-coarse-screening-boundary.md:93-103`、`adr-043-provenance-readsurface-freeze-and-dataset-identity-openness.md`
- 审查：`tellurion/reports/v2-design-review-v23-v33-2026-12-01.md` §V-23/§V-30（D-04）、`v2-0-design-chain-master-verdict-2026-12-01.md` §5.5 P0-8
