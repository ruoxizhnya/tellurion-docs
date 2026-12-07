---
status: active
type: review
last-verified: 2026-12-07
verified-by: "只读核对 contracts / data / analytics / orchestration / agent 的 origin/main、GitHub Actions 运行与 tellurion-c3 隔离栈现状；实跑 tellurion-docs 文档工具链；未复跑代码测试、未启动或修改真栈"
---

# V3.0 M0 实施结果回写（C1–C4，2026-12-07）

> **结论先行**：C1–C3 已在真实服务 / 真实 core WFA 上完成验收并推送 `origin/main`，C4 回写完成。M0-01 最小切片可复核地跑通「协议登记 → 真实 owner 解析 → 真实 replay → `failed` 负结论」；但 `passed` 无真实触发、协议冻结的成本 / seed 未被 core 强制、M0 出口 #4 仍为 partial，**不能对外宣称 M0 全面完成**。

### 结论（一句话）

C1–C3 真实验收落地且可复核，C4 回写完成；M0-01 最小切片跑通，但仍有 `passed` 未真实触发、成本口径未强制、agent→core 回测腿受阻等边界，按「部分完成 / 带边界」交接。

## 1. 提交

> 远端核对方式：逐仓 `git fetch` + `git merge-base --is-ancestor <sha> origin/main`；下表 commit 均已确认在 `origin/main`。GitHub Actions 状态另见 §6。

| 腿 | 仓 | commit | tag | 已推 `origin/main` | 依赖 / 备注 |
|---|---|---|---|---|---|
| C1 真实 owner 联调 | orchestration | [`2d5b017`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/2d5b017e2c67849b64f199150895b8f5720a883e) | 无 | 是 | contracts `v0.25.1`；无 replace / go.work |
| C2 agent↔orchestration | agent | [`a203944`](https://github.com/ruoxizhnya/tellurion-agent/commit/a203944a93febe720292d3346721864f3a28cef4) | 无 | 是 | pin contracts `v0.25.1`；无 replace / go.work |
| C3 真实 core WFA replay | orchestration | [`c78c55f`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/c78c55f3230f76862b491a9658d96583451e25e8) + [`571872a`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/571872a3757df37c1c359b5d1512fb8f65eb779c) + [`0246b25`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/0246b254573e634ae46553cb9b9e0d183418f357) | 无 | 是 | 同一次推送；GitHub 只对 head `c78c55f` 产生 check-run，`0246b25` / `571872a` 无独立 check-run |
| M0 结构（主账） | orchestration | [`2a67e95`](https://github.com/ruoxizhnya/tellurion-orchestration/commit/2a67e95f11ae4c7e065351f9cd0b4ef94263459b) | 无 | 是 | 三表 + 7 路由 + replay + attempt 计数 |
| M0 结构（消费面） | agent | [`ec9aeab`](https://github.com/ruoxizhnya/tellurion-agent/commit/ec9aeab5d26942379beb33f26d2b8b4179f9e5f6) | 无 | 是 | 删本地 wire 类型，只留适配层 |
| 研究契约 | contracts | [`4208b17`](https://github.com/ruoxizhnya/tellurion-contracts/commit/4208b177d493df114b3de88501d6c181c55a3e30) | `v0.25.1` | 是（tag 远端存在） | 下游统一 pin |
| UniverseSpec owner | data | [`3f1c445`](https://github.com/ruoxizhnya/tellurion-data/commit/3f1c4450d48d221384ea03fa45457c5c7150d0fe) | 无 | 是 | — |
| LabelSpec owner | analytics | [`724597a`](https://github.com/ruoxizhnya/tellurion-analytics/commit/724597a0fbe5e7194149ae3839ca9ba212d3bc5f) | 无 | 是 | — |
| C4 回写 | docs | `f435309` + 本报告提交 | 无 | 本报告提交推送后为「是」 | 本文件所在提交；hash 见 `git log -1 -- docs/reviews/2026-12-07/v3-m0-result.md` |
| 平台内核 | core | [`e0f968e`](https://github.com/ruoxizhnya/tellurion/commit/e0f968edb1009b4c62fa2b9fbca7a4acb3b04a13) | 无 | 是 | M0 未改 core 代码 |

- 本阶段**没有新 tag**；唯一相关 tag 是 contracts `v0.25.1`（`4208b17`）。
- orchestration / agent 的 `go.mod` 直依赖 contracts `v0.25.1`，`git ls-tree origin/main go.work` 为空，`go.mod` 无 `replace`；未用伪版本冒充本地依赖。

## 2. 验收（实测）

### 2.1 C1 · 真实 owner 联调（orchestration `2d5b017`）

- **生产装配**：`cmd/orchestrationservice` 补 `researchStore` / owner resolver / 日历 / 票池解析门（`DATA_URL` / `DATA_SERVICE_TOKEN` / `ANALYTICS_URL` / `ANALYTICS_SERVICE_TOKEN`）；此前生产二进制 `/api/research/*` 恒裸 404 的缺口已补。
- **登记对拍**：协议登记时对拍 data `universe_id` 与 analytics `label_id` 的真实 wire；身份漂移 / 读不到 → `404 ref_not_found`，hash 漂移 → `409 ref_hash_mismatch`。
- **replay 前解析**：按冻结 `base_run_spec.start_date` 作 `as_of` 调 data 研究解析端点；四个 research 旗标（`pit_eligible=false` ∧ `pit_assertion=not_asserted` ∧ `retrospective_replay` ∧ `research_only`）与完整性三闸（`status=ok` ∧ `unavailable_count=0` ∧ 成员非空）不过即 fail-closed；成员以 `stock_pool` 注入提交体；**未走** `ResolveUniverse` 的显式 symbols 路径。
- **仓内可核对判据**：`go test ./internal/research`、`go test ./internal/httpapi -run TestResearch`、`go test ./internal/researche2e -run TestC1`、`go test ./cmd/orchestrationservice -run 'TestAPIOptions_Research|TestResearchAssemblyGates'`；验收腿 `TestC1UniverseMembershipMatchesFixture`（三个 `as_of` 窗口与 data 夹具 `universe_50.json` 一致），失败腿 `TestC1UniverseFailurePaths`（ref 缺失 / hash 漂移 / 缺上市数据 / `as_of` 越界）。
- **破坏验证**：施工回报 **6 条**（本机，改坏→红→逐字节还原）；orchestration 仓内未留逐条 mutation log / SHA256，**未取得，需回 C1 原腿补**。
- **本会话只读探测**：同一栈 `GET /api/research/trials/1549b9b5cb4027e24ed612371d43d745` → HTTP 200（conclusion `failed`），证明 `/api/research/*` 路由已注册、不再是裸 404；未复跑 C1 的登记 / 解析用例。
- **本会话边界**：未复跑 C1 测试；施工回报 `build / vet / 全量 go test（接真 PG）` 绿，本轮只核对 commit 与 CI 状态（CI 未跑到测试步，见 §6）。

### 2.2 C2 · agent ↔ orchestration 真实联调（agent `a203944`）

真实 orchestration 服务（非 stub），8 个场景逐条实测；证据详见 agent 仓 [`reports/v2/M0-01/mutation.log`](https://github.com/ruoxizhnya/tellurion-agent/blob/main/reports/v2/M0-01/mutation.log) 的 C2 节。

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

**破坏验证（4 条，SHA256 三态由 mutation.log 记录）**：

| 编号 | 改坏点 | 红用例 | 改动前 = 还原后 SHA256 | 改坏态 SHA256 |
|---|---|---|---|---|
| M1 | `assembleOwnerObject` 去掉「canonical 出现派生键即拒绝」 | `TestResearchClient_ViewMissingPiecesRejected` / `TestResearchClient_UnknownFieldInCanonicalRejected` | `e045c6bdafc1f9f2d08acc6681ef9b35f7d5acf3516e8977186a0cce106cb839` | `1cd0752621de2d4390d43c6bb1c993bc7f959e2ef384bd6f7176e087cb08a79f` |
| M2 | 预算耗尽改判 `ErrResearchConflict` | `TestResearchClient_StatusClassification` | `e045c6bd…cb839` | `2ecbe64bdcb2cee0d3774e4c1cfc77310ba532003cc23b95fa77b906bb4f548f` |
| M3 | 去掉 `ErrResearchForbidden → 403` 映射 | `TestExploreOwnerStatusMapping` | `15602890b804198d10ee49f37a92d33af55acbe2b6c6dfc8a5b6fa41e458e356` | `7be0876edf452adfa90f3bf772fdf1a3c88adb5089c729c5bc0f3c96032a4645` |
| M4 | 未装配分支把 `ErrResearchUnavailable` 换成 `ErrResearchRejected` | `TestResearchClient_UnconfiguredBaseURLIsUnavailable` + `TestExploreProtocolBaseURLUnset|TestExploreProtocolUnwired` | `e045c6bd…cb839` | `d4c4724707043ac007c7bace2180528b3e1aa029d492ad7ef72c2369c35adca7` |

- **本地门（施工记录）**：`gofmt -l .` 无输出；`go build ./...` = 0；`go vet ./...` = 0；选定包 `go test ./pkg/ai/research ./pkg/ai/client ./cmd/ai ./pkg/ai/pipeline -count=1` 全 ok。**施工记录未主动跑** `-race` / 覆盖率门 / CI / 跨仓 conformance；CI 由推送自动触发，结果见 §6。
- **边界（施工记录）**：agent → core 回测腿被 `WithInsecureLoopback` / service token 拦下，回测实际未跑成，只验证到「登记 → 写回坐标」；C2 记录的 `purge>0` 窗口切分分歧已由 orchestration `0246b25`（cherry-pick `0dee3dd`）修复，C3 的 purge 2 + embargo 2 真跑成功可作闭合证据；agent 仓台账仍写着「未修」，属他仓未回写。
- **CI 实测与本地结论不一致**：GitHub Actions 在 `a203944` 上 Test 步红于 `TestExperimentCount_PersistsAcrossRestart`（详见 §6）；该红在上一提交 `ec9aeab` 已存在，不是 C2 引入，但说明「本地全量绿」未覆盖 CI 的真 PG 集成条件。

### 2.3 C3 · 真实 core WFA replay（orchestration `c78c55f`，含 `571872a` / `0246b25`）

- **真栈实跑**（隔离栈 `tellurion-c3`，183xx 段）：trial `1549b9b5cb4027e24ed612371d43d745`、parent `6333e5fba38c2bbb04e75cf58918b140`（3 折 / purge 2 + embargo 2，窗锁 `oos_status=locked`、`oos_valid=true`）、耗时 5m51s；OOS 行写入既有 `run.run_evidence(kind=oos)`，`evidence_id=d233a5a17ddebd2d469bdbfe28878333`，`payload_hash=63180ac1…`；core 指标 `avg_test_sharpe=-1.7000084786585117`、`pass_rate=0`、`overall_pass=false` ⇒ 结论 `failed / overall_pass_false`。这是**合法 failed**（[ADR-052](../../adr/adr-052-platform-acceptance-vs-strategy-promotion.md)；平台侧通过），未改参数、未放宽判据、未换窗口。
- **本会话只读复核**：`GET /api/research/trials/1549…` → HTTP 200 + `conclusion.status=failed`；只读 SQL 核对 `run.research_trials` 有 attempt 1/2、同一 `parent_job_id`，`run.run_evidence` 有 `d233…` / `kind=oos` / `payload_hash=63180ac1…`；父作业 `6333…` 的 6 个子请求 `stock_pool` 均为 **33** 只。
- **三态真实触发（真栈故障注入，不是只测代码分支）**：

| 状态 | 真实触发 | 结果 |
|---|---|---|
| `failed` | C3 本次真跑 + 3 条 a-priori 探针，全部 `overall_pass=false` | `failed / overall_pass_false` |
| `inconclusive` | 取证前读结论 | `inconclusive / oos_evidence_absent` |
| `environment_failed` | 停 core；以及把 `run.run_evidence` 改名（账本读不到、trial 行仍读得到） | `walkforward_result_unreachable` / `evidence_ledger_unreachable`；均 HTTP 200 且**优先于**已成立的 `failed`，故障解除后回到 `failed` |
| `passed` | **未取得真实触发**：C3 + 3 条探针共 4 次真跑全 `overall_pass=false`，未继续搜策略；`TestConclusionMapping` 覆盖代码映射 | 只有单测，不是真栈证据 |

- **重试**：换幂等键 + 同 `trial_id` ⇒ `attempt=2`、`created:false`、**同一** `parent_job_id`；attempt 1 的 `parent_job_id` / `status` / `created_at` 逐字保留；`GET …/trials` 的 `trial_count=1` / `attempt_rows=2`；`docker restart` 编排进程后 attempts 与时间戳不变（跨重启不归零）。
- **破坏验证（4 条，改坏 → 红 → 逐字节还原）**：M1 hash 校验短路；M2 预算按 `trial_id` 去重；M3 `legacy/unfrozen` 放行；M4 成交数读不到仍判 `passed`。orchestration 仓内未留逐条 SHA256 留档，**未取得**；类型与红用例记录见 orchestration [`docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/TASKS.md) M0 节。
- **真实票池口径**：spec `c3-replay-50-real`（v1，hash `d679161f…`）共 **50 成员**（按 `delisted_on` 统计：19 退市 / 31 存续；真实窗口与 E-V44-2 夹具 20 / 30 不一致，**未硬凑**）。本会话只读 `resolve`（`as_of=2025-01-02`）返回 50 成员，其中 **33 `included` / 17 `delisted`**，`status=ok`、`unavailable_count=0`、四个 research 旗标正确；实际 replay 父作业 `6333…` 的 6 个子请求 `stock_pool` 均为 **33** 只。即 **50 票 spec / 33 票当日可用成员**，不是 50 票全部有 bar。E-V44-2（`avg_test_sharpe=-1.3683`）只作基线，**不冒充本次输出**，两组数字不可直接比较。
- **已知缺口（归 core / C4 交接）**：协议冻结的 `commission_rate` / `slippage_rate` / `seed` 在下发时被 core worker 的 [`specEnvelope`](https://github.com/ruoxizhnya/tellurion/blob/main/internal/orchestrationworker/spec.go) 静默丢弃；引擎实际成本来自部署配置（`config/analysis-service.yaml` 的 `0.0003` + contracts `fees.DefaultSlippageRate=0.001`）。C3 本次数值恰好等于冻结值，但**靠部署配置巧合，协议并未强制**。
- **读面边界**：整库不可达（停 PG）时 `GET /api/research/trials/{id}` 先崩在 trial 行读取 ⇒ HTTP 500 `internal`（`/readyz` 503），**不是** `environment_failed`；「账本故障优先」只在 trial 行读得到、账本读不到时成立。已落 orchestration [`api-schema.md` §9](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/api-schema.md) / [`dataflow.md` §9.1](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/dataflow.md)。

### 2.4 覆盖率

| 仓 / 腿 | 本机实测 | 交 CI | 结论 |
|---|---|---|---|
| contracts `4208b17` | **82.5%**（M0 结构腿记录） | — | 有本机数，未在本轮复跑 |
| data `3f1c445` | **69.1%**（门 54%，M0 结构腿记录） | — | 有本机数，未在本轮复跑 |
| analytics `724597a` | 未在本轮复测 | 门 72% 交 CI（M0 结构腿口径） | C4 未取得本机数 |
| orchestration C1 / C3 | **未测** | CI 覆盖率门步骤被跳过 | 无覆盖率结论 |
| agent C2 | **未测** | CI 覆盖率门步骤被跳过；`cmd/ai` 单包日志 69.2%，不是门结果 | 无覆盖率结论 |

> 结论：C1–C3 的覆盖率**不是本机实测，也没有 CI 门结果**；只能引用结构腿的 contracts / data 本机数，不能把「有测试」写成「覆盖率达标」。

### 2.5 文档工具链（本会话实跑）

| 命令 | 退出码 | 结果 |
|---|---|---|
| `python tools/check_doc_links.py` | 0 | 活跃层 501 条链接，0 断；历史层只统计不判红 |
| `python tools/check_design_trace.py` | 0 | V 点 263 / I 点 263 / E 判据 160；§3 `-run` 已校验 150 条，标注未执行 28 条（不计入通过） |
| `python tools/check_doc_counts.py` | 0 | 入口页 ADR / ODR / 12 仓服务卡计数一致（未给 `--workspace`，跳过磁盘腿） |
| `python tools/check_archive_index.py` | 0 | 归档 121 个文件 / 23 条条目，覆盖完整 |
| `python tools/check_guide_refs.py` | 0 | guides 跨仓引用仓名全部有效（未给 `--workspace`，只查仓名） |

- 交接包 `docs/V3-HANDOFF/source/01–06` 的 53 条相对链接按迁入 `docs/V3-HANDOFF/source/` 后的位置修正（只改路径前缀，正文内容未改）；`07-v2-*` / `08` / `09` 三份 V2 材料未动。该目录当前未跟踪，不随本报告提交。
- 本报告新增链接均按仓内相对路径 / 跨仓完整 GitHub URL 书写；最终数字以提交前最后一次运行为准。

## 3. 与设计的偏差

设计真相源：[v3-0-m0-implementation-design.md](../../design/v3-0-m0-implementation-design.md)。以下三类为**实质实施口径差异**，已补进该设计新增的 §14「实施回写（C4）」；其余为验证缺口或已闭合项。

| # | 设计条款 | 实测 | 判定 | 处置 |
|---|---|---|---|---|
| 1 | §1.2 / §9.2：首个切片用 E-V44-2 夹具（50 票：20 退市 / 30 存续） | C3 使用 `c3-replay-50-real`（v1）按真实上市/退市窗口重生成：50 成员（19 退市 / 31 存续）；`as_of=2025-01-02` 的 50 成员中 33 `included` / 17 已退市，实际 replay 子请求 `stock_pool=33`；与夹具 20 / 30 不一致，未硬凑 | 口径差异：结果不可与 E-V44-2 直接比较 | 设计 §14.1；E-V44-2 仍只作基线 |
| 2 | §2.4 / §9.2：`base_run_spec` 的成本 / seed 是重放唯一来源，不得被请求覆盖 | core worker `specEnvelope` 不接 `commission_rate` / `slippage_rate` / `seed`，静默丢弃；实际值来自部署配置，协议未强制 | **实质偏差（实现缺口）** | 设计 §14.2；归 core / C4 交接，本仓不代做 |
| 3 | §6.1：DB 故障 / 账本连接失败 ⇒ `environment_failed`，优先级高于 `inconclusive` | 停 core 或账本不可读（trial 行可读）时成立；**整库不可达**时 `GET /api/research/trials/{id}` 返回 500，不返回结论对象 | 读面边界 | 设计 §14.3；已落 orchestration `api-schema.md` §9 / `dataflow.md` §9.1 |
| 4 | §9.2 / `03` §3.3：`passed` / `failed` / `inconclusive` / `environment_failed` 各取一条真实触发条件 | `failed` / `inconclusive` / `environment_failed` 已真实触发；`passed` 只有单测 | 验证缺口，不是实现偏差 | 设计 §14.4；列入「未做 / 未验证」 |
| 5 | §9.2：`purge>0` 的 replay 需与 core 切窗一致 | C2 先撞到 orchestration / core 切窗分歧；orchestration `0246b25`（`0dee3dd` cherry-pick）修复；C3 purge 2 + embargo 2 真跑成功 | 已闭合（orchestration 侧） | agent 仓 C2 台账仍写「未修」，属他仓未回写 |
| 6 | §7.4 / §9.2：agent 消费面 + 跨仓 e2e | C2 只验到「登记 → 写回坐标」；agent → core 回测腿被 service token 拦下 | 验证边界 | 列入「未做 / 未验证」；不写成已通过 |

> 设计文档的 frontmatter `last-verified` / `verified-by` 已按本次回写改为 **2026-12-07**；契约字段、准入与验收定义未改。

## 4. 真实重放是否可用

**可用，但「可用」不等于「通过」**：

- `tellurion-c3` 隔离栈当前在跑（本会话 `docker ps` 实测 10 个容器：PG / orchestration / core analysis / worker / data / ai / analytics / risk / strategy / broker；PG 与 orchestration healthy）。C3 的真实 replay 已在此栈实跑 5m51s，产出真实 OOS 证据与 `failed` 结论。
- C3 的 e2e 腿 `TestRealReplayAgainstStack` 是 env-gated：缺 `C3_REAL_ORCHESTRATION_URL` 即 **skip（不是通过）**；坐标缺失直接 `t.Fatalf`，不允许占位值跑假绿。
- 当前不能由「真栈可用」推出的三件事：① `passed` 没有真实触发；② 成本 / seed 未被协议强制；③ agent → core 回测腿受 service token 限制，C2 未跑成。任何下游引用必须同时带上这三条边界。

## 5. 未做 / 未验证（必须显式列出）

| 项 | 状态 | 说明 |
|---|---|---|
| `-race` | **未跑** | C1 / C2 / C3 均未跑；本机无 gcc。CI 的 `-race` 步在三个 commit 上均被前序失败跳过 |
| 覆盖率门 | **未跑 / 无结果** | C1 / C3 无本机数；C2 无本机门；CI 覆盖率门步骤均被跳过。仅 contracts / data 有结构腿本机数（82.5% / 69.1%），analytics 交 CI |
| CI 是否跑到该 commit | **跑到，但全红** | orchestration `2d5b017` / `c78c55f` 红在 gofmt；agent `a203944` 红在 `TestExperimentCount_PersistsAcrossRestart`；详见 §6。没有一条 CI 绿 |
| 真栈是否可用 | **当前可用** | `tellurion-c3` 10 容器在跑；C3 真跑成功。但 `passed` 未真实触发、成本 / seed 未强制、agent → core 回测腿未跑 |
| C1 破坏验证逐条 SHA256 | **未取得** | 施工回报 6 条；仓内未留 mutation log；需回 C1 原腿补 |
| C3 破坏验证逐条 SHA256 | **未取得** | TASKS 记录 4 条类型 / 红用例；仓内无逐条 SHA256 留档 |
| C2 破坏验证 | **已取得** | 4 条，SHA256 三态见 §2.2 与 agent `reports/v2/M0-01/mutation.log` |
| 旧 run / artifact / evidence 读面 | **未复验** | M0 出口 #4 仍为 partial：legacy 新请求路径已真实联调；旧对象读面未在本轮逐项复验 |
| agent 侧 `ResearchContext` 消费 | **未做（他仓）** | orchestration TASKS 的 M0 剩余 ③；本会话不碰代码仓 |
| 全量代码测试 / 真栈改动 | **未做** | 本 C4 会话只读核对 commit / CI / 栈状态；未复跑代码测试、未启动或改栈 |
| V2 台账 / 旧报告 | **未触碰** | 未刷新 V2 计数、未改旧结论、未把 draft 写成 Accepted |

## 6. CI 实测明细

| commit | 仓 | GitHub Actions | 实测结果 |
|---|---|---|---|
| `2d5b017` | orchestration | [run 47792368122](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47792368122) | **红在 gofmt**：`internal/httpapi/parents_test.go`、`internal/queue/report_evidence_test.go`；两个文件都不在 C1 改动清单中（C1 commit stat 未含），属 main 既有红。Build / Vet / Govulncheck / Test（真库 + 覆盖率门）/ `-race` / Staticcheck 全部 skipped |
| `c78c55f` | orchestration | [run 47820011615](https://github.com/ruoxizhnya/tellurion-orchestration/actions/runs/47820011615) | **红在 gofmt**：`internal/queue/report_evidence_test.go`（`88343fa` 引入的 main 既有文件）；C3 未改它。Build / Vet / Test / 覆盖率 / `-race` 全部 skipped |
| `0246b25` / `571872a` | orchestration | 无独立 check-run（0） | 与 `c78c55f` 同一次推送；GitHub 只对 head 生成 check-run |
| `a203944` | agent | [run 47802582292](https://github.com/ruoxizhnya/tellurion-agent/actions/runs/47802582292) | Gofmt / Build / Vet / Govulncheck / Migrate **success**；Test **failure**：`TestExperimentCount_PersistsAcrossRestart`（`stubBacktestRunner` 不接受 `locked_params`）；Coverage gate / `-race` / Staticcheck skipped。同一失败在上一提交 `ec9aeab`（[run 47772510005](https://github.com/ruoxizhnya/tellurion-agent/actions/runs/47772510005)）已存在，属 main 既有红，不是 C2 引入 |

> 结论：C1–C3 **都有 CI 跑到对应 commit**，但**没有一条绿**；orchestration 的 CI 在 gofmt 处止步，agent 的 CI 在 Test 处止步。不能写「CI 通过」，也不能把 skipped 的 `-race` / 覆盖率门写成已跑。

## 7. 剩余边界与对下游影响

### 7.1 剩余边界

1. **成本 / seed 未强制**（core）：协议冻结值与引擎实际取值只靠部署配置巧合；重开条件见 §3 表 #2。下游若换部署配置，C3 的成本口径将不可复现。
2. **`passed` 无真实触发**：三态映射的 `passed` 分支只有单测；后续若需要真实验证，只能等一次 `overall_pass=true` 的合法真跑，不得为凑通过改参数 / 放宽判据。
3. **M0 出口 #4 仍 partial**：legacy 新请求路径已真实验；旧 run / artifact / evidence 读面未在本轮逐项复验。
4. **agent 侧 `ResearchContext` 消费**（agent）：orchestration TASKS 的 M0 剩余 ③，本会话不碰代码仓。
5. **agent → core 回测腿**（agent / 栈配置）：被 service token / loopback 限制拦下；C2 只验到登记 → 写回坐标。
6. **CI 既有红**：orchestration 的 gofmt（`report_evidence_test.go`，`88343fa`）与 agent 的 PG 集成测试（`TestExperimentCount_PersistsAcrossRestart`）在 main 上已红；下游看到「CI 未跑」或「本地全绿」时必须同时看这两条。

### 7.2 对下游的影响

- **M1 不得因本报告启动**：M0 出口 #4 仍 partial，且成本 / agent 消费两项边界未闭合；M1 需用户单独批准。
- **可用的下游坐标**：contracts `v0.25.1`（`4208b17`）；orchestration main `c78c55f`（C3 批次）；agent main `a203944`（C2）。两者未打 tag，按 commit 引用。
- **不得引用为「CI 通过」或「M0 全完成」**：CI 全红、`passed` 未真实触发、成本未强制、出口 #4 partial。负结论 `failed` 是合法平台证据（ADR-052），但不是策略通过。
- **V2 不受影响**：本阶段未刷新 V2 台账数字、未改旧报告结论、未把 draft 写成 Accepted；V2 材料保持原样。

## 8. 复现与取证边界

- 本会话只读核对：contracts / data / analytics / orchestration / agent 的 `origin/main`（`git fetch` + `merge-base --is-ancestor`）、GitHub Actions check-runs / job steps / failed logs、`tellurion-c3` 栈 `docker ps`、只读 HTTP 探测（trial 结论 / universe resolve）与只读 SQL 查询（trial / OOS / parent plan）；未改任何代码仓、未启动或重启真栈。
- 未复跑：C1 / C2 / C3 的代码测试、`-race`、覆盖率门；C1 / C3 的破坏验证；旧 run / artifact / evidence 读面。
- 证据入口：orchestration [`docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/docs/TASKS.md) M0 节；agent [`reports/v2/M0-01/mutation.log`](https://github.com/ruoxizhnya/tellurion-agent/blob/main/reports/v2/M0-01/mutation.log) C2 节；core 旧基线 [E-V44-2 OOS 报告](https://github.com/ruoxizhnya/tellurion/blob/main/reports/v2/E-V44-2/oos.md)（只作基线）。
- 交接包 `docs/V3-HANDOFF/` 是会话交接材料（当前未跟踪），其 `source/` 快照链接已按迁入位置修正；本报告不把它当成本仓活跃文档入库。

---

**一句话交接**：C1–C3 真实验收已落且可复核，C4 回写完成；M0-01 最小切片跑通并产出合法 `failed` 负结论，但 CI 全红、`passed` 未真实触发、成本 / seed 未强制、M0 出口 #4 仍 partial，按「部分完成 / 带边界」向下游交接。
