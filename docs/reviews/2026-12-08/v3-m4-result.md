---
status: accepted
type: review
last-verified: 2026-12-08
verified-by: "V3 M4 主干 T1–T6 收口 + 同日全面收口轮：五仓 `go test ./... -race -count=1 -p 1` 实测（contracts / strategy / orchestration / analytics 无 DSN 全绿；core 在隔离库 `tellurion_core_m4_test` 带 `TEST_DATABASE_DSN` 全量绿，含真库腿 `-tags=integration ./pkg/storage/... ./pkg/backtest/...`）；破坏验证 18 条隔离 worktree 真做真还原（M4 主干 16 + core `E-V44-3` 身份守卫一刀 + analytics 迁移 `VALIDATE` 一刀）；真栈 e2e 与跨仓 HTTP 联调仍未跑（无隔离栈 + M4 生产装配按裁决延后），按口径记未跑"
---

# V3.0 M4 收口报告：可选模型与 challenger（T1–T6 主干）

> 范围：设计 [`v3-0-m4-implementation-design.md`](../../design/v3-0-m4-implementation-design.md) §10 的 T1–T6（族类无关主干）；Tier 2（GBDT/DL / 生成式 / 路由 / 蒸馏）按 §3 闸门评估选族后另开，本报告**未启动**。
> 结论口径：**实现完成、验收部分未跑**。不写「M4 完成」，不把「有测试 / 有代码」当「真栈通过」。

## 1. 落地一览（一单一 commit + 破坏验证）

| 单 | 仓 | commit / 版本 | 产出 |
|---|---|---|---|
| T1 `CT-V3-M4-MODEL-SHAPES` | contracts | `d63dadd` / **`v0.32.0`** | `model/` 五形状 + `Validate` / `Compute*` / 严格 `Parse*`；导出面 963 → 1008（+45） |
| T2 `STRAT-V3-M4-MODEL-LIFECYCLE` | strategy | `ee53aea` | `internal/model` 制品 / 校准 / 策略 / 服务配置存储 + 复用 `lifecycle` 八态；4 张 append-only 表 |
| T3 `ORCH-V3-M4-MODEL-EVAL` | orchestration | `99c9add` | 预注册协议闸 + 试验计数 + `run_evidence(kind=model_evaluation)`；kind 词表 15 → 16 值 |
| T4 `CORE-V3-M4-BASELINE-FALLBACK` | core | `229d939`（+ `8c1efc3` AGENTS pin） | `pkg/model` 纯 Go 推理宿主骨架 + 确定性基线 + 失败回退；backtest / paperday 接入 |
| T5 `ANA-V3-M4-INCREMENT-REPORT` | analytics | `2678147` | 扣费后增量 / 漂移 / 归因内容寻址报告（只读）；`analysis_type` CHECK 13 → 14 值 |
| T6 `CORE-V3-M4-E2E` | core | `2390f98` | `e2e/v3m4` 回退语义 + 确定性端到端腿（6 用例 / 11 子例） |

四仓已 push 到 `origin/main`；contracts 已打 annotated tag `v0.32.0`，下游 core / strategy / orchestration / analytics 均升 pin 至 `v0.32.0`（core `check_contract_pin` 绿，无 `replace` / `go.work`）。

## 2. 出口 4 条 → 可复核测试名（`01` §8.3 / 设计 §11）

> 测试名均为各仓 `go test -list` 实测函数名，非设计目标名。

| 出口 | 落点 | 实测测试名 |
|---|---|---|
| #1 相对简单基线有预注册 OOS + 扣费后增量 | T1+T3+T5 | orchestration `TestEvaluationRequiresPreregisteredProtocol`、analytics `TestNetOfCostIncrementReport`、contracts `TestPassedRequiresIncrementAndMetrics` |
| #2 模型制品 / 权重 / 代码 / 校准 / 版本可查 | T1+T2 | strategy `TestModelArtifactAppendOnly` / `TestCalibrationHashReproducible`、contracts `TestGoldenHashes` |
| #3 漂移 / 再训练 / 回退 / 退役规则可查 | T2+T4 | strategy `TestRetrainAndRollbackUseLifecycleEdges`、core `TestDriftUsesOnDriftAction` / `TestDriftCheckFailureIsFailClosed`（analytics 只承载 core 的 `ref+hash`，不重算，符合设计 §9） |
| #4 失败回确定性基线，不叠加复杂度 | T4+T6 | core `TestModelUnavailableFallsBackToBaseline` / `TestNoSilentKeepLastOutput` / `TestInferenceFailureDoesNotFakeSuccess`、e2e `TestV3M4ModelUnavailableFallsBackToBaseline` / `TestV3M4RejectPathProducesNothing` |

**判定**：#1/#2/#3/#4 均为 **in-process 可复核**；不代表真栈 / 跨仓 HTTP 联调已跑（见 §5）。

## 3. 冻结裁决的落地证据

- **D-2/D-4（身份 + 生命周期复用）**：模型生命周期仍写 `strategy.lifecycle_transitions`，主体键 `definition_hash`，`artifact_hash` / `calibration_hash` 只以 `model-artifact://<definition_hash>/<artifact_hash>` 坐标进迁移行 `evidence_refs`；**未新增主键列、未建第二张状态表**（strategy）。
- **D-3（增量计算归 analytics）**：扣费后净增量只在 analytics 计算（`(model−baseline) − cost_bps/10000`，canonical ≤6 位小数）；core 只提供基线与实际指标；orchestration 只预注册 / 计数 / 落证据。
- **D-5（失败回基线）**：core `pkg/model` 宿主无「上一次输出」字段，`Picker` 三出口 `model` / `fallback` / `reject`；不可用 / 推理失败 / 超差 ⇒ 回基线或拒绝，**不静默保持、不 0 顶替、不伪造成功**。
- **D-7（不扩 EvidenceBundle v1）**：新 kind `model_evaluation` 落既有 `run.run_evidence`，`run_evidence_kind_vocab` 15 → 16 值，未建第二张证据表。
- **红线**：无 `plugin.Open`（core 护栏 `model_inference_boundary_test.go` + `model.Format` 拒 `plugin`）；`event_kernel=absent` 由 e2e `TestV3M4EventKernelAbsentIsDeclared` 钉住；未实现任何具体模型族。

## 4. 破坏验证（M4 主干 16 条，独立 worktree / %TEMP% 副本，逐字节还原）

> 另有收口轮新增的 2 条（core `E-V44-3` 身份守卫、analytics 迁移 `VALIDATE`）见 §8.4，合计 18 条。

| 仓 | 条数 | 内容（改坏 → 红 → 还原 → 绿） |
|---|---|---|
| contracts | 3 | 改字节不换 hash 放行 / 未知族类放行 / `unavailable` 带数值放行 |
| strategy | 3 | 覆盖旧制品 / 删迁移行（`Retrain` 直接返回）/ 回退跳级 |
| orchestration | 3 | 无协议放行 / 计数归零 / 建第二张证据表 |
| core T4 | 3 | 静默保持上次输出 / 推理失败伪造成功 / 引入 `plugin` 加载 |
| analytics | 2 | 无归因标 `passed` / 报告 hash 不稳 |
| core T6 | 2 | 把存在当通过 / 未跑写通过 |

全部 `exit=1` 后逐字节还原复绿，SHA256 已记录在各子代理回执；主工作树全程干净。

## 5. 未做 / 未验证（如实）

> **2026-12-08 全面收口轮已补跑下列多数项**，逐条结论见 §8；本节保留原口径，凡与 §8 冲突处以 §8 为准。

- **真栈 e2e / 跨仓 HTTP 联调未跑**：无隔离栈，按设计 §0.2 #3 记 `environment_failed`，**不写通过**。
- **`-race` / CI 未跑**：仅各仓 `go build` / `go vet` / `gofmt` / 目标包 `go test` 实测绿；全量 `-race` 交 CI。
- **真库腿按 DSN 分列**：strategy（`tellurion_strategy_m4_test`）/ orchestration（`ORCHESTRATION_TEST_DSN`）/ analytics（空库 `tellurion_analytics_t5_scratch`）本轮可真跑并 PASS；无 DSN 时为设计性 SKIP，**不计入通过**。core 真库腿无 DSN，`SKIP_DB_TESTS=1` 下 5 条库侧用例 fail-loud 属既有。
- **Tier 2 未启动**：§3 进入闸门评估未产出实测痛点表，族类未选，**未铺任何模型谱系**。
- **接线未上生产**：strategy 未加 HTTP 端点；orchestration `Evaluate` 仅显式入口、未装配到服务；core 生产装配 `Model` / `modelDecider` 均传 `nil`（回退语义由单测 + 结构护栏覆盖，模型分数尚未进选股 / 下单热路径）。均按设计「消费方未到位另立单」处理。

## 6. 偏差与遗留（登记在案，非本阶段引入）

1. **strategy `ee53aea` commit 标题带 UTF-8 BOM**（PowerShell 写消息所致）；按「未获用户明确同意不改写历史 commit」保留原样，内容与树不受影响。后续如需清洗可在推送前统一 amend（本轮已 push，不再动）。
2. **analytics 既有迁移链缺陷**（`ANA-MIGRATION-REPLAY-ORDER` ⏸，非本单引入）：DDL 链无版本表、每次全量重放，历史 CHECK 扩值写成「DROP + ADD（当时全词表）」，在**非空库**重放会 `check constraint ... violated by some row`（已用 `66bceb7` 在独立 worktree 复现）；CI 起空库不受影响。修法需改已合并语句（`NOT VALID` + 末条 `VALIDATE`），属独立 DDL 单 + 裁决，本阶段未动。
3. **core 既有红**（非本阶段引入）：`TestV1ElementsReport`、`TestV2Evidence`（E-V44-3 未登记）、`TestTasksSuspendedCensusMatchesLedgerLine`（§八 census 行缺），已在 core `docs/TASKS.md` P0-C 登记，本轮未修。
4. **`cmd/paperday` 为 `package main` 不可 import**：e2e 不重复覆盖其内部链路，改由既有单测 + `internal/repoguard/model_inference_boundary_test.go` 覆盖接线约束。

## 7. 复现命令（最小集）

```bash
# contracts（已发版）
cd tellurion-contracts && go test ./model/... ./conformance/... -count=1 -p 1 \
  && go run ./tools/check_api_surface && go run ./tools/check_surface_freeze \
  && go run ./tools/check_contract_shape && go run ./tools/check_release_matrix

# strategy / orchestration / analytics / core（按仓）
go build ./... && go vet ./... && gofmt -l . && go test ./... -count=1 -p 1

# core e2e 回退演练
cd tellurion && go test ./e2e/v3m4/... ./pkg/model/... -count=1
```

---

## 8. 全面收口轮（2026-12-08 晚）实测补记

> 本轮只做「验收补齐 + 既有缺陷修复」，**没有新增 M4 功能**，也没有放宽任何判据。凡本轮没跑成功的，仍在 §5 记未跑。

### 8.1 `-race` 全量（五仓，逐仓退出码）

| 仓 | 命令 | 结果 |
|---|---|---|
| contracts | `go test ./... -race -count=1 -p 1` | `EXIT=0`（29 包 ok） |
| strategy | 同上 | `EXIT=0`（12 包 ok） |
| orchestration | 同上 | `EXIT=0`（22 包 ok） |
| analytics | 同上 | `EXIT=0`；**再带 `ANALYTICS_TEST_DSN` 在非空库上 `-race` 复跑仍 `EXIT=0`** |
| core | 同上，带 `TEST_DATABASE_DSN`（隔离库 `tellurion_core_m4_test`） | `EXIT=0`（全 80+ 包 ok，含 `pkg/backtest 60.4s` / `pkg/storage 8.6s` / `internal/repoguard 11.7s`） |

`CGO_ENABLED=1 CC=gcc`（本机 WinLibs mingw-w64 16.2.0）下真跑，**不是「交 CI」**。

### 8.2 core 真库腿（本轮首次真跑）

```bash
# 隔离库，全程未碰活栈库 tellurion
psql -c "create database tellurion_core_m4_test"
TEST_DATABASE_DSN="…/tellurion_core_m4_test?sslmode=disable" go run ./tools/ci/applymigrations
TEST_DATABASE_DSN="…/tellurion_core_m4_test?sslmode=disable" \
  go test -tags=integration ./pkg/storage/... ./pkg/backtest/... -count=1      # EXIT=0
```

`pkg/storage 20.4s` / `pkg/backtest 17.2s` 及全部子包 ok。这条腿此前一直是「无 DSN 记未跑」，§5 第三条的 core 半条**现已补上**。

### 8.3 修掉的既有红（非 M4 引入，均已登记在案）

| # | 位置 | 处置 |
|---|---|---|
| 1 | `cmd/analysis` `TestV1ElementsReport` | **裁决 = `oos_and_identity` 继续 `absent`**：`E-V44-3` 自己 §6 写明 HTTP 真栈探针 `environment_failed`、`version_hash` 真栈非空未取得、`risk_rules_hash` 仍空 ⇒ 有报告 ≠ 真栈闭合（改成 `present` 就是拿单元 + 库层证据冒充真栈）。只把 `Missing` 的理由重登记为指向 `reports/v2/E-V44-3/real-stack.md`，判据加两条反向断言（理由必须点名 `E-V44-3` 与 `environment_failed`） |
| 2 | `internal/repoguard` `TestV2Evidence`（R-D 未登记） | 新增 `reports/v2/E-V44-3/mutation.log`（真做破坏验证）+ `reports/v2/COVERAGE.d/v3-m4-closure-identity.md`（`E-V44-3` 走 `[R]`，产物 + 四要素齐） |
| 3 | `internal/repoguard` `TestTasksSuspendedCensusMatchesLedgerLine` | `docs/TASKS.md` 计数行补 `§八 0`（实际 0 条） |
| 4 | `cmd/analysis` `-race` 下 16 个测试的 `gin.SetMode` 数据竞争 | 按 `main_test.go` 已写下的 AUD-12 规则（「个别用例不得自己调 `gin.SetMode`」，`TestMain` 设一次）删掉 16 个测试文件里的冗余调用；**生产代码零改动** |

第 4 条是本轮唯一的意外发现：core 之前从未跑过全量 `-race`，这条竞争一跑就暴露（`WARNING: DATA RACE` 全指向 gin 的 `ginMode` / `modeName` 全局，写入方全是测试 helper）。修前 `cmd/analysis` 在 `-race` 下 16 条用例贴 `race detected`，修后 `EXIT=0`。

### 8.4 新增两条破坏验证（第 17、18 条，隔离 worktree 真做真还原）

- **core `E-V44-3` 身份守卫**：`pkg/backtest/strategy_source_identity.go` 的 `cleanBuildCommit` 去掉 `ValidateEngineVersionStamp` ⇒ `空注入` / `devel` / `unknown` 三个子用例红（身份落成 `git:devel`，一个反查不到源码的值）、`EXIT=1`；还原后 sha256 `b3ce953c…4318fc` 与改坏前逐字节一致、复跑 `EXIT=0`。
- **analytics 迁移收敛**：删掉链尾 `VALIDATE CONSTRAINT` ⇒ `TestPGAnalysisTypeCheckIsValidated` 红（`convalidated=false`）、`EXIT=1`；还原后 sha256 `d504c8bf…a3ec7` 逐字节一致、复跑 `EXIT=0`。这一刀同时证明「为什么必须新增这条判据」：`TestPGMigrateIdempotent` / `TestG2MigrationReplayIsStable` 在这种改坏下**仍然绿**（重放指纹只看行数 / 索引 / 列，看不见约束是否验证过）。

### 8.5 analytics 既有迁移重放缺陷（`ANA-MIGRATION-REPLAY-ORDER`，非 M4 引入）已修

复现（隔离库 `tellurion_analytics_m4_replay`，先落满 14 类 `analysis_type` 行）：
`migration 13: check constraint "reports_analysis_type_check" … is violated by some row (SQLSTATE 23514)`。
修法：三条 `analysis_type` 快照改 `ADD CONSTRAINT … NOT VALID`，链尾新增 `VALIDATE CONSTRAINT`。
修后同一非空库：`TestPGMigrateIdempotent` / `TestG2MigrationReplayIsStable`（`replayed 19 migration statements; fingerprint stable`）/ `TestPGAcceptsAllAnalysisTypes` / `TestAnalysisTypeCheckCoversModelConstants` 全绿；另建空库 `tellurion_analytics_m4_fresh` 验证**首建迁移**同样绿（最终约束形状与「直接 ADD 最终词表」等价）。

### 8.6 仍未做（不写通过）

- **真栈 e2e / 跨仓 HTTP 联调**：本机 Docker 29.9.3 可用但**无隔离栈在跑**，且本地镜像最新只到 `c3` / `ev443` 世代（不是 M4 构建）；更关键的是 M4 的生产装配按裁决**尚未接线**（`pkg/backtest` 的 `Model` 与 `cmd/paperday` 的 `modelDecider` 均传 `nil`），即使起栈也只能跑到接线前的行为。⇒ 记 `environment_failed` + `not_wired`，**不写通过**。
- **CI 未跑**：本轮是本地实测；CI 由推送后的流水线判定。
- **Tier 2（GBDT/DL / 生成式 / 路由 / 蒸馏）**：设计 §3 进入闸门评估未产出实测痛点表，族类未选，**仍未启动**（无证据不开工，D-1）。
