---
status: evergreen
type: review
last-verified: 2026-12-07
verified-by: "M1 施工收口；数字来自 2026-12-07 本机实测与各仓 origin/main"
---

# V3.0 M1 实施结果回写：完整策略与确定性组合（2026-12-07）

> **结论先行**：M1 五类工作（`StrategyDefinition` 聚合、`PortfolioPolicy`、三跳链、Batch/Event 同版本、风控顺序）均已落地并各有本机实测证据；出口 5 条中 4 条 done、1 条 **partial（仅装配层）**；阶段门 7 条按 [`05` §8](../../V3-HANDOFF/05-约束验收与验证口径.md) 逐条判全部通过。**M1 阶段完成，带两条边界**：出口 #1 没有真实 Batch run 的绩效重放证据，出口 #2 只有装配层与进程内证据、真栈双引擎一致性未证且 M1 明确不做。
>
> **本报告只写「本轮真跑过什么」**：未跑项在 §5 独立成节；不带 `TEST_DATABASE_DSN` 的红是 fail-loud 设计，不是 bug；13 条 SKIP 不计入通过。

## 1 结论（一句话）

M1 阶段完成（出口 #2 带「仅装配层」边界、#1 带「无真实绩效」边界），阶段门 7 条全部通过；`event_kernel` 仍 **absent**，`risk.risk_events` 真栈审计、CI 与真栈 HTTP e2e 均未做（`-race` 已补跑、六仓全绿），M2 不得由本报告自动启动。

## 2 各仓交付

> `origin/main` 为 2026-12-07 本机 `git fetch` 后实测值。本轮**只新增两个 tag**：contracts `v0.26.0` / `v0.26.1`。

| 仓 | `origin/main` | 本轮提交 | tag | 证据（实测） | 边界 |
|---|---|---|---|---|---|
| tellurion-docs | [`2764c25`](https://github.com/ruoxizhnya/tellurion-docs/commit/2764c25) | `abf5cf1` 台账订正 · `5ff3b4a` M1 实施设计 · `00556b8` ADR-053 D4 裁定 · `0d24e7f` PolicyRef 归位回写 · `8f02dec` T5 审计口径修正 · `4eda412` RebalanceDecision 三处形状缺陷 · `2764c25` decision_id 6→8 字段 | — | 四条文档工具链 EXIT=0（见 §8）；本报告为收口提交 | 本仓无代码、不跑业务测试 |
| tellurion-contracts | [`af06297`](https://github.com/ruoxizhnya/tellurion-contracts/commit/af06297) | `d31ff4f`（`v0.26.0`）· `4b23656` AGENTS 回写 · `af06297`（`v0.26.1`） | **`v0.26.0`**、**`v0.26.1`** | `go build` / `go vet` / `gofmt` 干净；`go test ./...` 全绿；**5 条 research golden 改前改后逐字节相同**（`4a420e86…` / `641b4995…` / `1ff3d5c9…` / `9b45df22…` / `01e0767e…`）；导出面 **706→770**；仓外 `go get @v0.26.0` 与 `@v0.26.1` 均成功；四道护栏（api_surface / release_matrix / contract_shape / surface_freeze）绿；覆盖率 **83.6%**（仓级） | `-race` 全绿（见 §5）；CI 未跑到本轮 commit |
| tellurion（core） | [`4b61117`](https://github.com/ruoxizhnya/tellurion/commit/4b61117) | T3：`71da715` / `afa51f5` / `dc94f4f` · T5：`887673e` · T4：`8f1905c` + `b04eee2`（身份落账 + 三桶修正）· T8：`68a9534` + `fa6c488`（夹具修正）· `30cd26a`（E-V44-3 报告）· `4b61117`（TASKS 三条边界） | — | T3 `policy_hash` golden `3ae937c8…cb03`；T4 修正后 `content_hash` `09f77496…b345`、`decision_id` `7287834e…8e93`；T5 `GateOrderVersion=gate-order-v1`、`GateOrderHash=ab3784ba…328`（**未变**）；T8 `e2e/v3m1` 6 条用例 PASS；T9 库层探针：专用库 `tellurion_ev443_test` 6 行 `version_hash=fb8e7029…cc25`，与其独立复算值逐字相等 | 不带 `TEST_DATABASE_DSN` ⇒ 3 包 7 条红（`pkg/backtest` 5 / `cmd/analysis/wiring` 1 / `pkg/storage` 1，均为缺 DSN 的 fail-loud）；带 DSN ⇒ 0 红但仍有 **13 条 SKIP** |
| tellurion-strategy | [`83d660b`](https://github.com/ruoxizhnya/tellurion-strategy/commit/83d660b) | `f422f04`（T2 definition）· `83d660b`（AGENTS pin 订正） | — | `definition_hash` golden `2374251919ccba44b8497521152b28ec6ddd27b853143b1551e4fb48675e84f8`；新包覆盖 **84.2%**；contracts pin `v0.11.0`→`v0.26.0` **零适配** | `-race` 全绿；CI 未跑到本轮 commit |
| tellurion-orchestration | [`1455477`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/1455477) | `1455477`（T6 同版本绑定 + DDL 一列） | — | **真库腿已跑**（专用库 `tellurion_orch_m1_test`，PG 16.15）：`go test ./... -count=1 -p 1` **全绿**（pgstore 22.9s） | 生产装配**未接** `DefinitionResolver`（本仓无 strategy 读面），线上只能 `unverified` |
| tellurion-analytics | [`a214292`](https://github.com/ruoxizhnya/tellurion-analytics/commit/a214292) | `a214292`（T7 差异归因读模型） | — | `BuildBatchEventDiff` 三态真值表 + 2 条破坏验证；**零 DDL、零写回** | pin 未动（只用标准库与包内既有符号）；Event 侧无指标 |

**破坏验证（20+ 条，全程真做）**：contracts 4+2、strategy 2、core T3 4、T4 3+3、T5 2、T8 2、orchestration 2、analytics 2。每条均「改坏 → 真红 → 逐字节还原（SHA256 / `git hash-object` 一致）→ 复绿」。

**核心基线的两档实测**（不计入通过）：不带 `TEST_DATABASE_DSN` ⇒ 3 包 **7 条红**，均为缺 DSN 的 fail-loud 断言；带 DSN ⇒ 0 红，但仍有 **13 条 SKIP**（`cmd/analysis` 2 / `wiring` 1 / `e2e/v2` 3 / `internal/orchestrationworker` 3 / `internal/repoguard` 1 / `pkg/backtest` 1 / `nautilus` 1 / `pkg/brokerhttp` 1）。**SKIP 不等于通过**。

## 3 M1 出口 5 条判定

| # | 出口 | 判定 | 依据 / 缺口 |
|---|---|---|---|
| 1 | 信号→目标组合→调仓→订单意图可重放 | **done（带边界）** | `e2e/v3m1`（core `68a9534` + `fa6c488`）同输入两次 `content_hash` / `decision_id` / `OrderID` 逐字相等；**未跑真实 Batch run**（无行情栈），故「真实绩效可重放」**未证** |
| 2 | Batch 与 Event 同版本 | **partial（只能写装配层）** | orchestration `1455477` 的 `DefinitionBinding` 单一 accessor + 进程内 Event 入口；`event_kernel` **absent**（`registered kernels: [go]`）；真栈双引擎一致**未证且 M1 不做** |
| 3 | 差异有归因、未归因不得宣称一致 | **done（模型级）** | analytics `a214292` 三态真值表 + `inconclusive` 硬判据；**Batch/Event 真实指标差异不可得**（Event 无指标），T8 夹具两侧 metrics 均 `null` |
| 4 | 风控在订单意图之后裁决、拒绝可审计 | **done（进程内）** | `rejected[]` 回写 + `DecisionID` 贯穿（core T5 `887673e`）；真栈审计（`risk.risk_events` 写入面）**未做**，owner 是 risk 仓，另立任务 |
| 5 | 无学习型组合、无自动晋级 | **done** | 三族规则化权重；M1 全程未引入 optimizer / 参数搜索 / 晋级阶梯 |

> **出口结论**：4 done + 1 partial（#2）。**不得**把 #2 读成「Batch/Event 已验证」，也不得把 `event_kernel` 读成 present。

## 4 阶段门 7 条（按 `05` §8 逐条判）

| # | 判据 | 判定 | 依据 |
|---|---|---|---|
| 1 | 出口证据逐条有可复核的 commit / 报告 / 测试名 | **通过** | §2 每仓列 commit，§3 每条给测试名与 SHA256 |
| 2 | 有没有把「存在」当「通过」 | **通过** | 本报告正文区分「有测试」与「真栈通过」：出口 #2 写 partial，`risk_events` 真栈审计写「未做」 |
| 3 | 有没有未跑项写成已通过 | **通过** | CI / 真栈 HTTP e2e / 13 条 SKIP 全部列在 §5，均未写成通过；`-race` 初版曾误记为「未跑」，复查环境后已补跑并把结果写回 §5（错误本身也记录在案） |
| 4 | 旧对象是否仍可读、仍标 legacy | **通过** | M0 设施（`registration` 标记、旧读面）本轮未动，未新增第二读面 |
| 5 | 是否出现第二权威（第二账 / 第二 PIT / 第二指标 / 第二 canonical） | **通过** | canonical 原语唯一在 contracts `canonical/`；决策仍写 core `pkg/decision` 既有账；`risk.risk_events` 不被 core 写 |
| 6 | 破坏验证是否真做过、并逐字节还原 | **通过** | 20+ 条，每条有 SHA256 / `git hash-object` 三态记录并已还原复绿 |
| 7 | 是否越过「明确不做」清单 | **通过** | 未做学习型组合 / 参数优化 / 自动晋级 / `ForwardPaper` / 双跑 / 真钱 / 事件内核 |

> **阶段门结论**：7 条全部通过 ⇒ 按 `05` §8 **M1 阶段完成**。出口 #2 的「仅装配层」不构成阶段门失败项（`05` §8 判的是「有没有把存在当通过」，本报告没有）。

## 5 未做 / 未验证（必须独立列出）

| 项 | 状态 | 说明 |
|---|---|---|
| `-race` | **已补跑，六仓全绿**（2026-12-07 20:00 后复查环境后补做） | **更正**：本报告初版写「本机无 cgo/gcc」是**错的** —— gcc 由 WinGet 装在 `BrechtSanders.WinLibs.POSIX.UCRT_*\mingw64\bin`（gcc 16.2.0），只是不在 PATH，且 `go env CGO_ENABLED=0` 默认关闭。显式置 `CGO_ENABLED=1 CC=gcc` 后实测：contracts `./...`、analytics `./...`、strategy `./...`、orchestration `./...`（带真库 DSN）、core `./pkg/portfolio/... ./pkg/risk/... ./pkg/decision/... ./e2e/v3m1/...`（带 DSN）与 `pkg/backtest` 身份 6 条（带已迁移库）**全部 ok**。已同步订正 `05` §6 的环境限制条目，后续 agent 不得再写「无 gcc」 |
| CI 是否跑到本轮 commit | **未跑** | contracts / core / strategy / orchestration / analytics 本轮 commit 均无 CI 结果；不得写「CI 通过」 |
| HTTP 真栈 e2e | **未通过（environment_failed）** | 8080–8085 无服务、无行情数据，真实 Batch run 与双引擎比对无法开跑 |
| 真实 Batch run 绩效重放 | **未证** | 出口 #1 的可重放只在 `e2e/v3m1` 同输入两次的逐字相等上成立，不是绩效复现 |
| 真栈双引擎一致性 | **未证且 M1 不做** | `event_kernel` absent（`registered kernels: [go]`），出口 #2 只能止步装配层 |
| `risk.risk_events` 真栈审计 | **未做** | 写入面 owner 是 risk 仓；本轮审计走 core 自有账本，另立任务 |
| core 13 条 SKIP | **未计入通过** | 带 DSN 后仍 SKIP：`cmd/analysis` 2 / `wiring` 1 / `e2e/v2` 3 / `internal/orchestrationworker` 3 / `internal/repoguard` 1 / `pkg/backtest` 1 / `nautilus` 1 / `pkg/brokerhttp` 1 |
| core 7 条红（无 DSN） | **不是缺陷** | `pkg/backtest` 5 / `cmd/analysis/wiring` 1 / `pkg/storage` 1 均为缺 DSN 的 fail-loud，带 DSN 即 0 红 |
| Batch/Event 真实指标差异 | **不可得** | Event 侧无指标；夹具两侧 metrics 均 `null`（不跑 Batch run 就不填 0） |
| analytics pin 升级 | **未做（有意）** | 只用标准库与包内既有符号，无需新符号 |
| V2 台账数字 | **未触碰** | 749 行历史仍空是事实，未刷新 |

## 6 与设计的偏差

设计真相源：[v3-0-m1-implementation-design.md](../../design/v3-0-m1-implementation-design.md)。

| # | 偏差 | 性质 / 处置 |
|---|---|---|
| 1 | `PolicyRef` 放 `contracts/strategy`（初稿写 `portfolio`） | 语义无差（同为三元组）；按「唯一使用方归位」处理，已回写设计 §2.0；M2 若需独立引用则加类型 + 旧类型留别名，不做破坏性移动 |
| 2 | `RebalanceDecision` 增 `dataset_snapshot_hash` / `info_set_hash`（`v0.26.1`） | 原形状缺输入身份，落账只能伪造；属**形状缺陷修正** |
| 3 | `decision_id` 改**内容派生**，且从 6 字段扩到 **8 字段**（含两项输入身份） | 内容派生才可重放；字段扩容与 #2 同源 |
| 4 | 失败决策 `reasons` 允许 `[]` | 失败不一定总有原因桶；空数组是合法态，不是「未归因」 |
| 5 | `reasons` 三桶一致性（持有被淘汰不算冲突） | 避免把「本来就不想买」误记成冲突 |
| 6 | `risk.risk_events` **不写**（owner 是 risk 仓） | 审计走 core 自有账本；设计 §5.4 已回写（`8f02dec`） |
| 7 | core 手工单 API 收紧：`POST /api/execution/orders` 新增必填 `decision_id`，缺 ⇒ 400 `decision_id_required` | **破坏性接口变更**：需 UI / agent / e2e 调用方配合 |
| 8 | analytics pin 未从 `v0.25.1` 升级 | 无需新符号；不是遗漏 |
| 9 | T8 夹具两侧 metrics 均 `null` | 不跑 Batch run 就不填 0，避免伪造一致 |
| 10 | orchestration 生产装配**未接** `DefinitionResolver`（本仓无 strategy 读面），线上只能 `unverified` | 装配层证据成立，生产路径留待 M2 / orchestration 独立任务 |

> 另注：设计 §8.1 原把 T8 记为 docs 工具链腿；本轮 T8 的实际交付是 core `e2e/v3m1` 同输入重放用例（`68a9534` + `fa6c488`），docs 工具链照旧在 §8 复跑。这是分工细化，不改任何字段契约。

## 7 剩余边界与 M2 前置

1. **真实 Batch run 与双引擎比对**：需要行情栈与 `event_kernel`；M1 明确不做事件内核，故这两项必须等 K2–K4 授权。
2. **`risk.risk_events` 写入面**：owner 是 risk 仓，需在 risk 会话里单独定 payload 读口径（是否显示 `decision_id` / `gate`）。
3. **`POST /api/execution/orders` 的 `decision_id` 强制**：调用方（UI / agent / e2e）未跟进的会拿到 400 `decision_id_required`，M2 前需完成调用方改造清单。
4. **orchestration 生产装配**：缺 strategy 读面 ⇒ `DefinitionResolver` 未接，线上绑定只能 `unverified`。
5. **CI**：CI 尚未跑到本轮 commit，下游引用前必须补跑。`-race` 已于 2026-12-07 本地补跑、六仓全绿（见 §5 更正说明）；覆盖率门仍以 CI 为准。
6. **13 条 SKIP 与 7 条无 DSN 红的口径**：SKIP 不得计入通过；无 DSN 红不得写成代码缺陷。
7. **M2 前置**：`EvidenceBundle` 读模型、复核角色、以及第 1 条的行情 / 事件内核授权。

## 8 复跑命令清单

```bash
cd /c/Users/ruoxi/Workspace/tellurion-docs
python tools/check_doc_links.py
python tools/check_doc_counts.py
python tools/check_archive_index.py
python tools/check_guide_refs.py
```

本轮实测输出（四条全部 `EXIT=0`）：

```
活跃层：530 条链接，0 条断
历史层（docs/adr/docs/archive）：923 条链接，264 条断（只统计，不判红）
入口页计数校验：ADR 索引 / ADR 文件 / ODR 范围 / 12 仓服务卡 / 版本 pin
  · 未给 --workspace：跳过 12 份 SERVICE.md 与 REPO-MAP pin ↔ go.mod 比对（CI 只 checkout 本仓）
  · REPO-MAP pin 表结构已校验（go.mod 比对腿跳过）
✓ 入口页计数与台账一致
归档索引校验：121 个文件 / 23 条条目
✓ 归档清单覆盖完整，status 语义正确
guides 跨仓引用检查：C:\Users\ruoxi\Workspace\tellurion-docs\docs\guides · 只查仓名（未给 --workspace）
✓ 跨仓引用全部有效
```

**证据入口**（跨仓文件一律完整 URL）：core [`docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md)（M1 施工单与三条边界）；core [`pkg/risk/gate_order.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/gate_order.go)（`GateOrderSteps()` / `GateOrderVersion` 唯一顺序源，M1 只读不改）；core [`pkg/decision/model.go`](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/decision/model.go)（既有决策账与身份原语）。

各仓复跑入口（交 CI 或下轮施工时执行，本轮未跑）：

```bash
# contracts
go build ./... && go vet ./... && gofmt -l .          # 期望无输出
go test ./... -count=1 -p 1                           # 期望全绿
# core（两档，缺 DSN 的 7 条红是 fail-loud）
go test ./... -count=1 -p 1
TEST_DATABASE_DSN=... go test ./... -count=1 -p 1
go test ./e2e/v3m1 -count=1                           # 6 条用例
# strategy
go test ./... -count=1 -p 1
# orchestration（真库腿，PG 16.15）
TEST_DATABASE_DSN=...tellurion_orch_m1_test go test ./... -count=1 -p 1
# analytics
go test ./... -count=1 -p 1
```

---

**一句话交接**：M1 阶段完成（出口 4 done + #2 partial 仅装配层；#1 无真实绩效），阶段门 7 条通过；`event_kernel` 仍 absent、`risk.risk_events` 真栈审计未做、CI / 真栈 e2e 未跑到本轮 commit（`-race` 已补跑全绿），M2 需另行授权。
