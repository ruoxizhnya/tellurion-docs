---
status: evergreen
type: review
last-verified: 2026-12-08
verified-by: "M3c 施工收口（T15b 文档回写）；提交 hash / 推送状态来自 2026-12-08 本机 git log 与 git status -sb，测试名来自各仓 go test -list 实测，五个目标包本轮复跑绿；代码仓按纪律仅 contracts 已 push"
---

# V3.0 M3 实施结果回写：双跑 / 监控 / 再验证与退役（2026-12-08）

> **结论先行**：M3 三段（M3a / M3b / M3c）的 T1–T15 已全部落地，契约发版 `v0.31.0` 并推送（main + tag），其余四仓只在本地提交。**M3 出口 4 条中的 #1 / #2 / #4 判「可复核（in-process）」、#3 判「partial」**（五维 / 再验证 / 退役可查；**漂移面没有实现**，TCA 只到「复用既有实现」粒度）。**阶段门 7 条全部判过（#1 带边界）**，但真栈 e2e、跨仓 HTTP 联调、`-race`、CI 均未跑 ⇒ 本报告**不写「M3 完成」**，只写「实现完成、验收部分未跑」。
>
> 本报告只写「本轮真跑过什么」；未跑项在 §7 独立成节，台账已有的破坏验证在 §6 逐条列出并标明证据粒度。

---

## 1 M3 出口 4 条 → 可复核映射（`01` §7.3）

| # | 出口证据（原文） | 真实测试名（`go test -list` 核实） | commit | 状态 |
|---|---|---|---|---|
| 1 | 双跑差异在声明容差内，或有归因且被接受 | contracts `TestToleranceValidateAcceptsFiveDimensions` / `TestToleranceGolden` / `TestSpecHashChangesWhenContentChanges`；core `TestDualRunSameCaliberCompares` / `TestDualRunCaliberMismatchRefusesComparison` / `TestDualRunDeterministicAcrossRuns`；analytics `TestDualRunDiffUnattributedExceedIsInconclusive` / `TestDualRunDiffUnavailableDayIsPreserved` | contracts `d487400`（M3a T1，`v0.29.0`）+ `4a401b9`（补用例）；core `cd0cb60`（M3a T3）+ `e208d11`（M3a T5）；analytics `a6cda58`（M3a T4） | **可复核（in-process）**；真栈双跑未跑 |
| 2 | 切换是**单独裁决**，不是双跑自动结果 | orchestration `TestDualRunCompletionDoesNotSwitch` / `TestAuthoritySwitchRequiresHumanApproval` / `TestSwitchRejectedStates`；core `TestDualRunCompletionDoesNotSwitch` | orchestration `2c51ed3`（M3a T2）；core `e208d11`（M3a T5） | **可复核（in-process）** |
| 3 | 实际 vs 预期 / TCA / 漂移 / 再验证 / 退役记录可查 | 五维：core `TestPaperdayActualVsExpectedMissingActualIsNotZero` / `TestPaperdayActualVsExpectedMissingBaselineIsUnavailable` / `TestActualVsExpectedNegativeConclusionDoesNotFoldToZero`、analytics `TestActualVsExpectedUnattributedExceedIsInconclusive` / `TestActualVsExpectedReportRefAddressable`；TCA：analytics 既有 `TestTCAAttribution` / `TestTCAPipeline`；再验证：orchestration `TestRevalidationEightKindsFrozenOrder` / `TestRevalidationTriggerDoesNotChangeState` / `TestRevalidationPostThenIdempotentReadBack`、core `TestRevalidationSourcesEmitsEightKinds` / `TestRevalidationSourcesDoNotChangeState` / `TestRevalidationAllSourcesMissingAreEightUnavailable`、analytics `TestRevalidationReportCarriesTriggersAndSummary` / `TestRevalidationReportRefAddressable`；退役：strategy `TestLifecycleTransitionsAppendOnly` / `TestRetiredKeepsOldEvidenceReadable` / `TestLifecycleRejectsIllegalEdge` | 五维：core `3f86de9`（M3b T8）+ `dea167d`（T15 e2e）、analytics `1387ce5`（M3b T9）；再验证：orchestration `4e97148`、core `af1c35a`、analytics `7a15ee3`；退役：strategy `641efa6` | **partial**：五维 / 再验证 / 退役可复核；**漂移无实现**（只收 `drift_evidence` 坐标，缺省 `unavailable`，见 [M3b 报告 §6](./v3-m3b-result.md) #8）；TCA 只复用既有实现、未与 M3 报告联调 |
| 4 | 旧链在切换前始终可用 | core `TestCandidateFailureDoesNotAffectAuthority`；orchestration `TestCandidateFailureDoesNotAffectAuthority` / `TestChainReadIsolatesCandidate`；strategy `TestRetiredKeepsOldEvidenceReadable`（终态后旧迁移行与冻结点仍可读） | core `af1c35a` / `e208d11`；orchestration `2c51ed3`；strategy `641efa6` | **可复核（in-process + strategy 真库腿台账记录）**；本轮无 DSN，该库腿 SKIP（见 §7） |

> 出口 #3 判 partial 的依据是「能力面缺口」，不是「测试没跑」：漂移检测在 v1 没有实现，analytics 的报告只承载上游给来的漂移坐标。这条与 [M3b 报告](./v3-m3b-result.md) 的判定一致，不因本轮回写而改写。
>
> 「可复核（in-process）」= 判据由进程内用例守住、本轮或台账记录中真绿；**不等于**真栈端到端已验。

## 2 阶段门 7 条（`05` §8）

| # | 判据 | 判定 | 依据 / 缺口 |
|---|---|---|---|
| 1 | 出口证据逐条有可复核的 commit / 报告 / 测试名 | **过（带边界）** | §1 四条均有真实测试名与 commit；边界 = 出口 #3 的漂移面没有实现，只能标 partial |
| 2 | 有没有把「存在」当「通过」 | **过** | §1 区分「进程内可复核」与「真栈」；§6 区分「落账破坏验证」与「未落账」；§7 单列未做 |
| 3 | 有没有未跑项被写成已通过 | **过** | 真栈 / 跨仓联调 / `-race` / CI / strategy 真库腿（本轮）/ orchestration pgstore 腿 / analytics 真库落行全部写成未跑（§7） |
| 4 | 旧对象是否仍可读、仍标 `legacy` | **过** | `run.run_evidence` 既有 kind 词表只**加**不删（14 → 15 值，`revalidation_trigger` 追加，旧行语义未动）；strategy 只新增 `strategy.lifecycle_transitions`（append-only，反射守卫 `TestLifecycleStoreHasNoUpdateOrDelete`）；`frozen_champions` 一列未改；M3a 三张双跑表与 M2 ForwardPaper 读面未动 |
| 5 | 是否出现第二权威 | **过** | 契约形状只在 contracts；退役迁移唯一权威在 strategy `strategy.lifecycle_transitions`（不写 `run_evidence`，D-7）；再验证只产 `run_evidence(kind=revalidation_trigger)` 事件、不写状态；报告只在 analytics（内容寻址）；orchestration 不重算指标、不写 `strategy.*` |
| 6 | 破坏验证是否真做过、并逐字节还原 | **过** | 本段 16 条（§6）在隔离 worktree / `%TEMP%` 副本真做；**粒度如实标注**：orchestration 3 条与 core T15 2 条有 SHA256，contracts 3 条与 strategy 3 条台账只记「真红 + 复绿」未落 SHA256（见 §6 注） |
| 7 | 是否越过本阶段「明确不做」清单 | **过** | 无自动切换 / 自动休眠 / 自动退役；无第二本账、无第二套 canonical；`event_kernel = absent` 仍由 `TestV3M3EventKernelAbsentIsDeclared` 钉住；EvidenceBundle v1 七类未扩；无真钱 / XTP；未写 `risk.*` |

> 阶段门 7 条全部判过 ⇒ 证据纪律成立；**但出口 #3 的漂移面与「真栈未跑」不是纪律问题而是判据未全跑**，因此不据此宣布「M3 完成」。

## 3 结论（一句话）

M3 三段实现完成：双跑与单一权威（M3a）、五维实际 vs 预期（M3b）、再验证触发与八态退役（M3c）三条主线的形状、计算、控制面、证据与报告均已落地，出口 4 条中 3 条可复核、1 条 partial；真栈 e2e / 跨仓 HTTP 联调 / `-race` / CI 未跑，代码仓（除 contracts）未 push。

## 4 提交

| 仓 | 本轮 M3c 提交 | tag / pin | 推送状态（`git status -sb` 实测） |
|---|---|---|---|
| tellurion-contracts | `5ed5aef`（feat `lifecycle`）+ `8425915`（发版记账）+ `7e65d40`（README 矩阵改已推送口径） | **`v0.31.0`（已推 origin/main + tag）** | 与 origin/main 同步 |
| tellurion-strategy | `641efa6`（feat）+ `b0b7544`（docs） | contracts `v0.31.0` | 本地 `ahead 3`，**未 push** |
| tellurion（core） | `af1c35a`（feat）+ `fb1db9e`（docs）；T15：`dea167d`（e2e）+ `14c5430`（台账） | contracts `v0.31.0` | 本地 `ahead 9`，**未 push** |
| tellurion-orchestration | `4e97148`（feat）+ `a4b9825`（docs） | contracts `v0.31.0` | 本地 `ahead 6`，**未 push** |
| tellurion-analytics | `7a15ee3`（feat）+ `28029e9`（docs） | contracts `v0.31.0` | 本地 `ahead 7`，**未 push** |
| tellurion-docs | 本报告 + 看板 + 设计偏差登记 + 台账关闭（两个 commit，见交付说明） | — | 本地，**未 push** |

依赖纪律：五个代码仓均无 `replace` 指向仓外、无 `go.work` 入库；pin 统一 `v0.31.0`（真 tag）。

## 5 验收（实测）

**本轮复跑（2026-12-08，本机，无 DSN）**

| 命令 | 结果 |
|---|---|
| `contracts: go test ./lifecycle/ -count=1` | `ok …/lifecycle 0.218s` |
| `strategy: go test ./internal/lifecycle/... ./internal/httpapi/... -count=1` | `ok …/internal/lifecycle` + `ok …/internal/httpapi`（无 DSN：`TestLifecycleTransitionsAppendOnly` / `TestRetiredKeepsOldEvidenceReadable` SKIP） |
| `orchestration: go test ./internal/revalidation/... ./internal/httpapi/... ./internal/queue/... -count=1` | 三包 `ok` |
| `analytics: go test ./internal/analysis/ -run 'TestRevalidation\|TestActualVsExpected\|TestDualRunDiff\|TestTCA' -count=1` | `ok …/internal/analysis 0.092s` |
| `core: go test ./e2e/v3m3/... -count=1` | `ok tellurion/e2e/v3m3 0.057s` |

**台账记录（本轮未复跑，按各仓施工记录引用）**

- 四仓 `go build ./...` / `go vet ./...` / `gofmt -l .`（必须空）全绿；contracts 四道仓内护栏（`check_api_surface` / `check_surface_freeze` / `check_contract_shape` / `check_release_matrix`）全 0，导出面 925 → 963。
- strategy 带 DSN（`tellurion_strategy_m3c_test`，非部署库）：`go test ./... -count=1 -p 1` 全绿，覆盖率 **78.0%**（地板 72%），三条库腿 PASS，迁移幂等（`TestPGMigrationsAreReplayable` 连跑两次）。
- analytics：端点面 19 → 21 条；`report_ref = analysis://revalidation-reports/<report_id>`；`unavailable` 逐字段原样保留。
- core：`go test ./e2e/v3m3/...` 含 M3a 六条 + T15 四条共 10 条；`pkg/revalidation` / `cmd/paperday` 绿；`pkg/backtest` 无 DSN 时 5 条库侧用例 fail-loud（HEAD 既有，`SKIP_DB_TESTS=1` 下全绿）。
- orchestration：路由 54 → 56 条（`g2_test.go` 普查同步）；真库腿 `TestMonitorEvidencePersistsOncePerPeriod`（M3b）实跑 PASS；M3c 的真库腿 `TestRevalidationTriggerEvidenceAndVocabularyUpgrade` 由主 session 在 `tellurion_orch_m3c_test` 上实跑 PASS，`internal/pgstore` 同批 25.4s 全 ok（迁移连跑两遍幂等）。

## 6 破坏验证清单（T11 / T12 / T13 / T13b / T14 / T15，共 16 条）

> 全部在独立 worktree 或 `%TEMP%` 副本内做「改坏 → 红 → 逐字节还原 → 复绿」；共享工作树未做改坏窗口。**证据粒度如实分两档**：带 SHA256 的 5 条、只记「真红 + 复绿」的 11 条。

| 腿 | 改坏点 | 红用例（台账原文 / 用例名） | 还原证据 |
|---|---|---|---|
| T11 contracts ① | 跳级放行（边表加越级边） | 台账未点名；判据由 `TestSkipEdgesAreRejected` / `TestEdgeTableIsFrozenToDesign` 守住 | 未落 SHA256（台账只记「各贴红后复绿」） |
| T11 contracts ② | 缺 `reason` 放行 | 台账未点名；判据由 `TestTransitionValidateRejects` 守住 | 未落 SHA256 |
| T11 contracts ③ | 触发带 `to` 放行 | 台账未点名；判据由 `TestTriggerHasNoToField` / `TestParseTriggerRejectsToField` 守住 | 未落 SHA256 |
| T12 strategy ① | `Current` 里自动 `Append`（自动休眠） | `TestLifecycleAppendOnlyReachableFromHTTP` | 未落 SHA256（记录「已还原」） |
| T12 strategy ② | store 加 `Delete` 并被终态路径调用（删除旧行） | `TestLifecycleStoreHasNoUpdateOrDelete` | 未落 SHA256 |
| T12 strategy ③ | 退役跳过 `frozen_champions` 存在性校验（退役删证据） | `TestLifecycleRejectsIllegalEdge`（退役冻结点属于别的定义）+ `TestAppendRejectsHistoricalViolations` | 未落 SHA256 |
| T13 core ① | 读不到当未触发（`unavailable` → `not_fired`） | 台账措辞「读不到改 `not_fired` ⇒ 红」 | 未落 SHA256 |
| T13 core ② | 观测值不稳定（`source_ref` 混入 map 序） | 台账措辞「`source_ref` 混入 map 序 ⇒ 幂等用例红」 | 未落 SHA256 |
| T13 core ③ | 源直接触发迁移（端点内写一次状态） | 台账措辞「端点内写一次状态 ⇒ 只读用例红」 | 未落 SHA256 |
| T13b orchestration ① | 未触发当触发（`not_fired` 当 `fired`） | `TestRevalidationFiredAndNotFiredPassthrough` | SHA256 `D03BA9ED…700421`（统一） |
| T13b orchestration ② | 三值外 state（`suspended`）被洗成 `not_fired` | `TestRevalidationRejectsMalformedSources/lifecycle_state_as_trigger_state` | SHA256 `D03BA9ED…700421` |
| T13b orchestration ③ | 读不到当未触发（`unavailable` 折 `not_fired`） | `TestRevalidationUnavailableKeepsReason` | SHA256 `D03BA9ED…700421` |
| T14 analytics ① | `unavailable` 折 `not_fired` | 台账未点名；判据由 `TestRevalidationUnavailableIsPreservedVerbatim` 守住 | SHA256 `416642F4…` |
| T14 analytics ② | GET 不从我复算 hash（报告体删掉 `triggers`） | 台账未点名；判据由 `TestRevalidationReportHashIsDeterministic` / `TestRevalidationReportRefAddressable` 守住 | SHA256 `416642F4…` |
| T15 core ① | `Build` 里把 `StateUnavailable` 折成 `StateNotFired` | `TestRevalidationAllSourcesMissingAreEightUnavailable` + `TestRevalidationPartialObservationsKeepPlatformUsable` 双红 | `revalidation.go` SHA256 `F665BBEDDB004D4604DD53D7EA465156EEABD8AA07C497923BBD347C039A2516`（逐字节一致） |
| T15 core ② | 只留 `state=unavailable`、抹掉 `Reason`（结构在、理由没了） | 同上两条，红在「必须写明为什么读不到」 | 同 SHA256 `F665BBED…A2516` |

> **注（不许把「没记录」当「有记录」）**：contracts 3 条、strategy 3 条、core T13 3 条、analytics 2 条的红输出与 SHA256 **没有在本轮回写材料里落账**。它们的事实是「台账记录真做过并复绿」，不是「有 SHA256 证据」。要把它升级成 §5.1 六步完整证据，需回对应仓重做并在该仓台账补 SHA256——本轮**不做**（docs 仓不重做代码仓破坏验证）。

## 7 未做 / 未验证（必须显式列出）

| 项 | 状态 | 说明 |
|---|---|---|
| 真栈 e2e（跨进程全链） | **未跑** | 无行情栈；与 M1/M2 同因（`environment_failed` 口径，不算平台缺陷） |
| 跨仓 HTTP 联调：orchestration → core `POST /api/paper/revalidation-sources` | **未跑** | 只做了 `httptest` 级 `HTTPSourceReader` 状态码分类单测（`internal/revalidation/source_http_test.go`） |
| 跨仓联调：analytics ↔ orchestration / lifecycle 消费 `report_ref + report_hash` | **未跑** | analytics 侧只验了自身可寻址与可重放 |
| strategy 真库腿（本轮） | **SKIP** | 无 `STRATEGY_TEST_DSN`；台账记录带 DSN 时三条 PASS（`tellurion_strategy_m3c_test`） |
| orchestration pgstore 真库腿 `TestRevalidationTriggerEvidenceAndVocabularyUpgrade` | **已跑（主 session 复核）** | `ORCHESTRATION_TEST_DSN=postgres://postgres:postgres@127.0.0.1:5432/tellurion_orch_m3c_test?sslmode=disable` 下该用例 PASS（0.26s），`./internal/pgstore` 25.4s 全 ok；用例内迁移连跑两遍幂等 |
| analytics 真库落行 | **未验证** | `analysis.reports` 的 `reports_analysis_type_check`（`internal/analysis/ddl.go` 107–109 行）仍只含 7 个旧值，**不含** `dual_run_diff` / `actual_vs_expected` / `revalidation_trigger` ⇒ 新枚举真库落行会被 CHECK 拒；按「零 DDL」任务单执行，需独立 DDL 单 |
| 漂移检测 | **未实现** | analytics 无漂移实现，报告只收 `drift_evidence` 坐标，缺省 `unavailable`（M3b 偏差 #8；出口 #3 因此判 partial） |
| orchestration 后台调度 | **未做** | 只有显式 `POST /api/revalidation/triggers`；按日 / 按窗口自动评估未接 |
| 并发首写去重 | **未做** | 幂等键 `(definition_hash, kind, source_ref, observed_at)` 只在应用层查重，未加唯一索引；两个 `Evaluate` 同时首写理论上可各写一行 |
| `-race`（全仓） | **未跑** | M3c 各仓均未跑 `-race` |
| CI | **未跑** | 代码仓（除 contracts）未 push，未触发推送门禁 |
| 代码仓 push | **未做（按纪律）** | 仅 contracts `v0.31.0` 已 push main + tag |
| core 既有红 | **未计入本段** | `cmd/analysis TestV1ElementsReport`、`cmd/analysis/wiring`、`internal/repoguard` 两条，与 M3 无关；`pkg/backtest` 无 DSN 5 条 fail-loud 属 HEAD 既有 |

## 8 与设计的偏差（M3c）

完整登记见设计文档 [「M3c 施工偏差登记」](../../design/v3-0-m3-implementation-design.md)（与正文冲突时以该条为准直到设计升版）。要点：

| # | 偏差 | 性质 |
|---|---|---|
| 1 | `lifecycle.Trigger.source_ref` 契约要求永远非空可寻址，core wire 对 `unavailable` 返回空串 ⇒ orchestration 合成「被查询源」坐标 `revalidation://core/paper-sources/<definition_hash>/<kind>`（语义 = 查询了哪个源，不是观测值坐标） | 契约与 wire 的对齐选择，不是放宽判据 |
| 2 | core 四类结构性 `unavailable`（`definition` / `execution_semantics` / `drift` / `cost`）在 v1 **没有被 orchestration 用自己的源覆盖**，全部透传 | 设计留白（orchestration 无「最新定义版本 / 成本 registry」读面） |
| 3 | orchestration 无后台调度；并发首写未加唯一索引；八条全量入账（`not_fired` 也是记录） | 边界内实现选择 |
| 4 | analytics 的 `analysis_type` CHECK 未扩三个新枚举 ⇒ 真库落行未验证；别族 `report_ref` 返回 404（兄弟端点多为 400） | 既有缺口延续（零 DDL 约束），需独立 DDL 单 |
| 5 | core T15 e2e 走纯函数链路（`cmd/paperday` 是 `package main` 不可 import），HTTP 面只读断言由 `cmd/paperday` 既有单测覆盖 | 必要取舍，已用「入参无 interface / func / chan / unsafe + 同输入两次逐字节相等」替代 store 计数 |
| 6 | strategy 端点前缀用 `/api/strategy-lifecycle/...`（与既有 `{id}/frozen-state` 在 Go 1.22 mux 下无法消歧，后者注册期 panic） | 路由前缀的强制选择，语义未变 |

## 9 对下游的影响

- **可依赖版本**：contracts `v0.31.0`（已 push，含 `lifecycle/` 八态 + 18 条边 + `Transition` / `Trigger` 纯形状与严格 `Parse`）。
- **下游看不到 M3c**：strategy / core / orchestration / analytics 的 M3c 提交只在本地（`ahead 3 / 9 / 6 / 7`），按 `origin/main` 引用的下游仓库与 CI 目前拿不到这些实现；push 后才进入 CI 门禁。
- **接线前提**：orchestration 的再验证需要 `CORE_PAPER_URL` 装配（未配置 ⇒ `SourceReader` nil、`POST` 503 `revalidation_source_unwired`）；**没有调度器**，只能显式 POST。
- **DDL 缺口**：analytics 若要真库落 `revalidation_trigger` 等三个新 `analysis_type`，必须先立独立 DDL 单扩 CHECK；在那之前报告只在内存 / 单测可复核。
- **出口 #3 的漂移面**：M4 之前 Vision 主线若需要「漂移可查」，要先补漂移检测实现（owner 待裁），不是继续在报告里加坐标。

## 10 复跑命令

```bash
# contracts（v0.31.0）
cd /c/Users/ruoxi/Workspace/tellurion-contracts && go test ./lifecycle/ ./dualrun/ -count=1
# strategy（T12；真库腿需 STRATEGY_TEST_DSN）
cd /c/Users/ruoxi/Workspace/tellurion-strategy && go test ./internal/lifecycle/... ./internal/httpapi/... -count=1
# core（T13 源 + T15 e2e）
cd /c/Users/ruoxi/Workspace/tellurion && go test ./pkg/revalidation/... ./cmd/paperday/ ./e2e/v3m3/... -count=1
# orchestration（T13；真库腿需 ORCHESTRATION_TEST_DSN）
cd /c/Users/ruoxi/Workspace/tellurion-orchestration && go test ./internal/revalidation/... ./internal/httpapi/... ./internal/queue/... -count=1
# analytics（T14）
cd /c/Users/ruoxi/Workspace/tellurion-analytics && go test ./internal/analysis/ -count=1
# docs 工具链（五条，末行见交付说明）
cd /c/Users/ruoxi/Workspace/tellurion-docs && python tools/check_doc_links.py && python tools/check_doc_counts.py && python tools/check_archive_index.py && python tools/check_guide_refs.py && python tools/check_design_trace.py
```

---

**一句话交接**：M3 实现完成、出口 3/4 可复核（#3 partial，漂移面无实现）；阶段门 7 条过、真栈 / 跨仓联调 / `-race` / CI 未跑，四仓提交未 push；下一步是把四仓 push 进 CI 门禁，并为 analytics 的三个新 `analysis_type` 立独立 DDL 单。
