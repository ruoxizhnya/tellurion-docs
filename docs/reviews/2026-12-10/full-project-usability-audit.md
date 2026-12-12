---
status: active
last-verified: 2026-12-12
verified-by: 2026-12-12 复核订正（只改本报告）：按当前 HEAD 逐条重核 §3.1–§3.12、复跑 docs 仓巡检脚本、逐个核对证据目录留存件；未改业务代码、契约、DDL、TASKS 或其它文档
---

# Tellurion 全方位与真实可用性审查

> 日期：2026-12-10。审查执行时间跨 UTC 2026-12-09 晚至 12-10。
> 范围：12 个项目仓 + `tellurion-devkit`；方法为文档/代码静态审查、真实 HTTP 与浏览器走查、一次性数据库测试、隔离反例验证和外部标准研究。
> 性质：**只查不改业务**。本报告是本次新增文件；未修改代码、契约、DDL、TASKS 或既有文档，未 commit/push。
> 主要核查基线：core `1ac4e05`、agent `7c3b55c`、UI `0d96d45`、orchestration `50a2767`、contracts `d63dadd`、kit `0cdc7bc`、data `f2498a9`、strategy `ee53aea`、risk `3823683`、analytics `0237f13`、broker `155f3cd`、docs `c39d8bc`。审查期间 core/agent 有并行提交，关键结论以所引当前代码和实际运行环境为准。
> 证据目录：`%TEMP%/tellurion-audit-20261210/`。临时 worktree 与一次性数据库均已删除；未重启、重建或清理既有 `tellurion-next` 栈。

---

## 0. 订正记录（2026-12-12）

2026-12-12 按**当前 HEAD** 逐条重核了 §3.1–§3.12（多数仓已比本报告基线前进），复跑了 docs 仓五个巡检脚本，并逐个核对了证据目录里的留存件。**所有主要发现的代码事实均仍成立**；本次只订正下列 6 处表述与证据口径，**未新增发现、未改判级**：

| # | 位置 | 原表述的问题 | 订正 |
|---|---|---|---|
| C1 | §3.2 | 影响面未限定：本报告自测的有效口径是 `next_open`，而该口径下首日无成交，首个权益点恰等于初始资金，偏差**不出现** | 补范围限定：该缺陷只在 `same_close` 下生效，`next_open` 下为潜伏缺陷 |
| C2 | §3.2 / §8.1 | 反例的输入形态未说明 | 补：反例是**以合成权益序列直接调用 `GenerateBacktestResult`**（`startEquity=999000`），不是引擎跑出的 run |
| C3 | §3.3 | “window-lock 返回 400”与留存证据不符：`j4-wfa.ps1` 打的是 `POST /api/walkforward`（完整 WFA），不是 `/api/walkforward/window-lock`；“snake_case 成功签出 3 折”在证据目录里无留存件 | 按留存件重述，并把无留存件的数据点标为“未留存” |
| C4 | §3.1 | 反例成交价 `9.9925` 高于止损事件价 `9.99`（多头平仓走 `price×(1−slippage)`，需约 −0.00025 的负滑点），报告未解释 | 补注：probe 的 tracker 滑点配置未随日志留存，该数无法从留存件复原；**结论（跌停日新增平仓）不受影响** |
| C5 | 报告头 | 基线 SHA 与证据目录的 `git-baseline.txt` 对不上（该文件记 core `e2805ef`、agent `ccefc09`） | 补对照：12 仓中 10 仓一致，仅 core/agent 不一致（与“审查期间有并行提交”一致）；core 的 `1ac4e05` 由 `core-full-testrun.log` 的 `versionOverride` 佐证，agent 的 `7c3b55c` **无留存佐证** |
| C6 | §8.1 | 文档巡检行漏了 `check_doc_links.py`，而该脚本**实际退出码为 1**（活跃层 5 条断链，全部是 `v3-implementation-vs-design-audit.md` 里的 `file:///` 链接，早于本次审查）；devkit 无验证行 | 补该行并写明真实退出码；补 devkit 行（基线已记录 HEAD `961d590`，但未作为 harness 执行） |

同时补：§8.2 增加三条“本次未覆盖”的如实登记；新增 **附录 A 证据索引**（断言 → 留存文件），并标出**无留存件的断言**。

### 0.1 状态更新（2026-12-12 晚）

本报告 C6 与 §8.1 指出的两处「文档巡检红」已修；正文与 C1~C6 订正保持原样（审查史只读）：

- **5 条 `file:///` 断链**：`6c86344` 改为仓内相对路径（4 条指向 `../../design/…`，1 条指向同目录 `v3-0-closure.md`）；`check_doc_links.py` 复跑 **EXIT=0，活跃层 0 断**。
- **REPO-MAP 10 处 pin 漂移**：`dbc2ba0` 按 13 仓 `go.mod` 回填；`check_doc_counts.py --workspace ..` 复跑 **EXIT=0**。
- 同日晚仓库清单由 12 仓扩到 13 仓（新增 `tellurion-devkit`，服务卡见该仓 `SERVICE.md`），`check_repo_docs.py` 现为 13 仓齐套 / 豁免 3 仓——正文里的「12 仓」是审查当时的基线，不回改。
- **F10 其余四项**（同日）：core `AGENTS.md` kit → `v0.7.0`（`828d7c4`）；`local-dev.md` / `PRODUCT.md` / `V3-HANDOFF/00-README.md` 过期陈述订正与 `check_doc_counts.py` GBK 修复（`0286414`）；UI 双台账收敛（`b97a058`，`UI-REDESIGN-*` 17 条全部 ✅ 并登记为主台账「子台账 2」）。**至此 F10 六项全部 ✅；F1–F9 仍未开工。**

---

## 1. 直接结论

**这个项目已经是一套相当完整的量化研究工程底座，但还不是一条普通人可以放心走完的“AI 研究 → 可信验证 → 人类采纳 → 纸面监控”产品主链。**

它最突出的优点是：边界清楚、契约严格、测试资产多、失败通常愿意显式说出来；它最危险的问题不是“功能少”，而是**局部全绿与用户主链失真同时存在**：

- 回测引擎全量真库 `-race` 测试通过、覆盖率 76.8%，但本次用最小反例复现了**跌停日止损仍按旧价平仓**。这会直接影响退出价格、交易次数、回撤和胜率。
- 同一套 UI 的 932 条单测通过，但 WFA 页面发送的 `TrainDays/TestDays/StepDays` 与后端 `train_days/test_days/step_days` 不匹配，窗口参数被静默忽略，用户以为自己改了窗口，实际跑默认值或因区间太短失败。
- agent 与 orchestration 各自相关测试通过，但冻结协议 replay 的真实 HTTP 请求返回 `400 definition_hash_required`，跨仓接缝没有共同契约测试。
- 顶部“待审阅 3”实际是 **3 条已写采纳/否决、但结果尚未回填的台账记录**，不是 3 个等待审阅的候选；点击后也没有可直接处理的队列。
- 策略保存、promote、研究协议、证据包、晋级、FP 比较和五维监控主要停留在独立服务/API 层，没有形成统一的人类决策界面。

### 1.1 五档评分

分数是相对本项目“单人自托管 AI 量化实验室”的目标，不是行业绝对排名。平均分不抵消 P0。

| 档位 | 分数 | 一句话 |
|---|---:|---|
| 文档架构与卫生 | **6.3 / 10** | 分层和归档好，但 pin、启动指南、任务台账与现状已有明显漂移 |
| 产品设计与真实可用性 | **5.8 / 10** | 页面诚实、视觉统一，但黄金研究路径需要开发者拼 API，若干默认操作直接被挡 |
| 实现与领域正确性 | **6.4 / 10** | 基础设施强，生产身份/组合/研究链未完全闭合，成交与 PIT 仍有高风险旁路 |
| 测试与证据可信度 | **7.4 / 10** | 单测、真库、覆盖率和纪律显著进步，但跨仓线上形状与“真实触发”反证不足 |
| 文档与代码一致性 | **6.1 / 10** | 很多正确口径已写进文档，客户端、UI 文案和索引却没有跟上 |
| **综合（等权）** | **6.4 / 10** | **工程底座强于产品闭环；当前适合研究与开发，不宜把输出直接当作可信投资决策依据** |

### 1.2 当前最推荐的使用姿态

1. **可以用于**：在明确数据区间和部署成本口径后，做手工表达式/内置策略的探索性回测、结果比较、读取 provenance、查看监控与既有数据作业。
2. **只能谨慎用于**：WFA/批量、AI 探索、因子历史分析、风控与纸面订单。它们有真实能力，但存在上述断点或口径问题；每次使用必须核对实际请求、窗口、数据 schema、风险链和运行身份。
3. **暂不应据此**：判断策略已经通过严格 OOS、比较不同轮次的显著性、计算可信校准率、认为手工单受到完整风控，或推进真实资金。
4. **真钱**：没有开放。XTP 仍是 fail-closed 骨架，成交回报、独立账本、对账、订单重试与恢复尚未形成资金级闭环。

---

## 2. 做得好的地方

### 2.1 工程边界与契约纪律是真实资产

- core、agent、data、strategy、risk、orchestration、analytics、broker、contracts、kit 的职责和 schema owner 大体清楚；agent 不 import core，服务之间不通过编译期依赖耦合。
- 跨仓依赖使用真实 tag，禁止 `replace` 和 `go.work` 入库；contracts 的严格解码、canonical hash、conformance 与 release matrix 不是装饰。
- 数据库迁移有 advisory lock、锁内重读、checksum 和“账本领先代码拒绝启动”，冷启动并发问题已有真实修复与回归。
- 本次 `go build ./...` / `go test ./...` 在 data、risk、strategy、analytics、broker、contracts、kit 均通过；core 全量真库 `-race` 与 agent/orchestration 关键包也通过。

### 2.2 “不知道”没有被普遍伪装成“知道”

- `unavailable / absent / not_evaluated / legacy_unfrozen / invalid` 在证据、监控、风控和研究坐标中有明确区分。
- UI 对无数据、未锁定参数、不可判定、退役能力、503 和空结果有大量专门文案，而不是统一画 0 或绿色成功。
- 回测结果区分 `completed / invalid / failed`，不会仅凭结果 ID 存在就判成功；未定义指标显示原因，不强行补 0。
- 模型宿主 `Predictor=nil` 时如实记录 `model_unavailable` 并回确定性基线，没有把“回退”包装成模型推理能力。
- 事件内核未获权威时明确 `event_kernel=absent`，没有把装配层一致性写成权威 Event 精验。

### 2.3 回测基础设施已有不少硬防线

- 常规信号路径有停牌排除、T+1 可卖数量、涨跌停禁买/禁卖、日成交量截断和部分成交诊断。
- 财报主表达式路径按 `available_date` 对齐，未披露时为 NaN，而不是提前使用报告期数据。
- 复权锚首写者胜，漂移/缺锚会拒绝而不是静默重算。
- WFA HTTP 强制显式 `purge_embargo`，拒绝客户端自铸测试窗锁；锁定后同进程改窗口会被拒绝。
- provenance 记录数据快照、规则 hash、代码版本、参数 hash、成交时点等身份；关键冲突会 fail-loud。

### 2.4 AI 与安全边界的方向正确

- agent 只能经 HTTP 调 core，不直连 core 业务表；生成的 Go 不通过 `plugin.Open` 原生加载，WASM 有真实沙箱、内存/超时限制和 PIT 审计。
- AI 不得自批晋级，投资/技术复核与人类批准在设计上分离。
- broker 端有 `(account_id, client_order_id)` 原子 Reserve、载荷指纹和 unknown 不重发；mock/live 必须与对端 `/version` 一致，否则 core 拒启。
- 鉴权三态、loopback 发布约束、服务间 token、写面 503 和启动 WARN 有一致实现。

### 2.5 测试与运维已从“数量”走向“证据”

- core CI 已有 Postgres、`-race`、覆盖率门、integration tag 腿、双跑和契约 conformance；无 DSN 的特定 DB 用例现在会**直接失败**，不再静默 skip。
- `tellurion-devkit` 和 V3 测试计划明确 `pass/fail/inconclusive`、干净副本、只读诊断和证据要求。
- core runbook 已有整库 `pg_dump -Fc`、恢复到独立 `_test` 库、结构/行数对拍和破坏验证记录。
- 本次 UI 15 个路由实际打开均无控制台错误和 4xx/5xx，视觉与状态组件的一致性较好。

---

## 3. 主要问题与证据

> 严重度：P0 = 可直接导致错误研究结论/资金或数据安全风险/核心结论假证据；P1 = 关键工作流断或只能手工绕过；P2 = 明显低效、易错、维护成本高；P3 = 局部体验/卫生。

### 3.1 P0：跌停日止损旁路产生虚假平仓（已动态复现）

**事实**

常规信号在 `engine_daily.go` 有 `LimitUp/LimitDown` 检查，但 `processStopLosses` 的止损/止盈事件直接调用 `Tracker.ExecuteTrade`；该调用只排除停牌，没有接收当日 bar，也没有同等涨跌停/成交量约束。期末 `forceCloseAllPositions` 同样直接 `ClosePosition`，无价格时还可能回退最后已知价。

**本次反例**

- 临时 worktree 基于 core `1ac4e05`，未修改共享工作树。
- 持仓 100 股已 `AdvanceDay`，排除 T+1；补足 ATR 历史，先断言止损事件真实生成。
- 当日 bar 为 8.5 元、OHLC 全为 8.5、`LimitDown=true`。
- 止损事件为 `Price=9.99`，随后实际新增一笔 `direction=close, qty=100, price=9.9925`，持仓归零。
- 把“不应新增平仓”写成断言后：expected trades=1，actual=2，测试明确 FAIL。

**影响**

跌停无法卖出时，策略可能在回测中成功退出；止损价、成交价、费用、持仓、回撤、胜率、冷静期和换手记录都会被改变。`next_open` 主信号与止损/强平也可能混用不同成交时点。

**建议**

作为独立 P0 修复：统一所有退出路径的可交易性与成交时点，包括止损、止盈、期末强平、执行算法和部分成交；无有效价格/不可交易时应顺延并记录原因，不能按旧价静默成交。验收必须包含“事件确实生成 + 跌停/无量/停牌 + T+1 + 次日顺延”的行为测试，而不是源码存在性守卫。

证据：

- [engine_daily.go 止损直接成交](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/backtest/engine_daily.go#L1022-L1068)
- [engine_daily.go 期末强平](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/backtest/engine_daily.go#L1156-L1199)
- [常规信号跌停检查](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/backtest/engine_daily.go#L449-L460)
- [tracker.ExecuteTrade](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/backtest/tracker/tracker.go#L364-L471)
- 运行日志：`%TEMP%/tellurion-audit-20261210/probe-stoplimit3.log`、`probe-stoplimit-red.log`

> **订正 C4（2026-12-12）**：留存日志记的成交价是 `price=9.9925`，高于止损事件价 `9.99`。多头平仓走 `price×(1−slippage)`，要得到 9.9925 需要约 −0.00025 的负滑点；probe 的 tracker 滑点配置未随日志留存，这个数**无法从留存件复原**。判定所依赖的事实是 `before=1 after=2 positions=0` 与 `AUDIT_TRADE[1] dir=close`，二者都在留存件里，**结论不受影响**。

### 3.2 P1：总收益与 Sharpe 漏掉首个权益基准（已复现）

`GenerateBacktestResult` 用 `portfolioValues[0].TotalValue` 作为期初，而首个记录可能已经发生交易和费用；`initialCapital` 参数没有参与总收益基准。`CalculateReturns` 也从第二个点开始。

本次最小输入：初始资金 1,000,000，首日交易后权益 999,000，次日 1,000,000。结果 `TotalReturn=0.001001001…`（约 +0.1001%），而相对初始资金应为 0。

**影响**

首日交易越多、费用越大，收益和风险指标偏差越明显；不同策略若首日仓位不同，横向比较会失真。胜率的开仓费用归属和部分平仓费用也需要同批核对。

证据：[performance.go](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/backtest/metrics/performance.go#L479-L517)、[CalculateReturns](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/backtest/metrics/performance.go#L92-L109)、`probe-trading-metrics.log`。

> **订正 C1 / C2（2026-12-12）**
>
> **反例形态**：`probe-trading-metrics.log` 记的是 `total=0.001001001001001001 initial=1000000 end=1000000 startEquity=999000` —— 这是**以合成权益序列直接调用 `GenerateBacktestResult`** 的单元级反例，不是引擎跑出来的 run。它证明的是函数口径，不是某次真实回测的收益被算错。
>
> **影响范围必须限定**：本报告 §4.1 自测的有效口径是 `fill_timing=next_open`。该口径下待成交队列初值为空，首个交易日**没有任何成交**（信号、exec-algo 子单、止损均无），因此 `portfolioValues[0].TotalValue` 恰好等于初始资金，**偏差不出现**。该缺陷只在 `same_close`（首日即按收盘成交）下生效；在 `next_open` 下它是**潜伏缺陷**——一旦首日出现任何成交（未来改口径、加首日建仓、接入新执行路径）就会立刻变成真偏差。
>
> 因此本条的定级应读作「口径缺陷 + same_close 下生效」，而不是「当前默认口径下收益被系统性算错」。

### 3.3 P1：WFA 页面参数被静默忽略，默认请求不可依赖

后端契约为 `walk_forward_params.{train_days,test_days,step_days,min_train_days}`。UI 发送 `TrainDays/TestDays/StepDays/MinTrainDays`；Go 对带 snake_case tag 的字段不会把 `TrainDays` 匹配到 `train_days`，未知字段又未禁止，于是全部回落默认 250/60/60，`MinTrainDays=0` 也不是显式零值。

**实测**

同一份 117 个交易日日历：

- PascalCase `TrainDays=40/TestDays=20/...` → 按 `train=250/test=60` 处理，`window-lock` 返回 400“没有可锁定的折”。
- snake_case 40/20 → 成功签出 3 折。
- 完整 WFA 的合法小窗口请求成功产出 4 折，`oos_status=locked`。

此外，OpenAPI 仍写 `min_train_days <=0 = train_days/2`，而当前 `Validate()` 对显式 0/负数拒绝；UI 注释也保留旧口径。

**影响**

用户看到的窗口和实际执行窗口不一致；短区间页面操作直接失败。现有 UI 测试只验证“发了对象”，没有验证线上键名和后端解释。

证据：[WalkForwardBatch.vue](https://github.com/ruoxizhnya/tellurion-ui/blob/0d96d45/web/src/pages/WalkForwardBatch.vue#L413-L428)、[contracts/domain/backtest.go](https://github.com/ruoxizhnya/tellurion-contracts/blob/d63dadd/domain/backtest.go#L87-L110)、[openapi.yaml](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/docs/openapi.yaml#L6444-L6461)、`wodyewvhnv` 命令输出、`j4-wfa.log`。

> **订正 C3（2026-12-12）**：上面三条实测数据点里，**只有两条有留存件**，且端点与原表述不同：
>
> | 数据点 | 留存件 | 实际端点 |
> |---|---|---|
> | PascalCase 请求 → HTTP 400 | `j4-ui-exact-request.json` + `j4-wfa.log`（`===== ui-exact ===== HTTP 400`） | `j4-wfa.ps1` 打的是 `POST /api/walkforward`（**完整 WFA**），不是 `/api/walkforward/window-lock` |
> | snake_case 合法小窗口 → 4 折、`oos_status=locked` | `j4-valid-small-request.json` + `j4-valid-small-response.json` + `j4-wfa.log` | `POST /api/walkforward` |
> | “window-lock 返回 400『没有可锁定的折』” | **无留存件** | 未留存 |
> | “snake_case 40/20 → 成功签出 3 折” | **无留存件** | 未留存 |
>
> 「没有可锁定的折」这句错误文案确实存在于 `pkg/backtest/walkforward/oos_lock.go`（窗口锁签发路径），但**本报告没有留存任何打到 `/api/walkforward/window-lock` 的请求**。原表述把 400 归到 window-lock 端点，这一点无证据支撑，按上表重述。
>
> 不受影响的部分：PascalCase 请求被静默丢弃、回落 250/60/60、UI 注释与 OpenAPI 仍是旧口径——这三条由代码与留存请求体直接证明，仍成立。

### 3.4 P1：冻结协议 replay 的跨仓请求形状不兼容（真实 HTTP 复现）

agent `ResearchClient.SubmitReplay` 只发送 `idempotency_key`；orchestration `replayRequestBody.DefinitionHash` 必填，Service 在查协议前就校验。真实 POST 返回：

```json
{"error":"research: definition_hash is required","code":"definition_hash_required"}
```

agent 与 orchestration 各自测试均通过，因为 agent mock 不校验该字段，orch 单测按必填字段构造。agent API 文档甚至仍写“replay 请求体只有 idempotency_key/trial_id”，而 orch API 已明确必填 `definition_hash`。

**影响**

带 `protocol_ref` 的探索会在 trial 登记处失败，后续研究上下文、证据包和晋级无法开始；普通 legacy 探索不受这个特定字段影响。

证据：[research_client.go](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/pkg/ai/client/research_client.go#L276-L307)、[orchestration research.go](https://github.com/ruoxizhnya/tellurion-orchestration/blob/50a2767/internal/httpapi/research.go#L101-L111)、[research/service.go](https://github.com/ruoxizhnya/tellurion-orchestration/blob/50a2767/internal/research/service.go#L267-L280)、[agent api-schema](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/docs/api-schema.md#L78-L84)、[orch api-schema](https://github.com/ruoxizhnya/tellurion-orchestration/blob/50a2767/docs/api-schema.md#L628-L632)。

### 3.5 P1：PIT 仍有“知识版本”和 schema 两套缺口

1. **财务修订不可按当时版本重放。** data 侧 `UpsertFundamentals` 按 `(ts_code, trade_date)` 覆盖可变列；没有报告版本、首次披露时间或 ingestion 时点。后续更正后，无法重建“在更正前那个 as-of 看到的报表”。
2. **因子分析快照读裸表名。** `GetFundamentalsSnapshot` 使用 `FROM stock_fundamentals`，而主 PIT 查询已显式使用 `market.stock_fundamentals`。它服务 `internal/factoranalytics`，不是所有表达式回测的主数据路径。现有测试通过 `SaveFundamentalData` 写 public，再由同一裸表查询，因此无法发现生产数据在 market 时的空读。
3. **历史股票池不能由当前成分反推。** core 的历史指数成分 reader 生产为 nil，`index_code` 单独使用会拒绝；显式股票池只做上市状态过滤。若调用方提供当前成分或事后股票池，平台不能自动消除幸存者偏差。
4. **上市/退市数据不完整时存在宽松回退。** 上市窗口获取失败时可能退回“不过滤”；退市无有效价格时可能保留旧估值。需要按“不可判定不得假装全集完整”的原则复核。

证据：[reference_write.go](https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/store/reference_write.go#L365-L415)、[fundamentals.go 主 PIT](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/storage/fundamentals.go#L38-L72)、[fundamentals.go 快照](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/storage/fundamentals.go#L107-L121)、[fundamentals_pit_test.go](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/storage/fundamentals_pit_test.go#L39-L88)。

### 3.6 P1：策略/协议身份尚未成为执行绑定

`definition_hash/protocol_hash/universe_ref/label_ref` 已能进入部分请求信封、幂等口径和 provenance，但 core 主要校验形状并记录，不能据此证明实际执行的表达式/WASM 与 strategy 服务中的定义是同一份。`run_spec_hash` 也不包含全部身份。

WFA 子 run、异步 worker、订单决策与策略定义之间仍有断点；orchestration 的 `definition_hash` 同样主要是必填字符串和冲突账本，不重新计算策略内容。

**影响**

证据包、晋级和订单可以引用一个看似完整的身份，却无法仅凭它证明“这次成交来自该策略版本”。这与项目“任何订单可回溯到策略版本”的目标仍有距离。

### 3.7 P1：AI 验证器不是独立 OOS 裁判，多重检验分母跨 run 重置

- `ExperimentTrialStats` 按 `WHERE run_id = 当前 run` 计数。新 HTTP run 是新 UUID，因此跨轮、跨天、人工重试的历史尝试不会全部进入统计分母；它只解决同一 run 重启后的计数。
- 默认 `DatasetSplit=train`，没有最终 holdout；robustness 的 neighbors 主要是本轮已成功尝试，redundancy 的 Existing 是本轮前几次结果，不是现有策略组合。
- bias 固定为当前股票池 + 前复权，并未独立评估前视/幸存者偏差；因果维通常在委员会后只对 best 补做。
- 引擎结果已是扣成本净值，economic 维又把 `TotalReturn` 当 `GrossReturn` 再减一次估算成本，且未使用协议实际成本。
- 探索 run 只在内存 map 中，没有列表和重启恢复；实验行能持久化，但运行状态、stop/steer/ask 上下文不能靠它还原。

**影响**

页面上的“概率”和六维裁决应被理解为**启发式研究质疑**，不能解释成经过独立样本外验证的胜率，也不能直接用于校准仓位。

证据：[experiment.go](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/pkg/aistore/experiment.go#L241-L261)、[loop.go](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/pkg/ai/loop/loop.go#L336-L345)、[loop.go 验证输入](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/pkg/ai/loop/loop.go#L460-L484)、[turnover.go](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/pkg/ai/validation/turnover.go#L112-L126)、[economic.go](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/pkg/ai/validation/economic.go#L175-L197)。

### 3.8 P1：采纳与校准闭环没有“结果回填”终点

`adoption_ledger` 只提供不可变插入；同一 `proposal_id` 再写返回 409，没有 resolve/PATCH。UI 首次采纳/否决时通常不传 `outcome_hit`，之后也没有回填操作。

本次真实读面：

- `/api/pipeline/calibration`：`sample_size=0`、`pending=3`、entries 3 条且全部 `outcome_hit=null`。
- `/api/review/pending`：`pending=3`。
- `/api/pipeline/experiments/count`：`count=0`。

前两个数字并不矛盾：待审阅的实际定义是“已写决策但待结果回填”。问题在 UI 把它称为“待审阅”，且没有告知它是待复盘/待回填，也没有可点击队列。`experiments=0` 与 adoption=3 可以来自独立 e2e 台账或协议失败发生在实验行创建前；本次未查库，不能归因于某一条具体路径。

**影响**

用户会误以为有 3 个候选尚未审阅；长期看，没有正常回填就没有校准样本，“校准优于准确率”的产品目标无法形成数据闭环。

证据：[adoption.go](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/pkg/aistore/adoption.go#L59-L73)、[agent api-schema pending 定义](https://github.com/ruoxizhnya/tellurion-agent/blob/7c3b55c/docs/api-schema.md#L189-L189)、[ReviewDesk.vue](https://github.com/ruoxizhnya/tellurion-ui/blob/0d96d45/web/src/pages/ReviewDesk.vue#L14-L31)、[AppHeader.vue](https://github.com/ruoxizhnya/tellurion-ui/blob/0d96d45/web/src/components/layout/AppHeader.vue#L18-L38)。

### 3.9 P1：组合链已前进，但仍不是权威执行链

旧审查的“零生产导入者”已经过时：当前 `pkg/backtest/portfolio_chain.go` 有生产入口，`policy.Build` 会在 shadow 调仓日计算。但：

- 默认 `off`；`shadow` 只计算、记录，不改变订单；
- `rebalance.Build` 仍无生产执行调用；
- `authoritative` 明确返回尚未启用；
- 旧 tracker 和既有信号→目标持仓路径仍决定实际成交。

这是一种诚实的渐进接线，不应再报“完全没接线”；但也不能把 V3 的“完整策略→目标组合→订单意图”当成已经驱动生产回测。

证据：[portfolio_chain.go](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/backtest/portfolio_chain.go#L1-L79)、[engine_daily.go shadow 调用](https://github.com/ruoxizhnya/tellurion/blob/1ac4e05/pkg/backtest/engine_daily.go#L431-L438)。

### 3.10 P1：手工单、纸面系统与真钱运营仍未闭合

- **风控适用集与 UI 文案不一致。** 当前 `ManualOrderPreset` 至少包含硬边界；装配 breaker 时还包含接管态。UI 仍写“适用闸门集为空、六门全部未评估、不会经过任何风控裁决”。
- **部分不可判仍放行。** 手工单没有 ADT 时流动性门可以 `not_evaluated` 后继续；新鲜度/日历不可判也不等于拒绝。策略 run 的未知 ADT 则拒绝。这里需要按“研究模拟/纸面/真钱”分别定明确安全口径。
- **换手、权益、成交回报和独立账本未完整接通。** 手工单缺日度换手记账面；冷却/熔断的生产权益与成交触发不完整；`FillReceipts`、`LiveLedgerWriter` 主要在测试中；订单列表主要依赖进程内缓存。
- **订单重试可能产生第二笔。** core HTTP 入口没有稳定的客户端订单意图幂等键，`brokerhttp` 每次提交可能生成新的 `client_order_id`；发送后超时/unknown 后的安全查单与重试需要补强。broker 自身的 Reserve 不能弥补调用方换键。
- **对账仍偏向同源自检。** local 与 broker 共用一次账户/持仓读取，默认关闭，不能替代“独立本地账本 vs broker 快照”的对账。
- **紧急清仓可能部分失败但返回 200。** skipped 只在响应体中，调用方若只看状态码会误以为全部平仓。

这些不影响“当前 mock 不会动真钱”的事实，但决定了真钱重开仍不具备条件。

### 3.11 P2：同步 WFA 锁与多重检验协议不足以承载长期 OOS 结论

- 锁注册表在 core 进程内存中，重启/多实例可重新签发；身份只含 strategy、排序股票池、日期区间，不含策略参数、成本、数据快照、definition/protocol。
- 因此“同进程同窗口改 train/test”会被拦，但改策略参数、成本或数据版本不一定会被识别；重启后窗口锁清空。
- `purge/embargo` 只按交易日间隔，不知道标签结果区间、特征窗口和持有期。对 20 日 forward label 只 purge 1 天，仍可能让跨边界标签泄漏。
- WFA 本身是同策略同参数的分时段稳健性概览，不是参数优化；`overfit_score/prob_no_overfit` 是衰减启发式，不是 PBO。
- DSR 实现存在，但未找到生产调用方；未发现 PBO/CSCV、全历史试验账、最终 holdout 的完整生产闭环。

### 3.12 P2：文档与版本真相失真

- `REPO-MAP` pin 表仍写 contracts `v0.10.0`，实际各仓 `v0.17.0–v0.32.0`；analytics 已引入 contracts `v0.32.0` 却写“未引入”。工作区级检查报 10 处漂移。
- core `AGENTS.md` 写 kit `v0.5.0`，当前 go.mod 为 `v0.7.0`；agent `AGENTS.md` 与 go.mod 均仍为 contracts `v0.25.1`，但 REPO-MAP 写成 `v0.10.0`，且各消费仓版本已经明显分化。
- `local-dev.md` 前文仍写 Go 1.25、PG 17.5、Redis 7.4、容器因 `cmd/strategy` 构建失败；后文又承认构建阻断是历史。当前 core README/AGENTS 是 Go 1.26.11、Redis 已移除、broker 为必需服务。
- `PRODUCT.md` 仍写“宿主 PG 没有备份”，但 core runbook 已有 2026-11-12 整库备份/恢复演练、脚本和破坏验证。准确说法应是“已有方案与单次演练，定时/异机备份与当前 RPO 未由仓内证据证明”。
- `V3-HANDOFF/00-README.md` 仍停在 2026-12-07 的 M0 状态，没有醒目的“已被后续收口报告取代”。
- UI 主台账称“活跃层无开放项”，新 redesign 台账却记录 17 项施工与“全部收口、未提交”，并保留草案/逐任务旧状态，形成第二真相。
- 活跃文档链接检查有 5 条 `file:///` 越界误判；文件实际存在，属于链接规范与检查器不兼容，不是丢失。
- UI lint 为 0 error，但 2,150 个格式 warning，主要是模板换行。

---

## 4. 用户现在应该如何使用

> 以下只写本次实测或明确标注“静态可行、未实测”的方式。启动前先读各仓当前 `AGENTS.md`，不要照抄 11 月旧指南中的版本和环境。

### 4.1 推荐的最短可用路径：手工探索性回测

**适合**：验证一个内置策略/股票池在给定历史区间的大致表现，不用于证明策略可晋级。

1. 准备可达的 core、data、broker、risk、agent（如需 AI）和 PostgreSQL；推荐使用隔离栈，不要直接在唯一开发库上试迁移/清数据。
2. 检查：
   - `GET :8085/healthz`：进程存活；
   - `GET :8085/readyz`：数据库、schema、PIT 审计就绪；
   - data/risk/broker/strategy 各自 `/healthz`；
   - `GET /api/stocks/count`、目标股票的 `/api/ohlcv/{symbol}` 和交易日历覆盖。
3. 在 UI `/backtest` 选择策略、股票池、起止日期和初始资金。
4. **不要把页面手续费/滑点输入当成部署参数**。当前实际成本来自 core 引擎配置与默认值；本次环境实测有效口径为：
   - `fill_timing=next_open`
   - `slippage_rate=0.001`
   - `commission_rate=0.0003`
   新环境必须以 `EffectiveCostCaliber`/启动配置/实际 provenance 重新核实，不能把这三个数当成所有部署的恒定值。
5. 在“参数锁定”中显式填入部署实际值并保存。锁定只证明声明值等于引擎值，不证明策略正确。
6. 运行后依次查看：
   - `status/result_status` 与 `invalid_reasons`；
   - 报告、成交、权益；
   - provenance 的 `dataset_snapshot_hash / params_hash / version_hash / risk_rules_hash / fill_timing`；
   - monitor 的 `unavailable/fallback`，不要把“没算”读成“无漂移”。
7. 用 `/backtest/compare` 比较多次结果时，只比较相同数据区间、成本口径和成交时点的有效 run；`invalid` 不进入差异结论。

**本次实测样例**：`600000.SH`、2024-01-01–2024-06-30、初始资金 100 万、momentum、`next_open/0.001/0.0003`，返回 completed、7 笔成交，run id `098f8c53-b357-46d4-9a73-c3b76f1d7168`。**该结果只证明链路可运行，不证明策略有效；在首日基准和退出旁路修复前，不建议引用其收益/Sharpe 做决策。**

### 4.2 数据准备与质量核查

**可用入口**

- UI `/data-sync`：作业队列、重试/取消、排程、worker、同步读数、退市状态计数。
- API：`/api/sync/*`、`/api/datasource/status|health`、`/api/datasets/{hash}`、`/api/evidence/{content_hash}`。
- 数据仓原生 API：日历、universe、证据等（浏览器不直接可达）。

**使用纪律**

- 先确认目标区间的交易日历、行情、财务和复权锚，而不是只看服务健康。
- `stocks/count` 的 active/delisted 能说明股票池状态，但不能证明历史成分、退市日期和 PIT 财务完整。
- 失败的同步作业要读错误；不要把“队列里有记录”当成数据已覆盖。
- 无数据、服务不可用、快照回退和 source uncovered 是不同状态，应分别处理。
- 不向生产表写入手工夹具；需要构造反例时使用一次性数据库。

### 4.3 AI 探索、追问与采纳

**可用入口**

- `/explore`：启动、状态、停止、指方向、追问、标记。
- `/review`：候选审阅、校准、实验/采纳台账。
- core `/api/explore/*`、`/api/pipeline/*` 经 agent 反代。

**当前限制**

- 没有 run 列表；需要保存启动返回的 `run_id` 和 URL `?run=`。进程重启后内存 run 状态不可恢复。
- 候选卡的证据坐标仍可能缺失；“无法回溯”是诚实状态，不要把 Sharpe 旁的入口当成已有原始证据。
- 前端“平台面积 × 因果强度”是近似排序，不是后端权威评分。
- 六维概率和质疑只能用于决定下一步研究，不是独立 OOS 概率。
- “采纳”目前只写决策台账，不会把策略保存进 strategy 服务，也不会自动晋级。
- 已采纳/否决但未回填的记录会进入 `pending`；应在 UI/文案中把它当“待复盘”，不是“待审阅候选”。

**建议操作**

- 每轮只验证一个清晰假设，保存方向、区间、票池、参数、种子和 run id。
- 把失败尝试和环境失败分开记录；不要只保留最优 run。
- 不根据同一批 OOS 结果反复调参后仍称其为最终样本外证据。
- 真实 LLM 调用、费用和配额本次未消耗；无 key 时只能验证失败与装配路径。

### 4.4 WFA、批量与严格验证

**当前可行方式**

- 优先直接调用 core `POST /api/walkforward`，使用 **snake_case**：
  `walk_forward_params: {train_days,test_days,step_days}`，`purge_embargo: {purge_days,embargo_days}`，`initial_capital` 必填。
- 或使用 orchestration 的父作业/研究协议链；但后者当前有 replay `definition_hash` 断点，且需要补齐 `DATA_URL/CORE_BACKTEST_URL/CORE_PAPER_URL` 等运行配置与服务凭证。
- `POST /api/walkforward/window-lock` 可在不跑回测时验证窗口计划；适合先检查日历长度和折数。

**不要这样用**

- 不要直接相信当前 UI 的 Train/Test/Step 输入已生效；在修复前，以响应中的实际 folds/params 为准。
- 不要把 `oos_status=locked` 理解成“最终 holdout 从未被污染”。它只覆盖特定进程/身份下的窗口复判。
- 不要把 `overfit_score` 当 PBO，把 WFA 的 `overall_pass` 当未来收益保证。
- purge/embargo 应按标签和持有期设计，不是随便填 1 天。

### 4.5 纸面运行、监控与风控

需要区分三个不同入口：

1. **`/paper-trading` 的手工订单**：走 core execution → broker mock，适合观察订单和风险链；不是完整的日更研究组合纸面系统。
2. **`cmd/paperday`**：按日推进 buy-and-hold 纸面权益，提供 `run-day / actual-vs-expected / revalidation-sources`，默认 `:8092`，不在 core `:8085` 网关后。
3. **orchestration FP/monitor/revalidation**：负责预注册 spec、证据、报告和生命周期；需要额外装配与人工/外部调度，不会在实验结束后自动完成全套晋级。

手工下单前必须读实际 `risk_chain`：`pass/reject/not_evaluated` 分别表示真判、拒绝和未判，不能把未评估当通过。UI 当前“六门全空”的预置文案已过期，应以响应和当前代码为准。

### 4.6 研究协议、证据包、晋级和策略资产

这些能力目前主要通过独立服务 API 使用：

- strategy `:8090`：定义、版本、artifact、promote、lifecycle；
- orchestration `:8088`：research specs/protocols/trials、evidence bundles、promotions、FP、monitor/revalidation；
- analytics `:8087`：分析报告与归因；
- paperday `:8092`：纸面日循环和五维输入。

浏览器没有到这些服务的通用反代，普通用户不应需要直接记这些端口。当前更适合开发者/API 工作流；在 core 补齐只读聚合/反代与 UI 黄金路径前，不建议把它描述成“已完成的人类审批工作台”。

### 4.7 备份、恢复与升级

- 使用 `tools/pg_backup_drill.ps1` 和 core runbook §7 做整库备份/恢复演练；恢复只进独立 `_test` 库。
- 不要因为脚本存在就认为已有每日备份或异机副本；需在仓外核实计划任务、保留周期、异机复制和最近恢复记录。
- run 明细默认保留 90 天、汇总/provenance 365 天；长期研究审计应在到期前导出或归档，不能把数据库当永久证据库。
- 升级跨仓契约前运行 pin 检查、contracts conformance 和各仓测试；先核对 `REPO-MAP` 与 go.mod，当前该表本身不可信。

---

## 5. 工作流成熟度总表

| 工作流 | 实际入口 | 成熟度 | 主要阻断 |
|---|---|---|---|
| 数据准备与质量核查 | UI `/data-sync`、data API、evidence | **L2** | 缺统一“研究区间是否足够”结论；历史成分/修订/退市日期不完整 |
| 手工假设→回测→比较→血缘 | `/backtest`、`/backtest/compare` | **L2–L3** | 能跑通；费率控件误导、首日/退出指标口径缺陷 |
| AI 探索→干预→质疑 | `/explore`、agent API | **L1–L2** | run 不持久、无列表；验证器非独立 OOS；协议链断 |
| 采纳→结果回填→校准 | `/review`、pipeline API | **L1–L2** | 只有不可变插入，无回填；角标语义错位；不能自动入策略库 |
| WFA/批量/负结论/证据包 | `/walkforward`、core/orch API | **L1–L2** | UI 字段失效；协议 replay 400；证据/晋级靠手工 API |
| Paper→实际 vs 预期→再验证/退役 | paperday、orch、analytics | **L1–L2** | 多服务手工拼接，无统一 UI；调度默认关，不会自动晋级/退役 |
| 组合→订单→风控→成交/对账 | 回测内部 shadow、`/paper-trading`、broker | **L1–L2** | 新组合链不权威；风控/权益/成交/对账不完整；重试和恢复有缺口 |
| 安装、备份、恢复、升级 | compose、runbook、脚本 | **L2** | 旧指南误导；定时/异机备份和当前恢复状态未证实 |

L0 不可达；L1 仅代码/API 碎片；L2 可由开发者手工拼通；L3 用户可按文档独立完成；L4 可重复、可观察、可恢复且证据完整。

---

## 6. 将来如何进化

### 6.1 第一优先：先让数字可信、接缝可用、数据可恢复

1. **统一退出与成交时点。** 修复止损/止盈/强平/执行算法绕过涨跌停、成交量和下一时点的问题；补“事件真实生成”的反例与次日顺延。
2. **修正收益/胜率/费用口径。** 以期初现金和完整现金流为基准，核对首日费用、开平仓费用归属、部分平仓和指标 undefined 条件；对同一批真实 run 做前后差异报告。
3. **修 WFA 线上契约。** UI 改 snake_case，删除或正确表达 `min_train_days`；请求层禁止未知字段或至少对拼写不匹配 fail-closed；用真实 HTTP 测试锁定“表单值 = 后端实际 folds”。
4. **修协议 replay 跨仓契约。** 明确 `definition_hash` 由谁生成、如何与实际候选绑定；agent/orchestration 共用同一份请求 schema 和消费者驱动契约测试。
5. **补齐 PIT 知识版本与 schema 一致。** 财务修订保留版本/首次可见时间；所有 fundamentals 查询统一显式 schema；历史 universe、退市和上市窗口不可判时明确降级，不静默当全集。
6. **建立全历史试验账本与最终 holdout。** 所有 run（包括失败、人工重试、跨轮）进入选择偏差分母；协议预算与统计 N 同源；最终保留集与搜索集物理/权限隔离。
7. **确认备份调度和恢复 RPO。** 在已有脚本上补仓外定时、异机副本、保留策略和周期性恢复证据；长期审计数据避免被 90/365 天保留期删除。

### 6.2 第二优先：收敛成一条用户愿意每天用的黄金路径

1. **一个研究 run 列表与统一待办。** 区分“待审阅候选 / 待回填结果 / 待复核证据 / 待处理故障”，顶部数字可点击并直接进入对应队列。
2. **从探索到采纳不断点。** run → attempts → verdict → evidence → adoption → result resolve → strategy definition/version 用稳定 ID 串起来；采纳后明确“只记账”还是“已入资产库”，不能给假按钮。
3. **统一 WFA/研究协议/证据包/晋级入口。** 至少提供 core 只读聚合与少量受权写操作，让用户在 UI 完成“冻结协议、查看 trials、补证据、提交复核、查看当前阶段”，不必记五个端口。
4. **把部署口径变成只读事实。** 回测页显示引擎实际佣金/滑点/成交时点及其来源；若允许覆盖，就必须在执行层真正生效并进入 run 身份，否则移除输入框。
5. **提供数据就绪报告。** 按目标区间/票池报告日历、行情、财务、复权、退市、成分和证据覆盖，明确“可用于哪类结论”，而不是只显示作业成功。
6. **让报告回答“比上次好在哪、差在哪”。** 同窗口比较收益、回撤、成交、成本、暴露、数据版本和失败原因；不同窗口/不同股票池必须禁止直接比较。
7. **减少文档和导航的第二真相。** 更新 pin、启动指南、备份结论、手工单文案和 V3 状态；UI 新台账只有一个开放项入口。

### 6.3 第三优先：在真实痛点出现后扩展

- **组合权威链**：先在 shadow 与旧链逐笔对拍，再按显式授权切 authoritative；不要为了完成 V3 名义直接改实际下单量。
- **Event 权威内核**：先证明 Batch/Event 在同一策略、同一数据、同一成本下的差异可归因，再决定是否替代现有路径。
- **模型族/生成式特征**：先拿“简单基线的具体瓶颈 + 预注册增量实验”，再投入 GBDT/DL/LLM 特征；知识截止与原文可见时间必须先有隔离契约。
- **更多数据源/跨境/宏观 UI**：以一个真实假设因子完成验证为进入条件，避免继续增加“后端有、用户找不到”的能力。
- **自动监控/再验证/退役**：在有持续运行的 paper 组合和可靠权益/成交数据后再做自动触发；当前不应为了页面完整而发明健康结论。
- **真实券商**：另过资金安全门，至少完成稳定 client order id、发送后 unknown 查单、重启补拉成交、独立账本对账、部分成交/重复单/断连恢复、紧急退出与人工接管演练。

---

## 7. 外部研究口径与适用边界

本次方案参考了以下权威来源，用于确定审查维度，而不是用外部产品功能数量给项目打分：

- Bailey & López de Prado，[The Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf)，2014：试验次数、非正态和选择偏差校正；DSR 不能修复泄漏，也不能证明因果。
- Bailey et al.，[The Probability of Backtest Overfitting](https://escholarship.org/uc/item/4w1110bb)，期刊 2016 / eScholarship 2017：PBO/CSCV 的适用条件；PBO 不是策略亏损概率。
- López de Prado，[Advances in Financial Machine Learning](https://www.wiley.com/en-cn/Advances+in+Financial+Machine+Learning-p-9781119482109)，2018：purging/embargo 与标签重叠；不能替代 PIT 和最终留出集。
- NautilusTrader，[Bar-Based Execution](https://nautilustrader.io/docs/latest/concepts/backtesting/bar-execution/) 与 [Fill Models](https://nautilustrader.io/docs/latest/concepts/backtesting/fill-models/)：bar 时间戳、下单时点、延迟与流动性会改变成交结论；页面未标发布日期，访问日期为 2026-12-10。
- 上交所，[交易规则（2026 修订）](https://www.sse.com.cn/lawandrules/sselawsrules2025/trade/universal/c/c_20260424_10816492.shtml)，2026-04-24 发布、2026-07-06 生效；历史回测应使用当时有效规则，不能用新规则追溯全部年份。
- 上市公司信息披露管理办法，[中国政府网](https://www.gov.cn/gongbao/2025/issue_12026/202505/content_7022576.html)，2025-03-26 公布、2025-07-01 施行：法定披露期限不等于实际可见时间。
- OWASP，[LLM01 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) 与 [LLM06 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)，2025 版：不可信工具输入、最小权限、宿主授权、审计和人审。
- ISO，[9241-11:2018](https://www.iso.org/standard/63500.html)：可用性按效果、效率和满意度评估；本报告以任务完成率、人工绕行、错误和恢复成本作为代理，未做真实用户计时访谈。

---

## 8. 验证矩阵与未覆盖项

### 8.1 本次实际通过的检查

| 范围 | 结果 |
|---|---|
| core build / vet / gofmt | 通过 |
| core 全量真库 `-race` + 覆盖率 | 通过；76.8% total / backtest 82.9% |
| UI lint / typecheck / 932 tests / build | 0 error、通过、通过、通过；2,150 warnings |
| agent AI + cmd 关键包 | 通过 |
| orchestration research/promotion/httpapi/evidencebundle | 通过 |
| data / risk / strategy / analytics / broker / contracts / kit 默认测试 | 通过 |
| 文档 count/archive/guide/repo docs | count 无 workspace 通过；workspace pin 10 处漂移；archive/guide/repo docs 通过 |
| 文档链接检查 `check_doc_links.py`（**订正 C6 补入**） | **退出码 1**：活跃层 597 条链接、5 条断链，全部是 `docs/reviews/2026-12-08/v3-implementation-vs-design-audit.md` 里的 `file:///` 链接，**早于本次审查**，非本报告引入 |
| `tellurion-devkit`（**订正 C6 补入**） | 基线已记录 HEAD `961d590`；**未作为 harness 执行**，仅静态阅读 `START-HERE.md` 的证据规则 |
| 15 个 UI 路由 | 实际打开，无控制台错误和 4xx/5xx |
| 手工同步回测 | 实际完成并读取 report/provenance/monitor |
| 合法小窗口 WFA | 实际完成 4 折，locked |
| 协议 replay 负向 HTTP | 400 `definition_hash_required` |
| 跌停止损反例 | 先复现成交，再以“不应成交”断言得到预期 FAIL |
| 收益基准反例 | 复现 +0.1001% 与初始资金应为 0 的差异（**订正 C2**：合成权益序列直调 `GenerateBacktestResult` 的单元级反例，非引擎 run） |

> **留存件核对（2026-12-12）**：本表并非每一行都有留存件。逐行映射见 **附录 A**；其中「协议 replay 负向 HTTP 400」「§3.8 的三个读数（calibration / pending / experiments）」「§3.3 的 window-lock 400 与 3 折」在证据目录里**没有对应文件**，只能按“当时执行过、结果未留存”登记，不应按 E3 证据等级引用。

### 8.2 明确未验证 / 不能据此下结论

- 未从空环境完整执行全新安装、Docker 构建和首次管理员引导；J0/J7 只做现状与文档核查。
- 未消耗真实 LLM token、未验证模型生成质量、因果解释有效性或完整 100 次无人干预实验。
- 未调用付费 Tushare，未验证最新全市场数据完整性、财务修订样本和真实退市退出。
- 未执行完整 G0–G11 V3 harness、全部 Playwright E2E、integration tag 全套、双跑侧车、GitHub CI 历史和漏洞扫描。
- 未做真实券商、真实资金、断连/重复单/恢复演练；相关结论仅为代码路径与 mock 能力审查。
- 未查询当前部署数据库来归因 `experiments=0` 与 `adoption=3` 的具体来源；只确认了计数定义和可能路径。
- 未做用户访谈或计时实验；满意度与认知负荷来自页面走查和可观察操作，不是统计意义上的可用性研究。
- 未评价任何策略的收益水平或未来有效性，报告中的 run 仅作链路证据。
- **（2026-12-12 补登记）** 未把 `tellurion-devkit` 作为 harness 执行，只读了它的证据规则；因此“独立验收框架可用”这一优点是文档级判断，不是本次跑通的结果。
- **（2026-12-12 补登记）** 未给出 ISO 9241-11 的效果 / 效率 / 满意度**代理指标数字**（任务完成率、重复操作次数、错误次数、关键等待时间、文档跳数）。§7 只声明未做计时访谈，正文也没有这些数字；本报告的“可用性”结论因此只到页面走查与可观察操作这一层。
- **（2026-12-12 补登记）** 未盘点第三档 F 组的工程质量项：死路由 / 死页面、超大文件、全局状态、生产零消费者包、资源池。依赖漏洞扫描已在上面声明未做。

---

## 9. 历史发现复核

| 历史发现 | 本次状态 | 当前证据 / 限制 |
|---|---|---|
| 2026-11-13：e2e 对非 200 只记日志仍 PASS | **当前代码已加强，完整 e2e 未重跑** | `e2e/tests/integration_test.go` 多处改为 `require.Equal(http.StatusOK, …)`；未执行活栈全套，不能宣称所有 e2e 已无假绿 |
| 2026-11-13：core integration tag 从未进 CI | **已修复** | `.github/workflows/ci.yml` 有 `go vet -tags=integration` 与 `go test -tags=integration ./pkg/storage/... ./pkg/backtest/...`；本次未重跑该 tag 全套 |
| 2026-11-13：core 无真库时大量 skip | **纪律已改变** | 本次无 DSN 的 storage/backtest 直接失败；随后一次性真库全量 `-race` 通过 |
| 2026-11-13：UI 7 条 Playwright 失败、覆盖率无门 | **旧分类已闭环，当前 E2E 未重跑** | UI 台账记录 218 passed / 0 failed / 2 skipped 与后续隔离修复；本次只跑 932 条 Vitest 和 15 路由走查，不把它当作完整 Playwright 通过 |
| V3A-01：组合链零生产导入 | **已部分修复，但未权威化** | 现有 `portfolio_chain.go` 有生产入口和 shadow；rebalance 仍不驱动订单，authoritative 未开 |
| V3A-03：definition_hash 未进 core 决策身份 | **部分改善，绑定仍不完整** | 请求信封/provenance/幂等已有透传；实际表达式/制品一致性、异步/WFA/订单贯穿仍未闭合 |
| V3A-10：测试 import 被当生产消费者 | **已修复** | `package_wiring_test.go` 明确跳过 `_test.go`，并有 V3A-10 注释 |
| 主题切换死控件 | **已修复** | 当前 `AppHeader.vue` 无 `toggleTheme` / “开发中”匹配，浏览器也未见该按钮 |
| `PRODUCT`：宿主 PG 无备份 | **已过时** | runbook 与 `pg_backup_drill.ps1` 证明方案和 2026-11-12 演练存在；定时/异机与当前 RPO 仍未证实 |
| V3A-02：Event 权威内核缺失 | **仍未成为权威** | 当前有 K3/weight_replay 注册与边界，但 `EventKernelAvailable`/权威切换仍是独立任务；本次未做权威对拍 |
| V3A-09：FP 比较报告与晋级缺口 | **部分补证，未形成通用 UI 工作流** | 2026-12-08/09 已有真实预注册 spec、paperday 同窗报告与负结论证据；本次未复验这些历史产物，也未看到统一晋级界面 |

---

## 10. 建议的修复顺序（不含排期）

1. **CORE-EXIT-FILL-REALISM**：止损/止盈/强平/执行算法的可交易性、价格、时点与部分成交统一。
2. **CORE-RETURN-BASELINE**：收益、Sharpe、胜率与开平仓费用口径。
3. **UI-WFA-WIRE**：snake_case、min_train 三态、未知字段 fail-closed、真实 HTTP 消费者测试。
4. **AGENT-ORCH-REPLAY-CONTRACT**：definition 身份生成/传递与跨仓契约测试。
5. **PIT-SCHEMA-REVISION**：fundamentals schema、修订版本、历史 universe/退市缺口。
6. **RESEARCH-TRIAL-LEDGER**：全历史试验计数、holdout、协议与实际候选绑定、经济维成本口径。
7. **ADOPTION-RESOLVE**：结果回填 API + UI + 角标语义改名。
8. **UI-GOLDEN-PATH**：run 列表、统一待办、策略资产/证据/晋级只读聚合。
9. **RISK-EXECUTION-RECOVERY**：按 paper/真钱分级处理 not_evaluated、订单幂等、成交回报、独立对账。
10. **DOCS-TRUTH-SYNC**：pin、启动指南、备份、手工单、V3 状态、UI 台账和 OpenAPI 描述。

其中 1–5 应先于任何“策略已通过验证”的对外结论；6–8 是产品从“能跑”变成“愿意每天用”的关键；9 是真钱重开的前置，不应与普通研究功能混在同一阶段。

---

## 附录 A：证据索引（2026-12-12 核对）

证据目录 `%TEMP%/tellurion-audit-20261210/` 共 50 个文件，2026-12-12 逐个核对仍在（临时 worktree `wt-core` 已按声明删除）。

### A.1 有留存件的断言

| 报告位置 | 断言 | 留存件 |
|---|---|---|
| §3.1 | 跌停日止损旁路新增平仓 | `probe-stoplimit3.log`（`before=1 after=2 positions=0`、`AUDIT_TRADE[1] dir=close qty=100 price=9.9925`）；`probe-stoplimit-red.log`（断言后 expected 1 / actual 2，FAIL） |
| §3.2 | 收益基准漏首个权益点 | `probe-trading-metrics.log`（`total=0.001001001001001001 initial=1000000 end=1000000 startEquity=999000`） |
| §3.3 | PascalCase 请求被拒 / snake_case 成功 4 折 locked | `j4-ui-exact-request.json`、`j4-valid-small-request.json`、`j4-valid-small-response.json`、`j4-wfa.log`、`j4-wfa.ps1` |
| §3.5 | 快照读裸表名的测试盲区 | `probe-fundamentals.log`（该用例 PASS —— 正是“写裸表、读裸表”所以测不出生产空读） |
| §4.1 | 手工同步回测样例 | `j2-backtest.log`（run id `098f8c53-b357-46d4-9a73-c3b76f1d7168`、7 笔成交、`fill_timing=next_open`）、`j2-valid-response.json`、`j2-missing-lock-error.json`、`j2-drift-form-slippage-error.json` |
| §8.1 | core 全量真库 `-race` + 覆盖率 | `core-full-testrun.log`（`go test ./... -count=1 -race`、`versionOverride=1ac4e05…`、总量 76.8%、`pkg/backtest` 82.9%、门通过） |
| §8.1 | core 无 DSN 时 DB 用例直接失败 | `core-target-tests.log`（5 条 `--- FAIL`，均为 `TEST_DATABASE_DSN 未设置`） |
| §8.1 | UI lint / typecheck / 单测 / build | `ui-lint.log`、`ui-typecheck.log`、`ui-unit-tests.log`（88 files / 932 passed）、`ui-build.log` |
| §8.1 | 15 个 UI 路由无控制台错误与 4xx/5xx | `ui-recon.log`、`ui-recon.json`、`ui-recon.cjs` + 15 张 `.png` |
| §8.1 | agent / orchestration 关键包 | `agent-target-tests.log`、`orch-target-tests.log` |
| §8.1 | 七个仓默认测试 | `data-tests.log`、`risk-tests.log`、`strategy-tests.log`、`analytics-tests.log`、`broker-tests.log`、`contracts-tests.log`、`kit-tests.log`（均为 `ok` 行；**未记录退出码**） |

### A.2 无留存件的断言（按“当时执行过、结果未留存”登记，不得按 E3 引用）

- §3.3 的「window-lock 返回 400『没有可锁定的折』」与「snake_case 40/20 → 成功签出 3 折」——留存的 `j4-wfa.ps1` 打的是 `/api/walkforward`。
- §3.4 的 replay `400 definition_hash_required` 响应体——证据目录里没有任何 orchestration 的 HTTP 日志。
- §3.8 的三个读数（`/api/pipeline/calibration` `sample_size=0/pending=3`、`/api/review/pending` `pending=3`、`/api/pipeline/experiments/count` `count=0`）。
- §8.1 的「core build / vet / gofmt 通过」——无对应日志。
- §8.1 的文档巡检四个脚本结果——2026-12-12 复跑可复现（`check_archive_index` / `check_guide_refs` / `check_repo_docs` 退出码 0；`check_doc_counts --workspace ..` 退出码 1、10 处漂移；`check_doc_links` 退出码 1、5 条断链），但本次审查当时未留存。

### A.3 基线 SHA 对照（订正 C5）

`git-baseline.txt`（12-09 23:28 采集）与本报告头逐仓对照：

| 仓 | `git-baseline.txt` | 报告头 | 一致 |
|---|---|---|---|
| core | `e2805ef` | `1ac4e05` | ✗（`core-full-testrun.log` 的 `versionOverride` 佐证 `1ac4e05`） |
| agent | `ccefc09` | `7c3b55c` | ✗（**无留存佐证**） |
| UI / data / strategy / risk / orchestration / analytics / broker / contracts / kit / docs | `0d96d45` / `f2498a9` / `ee53aea` / `3823683` / `50a2767` / `0237f13` / `155f3cd` / `d63dadd` / `0cdc7bc` / `c39d8bc` | 同左 | ✓（10 仓） |
| devkit | `961d590` | 未列 | — |

不一致的只有 core 与 agent 两仓，与报告头“审查期间 core/agent 有并行提交”一致；agent 侧缺留存佐证这一点已在此登记。
