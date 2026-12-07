---
status: active
type: review
last-verified: 2026-12-07
verified-by: "2026-12-07 C4 第四版：核验 orchestration fa496b5（origin/main）的 3 文件与 mutation-registration.log；在 fa496b5 临时快照实跑 gofmt/build/vet/全量 test/-race、Registration/PG 测试与 staticcheck v0.8.2；只读 SQL 复核 43 jobs / 36 research / 7 legacy；实跑 tellurion-docs 文档工具链；未改业务仓、未重启或切换真栈"
---

# V3.0 M0 实施结果回写（C1–C4 与补做证据，2026-12-07）

> **结论先行**：C1–C3 已在真实服务 / 真实 core WFA 上完成验收，C4 第二版补做已把 C1/C3 破坏验证 SHA256、`-race`、覆盖率、旧读面复验和 agent→core 回测腿真实跑通补齐；C4 第三版核验 `7bf832a` 后旧读面已显式带 `legacy`/`unfrozen` 标记；C4 第四版核验 `fa496b5` 后，六条 registration 破坏验证与 Staticcheck 修复均落地，**阶段门 #6 从 partial 转为 done**。M0 出口 5 条 + 阶段门 7 条现已全部 done，**M0 可以宣称完成**；M1 仍需 `StrategyDefinition` / 身份缺口 / agent 消费冻结策略的单独批准。

### 结论（一句话）

M0 出口 5 条全部 done、阶段门 7 条全部 done（#6 由 `fa496b5` 六条 mutation + Staticcheck 转绿补齐），按 `05` §8 **M0 完成**。M1 不自动启动：`StrategyDefinition`/身份缺口、agent 冻结策略消费等前置仍在；legacy 回测锁来源、成本/seed、core 路由能力表是剩余边界，不推翻 M0 完成判定。

## 1. 提交

> 远端核对方式：逐仓 `git fetch` + `git merge-base --is-ancestor <sha> origin/main`；下表 commit 均已确认在 `origin/main`。GitHub Actions 状态见 §6。

| 腿 | 仓 | commit | tag | 已推 `origin/main` | 依赖 / 备注 |
|---|---|---|---|---|---|
| C1 真实 owner 联调 | orchestration | [`2d5b017`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/2d5b017e2c67849b64f199150895b8f5720a883e) + 证据 [`7cd5a0b`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/7cd5a0b30f2d0e1992125d84dd4381ae2c0f4856) | 无 | 是 | contracts `v0.25.1`；`7cd5a0b` 含 C1 六条 mutation SHA256 + 旧读面复验；无 replace / go.work |
| C2 agent↔orchestration | agent | [`a203944`](https://github.com/ruoxizhnya/tellurion-agent/commit/a203944a93febe720292d3346721864f3a28cef4) + 补做 [`603c10e`](https://github.com/ruoxizhnya/tellurion-agent/commit/603c10e91f2ee77bfab4c9b3ed65bc4e0b96e5f1) | 无 | 是 | pin contracts `v0.25.1`；`603c10e` 含回测腿真跑 + `ResearchContext` 读回 + N1–N5 破坏验证 |
| C3 真实 core WFA replay | orchestration | [`c78c55f`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/c78c55f3230f76862b491a9658d96583451e25e8) + [`571872a`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/571872a3757df37c1c359b5d1512fb8f65eb779c) + [`0246b25`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/0246b254573e634ae46553cb9b9e0d183418f357) + 证据 [`bd758de`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/bd758de76e2dc3e762041ca61dde3fa977a22eef) | 无 | 是 | 同一次推送；GitHub 只对 head 生成 check-run；`bd758de` 含 C3 四条 mutation + `-race`/覆盖率 + gofmt 修复 |
| M0 出口 #4 标记 | orchestration | [`7bf832a`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/7bf832a6255eff560cfa0a77a324140dc175b43d) | 无 | 是 | 15 文件 / 5 新增；七处旧读面 additive `registration`；设计 §10.1 补实现；现由 `fa496b5` fast-forward；无 replace / go.work |
| M0 阶段门 #6 证据 | orchestration | [`fa496b5`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/fa496b59fc26b5ae5e46c462f763c69fd0725c50) | 无 | 是 | 3 文件 / +173−11；六条 registration mutation + `mutation-registration.log`；删除两处 Staticcheck U1000 测试帮助符号；fast-forward `7bf832a..fa496b5` |
| M0 结构（主账） | orchestration | [`2a67e95`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/2a67e95f11ae4c7e065351f9cd0b4ef94263459b) | 无 | 是 | 三表 + 7 路由 + replay + attempt 计数；CI Staticcheck 未用符号来自此提交 |
| M0 结构（消费面） | agent | [`ec9aeab`](https://github.com/ruoxizhnya/tellurion-agent/commit/ec9aeab5d26942379beb33f26d2b8b4179f9e5f6) | 无 | 是 | 删本地 wire 类型，只留适配层 |
| 研究契约 | contracts | [`4208b17`](https://github.com/ruoxizhnya/tellurion-contracts/commit/4208b177d493df114b3de88501d6c181c55a3e30) | `v0.25.1` | 是（tag 远端存在） | 下游统一 pin |
| UniverseSpec owner | data | [`3f1c445`](https://github.com/ruoxizhnya/tellurion-data/commit/3f1c4450d48d221384ea03fa45457c5c7150d0fe) | 无 | 是 | — |
| LabelSpec owner | analytics | [`724597a`](https://github.com/ruoxizhnya/tellurion-analytics/commit/724597a0fbe5e7194149ae3839ca9ba212d3bc5f) | 无 | 是 | — |
| C4 回写 | docs | [`a391fdc`](https://github.com/ruoxizhnya/tellurion-docs/commit/a391fdc109459c9bd269b3a84aae0199d68af6ef) + [`8dad49d`](https://github.com/ruoxizhnya/tellurion-docs/commit/8dad49df1fa52a12a75c895eba0f0dfec4c2e794) + [`d5844a6`](https://github.com/ruoxizhnya/tellurion-docs/commit/d5844a6) + 本报告提交 | 无 | 本报告提交推送后为「是」 | 第四版；hash 见 `git log -1 -- docs/reviews/2026-12-07/v3-m0-result.md` |
| 平台内核 | core | [`e0f968e`](https://github.com/ruoxizhnya/tellurion/commit/e0f968edb1009b4c62fa2b9fbca7a4acb3b04a13) | 无 | 是 | M0 未改 core 代码 |

- 本阶段**没有新 tag**；唯一相关 tag 是 contracts `v0.25.1`（`4208b17`）。
- orchestration / agent 的 `go.mod` 直依赖 contracts `v0.25.1`，`git ls-tree origin/main go.work` 为空，`go.mod` 无 `replace`；未用伪版本冒充本地依赖。

## 2. 验收（实测）

### 2.1 C1 · 真实 owner 联调（orchestration `2d5b017`，证据 `7cd5a0b`）

- **生产装配**：`cmd/orchestrationservice` 补 `researchStore` / owner resolver / 日历 / 票池解析门（`DATA_URL` / `DATA_SERVICE_TOKEN` / `ANALYTICS_URL` / `ANALYTICS_SERVICE_TOKEN`）；此前生产二进制 `/api/research/*` 恒裸 404 的缺口已补。
- **登记对拍**：协议登记时对拍 data `universe_id` 与 analytics `label_id` 的真实 wire；身份漂移 / 读不到 → `404 ref_not_found`，hash 漂移 → `409 ref_hash_mismatch`。
- **replay 前解析**：按冻结 `base_run_spec.start_date` 作 `as_of` 调 data 研究解析端点；四个 research 旗标（`pit_eligible=false` ∧ `pit_assertion=not_asserted` ∧ `retrospective_replay` ∧ `research_only`）与完整性三闸（`status=ok` ∧ `unavailable_count=0` ∧ 成员非空）不过即 fail-closed；成员以 `stock_pool` 注入提交体；**未走** `ResolveUniverse` 的显式 symbols 路径。
- **仓内可核对判据**：`go test ./internal/research`、`go test ./internal/httpapi -run TestResearch`、`go test ./internal/researche2e -run TestC1`、`go test ./cmd/orchestrationservice -run 'TestAPIOptions_Research|TestResearchAssemblyGates'`；验收腿 `TestC1UniverseMembershipMatchesFixture`（三个 `as_of` 窗口与 data 夹具 `universe_50.json` 一致），失败腿 `TestC1UniverseFailurePaths`（ref 缺失 / hash 漂移 / 缺上市数据 / `as_of` 越界）。
- **破坏验证（6 条，已留档）**：`7cd5a0b` 的 [`reports/v2/M0-01/mutation-c1.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/mutation-c1.log) 记录改动前 / 改坏态 / 还原后三态 SHA256，六条均 `RESTORED_Mx_EXIT=0`、四文件 `sha256sum -c` 全 OK。摘要如下（完整 64 位见 log）：

| 编号 | 改坏点 | 改动前 = 还原后 SHA256 | 改坏态 SHA256 |
|---|---|---|---|
| M1 | `ownerclient.go` 把 `universe_id` / `label_id` 改回旧 `id` 解码 | `eefc41c9…fdb234` | `ebe3539d…7cbc5` |
| M2 | `universe.go` 研究档旗标闸短路 | `3ae50e77…bca4ac` | `82335f88…2aec6` |
| M3 | `universe.go` 完整性闸短路 | `3ae50e77…bca4ac` | `c6892cf2…85eb9` |
| M4 | `service.go` 去掉 `injectStockPool` | `d374c9ae…58485e8` | `14eec2c2…a1c170` |
| M5 | `main.go` 关掉 research 装配 | `022bdd3e…b8eda0` | `9669bfdb…d594e3` |
| M6 | `service.go` 摘掉成员解析 fail-closed 闸 | `d374c9ae…58485e8` | `9cd2b355…929668` |

- **C4 首版只读探测**：同一栈 `GET /api/research/trials/1549b9b5cb4027e24ed612371d43d745` → HTTP 200（conclusion `failed`），证明 `/api/research/*` 路由已注册、不再是裸 404；未复跑 C1 的登记 / 解析用例。
- **C4 首版边界**：未复跑 C1 测试；`7cd5a0b` 的六条破坏验证是施工记录，本轮只读核对日志与 commit，不把它当成新复跑。C1 腿自身未跑 `-race`（由 C3 补做腿的全仓 `-race` 覆盖，见 §2.5）。

### 2.2 C2 · agent ↔ orchestration 真实联调（agent `a203944` + `603c10e`）

真实 orchestration 服务（非 stub），8 个场景逐条实测；C2 四条破坏验证见 agent 仓 [`reports/v2/M0-01/mutation.log`](https://github.com/ruoxizhnya/tellurion-agent/blob/main/reports/v2/M0-01/mutation.log) 的 C2 节。

| 场景 | 实测结果 | 关键证据 |
|---|---|---|
| S1 `protocol_ref` 存在且 hash 一致 | 受理；冻结轮次写 `params.research_context` | 协议 `c2-stack-ok-b/v1`（hash `42ceec75…`）；run `d6c8ab08-…`；`ai.experiments` 含 `trial_id` / `protocol_ref` / `registration_mode=retrospective_replay` |
| S2 hash 不一致 | 409，拒绝且零 trial | 两条腿均 409 `research content_hash mismatch`；无 trial、无 run |
| S3 覆盖冻结字段 | 400，零 replay | `start_date` / `end_date` / `stock_pool` / `lookback_min` / `lookback_max` 五条腿均 400；trials 计数保持 0 |
| S4 预算耗尽 | 409 `trial_budget_exhausted` | agent 侧 `max_tries=5 > 3`；owner 侧直连 replay 也 409；多带字段 400 `unknown field` |
| S5 无凭证 / 未装配 / 403 | 401 / 503 / 403 均命中 | `compose.c2-notoken` 401、`compose.c2-unwired` 503、`compose.c2-auth` 无 token 401 / 伪造 token 401 / role=user 403 / service token 200；验完还原基线并复验 |
| S6 无 `protocol_ref` 旧请求 | `legacy_unfrozen`，不写 `research_context`，不可晋级 | run `4c84c67c-…`；`attempt` 视图无 `research_context`；DB `has_rc=f` |
| S7 先登记坐标再执行 | 是 | `research_trials.created_at` 早于 `ai.experiments.created_at`（三对时间戳均在毫秒级先后）；登记失败的 run 无 DB 行、预算不变 |
| S8 写回失败 | 判失败 + `degraded`，不吞错 | replay 登记失败可见；注入 PG 触发器拒绝写 `research_context` ⇒ error + `degraded.research_context.state=failed`，删除触发器后复绿 |

**agent→core 回测腿真跑（`603c10e`，真实服务令牌）**：

- 协议 `c3-real-replay-e2e-20261207120943/v1`，hash `fd0b2f308ca9f52ba05684c66ba374b53547ad7e2a2a2292a9b16d9762a13806`；`POST /api/explore/runs` → 200，run `d29c2974-2d81-4c85-a140-384ab61a890e`（`stock_pool_size=50`、`window_bars=451`、purge 2 + embargo 2）。
- attempt seq=0：`ok=true`、`experiment_id=12`、`sharpe=-1.2106914844691665`；`research_context.trial_id=055bcbeba67fc01f2acb96da105928f5`；core 侧 `backtest_id=475c1d46-1db5-4113-8626-2f708392d86a` 实跑（`strategy=expression_template`、`fill_timing=next_open`、区间 2025-01-02..2026-11-13）；DB `ai.experiments` id=12 `has_rc=t` / `registration_mode=retrospective_replay`。
- 读回消费端点 `GET /api/explore/runs/{runID}/research-contexts`：真栈覆盖 `present`（run `d29c2974-…` / exp 12 / `promotable=true`）与 `legacy_unfrozen`（C2 的 run `4c84c67c-…` / exp 4 / `promotable=false`）；未知 run 返回 `count=0` / `experiments=[]`（真答案，不是 503）；`invalid`（账本漂移）由 N2 单测覆盖，未在真栈注入。
- **边界**：这条回测腿证明「协议轮次能真发请求并落坐标」，不等于「legacy 轮次能跑」——legacy 没有冻结锁值，仍被 core 的 `locked_params` 拒绝；也不等于「冻结策略被消费」——实际 strategy 是 `expression_template`，不是冻结的 `momentum`。详见 §3、§7。

**破坏验证（C2 4 条 + 补做 N1–N5；SHA256 三态均在 log）**：

| 编号 | 改坏点 | 红用例 | 改动前 = 还原后 SHA256 | 改坏态 SHA256 |
|---|---|---|---|---|
| C2-M1 | `assembleOwnerObject` 去掉「canonical 出现派生键即拒绝」 | `TestResearchClient_ViewMissingPiecesRejected` / `TestResearchClient_UnknownFieldInCanonicalRejected` | `e045c6bd…6cb839` | `1cd07526…cb08a79f` |
| C2-M2 | 预算耗尽改判 `ErrResearchConflict` | `TestResearchClient_StatusClassification` | `e045c6bd…6cb839` | `2ecbe64b…b4f548f` |
| C2-M3 | 去掉 `ErrResearchForbidden → 403` 映射 | `TestExploreOwnerStatusMapping` | `15602890…58e356` | `7be0876e…32a4645` |
| C2-M4 | 未装配分支把 `ErrResearchUnavailable` 换成 `ErrResearchRejected` | `TestResearchClient_UnconfiguredBaseURLIsUnavailable` + `TestExploreProtocolBaseURLUnset` / `TestExploreProtocolUnwired` | `e045c6bd…6cb839` | `d4c47247…35adca7` |
| N1 | `consume.go` 缺键（legacy）改判 present | `TestConsume_AbsentIsLegacyUnfrozen` | `d2f37128…db45d0` | `140599be…1b2058d` |
| N2 | `consume.go` invalid 降级成 legacy_unfrozen | `TestConsume_InvalidIsNotDowngradedToLegacy` | `d2f37128…db45d0` | `058d1ee9…81ec5ce` |
| N3 | `handlers_explore_research_contexts.go` 读库失败降级成 200 空数组 | `TestResearchContexts_ReadFailureIs503` | `42acb76c…897f77` | `5e706136…adcbf6` |
| N4 | `http_runner.go` 忽略 ctx 里的协议冻结锁 | `TestHTTPBacktestRunner_FrozenLockFromContext` | `1123f626…45039c` | `4c00bbf9…5358958` |
| N5 | `http_runner.go` 忽略 ctx 里的冻结本金 | `TestHTTPBacktestRunner_FrozenCapitalFromContextWins` | `1123f626…45039c` | `a67d3809…a6cb98` |

- **本地门（施工记录）**：`gofmt -l .` 无输出；`go build ./...` = 0；`go vet ./...` = 0；`go test ./... -count=1 -p 1 -coverprofile=coverage.out` = 0（0 FAIL），覆盖率 **68.9%**（门 60%）；`go test ./... -race -count=1 -p 1` = 0（无 DATA RACE；CGO_ENABLED=1、WinLibs GCC 16.2.0）。**未接 `TEST_DATABASE_DSN`，库侧用例按设计 skip**。
- **CI 与本地不一致**：GitHub Actions 在 `a203944` / `603c10e` 上 Test 步红于 `TestExperimentCount_PersistsAcrossRestart`，错误为 `stubBacktestRunner` 不接受 `locked_params`；该红在 `ec9aeab` 已存在。CI 的 Coverage gate / `-race` / Staticcheck 因此 skipped。不能把本地「无 DSN 绿」写成 CI 通过。详见 §6。

### 2.3 C3 · 真实 core WFA replay（orchestration `c78c55f`，含 `571872a` / `0246b25`；证据 `bd758de`）

- **真栈实跑**（隔离栈 `tellurion-c3`，183xx 段）：trial `1549b9b5cb4027e24ed612371d43d745`、parent `6333e5fba38c2bbb04e75cf58918b140`（3 折 / purge 2 + embargo 2，窗锁 `oos_status=locked`、`oos_valid=true`）、耗时 5m51s；OOS 行写入既有 `run.run_evidence(kind=oos)`，`evidence_id=d233a5a17ddebd2d469bdbfe28878333`，`payload_hash=63180ac1…`；core 指标 `avg_test_sharpe=-1.7000084786585117`、`pass_rate=0`、`overall_pass=false` ⇒ 结论 `failed / overall_pass_false`。这是**合法 failed**（[ADR-052](../../adr/adr-052-platform-acceptance-vs-strategy-promotion.md)；平台侧通过），未改参数、未放宽判据、未换窗口。
- **C4 首版只读复核**：`GET /api/research/trials/1549…` → HTTP 200 + `conclusion.status=failed`；只读 SQL 核对 `run.research_trials` 有 attempt 1/2、同一 `parent_job_id`，`run.run_evidence` 有 `d233…` / `kind=oos` / `payload_hash=63180ac1…`；父作业 `6333…` 的 6 个子请求 `stock_pool` 均为 **33** 只。
- **三态真实触发（真栈故障注入，不是只测代码分支）**：

| 状态 | 真实触发 | 结果 |
|---|---|---|
| `failed` | C3 本次真跑 + 3 条 a-priori 探针，全部 `overall_pass=false` | `failed / overall_pass_false` |
| `inconclusive` | 取证前读结论 | `inconclusive / oos_evidence_absent` |
| `environment_failed` | 停 core；以及把 `run.run_evidence` 改名（账本读不到、trial 行仍读得到） | `walkforward_result_unreachable` / `evidence_ledger_unreachable`；均 HTTP 200 且**优先于**已成立的 `failed`，故障解除后回到 `failed` |
| `passed` | **未取得真实触发**：C3 + 3 条探针共 4 次真跑全 `overall_pass=false`，未继续搜策略；`TestConclusionMapping` 覆盖代码映射 | 只有单测，不是真栈证据 |

- **重试**：换幂等键 + 同 `trial_id` ⇒ `attempt=2`、`created:false`、**同一** `parent_job_id`；attempt 1 的 `parent_job_id` / `status` / `created_at` 逐字保留；`GET …/trials` 的 `trial_count=1` / `attempt_rows=2`；`docker restart` 编排进程后 attempts 与时间戳不变（跨重启不归零）。
- **破坏验证（4 条，已留档）**：`bd758de` 的 [`reports/v2/M0-01/mutation.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/mutation.log) 记录三态 SHA256，四轮均「改坏 → 真红 → 逐字节还原 → 复绿」；完整 64 位见 log。摘要：

| 编号 | 改坏点 | 改动前 = 还原后 SHA256 | 改坏态 SHA256 |
|---|---|---|---|
| M1 | `spec.go` 的 `VerifySpecHash` / `VerifyProtocolHash` 比较短路 | `e9302c64…f2742` | `981fd86a…bbf99` |
| M2 | `store.go` 预算按 `trial_id` 去重计数 | `bb38f331…ec61b` | `b3f7ea9b…787aa` |
| M3 | `conclusion.go` 的空身份拒绝分支短路（legacy 放行） | `b0826be5…39d4d3` | `a535556c…ab6161` |
| M4 | `conclusion.go` 的 `Trades == nil` 仍判 `passed` | `b0826be5…39d4d3` | `d93d5a3c…e3cec93` |

- **真实票池口径**：spec `c3-replay-50-real`（v1，hash `d679161f…`）共 **50 成员**（按 `delisted_on` 统计：19 退市 / 31 存续；真实窗口与 E-V44-2 夹具 20 / 30 不一致，**未硬凑**）。C4 首版只读 `resolve`（`as_of=2025-01-02`）返回 50 成员，其中 **33 `included` / 17 `delisted`**，`status=ok`、`unavailable_count=0`、四个 research 旗标正确；实际 replay 父作业 `6333…` 的 6 个子请求 `stock_pool` 均为 **33** 只。即 **50 票 spec / 33 票当日可用成员**，不是 50 票全部有 bar。E-V44-2（`avg_test_sharpe=-1.3683`）只作基线，**不冒充本次输出**，两组数字不可直接比较。
- **已知缺口（归 core / C4 交接）**：协议冻结的 `commission_rate` / `slippage_rate` / `seed` 在下发时被 core worker 的 [`specEnvelope`](https://github.com/ruoxizhnya/tellurion/blob/main/internal/orchestrationworker/spec.go) 静默丢弃；引擎实际成本来自部署配置（`config/analysis-service.yaml` 的 `0.0003` + contracts `fees.DefaultSlippageRate=0.001`）。C3 本次数值恰好等于冻结值，但**靠部署配置巧合，协议并未强制**。
- **读面边界**：整库不可达（停 PG）时 `GET /api/research/trials/{id}` 先崩在 trial 行读取 ⇒ HTTP 500 `internal`（`/readyz` 503），**不是** `environment_failed`；「账本故障优先」只在 trial 行读得到、账本读不到时成立。已落 orchestration [`api-schema.md` §9](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/api-schema.md) / [`dataflow.md` §9.1](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/dataflow.md)。

### 2.4 旧读面 registration 标记（M0 出口 #4，orchestration `7bf832a`，证据 `fa496b5`）

[`7bf832a`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/7bf832a6255eff560cfa0a77a324140dc175b43d)（`origin/main` 的父提交，现 head `fa496b5`；15 文件 / 5 新增）在七处旧读面新增 **additive** `registration` 对象；判据只有一条：研究账本 `run.research_trials` 里有没有命中该对象坐标（`run_id` 或 `parent_job_id`）的 trial 行，不靠证据 `kind` 猜、不靠时间猜。

| 字段 | 旧对象（未命中） | research 对象（命中） |
|---|---|---|
| `registration_mode` | `legacy_unfrozen` | 冻结协议原值（本次为 `retrospective_replay`） |
| `evidence_eligibility` | **省略**（不发明契约词表外的值） | 冻结协议原值（本次为 `research_only`） |
| `legacy` / `unfrozen` | `true` / `true` | `false` / `false` |
| `promotion_eligible` | `false` | 由 `CheckPromotionEligibility` 现算；M0 的 `research_only` ⇒ `false` |
| `trial_id` | 省略 | 命中坐标的**最新 attempt** trial |
| `reason` | `no_research_registration` 等 | `not_promotion_eligible` / `research_registered` |

**覆盖读面**：`GET /api/runs/jobs`（列表逐行）、`GET /api/runs/jobs/{id}`、`/{id}/provenance`（契约 `ProvenanceView` 原样内嵌 + 新键）、`/{id}/evidence`、`/{id}/evidence-attempts`、`/{id}/evidence-pack`（200 与 503 两条分支都带）、`GET /api/runs/parents/{id}`。列表只做一次批量坐标查询，不逐行打账本。

**reason 词表**：

| reason | 何时 | 标记 |
|---|---|---|
| `no_research_registration` | 账本读得到、坐标上没有 trial | legacy / unfrozen |
| `research_ledger_unconfigured` | store 未实现坐标查询 / research 未装配 | 保守 legacy |
| `research_ledger_unreachable` | 账本读失败（连接 / 扫描） | 保守 legacy |
| `research_protocol_unreachable` | trial 命中但冻结协议读不回 | 保守 legacy |
| `research_registered` | research 对象且可晋级（未来版本） | 非 legacy |
| `not_promotion_eligible` | research 对象但按 M0 判据不可晋级 | 非 legacy |

**真栈与测试**：

- 施工记录（`m0-legacy` 覆盖层，隔离栈 `tellurion-c3`）：旧 run `59c65db6…` / 旧父 `1354572c…` 为 `legacy_unfrozen` / `legacy=true` / `unfrozen=true` / `promotion_eligible=false` / `reason=no_research_registration`；研究 run `7eaeb615…` / 研究父 `6333e5fb…` 为 `retrospective_replay` / `research_only` / `legacy=false` / 带 `trial_id`；404 与旧字段不变。
- C4 本轮只读 SQL 复核真栈数据：`run.backtest_jobs` 共 **43** 行，按同一坐标判据 **36 research / 7 legacy**；旧 run / 旧父不在 `run.research_trials`，研究父 `6333e5fb…` 有多 attempt trial。
- **当前 18308 已回滚到基线镜像 `c3-replay2`**，HTTP 读面不含 `registration`；`m0-legacy` 镜像仍在（2026-12-07 15:43 构建），覆盖层 `compose.m0-legacy.yaml` 未重新激活。因此本轮**未复验响应字段**，只复验了数据层坐标计数；不把「当前基线无标记」误读成实现失败。
- C4 第三版在 `7bf832a` 的 `git archive` 快照（临时目录，共享 checkout 未动）实跑：`gofmt -l .` 无输出；`go build ./...` / `go vet ./...` = 0；`go test ./... -count=1 -p 1` = 0；`go test ./... -race -count=1 -p 1` = 0；`go test ./internal/research -run TestRegistration -count=1` 7/7 PASS；`go test ./internal/httpapi -run TestRegistration -count=1` 4/4 PASS；`ORCHESTRATION_TEST_DSN=…18332/tellurion_orchestration_test go test ./internal/pgstore -run TestPGResearchTrialsByCoordinates -count=1` PASS。
- **C4 第四版在 `fa496b5` 的 `git archive` 快照复跑**（另一临时目录，共享 checkout 未动）：`gofmt -l .` 无输出；`go build ./...` / `go vet ./...` = 0；`go test ./... -count=1 -p 1` = 0；`go test ./... -race -count=1 -p 1` = 0；research `TestRegistration` 7/7、httpapi `TestRegistration` 4/4、`TestLegacyUnfrozenCannotBePromoted`、PG 坐标真库腿均 PASS；**`staticcheck` v0.8.2 EXIT=0、无输出**。

**阶段门 #6 补做（`fa496b5`，六条破坏验证）**：

[`fa496b5`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/fa496b59fc26b5ae5e46c462f763c69fd0725c50)（`origin/main`，3 文件 / +173−11）只做两件事：删除两处 Staticcheck U1000 测试帮助符号（`stringScalar` / `testLockedParams`），新增 [`reports/v2/M0-01/mutation-registration.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/mutation-registration.log)。六条均在**独立 detached worktree** 按「基线 SHA256 → 改坏 → 真红 `exit 1` + FAIL → 逐字节还原 → 基线 SHA256」执行；还原后四个文件 `sha256` / `git hash-object` 全部与基线一致，`git status --porcelain` 为空，验证 worktree 已删除，共享 main checkout 未触碰。摘要（完整 64 位见 log）：

| 编号 | 改坏点 | 红用例（摘要） | 改坏态 SHA256 | 还原后 = 基线 |
|---|---|---|---|---|
| M1 | `Registrations` 的 `if !hit` → `if hit` | research 5 条；httpapi 六读面（job / provenance / evidence / evidence-attempts / evidence-pack / parent）+ research 对象误标 | `38b20441…dffa4` | `7d2e7033…07bd7` |
| M2 | `LegacyRegistration` 的 `Legacy` / `Unfrozen` 由 `true` 翻 `false` | research 5 条；httpapi 3 条（含六读面） | `535d3a61…add9b5` | `7d2e7033…07bd7` |
| M3 | `CheckPromotionEligibility` 开头 `if true { return nil }` | `TestRegistration_ResearchCoordinateIsNotMislabeled` / `TestLegacyUnfrozenCannotBePromoted` / httpapi research 对象误标 | `f6dbd8a5…a57222` | `b0826be5…39d4d3` |
| M4 | 账本读失败不再保守 legacy | research `TestRegistration_LedgerFailureIsConservativeAndDistinguishable`；httpapi `..._LedgerFailureKeepsReadFaceReadable`（GET 仍 200） | `db323aaa…bc1112` | `7d2e7033…07bd7` |
| M5 | `registrationOf` 的 `s.rsvc == nil` 不再保守 | `TestRegistration_WithoutResearchStoreIsConservative` | `f51983c0…98ab5e` | `5ca2a78a…77056d` |
| M6 | PG `TrialsByCoordinates` 的 run 轴改恒假 | `TestPGResearchTrialsByCoordinates`（真库腿） | `acd9f061…f17afca` | `3b4ef937…603da0` |

- 六条全部 `exit 1`，红的是预期判据（FAIL 文本在 log），不是编译错误；还原后复跑相关包 `exit 0`。M3 的同一改坏**同时**打红读面 `promotion_eligible` 与 `TestLegacyUnfrozenCannotBePromoted`，正面证明两者同源；M4 的红的是标记而非状态码（GET 仍 200），符合「账本坏了读面不塌」的纪律。
- **如实注（破坏项 M1）**：M1 还原时曾 `cp` 同名 basename 的错备份（research 与 httpapi 都叫 `registration.go`），当场被编译错误拦下，随即在**验证专用 detached worktree** 用 `git checkout -- internal/research/registration.go` 纠正并逐字节核回基线；共享 checkout 未受影响。log 已记录此 as-built 细节。
- **Staticcheck**：`fa496b5` 只删除 `stringScalar` / `testLockedParams` 两个未使用测试帮助符号，仓内零残留引用；`NewStringScalar` 生产函数未动。本机 v0.8.2 EXIT=0；CI [run 47850192948](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47850192948) **completed / success**，gofmt / Build / Vet / Govulncheck / Test（真库 + 覆盖率门）/ `-race` / **Staticcheck** 全部 success。此前 `7bf832a` 的 Staticcheck 红已消除。

**边界**：

1. **破坏验证已补做**：`fa496b5` 六条 registration mutation 全部真红并逐字节还原；阶段门 #6 不再是缺口。破坏项 M1 的一次同名备份误操作已在 detached worktree 自纠并核回基线，不是实现缺陷。
2. 账本不可达 / 未装配时，research 对象会被**保守误标成 legacy**（`reason` 可区分；不反向洗白），这是设计接受的降级方向。
3. `evidence-pack` 的 200 分支有标记断言；503 分支代码同样附加 `registration`，但本轮未单独构造 503 标记断言。
4. worker 打活面（claim）与技能读面（`/api/runs/skills/*`）不在 M0 的「旧 run / artifact / evidence」集合，本单不加标记。
5. `TestProvenanceWireShapeUnchanged` 钉住的是内嵌 `ProvenanceView` 的旧字段字节；新增 `registration` 是 additive 键，完整响应必然多这一个键，不能把两者混为一谈。

### 2.5 `-race` 与覆盖率（本机实测 + CI 实况）

| 仓 / 腿 | 本机实测 | 门 | 结论 |
|---|---|---|---|
| orchestration（全仓，C1+C3 代码） | 无 DSN **55.6%**；带 DSN **69.0%**；`go test ./... -race -count=1` 无 DSN 9s / 带 DSN 47s，均 exit 0 | 51% | **本机实测**；两档均高于门；日志见 [`race-coverage.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/race-coverage.log) |
| agent（全仓，C2+补做） | **68.9%**；`go test ./... -race -count=1 -p 1` exit 0 | 60% | **本机实测**；但**未接 `TEST_DATABASE_DSN`，库侧用例 skip**，不等于 CI 真库腿 |
| orchestration `7bf832a`（出口 #4 标记） | 全量 `go test ./... -count=1 -p 1` 与 `-race` 均 exit 0；本机覆盖率未重测 | 51% | CI 的 Test+覆盖率门/`-race` success；临时快照测试见 §2.4 |
| orchestration `fa496b5`（阶段门 #6 证据） | 全量 `go test ./... -count=1 -p 1` 与 `-race` 均 exit 0；静态检查 EXIT=0 | 51% | CI run 47850192948 全绿；本机覆盖率未重测，沿用上一行 CI 覆盖率门结果 |
| contracts `4208b17` | 82.5%（M0 结构腿记录） | — | 本轮未复跑 |
| data `3f1c445` | 69.1%（门 54%，M0 结构腿记录） | 54% | 本轮未复跑 |
| analytics `724597a` | 本轮未复测 | 72%（交 CI） | 无本机数 |

- **CI 实况**：orchestration `fa496b5` 的 [run 47850192948](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47850192948) **completed / success**，gofmt / Build / Vet / Govulncheck / Test（真库腿 + 覆盖率门）/ `-race` / Staticcheck 全绿；覆盖率门已真跑，不是 skipped。此前 `7bf832a` / `bd758de` / `7cd5a0b` 只红 Staticcheck（`stringScalar` / `testLockedParams`），现已由 `fa496b5` 清除。agent `603c10e` 的 Test 步红，Coverage gate / `-race` / Staticcheck **skipped**，所以 agent 的 CI 覆盖率 / 竞态门没有结果。
- **环境**：本机 WinLibs GCC 16.2.0（MinGW-W64 UCRT），`CGO_ENABLED=1`；`-race` 真实可跑。旧 shell 若仍是 `CGO_ENABLED=0`，需把 WinGet 的 `mingw64\bin` 加进 PATH；这不是 CI 结论。
- **不能写**：不能把 agent 的本机绿写成 CI 绿；orchestration `fa496b5` 的 Test / 覆盖率门 / `-race` / Staticcheck 已在 CI 全绿，agent CI 仍停在 Test 红，覆盖率门 / `-race` skipped。

### 2.6 文档工具链（C4 第四版实跑）

| 命令 | 退出码 | 结果 |
|---|---|---|
| `python tools/check_doc_links.py` | 0 | 活跃层 501 条链接，0 断；历史层只统计不判红 |
| `python tools/check_design_trace.py` | 0 | V 点 263 / I 点 263 / E 判据 160；§3 `-run` 已校验 150 条，标注未执行 28 条（不计入通过） |
| `python tools/check_doc_counts.py` | 0 | 入口页 ADR / ODR / 12 仓服务卡计数一致（未给 `--workspace`，跳过磁盘腿） |
| `python tools/check_archive_index.py` | 0 | 归档 121 个文件 / 23 条条目，覆盖完整 |
| `python tools/check_guide_refs.py` | 0 | guides 跨仓引用仓名全部有效（未给 `--workspace`，只查仓名） |

- 交接包 `docs/V3-HANDOFF/source/01–06` 的 53 条相对链接已按迁入位置修正（只改路径前缀，正文内容未改）；`07-v2-*` / `08` / `09` 三份 V2 材料未动。该目录当前未跟踪，不随本报告提交。
- 本报告新增链接均按仓内相对路径 / 跨仓完整 GitHub URL 书写；最终数字以提交前最后一次运行为准。

### 2.7 M0 出口 5 条（重判）

| # | 出口证据 | 状态 | 依据 / 缺口 |
|---|---|---|---|
| 1 | 从冻结协议重放，产出三态结论 | **done（带边界）** | 真实 replay 产出 `failed`；`inconclusive` / `environment_failed` 真实触发；`passed` 无真实触发（仅单测）；agent 协议回测腿真跑但实跑 `expression_template`，未消费冻结 `momentum`；成本/seed 未强制 |
| 2 | 全部试验计数可查 | **done** | 主账 + attempt 计数 + 预算闸；C3 attempt=2 跨重启；agent exp 12 落 `research_context` |
| 3 | 协议修订保留旧版本 | **done** | 不可变版本 + 只追加；PG 真库用例；旧 run/trial 不删除 |
| 4 | 旧 run/artifact/evidence 仍可读且明确 `legacy`/`unfrozen` | **done** | `7bf832a` 七处旧读面新增 additive `registration`；旧对象 `legacy_unfrozen` / `legacy=true` / `unfrozen=true` / `promotion_eligible=false` / `reason=no_research_registration`；research 对象取冻结协议原值；真栈数据 43 = 36 research / 7 legacy；404 与旧字段不变。真栈响应字段因栈已回滚未复验，见 §2.4 |
| 5 | 无第二账/第二 PIT/第二份 canonical | **done** | OOS 仍写 `run.run_evidence(kind=oos)`；orchestration 只做别名/引用；agent 无第二证据账；本轮未新增第二套实现 |

> **M0 出口结论**：5 条全部 **done**（#1 带边界）；阶段门第 6 条已由 `fa496b5` 补齐（见 §2.4 / §2.8），7 条全部 done，**M0 完成**。

### 2.8 阶段门 7 条（按 `05` §8 重判）

| # | 判据 | 状态 | 证据 / 缺口 |
|---|---|---|---|
| 1 | 出口证据逐条有可复核的 commit/报告/测试名 | **done** | C1/C2/C3 的 commit/测试名/mutation log，`7bf832a` 的 commit/测试名/api-schema §10/dataflow §10，`fa496b5` 的六条 mutation log / CI run，以及 race/coverage log、旧读面 log 均可复核 |
| 2 | 有没有把「存在」当「通过」 | **done** | 本报告明确区分「有测试」与「真栈通过」；`passed` 只有单测已如实写 |
| 3 | 有没有未跑项被写成已通过 | **done** | §5 专列未做/未验证；CI skipped、read 503 单测、legacy 回测未跑通均未写成通过 |
| 4 | 旧对象是否仍可读、仍标 `legacy` | **done** | `7bf832a` 七处旧读面显式 `registration`；旧对象 `legacy_unfrozen`，research 对象不误标；真栈数据 43 = 36 research / 7 legacy；404 与旧字段不变。当前栈已回滚，响应字段未复验，见 §2.4 |
| 5 | 是否出现第二权威（第二账/第二 PIT/第二指标/第二 canonical） | **done** | OOS 仍用既有 `run.run_evidence`；无第二证据账；canonical 只在 contracts；agent 只消费 |
| 6 | 破坏验证是否真做过、并逐字节还原 | **done** | C1 6 条、C3 4 条、C2 4 条 + N1–N5 有 SHA256；`fa496b5` 为 `7bf832a` 的 #4 新验收补做 **6 条** registration mutation，全部 `exit 1` + FAIL，还原后四文件 SHA256 / `git hash-object` 与基线逐字节一致；M1 误备份已在 detached worktree 自纠；CI 全绿 |
| 7 | 是否越过本阶段「明确不做」清单 | **done** | M1–M4 未动；未做 `StrategyDefinition`/`PortfolioPolicy`/`ForwardPaper`/双跑/路由/蒸馏/GBDT/真钱；V2 台账未刷新 |

> **阶段门结论**：第 6 条已由 `fa496b5` 转为 **done**，7 条全部 done ⇒ 按 `05` §8 **M0 阶段完成**。M1 不自动启动；其前置（`StrategyDefinition` / 身份缺口 / agent 消费冻结策略）仍需单独判断和授权。

## 3. 与设计的偏差

设计真相源：[v3-0-m0-implementation-design.md](../../design/v3-0-m0-implementation-design.md)。以下为**实质实施口径差异**，已补进该设计 §14；其余为验证缺口或已闭合项。

| # | 设计条款 | 实测 | 判定 | 处置 |
|---|---|---|---|---|
| 1 | §1.2 / §9.2：首个切片用 E-V44-2 夹具（50 票：20 退市 / 30 存续） | C3 使用 `c3-replay-50-real`（v1）按真实上市/退市窗口重生成：50 成员（19 退市 / 31 存续）；`as_of=2025-01-02` 的 50 成员中 33 `included` / 17 已退市，实际 replay 子请求 `stock_pool=33`；与夹具 20 / 30 不一致，未硬凑 | 口径差异：结果不可与 E-V44-2 直接比较 | 设计 §14.1；E-V44-2 仍只作基线 |
| 2 | §2.4 / §9.2：`base_run_spec` 的成本 / seed 是重放唯一来源，不得被请求覆盖 | core worker `specEnvelope` 不接 `commission_rate` / `slippage_rate` / `seed`，静默丢弃；agent 补做把冻结成本声明进 `locked_params`，但 core `POST /api/backtest` 契约**没有**成本字段，实际生效值仍来自 core 部署配置；`seed` 无处可发 | **实质偏差（实现缺口）** | 设计 §14.2；归 core / C4 交接，本仓不代做 |
| 3 | §6.1：DB 故障 / 账本连接失败 ⇒ `environment_failed`，优先级高于 `inconclusive` | 停 core 或账本不可读（trial 行可读）时成立；**整库不可达**时 `GET /api/research/trials/{id}` 返回 500，不返回结论对象 | 读面边界 | 设计 §14.3；已落 orchestration `api-schema.md` §9 / `dataflow.md` §9.1 |
| 4 | §9.2 / `03` §3.3：`passed` / `failed` / `inconclusive` / `environment_failed` 各取一条真实触发条件 | `failed` / `inconclusive` / `environment_failed` 已真实触发；`passed` 只有单测 | 验证缺口，不是实现偏差 | 设计 §14.4；列入「未做 / 未验证」 |
| 5 | §9.2：`purge>0` 的 replay 需与 core 切窗一致 | C2 先撞到 orchestration / core 切窗分歧；orchestration `0246b25`（`0dee3dd` cherry-pick）修复；C3 purge 2 + embargo 2 真跑成功 | 已闭合（orchestration 侧） | agent 仓 C2 台账仍写「未修」，属他仓未回写 |
| 6 | §7.4 / §9.2：agent 消费面 + 跨仓 e2e | 协议轮次已真跑通（`603c10e`）；但 **legacy 轮次回测仍跑不通**：core 要求 `locked_params`，legacy 没有冻结口径可声明，agent 不代填 | **未闭合（需裁决）** | 设计 §14.5；需用户拍板 legacy 锁值来源（部署配置声明 / 技能声明 / 显式拒绝） |
| 7 | §2.4 / §7.4：冻结 `base_run_spec.strategy=momentum` 是重放唯一来源 | agent 实际跑 `expression_template`，**未消费**冻结 `momentum`；`CheckOverrides` 只覆盖日期 / 票池 / lookback / 预算 | **实质偏差（实现缺口）** | 设计 §14.6；与 M1 入口「策略身份缺口有解」相关，归 agent，本仓不代做 |
| 8 | §7.4 / §9.2：orchestration 读 core OOS 报告并写证据 | core 开全闸后，orchestration 的 OOS 证据腿读 `GET /api/backtest/{id}/report` 被能力闸拒（`no_capability_for_route`：该路由不在 core 分析面能力表内） | **实质偏差（core 路由能力表缺口）** | 设计 §14.7；归 core，补路由能力表后再验 |

> `7bf832a` 的旧读面 `registration` 是设计 §10.1 的**补实现**（不是新偏差），字段 / reason 词表 / 真栈数据见 §2.4 与设计 §14.8。`fa496b5` 只新增六条破坏验证并删两处未使用测试帮助符号，不改变实现语义、契约字段或验收定义。设计文档的 frontmatter `last-verified` / `verified-by` 已按本次回写改为 **2026-12-07**；准入与验收定义未改。

## 4. 真实重放是否可用

**可用，但「可用」不等于「通过」**：

- `tellurion-c3` 隔离栈当前在跑（C3 真跑使用 PG / orchestration / core analysis / worker / data / ai / analytics / risk / strategy / broker 等容器；PG 与 orchestration healthy）。C3 的真实 replay 已在此栈实跑 5m51s，产出真实 OOS 证据与 `failed` 结论。
- agent→core 回测腿在**打开 core 真鉴权**的变体栈上真跑通过（服务令牌 `capabilities=run:read,run:execute`；无凭证 401、带令牌通过，未绕过 fail-closed）；legacy 读面复验使用 open-access 形态的另一栈，两者不要混为一条鉴权结论。
- **当前 18308 是基线镜像 `c3-replay2`**：`registration` 标记只在 `m0-legacy` 镜像/覆盖层里；覆盖层已按施工收尾撤下，镜像仍在（15:43 构建）。因此当前 HTTP 读面看不到 `registration` 是**回滚后的预期**，不是实现失效；本轮用只读 SQL 复核数据层 43 = 36 research / 7 legacy，未重新激活覆盖层。
- C3 的 e2e 腿 `TestRealReplayAgainstStack` 是 env-gated：缺 `C3_REAL_ORCHESTRATION_URL` 即 **skip（不是通过）**；坐标缺失直接 `t.Fatalf`，不允许占位值跑假绿。
- 当前不能由「真栈可用」推出：① `passed` 没有真实触发；② 成本 / seed 未被协议强制；③ 冻结 `momentum` 未被 agent 消费；④ legacy 回测仍跑不通；⑤ core 路由能力表未补，OOS 证据腿在全闸下会被拒。任何下游引用必须同时带上这些边界。

## 5. 未做 / 未验证（必须显式列出）

| 项 | 状态 | 说明 |
|---|---|---|
| `-race` | **已跑（本机 + CI）** | orchestration `fa496b5` CI `-race` step success；C4 第四版在 `fa496b5` 临时快照跑 `go test ./... -race -count=1 -p 1`（无 DSN）EXIT=0；`7bf832a` 第三版快照也 EXIT=0；agent 本机无 DSN exit 0，但 agent CI `-race` 被 Test 红跳过，agent 真库腿未覆盖 |
| 覆盖率门 | **orchestration 有 CI 结果；其余部分** | orchestration `fa496b5` CI 的 Test（真库 + 覆盖率门）success；C4 未重测本机覆盖率（旧记录 55.6% / 69.0%，门 51%）；agent 本机 68.9%（门 60%）但 CI 覆盖率门 skipped；contracts / data 只有结构腿旧数，analytics 未复测 |
| CI 是否跑到该 commit | **orchestration 已有全绿；agent 仍红** | orchestration `fa496b5` 的 [run 47850192948](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47850192948) completed / success，所有步骤含 Staticcheck 全绿；agent `603c10e` 仍红 `TestExperimentCount_PersistsAcrossRestart`，Coverage gate / `-race` skipped；详见 §6 |
| 真栈是否可用 | **当前可用，但当前是基线镜像** | C3 replay + agent 回测腿均真跑；当前 `18308` 已回滚到 `c3-replay2`，HTTP 读面不含 `registration`；`m0-legacy` 镜像仍在但覆盖层未激活；本轮只读 SQL 复核 43 = 36 research / 7 legacy，未复验响应字段 |
| C1 破坏验证逐条 SHA256 | **已取得** | 6 条，三态 SHA256 见 `mutation-c1.log`；C4 第二版只读核对，未复跑 |
| C3 破坏验证逐条 SHA256 | **已取得** | 4 条，三态 SHA256 见 `mutation.log`；C4 第二版只读核对，未复跑 |
| C2 破坏验证 | **已取得** | C2 4 条 + N1–N5，三态 SHA256 见 agent `mutation.log` |
| `7bf832a` #4 新验收破坏验证 | **已补做（`fa496b5`）** | 六条 registration mutation，全部 `exit 1` + FAIL，四文件还原 SHA256 / `git hash-object` 与基线一致；完整 log 见 `mutation-registration.log`，阶段门 #6 已 done。破坏项 M1 一次同名备份误操作在 detached worktree 自纠，已核回基线 |
| `fa496b5` 全量代码测试 / Staticcheck | **已跑（临时快照）** | `git archive` 到临时目录（共享 checkout 未动）：`gofmt -l .` 空；build/vet/全量 test（无 DSN）/`-race` 全 0；research `TestRegistration` 7/7；httpapi `TestRegistration` 4/4；`TestLegacyUnfrozenCannotBePromoted`；PG 坐标真库腿 PASS；`staticcheck` v0.8.2 EXIT=0 |
| 旧 run / artifact / evidence 读面 | **done（带边界）** | `7bf832a` 七处读面显式标记 + research 7 / httpapi 4 / PG 真库测试通过；但当前基线栈未复验响应字段，`evidence-pack` 503 分支未单独断言 |
| `legacy` 回测 | **未跑通** | core 要求 `locked_params`，legacy 无冻结口径；需裁决锁值来源 |
| 冻结策略消费 | **未做** | agent 实跑 `expression_template`，不是冻结 `momentum`；`CheckOverrides` 不覆盖 strategy |
| 成本 / seed 强制 | **未做（core）** | agent 只把成本声明进 `locked_params`；core 契约无成本字段，`seed` 无处可发；实际值来自部署配置 |
| core 路由能力表 | **未补** | `GET /api/backtest/{id}/report` 不在能力表；全闸下 orchestration OOS 证据腿 `no_capability_for_route` |
| 读面 503 真栈故障注入 | **未做** | agent `research-contexts` 的未装配 / 读库失败 503 只有单测；orchestration `evidence-pack` 503 只有代码路径 + 单测，真栈未注入；`registration` 在 503 分支的断言未单独建立 |
| `passed` 真实触发 | **未取得** | 4 次真跑全 `overall_pass=false`；只有单测映射，不得为凑通过改判据 |
| V2 台账 / 旧报告 | **未触碰** | 未刷新 V2 计数、未改旧结论、未把 draft 写成 Accepted |
| orchestration 本地 main | **non-fast-forward** | 本地 `c2b6127` 与 `origin/main`（`fa496b5`）不同步；`0dee3dd` 可丢、`c2b6127` 待重落；本轮只读记录，不改仓 |
| orchestration `AGENTS.md` 覆盖率说明 | **过期，未改** | 记「无 DSN 43.0%」；旧实测 55.6%；不在 C4 文档仓范围，留给 orchestration 台账 |

## 6. CI 实测明细

| commit | 仓 | GitHub Actions | 实测结果 |
|---|---|---|---|
| `fa496b5` | orchestration | [run 47850192948](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47850192948) | **completed / success**：gofmt / Build / Vet / Govulncheck / **Test（真库腿 + 覆盖率门）** / **`-race`** / **Staticcheck** 全部 success；六条 mutation log 同 commit |
| `7bf832a` | orchestration | [run 47845733955](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47845733955) | gofmt / Build / Vet / Govulncheck / **Test（真库腿 + 覆盖率门）** / **`-race`** 全部 success；**Staticcheck failure**：同一对未使用测试帮助符号（`stringScalar` / `testLockedParams`，来自 `2a67e95`）；该红已由 `fa496b5` 清除 |
| `bd758de` | orchestration | [run 47829813497](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47829813497) | gofmt / Build / Vet / Govulncheck / **Test（真库腿 + 覆盖率门）** / **`-race`** 全部 success；**Staticcheck failure**：`internal/research/design_delta_test.go:77` 的 `stringScalar` 与 `internal/research/research_test.go:24` 的 `testLockedParams` unused（来自 `2a67e95`，非本次补做引入） |
| `7cd5a0b` | orchestration | [run 47831110334](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47831110334) | 同上：Test / 覆盖率门 / `-race` success；Staticcheck failure（同两处 unused） |
| `603c10e` | agent | [run 47836395140](https://github.com/ruoxizhnya/tellurion-agent/actions/runs/47836395140) | Gofmt / Build / Vet / Govulncheck / Migrate **success**；**Test failure**：`TestExperimentCount_PersistsAcrossRestart`（`stubBacktestRunner` 不接受 `locked_params`）；Coverage gate / `-race` / Staticcheck **skipped** |
| `a203944` | agent | [run 47802582292](https://github.com/ruoxizhnya/tellurion-agent/actions/runs/47802582292) | 同上：Test 红，Coverage gate / `-race` / Staticcheck skipped；该红在 `ec9aeab` 已存在 |
| `2d5b017` | orchestration | [run 47792368122](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47792368122) | 首版记录：红在 gofmt（`parents_test.go` / `report_evidence_test.go`）；后续 `bd758de` 已修 gofmt，但当前红点变为 Staticcheck |
| `c78c55f` | orchestration | [run 47820011615](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47820011615) | 首版记录：红在 gofmt（`report_evidence_test.go`）；后续 `bd758de` 已修 |
| `0246b25` / `571872a` | orchestration | 无独立 check-run（0） | 与 `c78c55f` 同一次推送；GitHub 只对 head 生成 check-run |

> 结论：orchestration 最近一条 `fa496b5` 的 CI **已全绿**（含 Staticcheck），此前 `7bf832a` / `bd758de` / `7cd5a0b` 的 Staticcheck 红已消除。agent `603c10e` / `a203944` 仍停在 Test 红，Coverage gate / `-race` / Staticcheck skipped，不能写「agent CI 通过」，也不能把 skipped 写成已跑。agent 的 `TestExperimentCount_PersistsAcrossRestart` 红是既有测试未跟进 `locked_params` 强制，不是本轮新写用例；按用户决定单独立项，不在本 C4 修。

## 7. 剩余边界与对下游影响

### 7.1 剩余边界

1. **旧读面真栈响应未在当前栈复验**（环境）：实现、单元/真库测试、数据层 43 = 36 research / 7 legacy 已核；但当前 18308 已回滚到基线 `c3-replay2`，`registration` 字段不可见；`m0-legacy` 镜像与覆盖层仍在，未重新激活。若需要响应级真栈证据，应另开验证，不改验收口径。
2. **legacy 回测锁来源未裁决**（agent / core）：core 要求 `locked_params`，legacy 没有冻结口径；agent 不代填。**需用户拍板**：部署配置声明 / 技能声明 / 显式拒绝三选一；选定前 legacy 回测保持未跑通。
3. **core 路由能力表缺口**（core）：`GET /api/backtest/{id}/report` 不在 core 分析面能力表；全闸下 orchestration OOS 证据腿 `no_capability_for_route`。需 core 补表或明确替代端点，补前该腿不能算通过。
4. **冻结策略未被消费**（agent）：实际 `expression_template` ≠ 冻结 `base_run_spec.strategy=momentum`；`CheckOverrides` 只覆盖日期 / 票池 / lookback / 预算。与 M1 入口「策略身份缺口有解」相关，需 agent 消费冻结策略或显式拒绝不支持。
5. **成本 / seed 未强制**（core）：agent 已把成本声明进 `locked_params`，但 core `POST /api/backtest` 契约无成本字段，`seed` 无处可发；实际值来自部署配置。下游换部署配置将不可复现。
6. **读面 503 未真栈故障注入**（agent / orchestration）：`research-contexts` 未装配 / 读库失败 503 与 `evidence-pack` 503 只有单测；`registration` 在 503 分支的断言也未单独建立；真实故障样本未取得。
7. **agent CI 未绿**（agent）：`603c10e` / `a203944` 的 Test 红在既有 `TestExperimentCount_PersistsAcrossRestart`（`locked_params`），Coverage gate / `-race` / Staticcheck skipped；orchestration 侧 `fa496b5` 已全绿，不要把两边混成一条 CI 结论。
8. **`passed` 无真实触发**：三态映射的 `passed` 分支只有单测；后续若需真实验证，只能等一次 `overall_pass=true` 的合法真跑，不得为凑通过改参数 / 放宽判据。
9. **仓状态备注**（不属代码缺陷）：orchestration 本地 main 为 `c2b6127`，与 `origin/main`（`fa496b5`）non-fast-forward；`0dee3dd` 可丢、`c2b6127` 待重落。`AGENTS.md` 的「无 DSN 43.0%」已过期（旧实测 55.6%），未改。

> 阶段门 #6 已由 `fa496b5` 闭合，不在剩余边界内；上述边界不推翻 M0 完成判定，但会影响 M1 的启动条件。

### 7.2 对下游的影响

- **M0 已完成，M1 仍不得自动启动**：出口 5 条 + 阶段门 7 条已全部 done（阶段门 #6 由 `fa496b5` 补齐）；但 M1 前置 `StrategyDefinition` / 身份缺口与 agent 消费冻结策略未满足，M1 需用户单独批准。不要把「M0 完成」误读为「M1 已授权」。
- **可用的下游坐标**：contracts `v0.25.1`（`4208b17`）；orchestration `origin/main` `fa496b5`；agent `origin/main` `603c10e`；docs 本报告提交。均未打新 tag，按 commit 引用。
- **不得引用为「全部 CI 全绿」或「M1 可启动」**：orchestration `fa496b5` CI 已全绿，但 agent CI 仍红在既有测试；`passed` 未真实触发、legacy 回测未跑通、冻结策略未消费、成本未强制。M0 可以宣称完成，不等于这些边界消失；负结论 `failed` 是合法平台证据（ADR-052），但不是策略通过。
- **V2 不受影响**：本阶段未刷新 V2 台账数字、未改旧报告结论、未把 draft 写成 Accepted；V2 材料保持原样。

## 8. 复现与取证边界

- C4 首版已只读核对：contracts / data / analytics / orchestration / agent 的 `origin/main`（`git fetch` + `merge-base --is-ancestor`）、`tellurion-c3` 栈 `docker ps`、只读 HTTP 探测与只读 SQL 查询。C4 第二版只读核对：orchestration `7cd5a0b` / `bd758de`、agent `603c10e` 的 `origin/main`、证据日志与 GitHub Actions job/step。C4 第三版只读核对：orchestration `7bf832a` 在 `origin/main`（`merge-base --is-ancestor` 退出 0）、15 文件 / 5 新增、api-schema §10 / dataflow §10 / TASKS，以及 CI run 47845733955。C4 第四版只读核对：orchestration `fa496b5` 在 `origin/main`（`git merge-base --is-ancestor fa496b5 origin/main` 退出 0）、3 文件 / +173−11、`mutation-registration.log` 六条、CI run 47850192948 全部步骤 success。四轮均未改任何代码仓、未启动或重启真栈；第三版只读 SQL 核对 43 = 36 research / 7 legacy。
- C4 第三版在 `7bf832a` 的快照（`C:/Users/ruoxi/AppData/Local/Temp/m0-exit4-verify`，共享 checkout 未动）实跑：`gofmt -l .` 无输出；`go build ./...` / `go vet ./...` = 0；`go test ./... -count=1 -p 1` = 0；`go test ./... -race -count=1 -p 1` = 0；research `TestRegistration` 7/7、httpapi `TestRegistration` 4/4、`TestProvenanceWireShapeUnchanged` PASS；`ORCHESTRATION_TEST_DSN=… go test ./internal/pgstore -run TestPGResearchTrialsByCoordinates` PASS。
- C4 第四版在 `fa496b5` 的另一快照（`C:/Users/ruoxi/AppData/Local/Temp/m0-exit4-final/tellurion-orchestration`，共享 checkout 未动）复跑：`gofmt -l .` 无输出；build / vet = 0；全量 `go test ./... -count=1 -p 1` = 0；`go test ./... -race -count=1 -p 1` = 0；research `TestRegistration` 7/7、httpapi `TestRegistration` 4/4、`TestLegacyUnfrozenCannotBePromoted`、PG 坐标真库腿 PASS；`staticcheck` v0.8.2 EXIT=0、无输出。
- 未复跑 C1 / C2 / C3 的全套测试与 C1 / C3 破坏验证；`7bf832a` 的 #4 新验收破坏验证已由 `fa496b5` 的六条 mutation 补齐，本轮只读核对 log 与 CI；未重新激活 `m0-legacy` 覆盖层，因此未复验当前栈的 HTTP `registration` 响应字段（只验数据层坐标计数）。
- 证据入口：orchestration [`docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/TASKS.md) M0 节、[`api-schema.md` §10](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/api-schema.md)、[`dataflow.md` §10](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/dataflow.md)、[`mutation-c1.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/mutation-c1.log)、[`mutation.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/mutation.log)、[`mutation-registration.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/mutation-registration.log)、[`race-coverage.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/race-coverage.log)、[`legacy-readface.log`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/reports/v2/M0-01/legacy-readface.log)；agent [`reports/v2/M0-01/mutation.log`](https://github.com/ruoxizhnya/tellurion-agent/blob/main/reports/v2/M0-01/mutation.log) 的「M0 补做」节；core 旧基线 [E-V44-2 OOS 报告](https://github.com/ruoxizhnya/tellurion/blob/main/reports/v2/E-V44-2/oos.md)（只作基线）。
- 交接包 `docs/V3-HANDOFF/` 是会话交接材料（当前未跟踪），其 `source/` 快照链接已按迁入位置修正；本报告不把它当成本仓活跃文档入库。

---

**一句话交接**：M0 出口 5 条 + 阶段门 7 条全部 done（#4 由 `7bf832a` 七处旧读面标记补齐，#6 由 `fa496b5` 六条 mutation + Staticcheck 转绿补齐），按 `05` §8 **M0 完成**；M1 仍需 `StrategyDefinition` / 身份缺口 / agent 冻结策略消费的单独批准，legacy 锁来源、成本 / seed、core 能力表、agent CI 红等边界仍在。
