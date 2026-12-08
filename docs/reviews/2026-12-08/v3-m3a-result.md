---
status: evergreen
type: review
last-verified: 2026-12-08
verified-by: "M3a 施工收口；数字来自 2026-12-08 本机实测（四仓 build/vet/gofmt/test 复跑），代码仓按纪律未 push"
---

# V3.0 M3a 实施结果回写：双跑与单一权威（2026-12-08）

> **结论先行**：M3a 四条腿（T1 contracts / T2 orchestration / T3+T5 core / T4 analytics）已全部落地，契约发版 `v0.29.0` 并推送；本地可复核的出口 2 条 **done（in-process）**，第 3 条属 M3b/M3c、不在本段。**M3a 段门通过（带边界）**：真栈 e2e 未跑、core 真库腿未执行、代码仓未 push（按共享工作树纪律）。
>
> 本报告只写「本轮真跑过什么」；未跑项在 §5 独立成节。

## 1 结论（一句话）

M3a 完成：双跑形状 / 控制面 / 执行对比 / 内容寻址报告四腿落地，出口「差异在容差内或有归因」「切换是单独裁决」「旧链始终可用」均有可复核测试；真栈与 CI 未跑。

## 2 各仓交付

| 仓 | 本轮提交 | tag / pin | 证据（实测） |
|---|---|---|---|
| tellurion-docs | `beb11a3` T0 授权收口；本报告 | — | 文档工具链 4 条 EXIT=0 |
| tellurion-contracts | `0dc01dc` 任务登记、`d487400` T1、`4a401b9` 补用例、`238d616` 发版记账 | **`v0.29.0`（已推送 main + tag）** | 导出面 848→899；build/vet/gofmt/test 全绿；四道护栏绿；破坏验证 3 条 |
| tellurion-orchestration | `1dbe3ca` 任务登记、`2c51ed3` T2 | contracts `v0.29.0` | 全仓 17 包 test 全绿；真库腿 `tellurion_orch_m3_test` 实跑（三表迁移幂等 + 生命周期 + 约束）；破坏验证 3 条 |
| tellurion（core） | `b8a40fc` 任务登记、`cd0cb60` T3、`e208d11` T5 e2e | contracts `v0.29.0`（`check_contract_pin.py` GREEN） | `pkg/backtest/dualrun` + `cmd/paperday` + `e2e/v3m3` 全绿；无 DSN，真库腿未执行；破坏验证 3 条 |
| tellurion-analytics | `46962d7` 任务登记、`a6cda58` T4 | contracts `v0.29.0` | 全仓 6 包 test 全绿；同输入同 hash；破坏验证 2 条 |

**破坏验证（11 条，全程隔离 worktree 真做真还原）**：contracts 3（容差改值不换 hash / 未知结论放行 / 链不可用折成一致）、orchestration 3（候选混入权威读面 / 双跑完成自动切换 / 同日写两行）、core 3（跳过口径校验 / 超差标 consistent / 候选失败污染旧链）、analytics 2（无归因标 consistent / 报告 hash 不稳）。

## 3 M3a 出口判定（设计 §10）

| 出口 | 判定 | 依据 |
|---|---|---|
| 双跑差异在声明容差内，或有归因且被接受 | **done（in-process）** | T1 容差表五维与四值闭集；T3 `TestDualRunDiffWithinToleranceOrAttributed` / `TestDualRunUnattributedIsInconclusive` / `TestDualRunRejectsCaliberMismatch`；T4 无归因 ⇒ `inconclusive` |
| 切换是单独裁决，不是双跑自动结果 | **done（in-process）** | T2 `TestDualRunCompletionDoesNotSwitch` / `TestAuthoritySwitchRequiresHumanApproval`（agent 身份拒、完成事件不写 switch） |
| 实际 vs 预期、TCA、漂移、再验证、退役记录可查 | **不在本段** | 归 M3b（T7–T10）与 M3c（T11–T15） |
| 旧链在切换前始终可用 | **done（in-process）** | T2 `TestCandidateFailureDoesNotAffectAuthority` + 读面隔离；T3 候选失败只停候选、旧链日账保持可读；T5 e2e 同判据 |

## 4 阶段门（M3a 段门）

1. 每条出口有可复核 commit / 测试名 —— **通过**（§2/§3）。
2. 未把「存在」当「通过」 —— **通过**（真栈与真库腿分列）。
3. 未跑项未写成已通过 —— **通过**（§5）。
4. 旧对象仍可读 —— **通过**（`run.run_evidence` 旧 kind、`forward_paper_*`、V2 读面一字未动；新表只加不删）。
5. 无第二权威 —— **通过**（控制面只在 orchestration；canonical 只在 contracts；analytics 只读报告；switch 只写记录）。
6. 破坏验证真做并逐字节还原 —— **通过**（11 条，隔离 worktree）。
7. 未越「明确不做」清单 —— **通过**（无自动切换 / 无自动休眠 / 无真钱 / 不扩 bundle v1 / 不写 risk.*）。

## 5 未做 / 未验证（必须显式列出）

| 项 | 状态 | 说明 |
|---|---|---|
| 真栈 e2e（跨进程全链） | **未跑** | 无行情栈；与 M1/M2 同因（`environment_failed` 口径，不算平台缺陷） |
| core 真库腿 / `-tags=integration` | **未执行** | 无 `TEST_DATABASE_DSN`；paperday 真库腿与 storage/backtest integration 均未跑 |
| core 全仓 `go test ./...` | **未跑** | 只跑目标包；已知基线红 6 条（库侧无 DSN）+ repoguard 2 条（`TestV2Evidence` / `TestTasksSuspendedCensusMatchesLedgerLine`），改动前后同红 |
| orchestration 窗口内逐日缺口检测 | **未做** | 依赖 data 交易日历；`complete` 只判「日账非空 + 末行=window_end + 无越窗」，已在 orchestration TASKS 登记重开条件 |
| core HTTP 触发端点 | **未做** | 控制面归 orchestration；`cmd/paperday.NewDualRunExecutor` 为装配接缝 |
| core 归因端口接线 | **未做** | `paperday` 装配处 `Attributor` 为 nil ⇒ 超差落 `inconclusive`；四类归因归 analytics T4 |
| analytics `analysis_type` CHECK | **未扩** | 零 DDL 约束下 `dual_run_diff` 落 PG 会被现有 CHECK 拒；与 M2 三个类型同缺口，已登记 `docs/db-schema.md` |
| CI / `-race`（全仓） | **未跑** | 只有 contracts `./dualrun -race` 实跑 |
| 代码仓 push | **未做（按纪律）** | contracts 已推送；orchestration / core / analytics 提交只在本地 |

## 6 与设计的偏差

| # | 偏差 | 性质 |
|---|---|---|
| 1 | contracts：`ChainDay.equity` 用 `*float64`（null = 读不到，非 ok 链必须 null）；集合字段在 canonical 排副本、`Validate` 只拒重复；`inconclusive/unavailable` 均强制 reason，`AuthoritySwitch.from != to` | 设计留白内的 fail-closed 收紧，已写入 `docs/API.md` |
| 2 | orchestration：`dual_run_specs` 追加 `state` / `state_reason` 两列；switch 准入额外要求 `to` = spec 候选定义、一轮双跑仅一条切换记录 | 沿用 M2 `forward_paper_specs.state` 先例；按单一权威推导 |
| 3 | core：窗口级 `report_hash` 用新域标签 `tellurion.dualrun.diff_digest/v1`；`ChainDay.run_id` 取 `paperday:<paper_id>:<trading_day>`（v1 无回测 run_id）；容差取宽（abs 或 rel 任一成立） | 不构成第二本账；T9 接真栈时替换 run_id |
| 4 | core：`cmd/paperday/handlers_paper.go` 抽出 `runDay` 供双跑复用（原 `POST /api/paper/run-day` 语义不变） | 行为保持的重构 |
| 5 | analytics：`analysis_type` 新枚举未扩 DDL CHECK（零 DDL 约束） | 既有缺口延续，独立 DDL 单收口 |

## 7 复跑命令

```bash
# contracts（v0.29.0）
cd /c/Users/ruoxi/Workspace/tellurion-contracts && go test ./... -count=1 -p 1
# orchestration（T2；真库腿需 ORCHESTRATION_TEST_DSN）
cd /c/Users/ruoxi/Workspace/tellurion-orchestration && go test ./... -count=1 -p 1
# core（T3/T5）
cd /c/Users/ruoxi/Workspace/tellurion && go test ./pkg/backtest/dualrun/ ./cmd/paperday/ ./e2e/v3m3/ -count=1
# analytics（T4）
cd /c/Users/ruoxi/Workspace/tellurion-analytics && go test ./... -count=1 -p 1
```

---

**一句话交接**：M3a 段门通过（带边界）；M3b（五维实际 vs 预期，T7–T10）可开工；真栈 e2e / core 真库腿 / CI 未跑，代码仓未 push 已如实登记。
