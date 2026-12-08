---
status: evergreen
type: review
last-verified: 2026-12-08
verified-by: "M3b 施工收口；数字来自 2026-12-08 本机实测（contracts 发版 + 四仓 build/vet/gofmt/test 复跑、orchestration 真库腿复跑），代码仓按纪律未 push"
---

# V3.0 M3b 实施结果回写：五维实际 vs 预期（2026-12-08）

> **结论先行**：M3b 四条腿（T7 contracts / T8 core / T9 analytics / T10 orchestration）已全部落地，契约发版 `v0.30.0` 并推送。**M3b 段门通过（带边界）**：五维逐项可查（present 或 unavailable）、报告可复核、旧链行为未动；真栈 e2e（core 端点 ↔ orchestration reporter）未联调、core 真库腿未执行、代码仓未 push 已如实登记。
>
> 本报告只写「本轮真跑过什么」；未跑项在 §5 独立成节。

## 1 结论（一句话）

M3b 完成：五维形状 / core 成对计算与只读端点 / analytics 内容寻址报告 / orchestration 调度与证据入账四腿落地，9 条破坏验证全部真做真还原；M3 出口第 3 条只走完「实际 vs 预期」这一半（再验证 / 退役归 M3c）。

## 2 各仓交付

| 仓 | 本轮提交 | tag / pin | 证据（实测） |
|---|---|---|---|
| tellurion-docs | 本报告 + 看板 + 设计偏差登记 | — | 文档工具链 4 条 EXIT=0；`check_design_trace.py` PASS |
| tellurion-contracts | `b6262a7` T7、`402a5ba` 发版记账 | **`v0.30.0`（已推送 main + tag）** | 导出面 899→925；build/vet/gofmt/test 全绿；四道护栏绿；破坏验证 2 条 |
| tellurion（core） | `3f86de9` T8、`5e4440f` 收口 | contracts `v0.30.0`（`check_contract_pin.py` GREEN） | `pkg/backtest` 新增 6 条 + paperday 5 组用例全 PASS；`pkg/backtest/dualrun` / `cmd/paperday` / `e2e/v3m3` 全绿；破坏验证 3 条；无 DSN 真库腿未跑 |
| tellurion-analytics | `42ac5fa` M3a 收口补记、`1387ce5` T9、`3fccc11` 收口 | contracts `v0.30.0` | 全仓 6 包 test 全绿；同输入 hash 相等、无归因 `inconclusive`；破坏验证 2 条 |
| tellurion-orchestration | `a1ff08f` T10、`ec10cd5` 收口 | contracts `v0.30.0` | 全仓 test 全绿；真库腿 `tellurion_orch_m3_test` 实跑（`TestMonitorEvidencePersistsOncePerPeriod` PASS）；3 包 `-race` 绿；破坏验证 2 条 |

**破坏验证（9 条，全程隔离 worktree / `%TEMP%` 副本，真做真还原）**：contracts 2（缺维补 0 / `unavailable` 降 `absent`）、core 3（缺成交当 0 / 缺基线当一致 / 失败静默 ok）、analytics 2（无归因标 consistent / 报告 hash 不稳）、orchestration 2（调度失败吞掉 / 重复入账）。

## 3 M3b 段门判定（设计 §9.2 / Runbook D5）

| 段门 | 判定 | 依据 |
|---|---|---|
| 五维逐项可查（present 或 `unavailable`，不折算 0） | **done（in-process + 真库证据行）** | core `TestActualVsExpectedFiveDimensions` / `TestActualVsExpectedMissingSideIsUnavailable` / `TestPaperdayActualVsExpectedMissingActualIsNotZero` / `TestPaperdayActualVsExpectedMissingBaselineIsUnavailable`；orchestration `TestReportRecordsEvidenceOncePerPeriod` + 真库 `TestMonitorEvidencePersistsOncePerPeriod` |
| 报告可复核（同输入 hash 相等、可回读） | **done** | analytics `TestActualVsExpectedReportHashIsDeterministic` / `TestActualVsExpectedReportRefAddressable` / `TestActualVsExpectedReplayDoesNotReland`；wire `PersistsAndIsRefAddressable` / `Deterministic` |
| 旧链不受影响 | **done（in-process）** | M3a `pkg/backtest/dualrun` 行为未改（仅 `withinTolerance`→`WithinTolerance` 导出，既有 6 条用例全绿）；orchestration 既有 52 条路由与 `run.dual_run_*` 语义未动；analytics M3a 报告用例全绿 |
| 证据只落既有账（不建第二本） | **done** | `run.run_evidence(kind=actual_vs_expected)` + analytics `analysis.reports`；无新表；证据载荷只存摘要 + 坐标 |

## 4 阶段门（M3b 段门）

1. 每条段门有可复核 commit / 测试名 —— **通过**（§2/§3）。
2. 未把「存在」当「通过」 —— **通过**（真栈、core 真库腿分列）。
3. 未跑项未写成已通过 —— **通过**（§5）。
4. 旧对象仍可读 —— **通过**（`run_evidence` 旧 kind、M3a 三张双跑表、M2 ForwardPaper 读面一字未动）。
5. 无第二权威 —— **通过**（计算在 core、报告在 analytics、调度与入账在 orchestration；契约只在 contracts）。
6. 破坏验证真做并逐字节还原 —— **通过**（9 条，隔离 worktree；共享树 `git status` 干净）。
7. 未越「明确不做」清单 —— **通过**（不算指标 / 不做归因 / 不自动改状态 / 不扩 bundle v1 / 不写 `risk.*`）。

## 5 未做 / 未验证（必须显式列出）

| 项 | 状态 | 说明 |
|---|---|---|
| 真栈 e2e（core 端点 ↔ orchestration reporter） | **未跑** | 未起 paperday / orchestrationservice 真进程联调；wire 形状按 `cmd/paperday/monitor.go` 对齐 + 回放快照单测覆盖；与 M1/M2 同因 `environment_failed` 口径 |
| core 真库腿 / `-tags=integration` | **未执行** | 无 `TEST_DATABASE_DSN`；`pkg/backtest` / `pkg/storage` 库侧用例仍是基线红 |
| core / analytics 全仓 `-race` | **未跑** | 只有 orchestration 的 `internal/monitor` / `internal/httpapi` / `internal/queue` 三包跑了 `-race` |
| CI | **未跑** | 四仓推送门禁未触发（代码仓按纪律未 push） |
| orchestration 并发首写去重 | **未做** | 同一 `(definition_hash, period_start, period_end)` 并发首次写入可能各写一行；要治需另立证据唯一索引单（已登记 TASKS） |
| orchestration 交易日历 | **未接** | `window=daily` 用 UTC 日期；非交易日由 core 如实回 `unavailable`（不伪装成「跑过了」） |
| 真钱 / XTP | **未授权** | 与 M1/M2 同边界 |

## 6 与设计的偏差

| # | 偏差 | 性质 |
|---|---|---|
| 1 | contracts：`snapshot_id` / `content_hash` 用 §5 的两个域标签（§4.2 规则 4 措辞与 §5 冲突，按 §5 执行）；`ToleranceStatus` 三值由 `monitor/` 定义；`absent`/`unavailable` 必须空 `metrics`（空集合 `[]`）；`delta` 必须自洽；维度词表复用 `dualrun.Dimension` | 设计留白内的 fail-closed 收紧，已写入设计「M3b 施工偏差登记」与 `docs/API.md` |
| 2 | core：新建 `pkg/backtest/actual_vs_expected.go` 计算器，而不是改写 `monitor_report.go`（run 收尾结论与五维成对快照不是同一对象）；expected 用基线 run 自己的窗口；actual `last_day` 不在周期内 ⇒ `unavailable`；新增两条 core 自有域标签；容差表未点名某指标 ⇒ 该维 `unavailable`；`fills=0` 在 buy-and-hold 下是 `present 0` 的事实 | 设计留白内的诚实口径，已登记同上 |
| 3 | analytics：窗口结论复用 `dualrun.Conclusion` 四值；漂移只收 `drift_evidence` 坐标（本仓无漂移实现）；`analysis_type` CHECK 未扩 `actual_vs_expected`（与 M3a `dual_run_diff` 同一既有缺口，需独立 DDL 单） | 边界内实现选择 + 既有缺口延续 |
| 4 | orchestration：`run_evidence.subject_kind` 加宽 `definition`（非新表、幂等约束替换块）；容差内联（v1 无容差存储）；监控调度默认关闭（不配文件不启动）；`AuthStatus` 判据串改名 `all-endpoints-authenticated`（401/403 行为不变，路由 52→54） | 必要的主体身份与装配选择，已登记同上 |
| 5 | core v1 不产 `absent`（只有 present / unavailable） | 如实：core 没有「确认该维不该有」的判据；`absent` 留给上游显式声明 |

## 7 复跑命令

```bash
# contracts（v0.30.0）
cd /c/Users/ruoxi/Workspace/tellurion-contracts && go test ./... -count=1 -p 1
# core（T8）
cd /c/Users/ruoxi/Workspace/tellurion && go test ./pkg/backtest/ ./pkg/backtest/dualrun/ ./cmd/paperday/ ./e2e/v3m3/ -count=1
# analytics（T9）
cd /c/Users/ruoxi/Workspace/tellurion-analytics && go test ./... -count=1 -p 1
# orchestration（T10；真库腿需 ORCHESTRATION_TEST_DSN）
cd /c/Users/ruoxi/Workspace/tellurion-orchestration && go test ./... -count=1 -p 1
```

---

**一句话交接**：M3b 段门通过（带边界）；M3c（再验证与退役，T11–T15）可开工；真栈 e2e / core 真库腿 / CI 未跑，代码仓未 push 已如实登记。
