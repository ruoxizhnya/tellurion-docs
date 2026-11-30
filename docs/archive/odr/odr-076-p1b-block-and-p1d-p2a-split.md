# ODR-076: P1b 外部阻塞认定 / P1d 与 P2a 拆两段 / P1c 收口 / B-05 解锁

> **Status**: Accepted
> **Date**: 2026-11-30
> **Category**: Process
> **Related ADRs**: [ADR-037](../adr/adr-037-factor-cache-read-model.md)（因子缓存是读模型、因子值按需求值）、[ADR-038](../adr/adr-038-factor-derived-ownership.md)（因子衍生数据归 core）、[ADR-039](../adr/adr-039-metric-authority-and-dual-implementation.md)（指标权威：core 运行时 / analytics 只读参考）、[ADR-041](../adr/adr-041-ai-factor-tools-no-phantom-endpoints.md)（能力未提供就显式「未提供」）
> **Supersedes**: n/a（承 `docs/design/v2-0-target-architecture.md` §6 门禁；本记录只裁决"现在能推进到哪、哪一段仍卡外部前提"，不含施工）

---

## Context

- **范围**：v2.0 门禁里 P1c / P1d / P2a 三段与 UI 第二批的 B-05 都停在半成品状态。P1c 的归属已于 ODR-075 D3 裁决（相关性算在 analytics、orchestration 只存证），P1d 与 P2a 在台账里仍是 ⏸ 且重开条件互相串联（P1d 等 P1b + strategy 两单，P2a 等 P1d）；B-05 的前置（core 因子读面）台账写"无"，需实测确认。
- **判断依据**：一律贴 v2 目标自身的条款（§1「V1 是默认安全状态」、§2 稳定内核、§4 仓级增量、§5.3 不做参数高原、§6 门禁、§7 验收）与各仓**已冻结的契约文本 / 既有裁决**；不按通用最佳实践选型。
- **纪律**：本记录只裁决"哪一段现在做、哪一段继续等、等的是什么"；代码与各仓台账由施工会话落账。本记录不新增 v2 范围，不替主任启动 S2 / V2。

## 实测事实（裁决的输入，均可复核）

- **P1b 的唯一上游**：v2 §6 P1b = 「至少 1 个产业链假设因子完成完整验证 + `hypothesis_source`」。其落点是 `tellurion-agent:docs/TASKS.md` 的 `AGENT-S2-HYPOTHESIS-SOURCE`（⏸），重开条件 = `CORE-S1-EXIT-EVIDENCE`（P0a：隔离全栈 + LLM 配额 + 授权消耗的 100 次无人干预实验）达成 **且** 主任明确启动 S2。agent 全仓 `grep hypothesis_source` = 0 命中，`grep` 来源词表 = 0 命中 —— 无任何可复用的骨架。2026-11-13 已裁「S2 启动时另立施工单 + 配一条 ADR（来源词表 + 空值语义），不在本单预埋」。
- **P1d 的实际依赖**：`CORE-V2-P1D-FREEZE-V1` 的验收要「strategy ref + 版本 hash + `run_spec_hash` + `dataset_snapshot_hash` + seed + 对照口径 + 冻结节 hash」七项齐全，其中前四项中的身份与资产登记归 `tellurion-strategy`（`STRATEGY-V2-P1D-EVIDENCE-REGISTRATION` / `STRATEGY-V2-P1D-FROZEN-V1-IDENTITY`，均 ⏸）；而 P1b 未过时，"用哪一份实验证据作为 V1 的对照锚"没有可引用的来源。**但"身份怎么算、清单长什么样、变了怎么报警"不依赖任何外部证据。**
- **P2a 的实际缺口**：`pkg/strategy/monitor/monitor.go` 的 `StrategyMonitor` / `DriftDetector` 零生产调用；`pkg/ai/drift` 包**已不存在**（`monitor.go:27/45/225` 注释里的 `drift.Detector` 是幽灵引用，全仓仅注释与测试提到）⇒ drift 侧零实现。regime 侧已在主流程（`pkg/backtest/engine.go:1289` 日循环内 `detectRegime`，失败仅 Warn + 默认 sideways/medium），但结论不外露。**即"调用点 + 读面 + 失败响亮"三件事都不依赖 champion 存在。**
- **B-05 前置**：core `cmd/analysis/handlers_factor_analytics.go` 已生产装配全量读面（`GET /api/factor-analytics/factors`、`/factors/:factor/returns`、`/factors/:factor/ic`、`POST /compute`，`cmd/analysis/main.go:456-459`）。UI 台账 `tellurion-ui/docs/TASKS.md:30` 与 `docs/design/stitch_quantlab_ux_redesign/TASKS.md:985-994` 的「core 读面无」是**过期陈述**。`/api/factors/:name` 仍 410（ADR-037/041），与新读面不冲突（新面只暴露横截面聚合结果，不提供单票因子值）。

## Decision

### 裁决速览

| # | 议题 | 裁决 | 一句话理由 | 落点 |
|---|---|---|---|---|
| D1 | P1b 能不能先推 | **不能，判为纯外部阻塞**；本轮不落 agent 代码、不预埋来源词表 ADR | 唯一上游是 P0a + 主任启动 S2 两个外部事件；预埋词表违反 2026-11-13 既有裁决 | 只写复核结论，不开工 |
| D2 | P1d 冻结 V1 | **拆两段**：P1d-a 冻结机制现在做；P1d-b 实际冻结仍等 P1b + strategy 两单 | 身份机制与"用哪份证据冻结"是两件事，前者零外部依赖 | core 新单 `CORE-V2-P1D-A-CHAMPION-IDENTITY` |
| D3 | P2a 监控接线 | **拆两段**：P2a-a 接线骨架现在做；P2a-b 基线对照 / 周报等 P1d | §6 P2a 的"调用点 + 失败降级 + 读面"不需要 champion 存在 | core 新单 `CORE-V2-P2A-A-MONITOR-SKELETON` |
| D4 | P1c | **已闭，不再施工** | 三腿均已 ✅（core 退市证据 / analytics 滚动相关性 / orchestration 存证） | 台账只补"增量需现跑"注记 |
| D5 | UI B-05 | **解锁，但只读**：保留「已退役」入口，能查历史、不能新建或启用；退役状态机不变 | 读面已存在；写面（`POST /compute`）属新建因子分析产物，与"已退役"语义冲突 | ui 新单 `UI-B05-FACTOR-HISTORY-READONLY` |

### D1 · P1b：纯外部阻塞，本轮不预埋

- **裁决**：**不推进**。P1b 的判据是"至少 1 个产业链假设因子完成完整验证 + `hypothesis_source`"，其施工落点在 agent，且重开条件是**两个外部事件同时成立**：P0a 的 100 次无人干预实验达成、主任明确启动 S2。
- **明确不做**：① 不在 core 或 agent 里预埋 `hypothesis_source` 字段 / 来源词表 / 空值语义 —— 2026-11-13 已裁「S2 启动时另立施工单 + 配一条 ADR」，预埋等于让未启动的能力搭车获批（违反 v2 §1「未触发不建设」）；② 不把"未评估"写成"失败"，也不把"没跑过"写成"通过"。
- **判据口径（写死，供 S2 启动时直接引用）**：`hypothesis_source` 非空 + 该因子在完整验证链（数据 → 因子 → 回测 → 归因 → 证据）上跑通；**"未评估"（没有实验）与"失败"（实验结论为假）是两种不同状态**，前者不得计入 P1b 通过，后者是真实结论、不阻断 S2 继续。

### D2 · P1d：拆 a / b，机制先落，实冻照旧等

- **P1d-a（现在做）**：冻结**机制**——
  ① core `internal/champion` 提供 V1 候选身份清单的构造与 hash（来源 = 注册表内置策略的 name + 描述 + 参数集，规范序列化后 SHA-256）；
  ② `docs/v1-champion.md` 落七字段冻结节**骨架**（strategy ref / 版本 hash / `run_spec_hash` / `dataset_snapshot_hash`（含 `data_version`）/ seed / 对照口径（成本 · 滑点 · 区间）/ 冻结节 hash），**状态显式 `unfrozen`**，每个未定项写明"未定 + 为何未定"，**不填任何伪造的冻结值**；
  ③ 守卫用例 `TestV1ChampionIdentityStable`：重复计算恒等、改任一字段 ⇒ hash 变、内置策略集合变化 ⇒ 红。
- **P1d-b（继续等）**：真正冻结仍需 P1b 通过 + `STRATEGY-V2-P1D-EVIDENCE-REGISTRATION` + `STRATEGY-V2-P1D-FROZEN-V1-IDENTITY` 三件事落地；父单 `CORE-V2-P1D-FREEZE-V1` **不出 ✅**。
- **为什么可以这样拆**：v2 §6 P1d 的实质是"冻结一个静态确定性 champion 及其身份与对照口径"，其中"身份怎么表达、变了怎么被发现"是纯机制；而"填哪个版本 hash、引哪份实验证据"必须等 strategy 的资产登记与 P1b 结论。机制先落让 P1d-b 只剩"填值 + 引证"，不改变任何判据。
- **边界**：a 段不宣告"V1 已冻结"；`status=unfrozen` 是读面语义，任何人看到清单时不会误以为门禁已过。

### D3 · P2a：拆 a / b，接线骨架先落

- **P2a-a（现在做）**：
  ① **drift 侧补真实实现**：`pkg/ai/drift` 已不存在，`pkg/strategy/monitor` 的 `DriftDetector` 接口今天没有任何生产实现 ⇒ 新增确定性两窗漂移检测器（参考窗 / 当前窗均值漂移，按参考窗标准差归一；零随机、可复算）；
  ② **调用点定死在 run 收尾**：日循环里的 regime 观测（`engine.go:1289`）进 run 级汇总，收尾时算滚动 Sharpe / 最大回撤 / 漂移结论，挂进 `BacktestState` 新字段并打结构化日志（`monitor_status`）；**不改冻结契约 DTO**（`BacktestResponse` 字段零改动），不新增数据库列；
  ③ **读面**：新增 `GET /api/backtest/:id/monitor`，三态 `ok` / `degraded` / `monitor_unavailable`；内存态不可得（仅 job 存储）时显式 `monitor_unavailable` + 原因，**不编造结论、不静默返回空对象**；
  ④ **失败不得静默**：监控计算失败 ⇒ 读面显式 `monitor_unavailable`（含 reason），日志 Error 级，不得回落旧值。
- **P2a-b（继续等）**：基线对照 / 周报口径（与 P1d 冻结的 champion 对拍）等 P1d-b；Block Bootstrap 与 HMM 基线**不预埋**（v2 §6 P2a ④ 与 ODR-075 D3 明文）。
- **为什么可以这样拆**：§6 P2a 的可机械验收是"① 用例红/绿、② 读面出现 regime 与 drift 两类结论字段、③ 失败腿显式 `monitor_unavailable`、④ 删调用点即红"——四条都不需要 champion；唯一需要基线的是"退化到什么程度算该停"的阈值口径，那是 b 段。

### D4 · P1c：已闭

- 三腿均 ✅：core 退市票池证据（`b20bade`）、analytics 滚动相关性（`4e4eaee`）、orchestration 存证（`POST /api/runs/jobs/{id}/correlation-evidence`，只存原文不解释 `pass`）。
- 本轮**不再施工**；台账只补一句「相关性 / 退市的增量证据需现跑，历史结论不自动续期」。

### D5 · B-05：解锁，但只读

- **裁决**：B-05 做 **UI 只读历史腿**：`/factors` 保留「已退役」入口，页面能查因子分析历史（因子列表 / 分位收益 / IC），**不提供新建或启用**。
- **不做**：不在 UI 暴露 `POST /api/factor-analytics/compute`（写面 = 新建因子分析产物，与"已退役"语义冲突，且 v2 §1 只读优先）；不补 `/api/factors/*` 相关任何调用（ADR-037/041 的 410 不动）；不出现 VERIFIED 徽标、不出现 Polars / Parquet / Barra 等未实现能力的词；变异建议 disabled。
- **口径订正**：两份 UI 台账里「core 读面无」改为「读面已就绪（`a45a11e`），本单只做只读 UI 腿」。
- **理由**：v2 §7.1「人工口头认可不能补齐机器证据」——历史读面是把已有机器证据变成可查状态的最低成本一步；而启用/新建属退役状态机的另一条路径，不在本单开。

## Consequences

- **该解锁的**：core P1d-a（champion 身份机制 + 冻结清单骨架）、core P2a-a（drift 实现 + run 收尾汇总 + `/monitor` 读面）、ui B-05 只读历史页，三段可立即施工且互不阻塞。
- **未解锁的（仍待定）**：P1b（P0a + 主任启动 S2）；P1d-b 实冻（P1b + strategy 两单）；P2a-b 基线对照 / 周报（P1d-b）；P2b challenger（P2a 通过 + 动态选包 ADR）；P3 V3 蒸馏（不触发）。
- **风险**：P1d-a 的清单若被人误读为"已冻结"，会让 P1d 门禁被提前宣告通过 —— 因此 `status=unfrozen` 必须出现在清单文件首屏、读面字段与守卫用例断言三处；P2a-a 的 `monitor_unavailable` 属**未覆盖**而非通过，台账必须显式登记，不得计入覆盖率或"可用"结论。
- **真栈验证**：本轮不做容器重建与长占用验证（`tellurion-next` 隔离栈被百次预跑占用）；P2a-a 的真栈腿（一次真实 run 后读面出现两类结论）登记为待预跑结束后的补证项。

## References

- `docs/design/v2-0-target-architecture.md` §1/§2/§4/§5.3/§6/§7
- `docs/archive/odr/odr-075-v2-four-rulings.md`（P1c 归属、施工顺序）
- core：`docs/TASKS.md` §一 v2.0 门禁表（P1b/P1c/P1d/P2a 行）、`pkg/backtest/engine.go:1289`、`pkg/strategy/monitor/monitor.go:27-51`、`cmd/analysis/handlers_factor_analytics.go:21-64`
- agent：`docs/TASKS.md` → `AGENT-S2-HYPOTHESIS-SOURCE`
- strategy：`docs/TASKS.md` → `STRATEGY-V2-P1D-EVIDENCE-REGISTRATION` / `STRATEGY-V2-P1D-FROZEN-V1-IDENTITY`
- ui：`docs/TASKS.md:30`、`docs/design/stitch_quantlab_ux_redesign/TASKS.md:985-994`
