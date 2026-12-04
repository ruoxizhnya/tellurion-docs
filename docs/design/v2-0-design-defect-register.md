# v2.0 设计缺陷台账（设计侧）

- 归属：`docs/design/`，与 [v2.0 实现设计](v2-0-implementation-design.md) 同层；**只登记设计侧缺陷**，施工侧的实现/证据问题留在各仓 `reports/`。
- 用途：把散落在各仓证据里的「设计写法导致假绿 / 口径错位 / 清单缺失」集中收口，避免同一缺陷被多个施工会话重复发现、重复解释，也避免修设计时漏项。
- 维护规则：编号一旦分配不复用；修法落地后把「状态」改为 `已修（提交号）`；无法本轮修的写 `挂起（重开条件）`，不得留空。

## 台账

| 编号 | 缺陷 | 发现于（证据） | 影响 | 修法 | 状态 |
|---|---|---|---|---|---|
| DD-01 | `E-V16-3` 判据命令指向空跑包：§3 与 §1 `I-V16.P4` 都写 `go test ./internal/schema -run TestPITContract -v`，而实现与用例都在 `internal/normalize` | `tellurion-data:reports/v2/E-V16-3/design-defect.md`（D-18 会话登记） | 该命令零匹配仍 exit 0，「PIT 三时间」可在无任何断言的情况下变绿，判据无证明力；同族风险波及全部 `[T]` 项 | 两处命令统一改为 `go test ./internal/normalize -run TestPITContract -v`，并在 §3 行内注明承载用例 `data:internal/normalize/pit_contract_test.go` | 已修（§1 `I-V16.P4` 与 §3 `E-V16-3`） |
| DD-02 | `-run` 形态判据缺「用例确实存在」的取证点：`go test -run` 零匹配 exit 0 被当作通过；且 §3 原 11 条门禁命令写在目标仓并不承载该用例的包上 | 2026-12-01 逐仓复核，命令与结果见下 [DD-02 复核记录](#dd-02-复核记录)；另见 DD-01 | 原 11 条 `[R]` 行会空跑：analytics `./internal/analysis` 8 条（E-V05-2、E-V05-3、E-V14-2、E-V24-1、E-V24-4、E-V26-3、E-V37-2、E-V37-3）、risk `./internal/event`（E-V32-4）、risk `./internal/rule`（E-V33-5）、orch `./internal/champion`（E-V43-1，该目录未建，`go test` 直接 exit 1）。「门禁绿」在这些行上不能证明报告受管；其中 risk 两条属包名写错（同仓 `internal/repoguard` 已有守卫），另外 9 条属门禁确实未建 | ① §3 已加「`-run` 取证通则」与「门禁未建」标注格式；② risk 两条（E-V32-4、E-V33-5）已改指 `risk:./internal/repoguard`，实跑 `=== RUN TestV2Evidence` / PASS / exit 0；③ analytics 8 条与 orch 1 条在矩阵行标注「门禁未建」（建成前不得声称通过）；④ `tools/check_design_trace.py` 增加「§3 `-run` 的包路径须与 §1 落点仓/包一致」静态校验 | ①已修；②已修并实跑核验；③已修（`11f1dab` 等：8 条 analytics 行改指真实用例，E-V43-1 改 `[T]`，原「门禁未建」标注已删；2026-12-04 复核无残留）；④已修（本单提交：`tools/check_design_trace.py` 增 §3 `-run` 包路径 vs §1 绑定行落点/同名用例包校验，`tools/test_check_design_trace.py` 12 条夹具；标注门禁未建/挂起/未覆盖的命令只计未执行，若同时声称已实跑/exit 0 即报红） |
| DD-03 | `E-V04-3` / `E-V44-1` 容器口径偏差：设计 `I-V04.P2` 写「生产库 hypertable」，`E-V04-3` 只列 `psql` 三查；证据实际取自隔离验证容器与临时库 | `tellurion-data:reports/v2/E-V04-3/report.md` §2（载体 `tellurion-timescale-verify`、`timescale/timescaledb:2.17.2-pg16`、`TEMPLATE template0` 空库 + 28800 行合成样本）、§6.1（`cmd/dataservice` 未接 `timescale.Boot`）；`tellurion-data:reports/v2/E-V44-1/UNCOVERED.md` | ①「生产库已装扩展且已转 hypertable」不能由该证据推出，判据读起来却是生产口径；②启动 fail-closed 只由包语义保证，进程装配未验；③`E-V44-1` 产物在 §3（湖/宽表/引擎/防火墙四项 + 门禁）与 §4（往返 + 身份 + 24 项矩阵摘要）两处写法不一致，宽表腿目前 `UNCOVERED` | ①判据里写明取证载体（容器名 + 镜像 digest + 库名）与「验证容器 ≠ 生产库」的等价边界；②把「启动接线」从 `I-V04.P2` 拆成独立 `I-`/`E-`，用「扩展缺失 → 进程退出」取证；③统一 `E-V44-1` 产物清单为 ADR-047 D6 六项格式，§3/§4 同文 | ①已修（本单提交：`E-V04-3` 写明取证载体 = 钉版本容器 `tellurion-timescale-verify` 且「验证容器 ≠ 生产库」）；宽表腿保持 **UNCOVERED**（`E-V44-1` 已写明，不计入已覆盖）；②挂起（重开条件：启动接线单立项，扩展缺失→进程退出取证）；③挂起（重开条件：`E-V44-1` 按 ADR-047 D6 六项格式统稿） |
| DD-04 | D-02 把 `I-V04.P2` 的「生产库 hypertable」收窄到 5 张表，设计未写入选/排除判据 | `tellurion-data:reports/v2/E-V04-3/report.md` §4（实测 `create_hypertable` 报 `cannot create a unique index without the column "trade_date"`；11 张自增主键/业务主键表待主键改造） | 设计读作「全量时序表已宽表化」，实际只 `market.{ohlcv_minute,realtime_quote,ohlcv_daily_qfq,global_ohlcv,daily_basic}` 5 张；不加注会被后续会话当成漏做或已做 | 在 §1 `I-V04.P2` 落点/失败列补「入选三判据（有时间轴列、主键/唯一约束含该列、观测流非参考数据）+ 首切片 5 张 + 其余 11 张走 `internal/schema` 主键改造单」；不为凑满而扩本单范围 | 已修（本单提交：`I-V04.P2` 落点列补入选三判据 + 首批 5 张表；失败列写明其余 11 张走 `internal/schema` 主键改造单，ADR-047 D1 全量要求不因首切片缩减） |
| DD-05 | 24 项清单未枚举，`E-V05-1` 的「24 行」无权威对表依据 | `tellurion-data:reports/v2/E-V05-1/report.md` §1（设计只规定「24 项 × 九列」，未逐条列出，施工侧按「已接入 14 + 设计点名缺口 10」构造）、§5（运维侧取值待 `E-V44-1` 补齐） | 矩阵虽可 diff，但口径由施工侧推定；若设计后续补枚举将产生返工，也存在「为凑 24 行而凑项」的风险；W3 边际贡献评估（`I-V05.P3`）会直接引用该清单 | 设计侧补 24 项枚举附表，或明确授权 `internal/catalog.DefaultRegistry().CSV()` 为唯一清单并冻结；W3 开工前做一次清单对表，差异写回本台账与 `coverage-matrix.csv` | 已修（本单提交：`I-V05.P1` 明确 24 项清单唯一现行来源 = `data:internal/catalog.DefaultRegistry().CSV()`，`coverage-matrix.csv` 逐行对齐；24 项内容未改） |
| DD-06 | 设计把 T+1 写成「`pkg/backtest/tracker` 在事件序中调用 `settlement.RollOver/SellableQty`」（§1 `I-V22.P2`），实测 **tracker 未调用 `RollOver`**：`AdvanceDay` 是**多批次累加**（`QuantityYesterday += QuantityToday`），而 `RollOver` 是**替换**语义（`return qtyToday, 0`，丢弃旧昨日量），「已有昨仓 + 当日加仓」时两者结果不同；tracker 只调 `settlement.IsFlat`，`RollOver`/`SellableQty` 在生产代码里无调用方（仅 `pkg/settlement` 自身测试） | `tellurion:reports/v2/E-V22-2/mutation.log`（破坏 1 后的「诚实记录」段，施工会话已实测并写明口径差异）；实测 `tellurion:pkg/settlement/settlement.go:36-38`、`tellurion:pkg/backtest/tracker/tracker.go:904-907`、`tracker.go` 内 7 处 `settlement.IsFlat`；`git grep "RollOver\|SellableQty"` 全仓仅命中 `pkg/settlement` 与其测试 | 设计读作「T+1 有一个被复用的统一入口」，实际是两套语义各自成立。若后续真按设计把 tracker 改成调用 `RollOver`，会在「已有昨仓 + 当日加仓」场景下覆盖昨仓量（少算可卖量），直接破坏 T+1 不变量；另外 §3 `E-V22-2` 只捆 settlement 侧用例，事件序那条只出现在 §1 验收列，单看 §3 会漏验 tracker 侧 | ① 改 §1 `I-V22.P2` 落点为「T+1 由 tracker 状态机（累加）与 settlement 纯函数（替换）双向钉住，二者语义不同、不可互相替代；`RollOver/SellableQty` 现仅由 settlement 单测钉住」；② 若要收敛为单一入口，先提 ADR 定义「昨仓叠加当日加仓」的唯一语义，再动代码（不得先改实现；**已判定不采纳**）；③ §3 `E-V22-2` 判据补事件序用例 `go test ./pkg/backtest/tracker -run TestT1 -v`，与 §1 同文 | 已按①落地（§1 `I-V22.P2` 改为「tracker 状态机（多批次累加）与 settlement 纯函数（替换）双向钉住，语义不同不可互替」，删掉 `RollOver/SellableQty` 调用断言）；③ 已落地（§3 `E-V22-2` 补事件序用例）；② 未采纳——无证据支持需要统一入口，为不存在的收敛点提 ADR 属加债 |
| DD-07 | `E-V04-1` 判据不覆盖排序确定性：主判据 `TestParquetRoundTrip` 只比「同一输入三次写」的内容 hash，夹具本身已有序；删掉 `data:internal/lake` 的 `sortRows(rows)` 后该判据仍 exit 0（变异存活），真正变红的是 `TestLifecycle`/`TestArchiveIdentity` | `tellurion:reports/v2-0-w1-exit-recheck-2026-12-01.md` 变异 **M4** 段（L112 表行「删 `sortRows(rows)` ⇒ `TestParquetRoundTrip` exit 0（存活）、整包 exit 1」，L116「M4 是一条值得记的变异存活」结论段）；判据本身见 §3 `E-V04-1` | 读者会把 `E-V04-1` 全绿当成「同一输入乱序仍得同一内容 hash」已证明；实际该不变量只由 `E-V04-4`（`TestLifecycle` 压缩前后 hash 不变）与 `E-V21-2`（`TestArchiveIdentity`）守着，删排序时归因会找错用例，且 `E-V04-1` 自身对该性质无证明力 | 在 `E-V04-1` 判据里补「乱序输入 ⇒ 同 hash」断言（同一批 rows 打乱顺序写入，内容 hash 必须与有序写入一致），使删 `sortRows` 时 `E-V04-1` 自己变红；不改 `sortRows` 语义、不做口径统一 | 已派 data 侧修复；**已销项（2026-12-01）**：data `93c6598` 在 `TestParquetRoundTrip` 补倒序写入断言，删 `sortRows` 后本用例自己变红（`入行顺序改变了内容 hash: sorted=0bf1f4ea…ce52c reversed=c8ca77c2…9c5`），逐字节还原后复绿；证据 `tellurion-data:reports/v2/E-V04-1/mutation.log` §5（L159-189） |
| DD-08 | `data:docs/db-schema.md` §6.2 的 B 集理由与实现不符：写「两表都已有 `as_of` 列，而 `as_of` 就是**这两条声明给的**可见锚点」，并引 core `declarations.go:83` 的 `VisibleField: "as_of"`；实测 `daily_basic` 的声明锚点是 `trade_date`（语义 after_close），只有 `macro_series` 是 `as_of`；且所引 core 文件已随 `pkg/data` 迁出、不再存在 | `tellurion-data:internal/ingest/declarations_tushare_daily_basic.go:9-14`（`TimeSemantics: VisibleAfterClose` + `VisibleField: "trade_date"`，注释「换手率族由全日成交量算出，收盘前不存在」）、`declarations_tushare_macro.go:15`（`as_of`）、adapter 同述 `internal/ingest/tushare_daily_basic_adapter.go:20-25`；B 集锚点登记 `internal/schema/visible_at.go:46-47`；DDL `internal/schema/market.go:372-382`；闸门按锚点列取值 `internal/ingest/gate.go:93-148`；`market_activity` 零写者见 `data:docs/db-schema.md` §9.2（⏸） | 读者会以为「两条声明都指向 `as_of`」，排查 PIT 泄漏时按「可见时刻来自声明里的 as_of」推断；更会把 `as_of` 的取值口径当成已验证（实际该表今天零写者）。**结论本身（B 集不加 `visible_at`）仍成立**，坏的是理由与证据链 | **出口①（结论不变，改理由并给证据）**：`macro_series` 锚点 = `as_of`；`daily_basic` 锚点 = `trade_date`，after_close ⇒ 可见时刻 = 交易日 15:00（contracts `market.DailyVisibleAt`），由既有 `as_of` 承载同一时刻，再建 `visible_at` = 同表两锚点必漂。同时补**待证点**：写入腿落地时必须断言 `as_of = market.DailyVisibleAt(trade_date)`，否则「同表两个锚点」的前提不成立；不为此改代码 | 已修（`tellurion-data:docs/db-schema.md` §6.2，data `bb8ce19`）；待证点随 `market_activity` 写入腿单验收 |
| DD-09 | 意图契约层与执行层能力不一致，且失败发生得晚、入口无前置拒绝：LLM 提示词把 `custom` 列为合法 `strategy_type`，规则匹配落 `default:` 即置 `StrategyTypeCustom`；但执行面只支持表达式类——`defaultSignalExpression` 对 custom 返回 `ok=false`，`ResolveExpression` 对无 `expression` 段硬失败，pipeline 把 Stage 3 错误当整轮失败 | S1 百轮预跑 idx13 实测（agent 仓）；`tellurion-agent:pkg/ai/intent/parser.go:212`（提示词枚举含 custom）、`:180-183`（`default:` → `StrategyTypeCustom`）、`pkg/ai/yaml/generator.go:354-357`（custom 返回 `false`，注释「给不出诚实的表达式，交给调用方报错」）、`pkg/ai/yaml/resolve.go:58-75`（无 `expression` 段硬失败） | `max_tries=1` 时单轮直接报废，S1 成功率被这条系统性拉低；且失败只在 Stage 3 暴露，使用者拿到的是不可行动的报错（不知道「选 custom 就必须自己给表达式」），契约层却仍宣称 custom 合法 | 已派 agent 侧实现：① 入口编码校验（乱码显式拒绝/降级并点名）；② `custom` 无 `expression` 时前置 400；③ 提示词与执行面能力对齐（删 custom 或在提示词写明必须给 `expression`） | **已修**（2026-12-01，agent 侧）：① `ccb8a73` `pkg/ai/intent/encoding.go:39` `ValidateDescriptionEncoding`，接在 `ParseDetailed` 最前（`parser.go:112-114`；两处 HTTP 入口另有预检 `cmd/ai/handlers_explore.go:317`、`cmd/ai/handlers_pipeline.go:316`），判据是**可逆性**（UTF-8→GBK→再解 UTF-8 且像正常中文才拒），不是「含非 ASCII 就拒」，包覆盖率 93.3%；② `5e6c4aa` `yaml.CheckExecutable`（`pkg/ai/yaml/executable.go:25`）放在 Stage 1 之后、生成 YAML 之前，落 `params.degraded.expression=failed`，同步端点 400、异步端点因启动即返回 `run_id` 表现为「首次尝试立即失败」（异步语义决定，非漏校验）；③ `2726762` 提示词保留 `custom` 但强制同时产出 `signal_expr`（`parser.go:218`、`:240-241`，理由：删掉会逼模型贴假标签）。证据：`tellurion-agent:reports/v2/DD-09/mutation-agent.log`（M3a 首版断言曾存活、收紧后变红见 L115-126；覆盖率 93.3% 见 L162）。归属说明：本缺陷在实现设计 §3 无对应 E-ID（属契约/入口层，不属某个 E 判据），故证据放 `reports/v2/DD-09/`，不新造 `E-V02-4` |
| DD-10 | `pkg/risk/regime.go` 的 `detectTrend` 把最近 20 个收盘价**反序**喂给 OLS 斜率（`recentPrices[i] = ohlcv[len-1-i]`），而方向分支要求 `bull: ratio>1.02 && slope>0` / `bear: ratio<0.98 && slope<0` —— 方向判据与自己用的斜率符号相反，`Trend` 在生产里只能是 `sideways`；且实现设计 §3 没有任何 E 判据守「趋势方向可达」 | 发现于 `CORE-V2-V06-OU-CONSUMPTION` 施工（2026-12-01）：core `pkg/risk/regime.go:337-359`（修复前）；夹具证据为「252 日单边下行 + 45 日斜坡」仍判 `sideways`（见 `pkg/risk/regime_process_test.go` 施工期注释）；迁移历史仅 `3e765ed`，无注释/ADR 表明反序填充有意 | `Trend` 实际是常量 ⇒ 所有以趋势方向为输入的消费方拿到同一个标签：① 仓位规模 `pkg/risk/manager.go:296-301`（bull ×1.1 / bear ×0.7，直接影响下单量）② run 收尾监控面 `pkg/backtest/monitor_report.go:119-135` 的 `Regime.TrendCounts` / `DominantTrend`（「一整个 run 全是 sideways」会被读成市场结论）③ 按 regime 分组的归因/报告切片与下游仓库（strategy 参数包、analytics 归因）—— 修后标签分布一次性变化 | ① 取窗改**时间正序**（`ohlcv[len-window+i]`），2% 容差与分支方向条件一律不动；② 判据 `pkg/risk/regime_trend_test.go`：单边上涨必 bull、单边下跌必 bear、横盘必 sideways，公开入口同判，另加斜率本身符号单测（防「把 ratio 符号翻过来」式假修）；③ 禁止为让用例绿而放宽断言或改判据 | 已修（2026-12-01，core `7f05fa2`）：修前三条判据全红（实测 `expected "bull", actual "sideways"`），修后 `./pkg/risk` 绿；破坏验证在隔离 worktree 把取窗改回反序 ⇒ 主判据 bull/bear 两腿必红，移出后复绿。**下游须按新分布复核**，见下节 |
| DD-11 | 闸门清单三份文本互不一致，且没有单点顺序源：vision `v2-0-vision-register.md:649` 写「冷静期、换手预算与硬边界」三样并列（无全集顺序、无熔断）；高层 `V-42.P4` 旧文写「冷静期/换手 → 硬边界 → 流动性 → 熔断」；实现 `I-V42.P4` 旧文写「陈旧的预测 → 冷静期 → 边界 → 流动性 → 熔断」。同一份设计里闸门的**集合**与**次序**各说各话，按任一份实现都能被另一份判成错；三份也都没说「哪些是否决、哪些是裁剪」 | ADR-046 补篇（`tellurion:docs/design/adr-046-amendment-gate-order.md`）§2 逐条摘录原文；`tellurion:pkg/risk/gate_order.go:5-20` 顶部注释记录同一矛盾 | 读者与实现者各取一份：高层读作「熔断最后」，实现读作「陈旧预测最先」，都无法从设计推出「命中即拒」与「只能收紧」是两种语义；两者混在一条链里，调用方分不清「没通过」与「被削了」 | 按 vision 优先裁为两类六道：否决类（输入新鲜度 → 熔断 → 冷静期）/ 裁剪类（换手预算 → 硬边界 → 流动性）；顺序升为带版本的身份（`GateOrderVersion` + `RenderGateOrder`/`GateOrderHash`，旧版本重算判不可比）；三份文本同批改成同一顺序，`V-42.P4`/`V-44.P4`/`I-V42.P4`/`I-V44.P4` 以此为唯一口径 | 已修（`tellurion` `pkg/risk/gate_order.go`；ADR-046 补篇；两文件四处已同文） |

## DD-02 复核记录

- 复核日期：2026-12-01（同日更正：早前「三仓都缺 `TestV2Evidence`」是旧结论，下表中的实测结果为准）。
- 复核命令（12 仓逐个执行，PowerShell 等价于 `git ls-files | grep repoguard` + `grep -rn "func TestV2Evidence"`）：

```powershell
$repos=@("tellurion","tellurion-data","tellurion-analytics","tellurion-broker","tellurion-risk",
         "tellurion-orchestration","tellurion-strategy","tellurion-agent","tellurion-contracts",
         "tellurion-kit","tellurion-ui","tellurion-docs")
foreach($r in $repos){
  git -C "..\$r" ls-files | Select-String "repoguard"
  git -C "..\$r" grep -n "func TestV2Evidence"
}
```

### 仓级结果（谁有门禁、谁没有）

| 仓 | `internal/repoguard` 落点 | `func TestV2Evidence` | 结论 |
|---|---|---|---|
| core（tellurion） | `internal/repoguard/v2_evidence_test.go`（`7c60e1e`） | `:112` 命中 | **已有门禁** |
| data（tellurion-data） | `internal/repoguard/v2_evidence_test.go`（`046b857`；证据目录随后改为 `reports/v2/COVERAGE.d/` 结构） | `:112` 命中 | **已有门禁** |
| risk（tellurion-risk） | `internal/repoguard/{evidence_test.go,doc.go}`（`0befce9`） | `:112` 命中 | **已有门禁** |
| analytics | 无 `internal/repoguard` | 命中 0 | 缺 |
| broker | 无 | 命中 0 | 缺 |
| orchestration | 无；`internal/champion` 目录亦未建 | 命中 0 | 缺 |
| strategy | 无 | 命中 0 | 缺 |
| agent | 有 `internal/repoguard/storage_import_test.go`，但不含该函数 | 命中 0 | 缺 |
| contracts / kit / ui | 无 | 命中 0 | 缺 |
| docs（本仓） | 不承载门禁 | — | 不适用 |

### 空跑实证（2026-12-01 实跑，退出码为真实值）

| 命令 | 仓 | 输出 | 退出码 |
|---|---|---|---|
| `go test ./internal/analysis -run TestV2Evidence -count=1 -v` | analytics | `no tests to run` / PASS | 0（空跑变绿） |
| `go test ./internal/event -run TestV2Evidence -count=1 -v` | risk | `no tests to run` / PASS | 0（空跑变绿，同仓 `internal/repoguard` 同命令为 ok） |
| `go test ./internal/rule -run TestV2Evidence -count=1 -v` | risk | `no tests to run` / PASS | 0（同上） |
| `go test ./internal/repoguard -run TestV2Evidence -count=1` | risk | `ok tellurion-risk/internal/repoguard` | 0（真跑） |
| `go test ./internal/champion -run TestV2Evidence -count=1` | orchestration | `directory not found` / `[setup failed]` | 1（不假绿，但门禁不存在） |

### 处理结果（2026-12-01）

| 类别 | E-ID | 处置 | 现状 |
|---|---|---|---|
| risk 包名写错（仓已有守卫） | E-V32-4、E-V33-5 | 改指 `go test ./internal/repoguard -run TestV2Evidence -v`（risk） | 已修；实跑 `=== RUN TestV2Evidence` → `--- PASS`，exit 0 |
| 门禁未建（analytics） | E-V05-2、E-V05-3、E-V14-2、E-V24-1、E-V24-4、E-V26-3、E-V37-2、E-V37-3 | 矩阵行改指真实用例（`TestContribution`、`TestCostLedger`、`TestSurvivalEvidence`/`TestBootstrap`、`TestPlateauNeighborhood`/`TestPlateauGrid`、`TestPlateauOOS`、`TestSliceReport`、`TestTCAAggregation`/`TestTCAMonthly`、`TestTCAImprovement`） | 已修（`11f1dab` 等；2026-12-04 复核全部命中、原标注已删） |
| 门禁未建（orch） | E-V43-1 | 矩阵行改 `[T]`，真判据 `TestProductionStageSource_RealEvidenceStopsAtIdentityV1` | 已修（`629d818`（core `2a8d26f` 留痕）；2026-12-04 复核实跑 PASS、原标注已删） |

### 2026-12-04 复核（DD-02④ 落地时）

- 复核命令：`python tools/check_design_trace.py`（新增 §3 `-run` 包校验后）。
- **E-V25-1 core 腿已零匹配（新发现的空转）**：core `6b053dd` 把锁档主体下沉 contracts v0.23.0 后删除了 `pkg/backtest/walkforward/shadow_spec.go` 与其测试；实测 `go test ./pkg/backtest/walkforward -list "TestShadowSpec"` 无任何测试名、exit 0。已把 §1 `I-V25.P2` 与 §3 `E-V25-1` 同文改指 contracts `./shadow -run TestLockGoldenBytes` + core `./pkg/backtest -run TestLockShadowCaliber` / `-run TestShadowSpecSinkContext`（两类用例实存，`-list` 可见），并订正 V-25 落点迁移注。
- **E-V38-2 绑定补齐**：同条 `./internal/event -run TestRegimeAudit` 的落点是 `I-V38.P6`（审计），原绑定只有 `I-V38.P2`；§3 绑定改为 `I-V38.P2/P6`，包校验才与其判据同文。
- **E-V42-7 §1 绑定补命令**：`I-V42.P4` 验收列原只写「另见 E-V42-7」，缺 `-run` 名称，§3 `TestTradingAge` 因此被判「未出现在 §1 绑定行」；已补 `go test ./pkg/risk -run TestTradingAge -v`。
- 判定口径不变：`-run` 必须按正则匹配，包路径必须能在 §1 绑定行找到同名用例或落点包，否则不计入入口在位。

判定口径：**「判据先行」不等于「可以算过」**——标注期间该 E-ID 只能记「未覆盖/不可判」，不得在报告或台账里写成通过。

## DD-06 同类待核（「A 调用 B」类断言）

- 扫描命令与范围：2026-12-01 `grep -n "调用" docs/design/v2-0-implementation-design.md`，命中 14 行（L79、121、244、508、512、538、539、660、705、795、797、888、904、1075）。
- 分类：共 14 行 = DD-06 本体 1 行（L539）+ 失败条件/审计字段描述 8 行（L79/244/512/660/795/797/888/1075，不构成调用关系断言）+ 现状取证 1 行（L508：§V-20 取证行 L504 给了 `engine.go:2395-2413`、`factor_derive.go:218/284/312`、`run_context.go:451/551` 的确切行号，要清的只是迁移目标）+ 余 4 行（L121、L904、L538、L705，按下表合并为 3 条）。

| 位置 | 断言原文要点 | 实测 | 判定 |
|---|---|---|---|
| §2.1 边表 L121 + L904 | `I-V35.* → I-V42.P4`：后处理链调用 V-35 冷静期，「路由只在后处理链里调用它」 | core `pkg/risk` 下 `Cooldown` 命中 0（全 `pkg` 仅命中无关的 `pkg/backtest/qt31_symbol_scope_test.go` 与 `pkg/alert/...`），`I-V35.P1` 状态为「新建」 | **目标态描述，非现状断言**；风险在于 `I-V42.P4` 现状列写「`pkg/risk/manager.go` 单点」会让人以为链路已在，需在 V-35/V-42 接线后以 `TestPostprocessOrder` 实证 |
| §1 L538（`I-V22.P1`） | 抽出的唯一规则集「`pkg/event/fill.go`（随 `I-V22.P5` 新建）调用」，即撮合调用规则集 | `pkg/event/fill.go` 未建（同列已标「随 P5 新建」） | **计划态**，与 DD-06 同族（调用关系写在目标包里）；实现时须补「调用点唯一」取证，否则与 DD-02 的 `-run` 空跑合流 |
| §1 L705（`I-V33.P3`） | 「`pkg/risk/manager.go` 仅在此调用 `Clip`；静态护栏证明无第二入口」 | `pkg/risk` 下无名为 `Clip` 的入口（`git grep "Clip" -- pkg` 只命中无关符号：`pkg/strategy/plugins/risk_parity.go:132/218` 的权重裁剪注释、`TestClipToRunRange` 等区间裁剪用例）；`TestClipperSingleEntry` 全仓命中 0 | **目标态**；该守卫用例不存在，按 DD-02 机制同属空跑风险，须在建包时同立守卫而非事后补 |

**2026-12-01 已落标注**：上表三条已在设计正文标为「目标态/新建待接线」——§2.1 边表 L121 与依赖正文 L904（冷静期）、§1 L538（`pkg/event/fill.go` 调用点）、§1 L705（`Clip` 唯一入口），均写明「接线/建包前不成立、非现状」。

判定口径：设计里的调用关系必须落在三种状态之一——**现状已实现（须给文件/行号或守卫）、目标态（须标「新建/待接线」，不得写成现状）、或计划外（删掉）**；写成现状但实测无调用方的，一律按 DD-06 处理。

## DD-10 判定口径与重校准影响面（2026-12-01）

### 判定口径（可机械执行）

- 主判据：`go test ./pkg/risk -run 'TestTrendDirectionIsReachable|TestDetectRegimeReportsTrendDirection|TestTrendSlopeUsesChronologicalOrder' -count=1` PASS。
- 证明力边界：这三条只证「方向可达」与「斜率与时间同向」，**不**证阈值（2% 容差、20 日斜率窗、20/200 均线）在真实行情上的合理性 —— 阈值校准属另一单，不得由本判据外溢承担（同 DD-07「证明范围不外溢」）。
- 反向取证（破坏）：把取窗改回 `ohlcv[len-1-i]` ⇒ `TestTrendDirectionIsReachable` 的 bull/bear 两腿必红（实测 `expected "bull", actual "sideways"` / `expected "bear", actual "sideways"`），逐字节还原后复绿；破坏须在隔离 worktree 执行，不在共享树里改坏。

### 重校准影响面（逐个点名，避免下游以为标签没变）

1. **仓位规模** —— `pkg/risk/manager.go:296-301`：`Trend` 从常量 `sideways` 变成会取 bull/bear，`bull ×1.1` / `bear ×0.7` 首次真正生效；同一策略同一区间的下单量会变，且 bull 侧更容易撞到 `max_position_weight` 截断。
2. **回测 / walk-forward 结论** —— 仓位变了，绩效数字随之变；历史报告与修复后报告**不可直接对比**（是口径变了，不是数据变了）。
3. **监控面** —— `pkg/backtest/monitor_report.go:119-135` 的 `Regime.TrendCounts` / `DominantTrend`：过去恒为 `{sideways: N}`，现在会出现 bull/bear 分布；`/api/backtest/:id/monitor` 两期对拍看到「分布从单一变多样」是修复，不是退化。
4. **归因切片** —— 以 regime 为分组键的报告（本仓 run 读面、analytics 归因）分组占比整体迁移；旧报告的分组标签是按常量切出来的，**不得**与新报告混用做同口径比较。
5. **下游仓库的键值域** —— 凡以 `regime.trend` 为键的路由/选参/告警（strategy 参数包、analytics 归因、orchestration 调度若引用该字段），键值域由「单值」变成三值；此前走不到的 `case "bull"` / `case "bear"` 分支会首次被走到，需在各自仓确认默认分支行为。
6. **未受影响** —— `InferRegimeFromMarket`（按持仓成本 vs 现价的独立启发式，`pkg/risk/manager_test.go:309-346`）与 `Volatility` / `Sentiment` 判定路径。

## 流程事实（非缺陷编号）

- **S1 百轮预跑脚本无 BOM，中文 `description` 全程乱码**：这是 **harness 问题**，不代表产品输入面已覆盖编码异常。今后读 S1 结论时不得据此认为「产品对乱码输入已验过」；产品侧编码校验是否成立，只能按 DD-09 修法① 的落地用例另行取证。

## 与验收矩阵的关系

- 本台账不替代 §3：每条缺陷修完后，§3 与 §1 的对应行必须同文（DD-01 即此类）。
- 判据形态变了但台账未更新，视为缺陷复发；`tools/check_design_trace.py` 只校验名称一致与门禁存在，不能替代 `-run` 取证通则（DD-02）。
- **`-run` 是正则匹配，不是函数名等值判断**（2026-12-01 统计落地率时踩到）：Go 的 `-run` 不锚定，`-run TestReconcile` 会匹配 `TestReconcile_*`。按「精确函数名」核对会把在位的用例判成零匹配——实测 broker `internal/reconcile` 有五条 `TestReconcile_*`，精确名判定得出「空转」是错的。因此：① 统计判据是否空转必须按正则匹配；② 结论里点名「某条判据零匹配」时，必须给出「该包内没有任何测试名匹配该正则」的证据，不能只凭一次精确名查找下结论。
- **证明范围不外溢**：「某 E-ID 全绿」只能证明该编号自己的断言，不能外溢证明相邻性质（DD-07：`E-V04-1` 全绿 ≠ 排序确定）；复核时的**变异存活**是发现这类外溢的唯一手段——删掉被测行为后仍绿，说明该判据并不守这个行为。
- **缺陷编号不自动继承 E-ID**：缺陷的证据放 `reports/v2/<DD-ID>/`，不得为了归属而新造 E-ID（DD-07「E-ID 不外溢」的直接推论；DD-09 即此例——属契约/入口层，实现设计 §3 无对应 E 判据，证据落 `reports/v2/DD-09/` 而非 `E-V02-4`）。
