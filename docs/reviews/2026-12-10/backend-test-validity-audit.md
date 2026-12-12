---
status: active
last-verified: 2026-12-12
verified-by: 2026-12-12 复核订正（只改本报告）：按当前 HEAD 逐条重核 P0-1~P0-6、§5~§8 的代码事实，补做报告自己建议的「无 WHERE 清表」全仓专项扫描，复跑 §3.3 与 dualrun 两条用例并取真实退出码，重数 §2.2 规模表；未改业务代码、契约、DDL、TASKS 或其它文档
---

# 后端代码库测试有效性审查

> 日期：2026-12-10。
> 范围：`tellurion`、`tellurion-agent`、`tellurion-data`、`tellurion-strategy`、`tellurion-risk`、
> `tellurion-analytics`、`tellurion-orchestration`、`tellurion-broker`、`tellurion-contracts`、
> `tellurion-kit`、`tellurion-devkit`。
> 方法：全量文件与测试函数盘点、定向精读测试及被测实现、调用点核对、CI 对照、无外部数据库全量运行。
> 非目标：不评价策略收益，不统计业务覆盖率作为有效性结论，不修复问题，不修改各仓 `TASKS.md`。
>
> **证据边界**：代码结论固定到审查时提交（见 §2）。审查结束后 core 与 agent 有新提交，
> 其中 core 的 Migration 085 末尾守卫已修复并在当前 HEAD 复测通过；其余新改动未纳入本轮复审。
> **2026-12-12 已按当前 HEAD 复核，订正见 §0；本报告的原始判断与证据一律保留，不原地改写历史。**

---

## 0. 订正记录（2026-12-12）

2026-12-12 按**当前 HEAD** 逐条重核了 P0-1~P0-6、§5、§6、§7、§8 的代码事实，补做了本报告自己建议的
「无 WHERE 清表」全仓专项扫描，重数了 §2.2 规模表，并复跑了两条用例取真实退出码。

**结论：全部主要发现的代码事实仍成立，没有一条被证伪。** 本次订正只做三件事：
① 修正两处已被后续提交改写的表述（P0-6）；② 补齐报告漏掉的同类问题与反例；
③ 把行号更新到当前 HEAD（原文行号是基线行号，不再逐条原地改写）。

### 0.1 复核基线（报告 §2.1 的表已过期）

报告只记录了 core 与 agent 前进。**实际有 8 个仓前进**，其中 6 个是 CI/QA 镜像类提交：

| 仓库 | 报告基线 | 2026-12-12 HEAD | 期间变化 |
|---|---|---|---|
| tellurion | `e2805ef` | `a877caf` | 11 提交：`b5fac68` WASM、`95ad4e1` 迁移守卫、`7454a22`/`fc65e7a`/`ce9c1d3` QA 镜像与 e2e token、`094382a`/`ecaf610` worker 与真编译、其余 docs |
| tellurion-agent | `ccefc09` | `13f7591` | 5 提交（`57e41cf` 模板导出名、`13f7591` 资产登记活栈腿、3 条 QA）；**另有未提交改动**（`cmd/ai/builders.go` 已改；`cmd/buildsandbox/`、`pkg/copilot/remote_executor*.go` 未跟踪） |
| tellurion-data | `f2498a9` | `1b5f737` | 3 提交，全部 CI/QA |
| tellurion-strategy | `ee53aea` | `0c911fc` | 6 提交，含 `0c911fc` 编译门归因码、`39651f5` 编译进程 service token、`aed6c7b` Dockerfile.service |
| tellurion-risk | `3823683` | `da6dfec` | 3 提交，全部 CI/QA |
| tellurion-analytics | `0237f13` | `1c57e32` | 3 提交，全部 CI/QA |
| tellurion-orchestration | `50a2767` | `2b520f5` | 3 提交，全部 CI/QA |
| tellurion-broker | `155f3cd` | `5aec821` | 3 提交，全部 CI/QA |
| tellurion-contracts / kit / devkit | `d63dadd` / `0cdc7bc` / `961d590` | 未变 | — |

### 0.2 必须订正的两处表述（P0-6）

1. **「检测到栈要求鉴权后仍 `os.Exit(0)`」现在分两支**（`e2e/tests/integration_test.go:138-156`）：
   设置了 `E2E_SERVICE_TOKEN`（`fc65e7a` 新增的全局注入）时**已改为 `os.Exit(1)`**（`ce9c1d3` fail-loud，`:141-147`）；
   未设置 token 时仍 `os.Exit(0)`（`:155`），且该分支**不读 `E2E_REQUIRE_STACK`**。
   ⇒ 报告结论「require-stack 下仍可零关键验证退出 0」**仍成立**，但成立路径是「无 token + 鉴权栈」，不是无条件。
2. **报告漏记两条已落地的收紧**（属遗漏，不是错误）：
   - 缺栈时 `E2E_REQUIRE_STACK=1` 已 `os.Exit(1)`（2026-12-01 收紧，`integration_test.go:110-126`）；
   - 活栈 e2e 自 2026-12-09（TP-G0-02）改为**显式 opt-in**：不设 `E2E_REQUIRE_STACK=1` 时 `TestMain`
     直接 `os.Exit(0)`（0 条用例，`:103-107`）、`TestManualOrderChain_RealStack` 直接 `t.Skip`。
     报告写于该变更之后但未记录这条。

仍成立未变的部分：`E2E_FORCE_SKIP` 在 require-stack 判断**之前** `os.Exit(0)`（`:84-88`）且两者同时出现无冲突检测；
`seedReferencePrice` 三处 `t.Skip` 不看 require-stack（现 `:462-491`）；`TestManualOrderChain_RealStack`
在 401/403/503 时仍 skip（即使 require-stack=1），只有「响应无 `risk_chain`」分支在 require-stack 下失败；
e2e Go 代码中仍**没有**任何 build commit / 镜像 revision / engine version 核验（`make e2e` 只重置锚点后跑测试）。

### 0.3 报告漏掉的同类问题（本次补齐）

**无 WHERE 清表专项扫描（全 11 仓，报告只列了 3 个 helper）**，新增确认：

| 位置 | 语句 | 备注 |
|---|---|---|
| `tellurion:internal/champion/freeze_pg_test.go:38-44,100` | `DISABLE TRIGGER USER` + `DELETE FROM champion.v1_freeze_log` | 冻结链治理日志，敏感度高于报告所列三处 |
| `tellurion:internal/orchestrationworker/wire_e2e_test.go:39-52` | `TRUNCATE run.parent_jobs, run.backtest_jobs CASCADE` | 注释自称「本包独占测试库」，但无任何强制 |
| `tellurion:cmd/analysis/auth_public_paths_test.go:256-270` | `DELETE FROM users`（同款 `requireEmptyUsersForAnalysis`） | 报告只点了 `pkg/auth` 的同款 |
| `tellurion:pkg/auth/bootstrap_test.go:147` | 用例体内另一处 `DELETE FROM users` | 报告只点了 helper 的 cleanup |
| `tellurion:pkg/storage/integration_test.go:205-220` | `truncateAll`：`TRUNCATE ... RESTART IDENTITY CASCADE` 覆盖 `stock_fundamentals` / `factor_returns` / `ic_analysis` / `run.backtest_results` | `-tags=integration` + Docker 腿，风险较低但应纳入守卫范围 |
| `tellurion:pkg/storage/migrate_guard_integration_test.go:32,34,202` | `DROP TABLE` | 迁移守卫用例，需逐条判是否 intentional |
| `tellurion:pkg/backtest/pit_audit_wiring_test.go:109`、`pkg/sandbox/audit_pg_test.go:42` | `DISABLE TRIGGER USER` | 删除本身带 WHERE，风险在触发器而非范围 |

**同时补一条报告漏记的缓解事实**：`pkg/testenv/dbenv.go` 现在有跳过登记 + 包末汇总
（`SkipNoDB` / `RunWithDBSummary`），「无 DSN 的绿」是**看得见**的绿；报告只说了它「不要求一次性库名」。
该 helper 的真实缺口仍然成立：不校验一次性库名 / 独立 schema / `_test` 后缀。

**其余补漏**：

- **P0-2**：该用例**根本没有权益曲线** —— `RecordDailyValue` 只在最后一天调用一次；信号回放分支把
  `ExecuteTrade` 的错误全部丢弃（`_, _ =`）。因此「从真实权益曲线生成 actual metrics」不是改一行断言的事。
- **P0-3**：报告漏了**对称缺口** —— `reconcileTrades` 的 NT 循环 `if seen[k] || goKeys[k] > 0 { continue }`
  会把 **NT 侧多出的同键重复成交完全丢弃**（既不计 matched 也不计 nt_only）：「Go 1 笔 / NT 2 笔」时
  `ntFills=1`。另确认 `gate.go:153` 消费 `Kind=="mismatch"`，而生产侧唯一产出者只有测试手工构造
  （`gate_test.go:168`）。
- **P0-4**：修复必须保住「先聚合后过滤」的半桶纪律 —— `aggregator.go` 与 `store/bars.go:56-57` 都写明，
  并有 `TestResolve_AggregatesBeforePITFiltering` 钉住。报告的「聚合前验证全部输入行的可见性」可行，
  但**不能**改成对 1m 直接走 `ReadBarsAsOf`。
- **§5.1**：`TestRoutePolicy_ProductionRouterMountsPolicy` 只数 handler 是**有记录的原因**
  （`AuditMiddleware` 在 auth pool 为 nil 时 panic，发请求需真库）。报告结论成立，但「换同数量空壳仍绿」
  这条反证必须连同真库腿一起做，不能只改测试。
- **§5.2 Brinson**：`validatePortfolioSnapshot` 的注释自称「缺了会静默按 0 计算…必须 fail-closed」，
  实现却只校验整表非空 —— **注释与实现不一致**，报告未提。
- **§5.2 风控**：`checkorder_test.go` 唯一带 `PositionValue` 的用例是 `TestCheckOrder_SellSkipsWeightCap`
  （平仓路径，不做权重裁决）⇒ 报告「已有持仓均为 0」成立。
- **§5.3 broker**：`internal/gateway/xtp_test.go:11` 用内存 `durableStore` 冒充持久实现，注释自认
  「生产实现是 ackstore.PgStore」⇒ 报告成立。
- **§5.3 orchestration**：`TestPGSkillJobsNonRetryableFailure` 的注释写「租约已释放 → ErrLeaseLost」，
  断言却是 `ErrInvalidTransition`（终态）—— **注释与断言不一致**，报告未提。
- **§5.4 agent**：`schema_core_drift_test.go:17` 的注释仍写「CI 会 checkout core…那条腿在 CI 里是跑的」，
  而当前 CI 明确不 checkout core —— **注释已过期且误导**，报告结论成立但未点出这条。
- **§8.5**：`pkg/api` 的唯一引用者是 `internal/repoguard/package_wiring_test.go:96`，其登记理由就是
  「各服务目前各自手写 /api/v1，待统一接线」⇒ 报告成立，且已有护栏登记。

### 0.4 复核通过、无需订正的部分

- **§2.2 规模表口径正确**。复现命令（排除 `TestMain`）：
  `find <repo> -name '*_test.go' -not -path '*/.git/*' -not -path '*/vendor/*' -not -path '*/node_modules/*' -exec grep -hE '^func Test[A-Za-z0-9_]*\(' {} + | grep -v '^func TestMain(' | wc -l`
  当前 HEAD 实测：core 713/3782、agent 206/1451、data 98/618、strategy 43/239、risk 41/142、
  analytics 91/344、orchestration 107/562、broker 15/97、contracts 81/454、kit 46/420、devkit 5/5，
  合计 **1446 / 8114**。与报告 1441 / 8095 的差异全部来自基线后新增文件与用例；
  **kit 的 420 与实测一致**（报告排除 `TestMain` 的口径是对的）。
- **§2.3 CI 断言准确**：agent / data / strategy / risk / analytics / orchestration / broker 七仓 CI
  均有 `postgres:16` service + 各自 DSN；core 有 `-tags=integration` 腿（`ci.yml:223-224`，范围
  `pkg/storage/... ./pkg/backtest/...`）、`-race` 与覆盖率门。补充报告未列的阈值：kit 81%、contracts 74%、
  data 54%、risk 69%、strategy 72%、analytics 72%、broker 73%、agent 60%、orchestration 51%。
- **§3.3 复跑通过**：`go test ./pkg/storage -run '^TestNewestMigrationIsLast$' -count=1` → `EXIT=0`（`ok tellurion/pkg/storage 0.085s`）。
- **dualrun 复跑通过**：`go test ./cmd/dualrun/... -count=1` → `EXIT=0`。这**不改变** P0-3 的结论：
  现有用例本来就不覆盖费用矛盾与重复同键。
- **§6 四条孤立门禁全部确认**：`EvaluateQuality` / `AuditConsistency` / `EvaluateV2Gate` / `GateForTCA`
  在各自仓内除定义与注释外**无任何非测试调用点**。
- **§7 全部 11 条弱测试逐条确认**（含 `RollOver` 无生产调用方：全仓非测试引用只有 `settlement.go:36` 的定义本身）。
- **§5.4 四条**（agent 跨仓守卫、kit integration tag、strategy 真 TinyGo、devkit 目标仓缺失 skip）全部确认；
  agent 另有两条依赖 `ANALYSIS_URL` 的对拍腿同样默认 skip。

### 0.5 本次复核未做的验证

- 未重跑 §3 的全量无 DSN 套件表（只复跑了上面两条点名单例）；
- 未运行 PostgreSQL / Redis / TimescaleDB 真库腿、integration tag、`-race`、Docker/TinyGo、真实券商/LLM/行情；
- 未做 mutation 或破坏性反证（所有「最小反证」仍待实现为测试）；
- §8.1 只做了静态确认（`DeduplicateWithCount` 确实无条件保留首条；其注释把内容冲突交给写面
  「同 hash no-op / 异内容 fail-loud」，写面是否真的对 ETL 批路径 fail-loud 未核）；
- §8.4（evidence 幂等）、kernel 真库 replay 断言、repoguard 文本守卫只做了样例确认，未逐条穷举。

---

## 1. 结论摘要

**当前后端测试不能整体判定为“有效”。**

大多数测试不是空壳。orchestration 的主队列共享语义套件、broker 的下单幂等与未知回执纪律、
contracts 的严格解码与 canonical 向量、core 的部分风控和迁移隔离护栏，都有真实行为断言。
问题主要集中在以下五类：

1. **伪 oracle**：测试名表达了业务目标，但期望值来自常量、被测函数自身，或根本没有读取真实执行结果。
2. **跨层替身失真**：HTTP fake core、Memory store 与真实上游/PostgreSQL 的行为不一致，单仓全绿不能证明跨仓链路可运行。
3. **孤立门禁未通电**：质量门、V2 晋升门、TCA 发布闸只有纯函数测试，生产入口没有调用。
4. **发布证据可绕过**：`E2E_REQUIRE_STACK=1` 下仍有零关键验证退出 0 的路径，也没有校验服务端是否由当前提交构建。
5. **测试自身的数据安全风险**：部分 PostgreSQL helper 会无 `WHERE` 清空整表；在一次性 CI 库中通常无害，
   但误指开发库或共享库时可能删除真实因子、用户与治理数据。

本次无外部 DSN 的全量运行中，只有 core `TestNewestMigrationIsLast` 失败。该项已于后续提交
`95ad4e1` 修复并复测通过，不应继续列入当前 HEAD 的未修复缺陷。

**优先顺序**：先约束测试清场与 DSN；再修 golden、dualrun、PIT、orchestration→core 四类会产生错误结论的测试；
随后补生产鉴权/审计/紧急清仓的真实入口断言与 e2e fail-loud；最后补齐 PG、真实工具链和跨仓契约矩阵。

---

## 2. 审查基线与盘点

### 2.1 提交基线

审查开始时 11 个代码仓工作树均干净。审查期间其他会话有新提交，因此代码行号以下表“证据基线”为准；
所有代码链接均固定到对应 commit，而不是会移动的 `main`。

> **2026-12-12 复核**：下表「审查后变化」列已过期 —— 实际有 8 个仓前进（6 个是 CI/QA 镜像类提交），
> 当前 HEAD 与期间变化见 [§0.1](#01-复核基线报告-21-的表已过期)。本表作为**历史基线**保留。

| 仓库 | 证据基线 | 审查后变化 |
|---|---|---|
| tellurion | [`e2805ef`][base-core] | 前进至 `95ad4e1`：`b5fac68` WASM 修复、`95ad4e1` 迁移守卫修复；仅后者已复测 |
| tellurion-agent | [`ccefc09`][base-agent] | 前进至 `57e41cf`：生成模板导出名修复；未复审 |
| tellurion-data | [`f2498a9`][base-data] | 无 |
| tellurion-strategy | [`ee53aea`][base-strategy] | 无 |
| tellurion-risk | [`3823683`][base-risk] | 无 |
| tellurion-analytics | [`0237f13`][base-analytics] | 无 |
| tellurion-orchestration | [`50a2767`][base-orchestration] | 无 |
| tellurion-broker | [`155f3cd`][base-broker] | 无 |
| tellurion-contracts | [`d63dadd`][base-contracts] | 无 |
| tellurion-kit | [`0cdc7bc`][base-kit] | 无 |
| tellurion-devkit | [`961d590`][base-devkit] | 无 |

### 2.2 测试规模

统计口径：排除 `.git`、`vendor`、`node_modules`；只统计 `_test.go` 与顶层 `func Test*`，不含 `Benchmark`、
`Fuzz`、`Example`、子测试和 `TestMain`。这是规模指标，不是有效性评分。

| 仓库 | `_test.go` 文件 | 顶层 `Test*` |
|---|---:|---:|
| tellurion | 712 | 3,770 |
| tellurion-agent | 203 | 1,451 |
| tellurion-data | 98 | 618 |
| tellurion-strategy | 42 | 232 |
| tellurion-risk | 41 | 142 |
| tellurion-analytics | 91 | 344 |
| tellurion-orchestration | 107 | 562 |
| tellurion-broker | 15 | 97 |
| tellurion-contracts | 81 | 454 |
| tellurion-kit | 46 | 420 |
| tellurion-devkit | 5 | 5 |
| **合计** | **1,441** | **8,095** |

静态扫描还发现 45 个顶层测试没有直接或经同包辅助函数传递的显式断言。人工核对后，其中包含共享套件入口、
接口存在性检查和 `-race` 并发烟测，不能全部判为空测试；已确认的弱断言见 §7。

### 2.3 与 2026-11-13 测试审查的关系

[2026-11-13 测试角度报告](../../archive/reviews/2026-11-13/03-testing.md) 指出的“服务仓 CI 普遍无 DB”
已明显改善：agent、data、strategy、risk、analytics、orchestration、broker 的当前 CI 均配置了隔离 PostgreSQL
和相应 DSN。core 也已有 DB、integration tag、`-race` 与覆盖率门。

本轮发现的重点因此不再只是“CI 没有数据库”，而是：

- 有 DB 不等于清理范围安全，也不等于 Memory 与 PG 走了同一条业务路径；
- 有覆盖率不等于断言读取了正确结果；
- 有纯函数门禁不等于生产链调用了门禁；
- 有 `E2E_REQUIRE_STACK` 变量不等于所有关键 skip 都会失败。

---

## 3. 实际运行结果

### 3.1 运行条件

- Windows/amd64，Go 1.26.11 工具链。
- 不设置 `TEST_DATABASE_DSN`、`DATABASE_URL`、`DATA_TEST_DSN`、`STRATEGY_TEST_DSN`、`RISK_TEST_DSN`、
  `ANALYTICS_TEST_DSN`、`ORCHESTRATION_TEST_DSN`、`BROKER_TEST_DSN` 等外部服务变量。
- core 显式设置 `SKIP_DB_TESTS=1`，仅用于让少量“无 DSN 默认失败”的套件进入显式 skip 路径。
- 命令形式：`go test -json ./... -count=1 -p=1`；core 超时 300 秒，其余仓 180 秒。
- **未连接数据库、未执行迁移、未运行 integration tag、未访问真实 LLM/行情/券商，也未调用真实下单。**

### 3.2 结果

下表为 Go JSON 的 `pass/skip/fail` **事件数，包含父测试与子测试**，不能与 §2.2 的顶层函数数直接相减。

| 仓库 | pass | skip | fail | 包级结果 |
|---|---:|---:|---:|---|
| tellurion | 5,938 | 174 | **1** | `pkg/storage` 失败，其余包完成 |
| tellurion-agent | 1,881 | 36 | 0 | 通过，含 DB/跨服务 skip |
| tellurion-data | 1,042 | 48 | 0 | 通过，含 PG/线上数据源 skip |
| tellurion-orchestration | 975 | 108 | 0 | 通过，含 PG/真栈 skip |
| tellurion-contracts | 1,435 | 0 | 0 | 通过 |
| tellurion-analytics | 632 | 14 | 0 | 通过，含 PG/跨进程 E2E skip |
| tellurion-kit | 652 | 0 | 0 | 通过；integration tag 文件未参与编译 |
| tellurion-strategy | 425 | 28 | 0 | 通过，含 PG/真 TinyGo skip |
| tellurion-risk | 345 | 12 | 0 | 通过，含 PG skip |
| tellurion-broker | 192 | 9 | 0 | 通过，含 PG skip |
| tellurion-devkit | 5 | 0 | 0 | 通过；目标兄弟仓存在，未触发目标缺失 skip |
| **合计** | **13,522** | **429** | **1** | — |

这些 skip 不能一概判为 CI 漏跑。多数服务仓 CI 已注入真库 DSN；上表只能证明**本次无外部依赖环境**的结果。
真正的 CI 缺口在 §5 与 §6 单独列出。

### 3.3 唯一失败：Migration 085 末尾冻结期望未同步

在基线 `e2805ef` 上稳定复现：

```text
--- FAIL: TestNewestMigrationIsLast
got  "CREATE INDEX IF NOT EXISTS idx_reference_runs_definition_hash ..."
want "ALTER TABLE quant.run_provenance ADD COLUMN ... label_ref ..."
```

原因是 `65d3a3b` 追加 Migration 085 的 `ReferenceRunSchemaDDL` 后，
[`TestNewestMigrationIsLast`][core-migration-test] 仍把最新语句冻结在 Migration 084。

**后续状态**：`95ad4e1 test(storage): 迁移末尾守卫补到 Migration 085` 已更新该期望；
2026-12-10 在当前 HEAD 执行：

```text
go test ./pkg/storage -run '^TestNewestMigrationIsLast$' -count=1
ok  tellurion/pkg/storage
```

该项从“当前未修复问题”转为“基线失败、后续已修复并复测”。

---

## 4. 高优先级发现

### P0-1 · 部分 DB 测试 helper 会无范围清空整表，可能误伤开发库或共享库

**证据等级：代码已证实；未在任何非一次性数据库执行删除验证。**

- [`factor_registration_test.go:28-39`][core-factor-reg] 在测试前后执行：
  `DELETE FROM factor_registration_audit`、`DELETE FROM factor_registrations`，没有 `WHERE`。
- [`factor_definition_test.go:26-36`][core-factor-def] 在测试前后执行：
  `DELETE FROM factor_definitions`，没有 `WHERE`。
- [`bootstrap_test.go:62-74`][core-users] 先检查 `users` 非空并 skip，但 cleanup 仍执行无 `WHERE` 的
  `DELETE FROM users`；检查与删除不在同一事务，不能防止检查后其他进程写入。
- [`testenv/dbenv.go:28-34`][core-dbenv] 只读取 `TEST_DATABASE_DSN`，不要求一次性库名、独立 schema 或 `_test` 后缀。

**影响**：一旦 DSN 指向开发库、共享 CI 库或并行会话正在使用的库，测试可能删除因子定义、登记、审计与用户数据。
不同包并行时，也可能互相清除前置数据，产生随机失败。

**边界**：这些删除只在提供 DSN 后发生；core CI 使用全新临时 PostgreSQL，没有证据表明当前 CI 已发生数据删除。
因此这是**条件触发的数据安全风险**，不是已报告的现网事故。

**建议验收**：

1. 测试 DSN 强制指向一次性数据库或独立 schema；
2. 清理只按本测试创建的唯一 ID/前缀删除；
3. 对无 `WHERE` 的 `DELETE`、`TRUNCATE`、`DISABLE TRIGGER` 增加静态守卫；
4. 在隔离空库插入 sentinel，证明测试结束后只删除本测试数据。

---

### P0-2 · core golden 收益测试比较两个常量，真实回测结果没有进入断言

**证据等级：代码已证实 + 当前基线单测实跑 PASS。**

[`TestGolden_Momentum5Stock1Yr`][core-golden] 执行了交易并记录每日净值，但最终断言为：

```go
assert.InDelta(t, exp.TotalReturn, 0.18, 0.15,
    "total return should be within tolerance of expected")
```

fixture 的 [`expected_output.total_return`][core-golden-fixture] 本身就是 `0.18`。
因此实际比较的是“fixture 期望值 0.18”与“硬编码 0.18”，而不是回测产生的 actual return。
Sharpe、MaxDrawdown、WinRate 也未参与结果断言。

该用例在本地实跑为 PASS，日志显示 5 个标的、252 天、5 笔成交。

**影响**：买入不扣现金、费用计算错误、权益曲线错误或收益汇总错误，只要仍产生足够成交，测试就会通过。

**最小反证**：令买入后现金不减少，或令组合价值返回常数；当前测试不会读取这些结果。

**修复方向**：从真实权益曲线、成交和费用生成 actual metrics，再与独立固定的 golden 向量比较；
同时保留“成交数不少于标的数”作为前置检查，而不是替代收益断言。

---

### P0-3 · dualrun 不比较 matched 成交费用，重复同键成交会被计数公式吞掉

**证据等级：代码已证实；现有正向与 mismatch 手工用例实跑 PASS。**

[`reconcileTrades`][core-dualrun-diff] 的键包含日期、标的、方向、数量和到分价格：

- 同键两侧都有时只把费用写入 `Detail` 字符串，不比较费用，也不生成 mismatch；
- 整个生产 switch 没有产生 `Kind: "mismatch"` 的分支；
- 同一键 Go 有 2 条、NT 有 1 条时，`MatchedTrades += goKeys[k]` 按 Go 侧全部条数计数。

随后 [`EvaluateGate` 的 fills 腿][core-dualrun-gate] 计算：

```go
goFills := r.MatchedTrades + r.GoOnlyTrades
ntFills := r.MatchedTrades + r.NTOnlyTrades
```

在“Go 两笔、NT 一笔、全部同键”的场景中，两侧都会被算成 2 笔，且不产生单侧差异。

[`TestGate_MismatchIsRed`][core-dualrun-test] 手工构造 mismatch 行，只能证明门禁能消费外部 mismatch；
[`TestBuildReport_TradeReconciliationNamesOrphans`][core-dualrun-orphan] 只覆盖不同标的的孤儿成交。
两者都不能证明真实对账器能发现费用矛盾或重复同键成交。

**影响**：佣金、印花税、过户费漂移可能仍全部记为 matched；重复回报或丢失一笔同键拆单可能绕过笔数守恒门。

**最小反证**：

1. 同键、同量价，Go 费用 5、NT 费用 9，经 `buildReport` 应产生费用 mismatch；
2. 同键 Go 两条、NT 一条，matched 应按 `min(2,1)=1`，多出的一条进入 go-only/重复差异。

---

### P0-4 · data 的 15m 聚合重新生成 `visible_at`，可能绕开输入 PIT 纪律

**证据等级：控制流已证实；尚未用 NULL `VisibleAt` 数据动态复现。**

- 1d/1m 直读走 `ReadBarsAsOf`，并对 `DroppedUnknown > 0` 返回错误。
- [15m 路径][data-aggregator] 改走普通 `ReadBars`，随后 `normalize.Aggregate`。
- [`Aggregate`][data-aggregate] 不检查输入 `VisibleAt`，而在输出桶上按 bucket 结束时间重新赋值。
- [`VisibleAsOf`][data-pit] 只能检查这些新生成的非零值；其注释明确禁止用理论时间为未知可见性兜底。

**影响**：分钟行若缺少 knowledge time，15m 聚合可能把它改写成“09:45/10:00 等理论时刻可见”，
从而使本应整批拒收的历史回填数据通过 PIT 过滤。

**最小反证**：构造一条 09:30 分钟 bar，令 `VisibleAt` 为零，请求 15m、`as_of` 晚于 bucket 结束。
预期应与直读路径一样返回 `ErrVisibleAtMissing`；按当前静态控制流会生成新的可见时间并继续。

**修复方向**：聚合前验证全部输入行的可见性，或从输入的可信 `VisibleAt` 推导桶可见时间；
补“缺 knowledge time 的分钟输入不得生成可过滤的 15m bar”测试。

---

### P0-5 · orchestration 技能测试未模拟真实 core 请求与异步响应

**证据等级：跨仓代码直接核对；未启动真实 core 联调。**

[`skills_test.go` 的请求夹具][orch-skill-fixture] 使用：

```json
{"strategy_id":"s-1","start_date":"2026-01-01"}
```

真实 core 的 [`classifyBacktestRequest`][core-request-mode] 会把带 `strategy_id` 的请求判为异步形状，
并强制要求 `universe`，否则返回 400。

同时，fake core 返回同步形态的 `id + status=completed`；真实 core 异步入口返回
[202 + `job_id + status`][core-async-response]。orchestration 的 [`parseOutcome`][orch-parse] 只接受 `id`，
即使请求改成合法异步形状，真实 202 也可能被判为 `core_response_invalid`。

另一个接缝是 [`DefaultTimeout = 30s`][orch-timeout]，生产装配未覆盖；
core 同步回测预算为 [`10 * time.Minute`][core-run-budget]。

**影响**：技能提交、入队、参数注入和 HTTP 单测可以全绿，但真实 core 第一步就可能 400，
或在异步响应解析、长回测超时处失败。

**最小契约测试矩阵**：

- `strategy_id + universe` → 202 `job_id`；
- legacy 同步请求 → 200 `id + completed`；
- 400/409/失败结论与错误码；
- 30 秒以上、10 分钟以内的合法响应；
- 重试时同一 job 的 `Idempotency-Key` 保持不变。

---

### P0-6 · `E2E_REQUIRE_STACK=1` 仍可零关键验证退出 0，且未核验“当前提交构建”

**证据等级：代码已证实；未对共享栈执行订单写入或鉴权绕过实验。**

- [`E2E_FORCE_SKIP` 在 require-stack 判断之前直接 `os.Exit(0)`][core-e2e-main]。
- 即使设置了 `E2E_REQUIRE_STACK=1`，[检测到栈要求鉴权后仍 `os.Exit(0)`][core-e2e-auth]。
- [`seedReferencePrice`][core-e2e-seed] 在缺少 DSN、数据库连不上或种子写入失败时只 `Skip`，
  不根据 require-stack 转为失败。
- [`TestManualOrderChain_RealStack`][core-e2e-manual] 在 401/403/503 时 skip；
  只有部分“镜像缺少 `risk_chain`”分支会在 require-stack 下失败。
- e2e 中未找到对服务端 build commit、镜像 revision 或 engine version 的主动核验。
  [Makefile 的 e2e 目标][core-e2e-make] 也只设置变量并运行测试，不检查镜像版本。

**影响**：发布前可能拿到退出码 0，但订单持久化、真实风控链或鉴权形态一条都没验证；
旧镜像只要仍提供部分兼容接口，也可能通过若干 HTTP 用例。

**建议**：将结果显式分为 `PASS / FAIL / INCONCLUSIVE`。require-stack 下任何关键用例 skip、
鉴权形态不符、依赖不可用或版本不匹配都应非零退出；`E2E_FORCE_SKIP` 与 require-stack 同时出现应直接报参数冲突。

---

## 5. 其他高价值覆盖缺口

### 5.1 生产鉴权、审计与紧急清仓

| 发现 | 证据 | 漏检后果 | 建议反证 |
|---|---|---|---|
| 生产 router 装配测试只比较 handler 数量 | [`TestRoutePolicy_ProductionRouterMountsPolicy`][core-route-count] | 把 authz/capability middleware 换成同数量的 `c.Next()` 空壳仍绿 | 对完整 `buildRouter` 发 viewer 写请求、无能力令牌请求和第二态写请求，断言状态码及业务 handler 零调用 |
| 审计中间件只测 `isMutating` 布尔值 | [`TestAuditMiddleware_RecordsMutating`][core-audit-test] | 漏挂中间件、删除 `RecordAudit`、丢失身份/状态/body hash 均不红 | fake/真库 recorder 断言一次变更请求产生且只产生一条字段完整的审计记录 |
| Emergency flatten 未测 token、confirmation、reason 与成功副作用 | 现有主要测试 [`TestEmergencyFlatten_5xxBodyHasNoInternalError`][core-flatten-test] | 双重确认被删、空 token 被误接受、成功未调用 trader 都可能漏掉 | 错误/缺失 token 与 confirmation 必须拒绝且 trader 零调用；成功路径只调用一次并透传结果 |
| 执行订单列表名不副实 | [`TestExecutionHandler_ListOrders_EmptyAndNonEmpty`][core-order-list] 实际只测空列表 | 非空列表、GET 回读、成功撤单与缓存更新可能失效 | 建单后断言列表、GET 字段、撤单调用及状态变化 |

### 5.2 风控、费用与归因

| 发现 | 证据 | 漏检后果 |
|---|---|---|
| `CheckOrder` 权重测试的已有持仓均为 0 | [`TestCheckOrder_WeightReject`][core-risk-weight]、[`Allow`][core-risk-allow]；生产使用 [`held + notional`][core-risk-impl] | 删除 `held` 后现有用例可能仍绿；已有集中持仓继续加仓突破上限漏检 |
| HTTP 成交回执把缺失费用字段变成非 nil 的 0 | [`FillReceipts`][core-fill] 使用非指针 `broker.Fill` 并无条件设置 `Fee=&reported` | 缺键无法到达 live ledger 的 `Fee == nil` 拒绝分支；需先裁决“缺键”是否等于通道确认零费用 |
| Brinson 只要求两张基准 map 整体非空 | [`validatePortfolioSnapshot`][analytics-brinson-validate] 与 [`attribution.go`][analytics-brinson-calc] | 单个行业缺权重或收益时按 map 零值计算，产出看似完整的错误归因 |
| shuffle 测试只比较 Mean/StdDev | [`TestMonteCarloShuffleIsDeterministic`][analytics-shuffle] | 这两个统计量对排列不变；完全不洗牌也可能通过。应比较固定排列、种子向量或顺序相关指纹 |
| actual-vs-expected 的 `incomplete/unavailable` 仍可能得到 `consistent` | [`actualVsExpectedConclusion`][analytics-ave-conclusion] | 若顶层结论被单独用于晋级，可能把“有指标不可比/有未决项”读成整体一致；需先裁决 `consistent` 的语义 |

### 5.3 Memory、fake 与 PostgreSQL 的覆盖不对称

- **risk `PutBreaker` 无 PG 行为测试**：[`pgstore.go`][risk-breaker-pg] 包含独立的 `INSERT ... ON CONFLICT`、
  冲突回读和载荷比较；现有 breaker/HTTP 测试使用 Memory。测试中对 `circuit_orders` 的引用主要是 DDL/表清单。
  应补同键重放、不同载荷冲突、reason/NULL 与并发同键真库用例。
- **broker PG 只覆盖 AckStore 原语**：[`pg_test.go`][broker-pg] 未把 `PgStore` 接入完整 `PlaceOrder`、
  replay 和 HTTP 错误映射。应补“PG 落盘失败仍为 unknown”“拒单回执跨 store 实例恢复”“同 ID 不同载荷”组合测试。
- **orchestration 技能非 owner fencing 用例先把行写成 failed**：
  [`skilljobs_test.go`][orch-skill-fencing] 随后其他 worker 写入时命中的是终态检查，而不是租约/owner 检查。
  应在原 worker 仍持有有效租约及租约过期两种状态下分别验证非 owner 写入被拒。
- **data 证据 PG 测试不自建 `ingest.raw`**：[`pgPool`/`scratchSchema`][data-pg-pool] 只准备市场相关 schema；
  证据测试直接依赖固定 `ingest.raw`。在已由其他包或部署建表的开发库上可能通过，在干净库单独跑包时不可重复。
  应由测试自身应用 `IngestStatements` 或显式依赖统一测试 fixture。

### 5.4 跨仓契约与真实工具链

- **agent 的 core 契约守卫在单仓 CI 中 skip**：[`openapi_contract_test.go`][agent-openapi] 与
  [`schema_core_drift_test.go`][agent-schema-drift] 找不到 core 文件时跳过；
  [agent CI][agent-ci] 明确只 checkout 本仓，也未设置 `TELLURION_OPENAPI` / `TELLURION_CORE`。
  真实表达式对拍还依赖未启动的 `ANALYSIS_URL`。应改为使用已发布 contracts、强制提供 core schema 快照，
  或在独立的跨仓 CI 中运行，并把 skip 计为“未验证”而不是普通成功。
- **kit 真实 PG/Redis 测试带 `integration` tag，但 CI 不运行该 tag**：
  [`connect_integration_test.go`][kit-integration]；[kit CI][kit-ci] 只有普通 `go test` 与 `-race`。
  真实连接、SQL 迁移和驱动行为在 CI 中甚至不参与编译。
- **strategy 真 TinyGo 编译腿默认 skip，CI 未提供 `STRATEGY_TINYGO_IMAGE`**：
  [`real_test.go`][strategy-tinygo]。固定 golden WASM 不能证明每次真实编译产物都能被 core runtime 加载。
- **devkit 目标仓不存在时 skip，但 `go test` 退出 0**：
  [`provenance_test.go`][devkit-provenance] 等探针以 `inconclusive` 名义 skip。
  上层若只收集退出码，会把“无法判定”当成功；需要 runner 显式解析 skip 并形成独立三态结论。

---

## 6. 孤立门禁：函数有效不等于生产链已保护

以下 `Evaluate*` / `GateFor*` 只有定义和测试调用，未找到真实生产调用方。它们可以证明“给定输入后判断正确”，
但不能证明真实批次、晋升或发布流程会被拦截。

| 能力 | 证据 | 当前能证明 / 不能证明 |
|---|---|---|
| data 七项质量门 | [`EvaluateQuality`][data-quality]；ETL 主流程 [`Process`][data-etl] 未调用 | 能证明手工构造的 `QualityMetrics` 阈值判断；不能证明真实 ETL 会计算缺失率、异常率、延迟等并拒批 |
| data 两态一致性审计 | [`AuditConsistency`][data-consistency] 只有算法与测试调用 | 不能证明存在生产作业或 HTTP 入口执行审计 |
| strategy V2 晋升门 | [`EvaluateV2Gate`][strategy-v2-gate]；[`Promote`][strategy-promote] 未调用 | 不能证明真实晋升会因 V2 证据不足而拒绝 |
| broker TCA 发布闸 | [`GateForTCA`][broker-tca-gate] 只有定义与测试调用 | 不能证明真实 TCA 发布入口会消费 `Publishable` 并阻断 critical/warning |

**处理原则**：要么接入真实生产入口并补端到端反证；要么在报告、任务台账和验收材料中明确标为“未接线工具/目标能力”，
不得把这些测试作为“能力已生效”的关闭证据。

---

## 7. 已确认的弱测试与错误预期

这些不是“测试数量不足”，而是测试名称或覆盖范围大于实际断言。

| 位置 | 实际行为 | 建议 |
|---|---|---|
| [`TestWalkForwardEngine_computeAggregateMetrics_Empty`][weak-wfa] | 只调用空窗口聚合，不检查返回字段 | 断言零窗口保持零值/明确状态；更重要的是为非空窗口保留独立手算期望 |
| [`TestLogChannel_RespectsSeverity`][weak-log] | 注释说明只验证各 severity “不 panic”，使用 nop logger | 捕获日志输出并断言级别、消息与未知级别处理 |
| [`TestWebhookChannel_DropsWhenQueueFull`][weak-webhook] | 发送 100 条后不检查丢弃数、入队数、服务端接收数或是否阻塞 | 暴露可观察计数/使用阻塞通道与确定性同步，断言队列容量和丢弃行为 |
| [`TestIntegration_Mutator_Mutate_NoValidMutation`][weak-mutator] | `err == nil` 时只 `Logf`，成功和失败都通过 | 固定 seed 与输入，明确应成功还是应返回 `no valid mutation`；若允许多 seed，应枚举并分类断言 |
| [`TestClassify_TableIsSorted`][weak-sorted] | 排序副本后不比较原序列，只打印数量 | 若要求有序，使用 `sort.StringsAreSorted` 并比较；若不要求有序，改名为统计测试 |
| [`TestTools_WriteTool_TraderAllowed`][weak-rbac] 与 read 正例 | 只断言“不是 403”，400/404/500 也通过 | 断言 200、结构化结果与工具执行次数；“通过 RBAC”不等于“请求成功”，但测试目标应明确 |
| [`TestRollOver_NormalCase`][weak-rollover] | 将 `RollOver(50,100)` 期望为新昨日 100，直接丢弃旧 50 | 与 tracker 的“旧昨日仓 + 当日仓”口径对齐。该函数目前无生产调用方，不是已复现的现网 T+1 故障；若保留共享原语，应先统一语义并修正 oracle |
| [`GetFundamentalDataHistory` 测试][weak-history] | 唯一结果断言为 `len(history) >= 0`，恒成立 | 自灌不同日期记录，断言顺序、字段、区间与空结果 |
| kernel 真库 replay 断言 | 只按当前时间宽窗口和 topic 匹配，未限定本次 `run_id`/publisher | 使用唯一 payload、实例 ID 或精确时间窗，避免共享库其他进程的同 topic 行满足断言 |
| 部分 repoguard 文本守卫 | 使用 `strings.Contains` 接受变量名、注释或日志文本 | 用 AST/注册集合双向比较，防止删真实注册但保留文本 |

---

## 8. 需要产品或领域裁决的事项

以下不直接写成“实现缺陷”，因为其正确语义取决于设计承诺：

1. **同批 ETL 同键异内容是否允许 first-wins**。
   [`DeduplicateWithCount`][data-dedupe] 无条件保留首条；[ETL 测试][data-etl-test] 使用同键 `close=10/11`，
   只断言去重数量，不检查保留值或冲突。若遵循“同键异内容 fail-loud + 整批回滚”，应在去重前检测内容冲突；
   若明确允许 first-wins，应把该选择、保留顺序与审计计数写成正式契约。
2. **成交回执缺费用字段的语义**。缺键究竟表示“通道确认费用为 0”还是“费用未知”，需要 broker/core 跨仓契约统一。
   在裁决前，不应让 HTTP 适配层绕过账本已有的未知费用拒绝分支。
3. **actual-vs-expected 的 `consistent` 是否允许 incomplete/unavailable**。
   若它只表示“已量化项未超差”，应明确禁止该结论单独用于晋级；若表示窗口整体一致，则应输出 `inconclusive`。
4. **同 payload、不同 citation 坐标的 evidence 幂等语义**。
   当前证据冲突后的比较集中在 payload；是否允许同内容拥有不同 source/dataset/key/as_of，以及重复请求应回显哪条记录，
   需要明确并补 HTTP 响应与 GET 回读一致性测试。
5. **`pkg/api` 版本/弃用中间件是否仍是产品承诺**。本仓内只看到独立样例 router 测试，未找到生产挂载点。
   若 `/api/v1` 仍对外承诺，应在真实 analysis router 装配并补行为测试；若已退役，应删除或明确标为未使用资产。

---

## 9. 做得好的部分

审查也确认了一批可作为测试范本的实现：

- **orchestration 主队列**：Memory 与 PG 共享 `qtest` 语义套件，覆盖幂等重放、租约 fencing、并发领取、
  SKIP LOCKED、队列上限与过期 owner 写入拒绝，而不是分别维护两套强弱不同的期望。
- **broker 下单与 ack**：同 ID 不同载荷、未知回执、禁止重发、拒单重放与并发同 ID 等场景有较明确的行为断言。
- **contracts**：严格解码、未知字段、尾部内容、nil 数组、canonical hash 与固定 golden 向量整体较扎实。
- **core 风控诚实性**：`not_evaluated`、未知状态不得送单、broker 零调用等链路有较强测试；
  问题主要在已有持仓增量权重、HTTP 费用缺键和生产装配，而非整个风控测试为空。
- **data 直读 PIT 与 NULL 语义**：1d/1m 的 `DroppedUnknown` fail-loud、Turnover NULL 往返和参考数据幂等有具体反例；
  15m 聚合是需要补齐的旁路。
- **core 结构护栏**：存储迁移入口隔离、msgbus 先记录后分发、公开路径双向名单等设计包含反空转或反向破坏思路。
  这些优点应保留，不应因少数弱测试否定全部测试资产。

---

## 10. 建议施工顺序与验收

### 第一批：先消除数据安全风险与当前红灯

1. 为 core DB helper 增加一次性库/schema 强制约束与最小范围清理；
2. 在当前 HEAD 重跑 `TestNewestMigrationIsLast`，确认 `95ad4e1` 已闭合；
3. 对所有后端仓的无 WHERE 清表语句做一次专项扫描，不只处理本报告列出的三个 helper。

**验收**：开发库 DSN 被明确拒绝；隔离库 sentinel 不被误删；迁移守卫绿且 085 只追加在末尾。

### 第二批：修复会直接产生错误研究结论的伪 oracle

1. golden 使用真实 actual metrics；
2. dualrun 增加费用 mismatch 与重复同键计数；
3. 15m 聚合保留输入 PIT fail-closed；
4. 修正 settlement 的错误预期前先统一 T+1 语义。

**验收**：每项先增加一个“当前实现应当变红”的真实反证，再修实现或错误 oracle；不得只删断言求绿。

### 第三批：恢复跨仓链路可信度

1. orchestration 技能使用真实 core 请求/响应契约，处理 202 `job_id` 与长回测；
2. agent 跨仓 OpenAPI/schema/DSL 守卫进入可执行的跨仓 CI，skip 不再被记成通过；
3. risk breaker、broker order recovery、orchestration skill fencing 补 PG 与真实 owner 状态组合；
4. kit integration tag 与 strategy 真 TinyGo 腿进入 CI 或明确的 nightly 证据。

**验收**：跨仓测试必须经过真实 HTTP 判别、响应解析和 PostgreSQL 实现，不再只验证 mock 自造的请求形状。

### 第四批：资金操作面与发布证据

1. 完整生产 router 的鉴权/能力/第二态写门行为测试；
2. emergency flatten 与审计落库；
3. require-stack e2e 关键 skip 一律 fail-loud，并核验服务端构建版本；
4. 订单创建、列表、GET、撤单的写后读回。

**验收**：每个高风险端点至少覆盖未认证、无权限、非法输入、依赖失败、成功副作用五种路径中的适用项；
发布脚本能够区分“通过”“失败”“未验证”。

### 第五批：清理弱测试与未通电门禁

1. 处理 §7 的无行为断言测试和恒真/无比较测试；
2. 对质量门、V2 门、TCA 门和一致性审计选择“接线”或“明确标为未接线”；
3. 将 Brinson 单行业缺键、Monte Carlo 洗牌顺序等数值边界补成独立手算/固定向量。

---

## 11. 证据等级与未验证范围

### 11.1 本报告使用的证据标签

| 标签 | 含义 |
|---|---|
| **实测** | 本轮直接读取并执行普通 `go test`，或从 CI/文件内容直接确认 |
| **代码已证实** | 测试、实现、调用点或 CI 配置可直接支持结论；未做破坏性运行 |
| **控制流推断** | 由代码路径推导的错误场景，已给出最小反证，但尚未用专门夹具动态复现 |
| **需裁决** | 是否构成缺陷取决于产品/领域语义，不能仅凭测试有效性判定 |

### 11.2 明确未做的验证

- 未运行 PostgreSQL/Redis/TimescaleDB 真库腿，未执行迁移或并发竞争实验；
- 未运行 `-race`、integration build tag、Docker/TinyGo、真实券商、真实 LLM、真实 Tushare/东财/Yahoo；
- 未启动跨仓服务栈，未执行真实 core↔orchestration、core↔broker 或浏览器 E2E；
- 未在共享工作树执行“改坏实现再还原”的 mutation。曾尝试使用临时 `-overlay` 做反证，
  但当前 Windows/Go 环境中异常耗时，已终止，未将其结果作为证据；
- 未逐行读完全部测试代码，采用的是全量盘点、定向精读、调用点核对与高风险模式扫描；
  未列出的模块仍可能存在同类问题；
- 未核验 GitHub Actions 历史运行记录，CI 结论只基于当前 workflow 文件；
- 报告不代表对当前所有 HEAD 的完整复验，尤其 core `b5fac68`、`95ad4e1` 与 agent `57e41cf` 的新改动需另审。
- **2026-12-12 复核**已按当前 HEAD 逐条重核代码事实（见 [§0](#0-订正记录2026-12-12)）；
  该轮复核同样**未**重跑全量套件、未接真库、未做 mutation，具体边界见 [§0.5](#05-本次复核未做的验证)。

---

## 12. 代码与 CI 证据索引

以下链接固定到 §2.1 的审查基线 commit。

### 仓库基线

- [tellurion `e2805ef`][base-core]
- [tellurion-agent `ccefc09`][base-agent]
- [tellurion-data `f2498a9`][base-data]
- [tellurion-strategy `ee53aea`][base-strategy]
- [tellurion-risk `3823683`][base-risk]
- [tellurion-analytics `0237f13`][base-analytics]
- [tellurion-orchestration `50a2767`][base-orchestration]
- [tellurion-broker `155f3cd`][base-broker]
- [tellurion-contracts `d63dadd`][base-contracts]
- [tellurion-kit `0cdc7bc`][base-kit]
- [tellurion-devkit `961d590`][base-devkit]

[base-core]: https://github.com/ruoxizhnya/tellurion/tree/e2805ef
[base-agent]: https://github.com/ruoxizhnya/tellurion-agent/tree/ccefc09
[base-data]: https://github.com/ruoxizhnya/tellurion-data/tree/f2498a9
[base-strategy]: https://github.com/ruoxizhnya/tellurion-strategy/tree/ee53aea
[base-risk]: https://github.com/ruoxizhnya/tellurion-risk/tree/3823683
[base-analytics]: https://github.com/ruoxizhnya/tellurion-analytics/tree/0237f13
[base-orchestration]: https://github.com/ruoxizhnya/tellurion-orchestration/tree/50a2767
[base-broker]: https://github.com/ruoxizhnya/tellurion-broker/tree/155f3cd
[base-contracts]: https://github.com/ruoxizhnya/tellurion-contracts/tree/d63dadd
[base-kit]: https://github.com/ruoxizhnya/tellurion-kit/tree/0cdc7bc
[base-devkit]: https://github.com/ruoxizhnya/tellurion-devkit/tree/961d590

[core-migration-test]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/storage/paper_equity_ddl_test.go#L61-L70
[core-factor-reg]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/storage/factor_registration_test.go#L28-L39
[core-factor-def]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/storage/factor_definition_test.go#L26-L36
[core-users]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/auth/bootstrap_test.go#L62-L74
[core-dbenv]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/testenv/dbenv.go#L28-L34
[core-golden]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/backtest/invariants_test.go#L402-L508
[core-golden-fixture]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/testdata/momentum-5stock-1yr.json#L28-L33
[core-dualrun-diff]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/dualrun/diff.go#L112-L174
[core-dualrun-gate]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/dualrun/gate.go#L150-L188
[core-dualrun-test]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/dualrun/gate_test.go#L161-L180
[core-dualrun-orphan]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/dualrun/wrreplay_test.go#L228-L248
[core-request-mode]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/analysis/backtest_request_mode.go#L82-L95
[core-async-response]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/analysis/handlers_backtest.go#L351-L367
[core-run-budget]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/analysis/handlers_backtest.go#L42-L44
[core-e2e-main]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/e2e/tests/integration_test.go#L51-L68
[core-e2e-auth]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/e2e/tests/integration_test.go#L99-L108
[core-e2e-seed]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/e2e/tests/integration_test.go#L414-L443
[core-e2e-manual]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/e2e/v2/manual_order_chain_e2e_test.go#L339-L397
[core-e2e-make]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/Makefile#L129-L143
[core-route-count]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/analysis/route_policy_rev17_test.go#L372-L387
[core-audit-test]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/auth/middleware_test.go#L394-L403
[core-flatten-test]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/analysis/handlers_rev23_test.go#L80-L99
[core-order-list]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/cmd/analysis/handlers_risk_execution_test.go#L350-L367
[core-risk-weight]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/risk/checkorder_test.go#L117-L130
[core-risk-allow]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/risk/checkorder_test.go#L182-L193
[core-risk-impl]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/risk/checkorder.go#L317-L324
[core-fill]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/brokerhttp/fills.go#L42-L57
[weak-wfa]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/backtest/walkforward/walkforward_test.go#L121-L125
[weak-log]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/alert/manager_test.go#L249-L267
[weak-webhook]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/alert/manager_test.go#L269-L290
[weak-rollover]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/settlement/settlement_test.go#L33-L40
[weak-history]: https://github.com/ruoxizhnya/tellurion/blob/e2805ef/pkg/storage/postgres_test.go#L128-L139

[data-aggregator]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/serving/aggregator.go#L136-L176
[data-aggregate]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/normalize/aggregate.go#L123-L147
[data-pit]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/normalize/pit.go#L42-L63
[data-quality]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/ingest/gate.go#L267-L294
[data-etl]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/ingest/etl.go#L130-L155
[data-consistency]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/evidence/consistency.go
[data-dedupe]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/ingest/dedupe.go#L16-L31
[data-etl-test]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/ingest/etl_test.go#L102-L134
[data-pg-pool]: https://github.com/ruoxizhnya/tellurion-data/blob/f2498a9/internal/store/write_pg_test.go#L25-L63

[orch-skill-fixture]: https://github.com/ruoxizhnya/tellurion-orchestration/blob/50a2767/internal/httpapi/skills_test.go#L31-L37
[orch-parse]: https://github.com/ruoxizhnya/tellurion-orchestration/blob/50a2767/internal/coreskill/client.go#L206-L237
[orch-timeout]: https://github.com/ruoxizhnya/tellurion-orchestration/blob/50a2767/internal/coreskill/client.go#L26-L29
[orch-skill-fencing]: https://github.com/ruoxizhnya/tellurion-orchestration/blob/50a2767/internal/pgstore/skilljobs_test.go#L142-L167

[analytics-brinson-validate]: https://github.com/ruoxizhnya/tellurion-analytics/blob/0237f13/internal/analysis/upstream_contract.go#L36-L54
[analytics-brinson-calc]: https://github.com/ruoxizhnya/tellurion-analytics/blob/0237f13/internal/analysis/attribution.go#L102-L122
[analytics-shuffle]: https://github.com/ruoxizhnya/tellurion-analytics/blob/0237f13/internal/analysis/montecarlo_test.go#L42-L54
[analytics-ave-conclusion]: https://github.com/ruoxizhnya/tellurion-analytics/blob/0237f13/internal/analysis/actual_vs_expected_report.go#L495-L511

[risk-breaker-pg]: https://github.com/ruoxizhnya/tellurion-risk/blob/3823683/internal/pgstore/pgstore.go#L592-L640
[broker-pg]: https://github.com/ruoxizhnya/tellurion-broker/blob/155f3cd/internal/ackstore/pg_test.go#L18-L38
[broker-tca-gate]: https://github.com/ruoxizhnya/tellurion-broker/blob/155f3cd/internal/reconcile/gate.go#L77-L105
[strategy-v2-gate]: https://github.com/ruoxizhnya/tellurion-strategy/blob/ee53aea/internal/asset/v2_gate.go#L58-L80
[strategy-promote]: https://github.com/ruoxizhnya/tellurion-strategy/blob/ee53aea/internal/asset/service.go#L508-L564
[strategy-tinygo]: https://github.com/ruoxizhnya/tellurion-strategy/blob/ee53aea/internal/compile/real_test.go#L84-L95
[agent-openapi]: https://github.com/ruoxizhnya/tellurion-agent/blob/ccefc09/pkg/ai/client/openapi_contract_test.go#L52-L76
[agent-schema-drift]: https://github.com/ruoxizhnya/tellurion-agent/blob/ccefc09/pkg/aistore/schema_core_drift_test.go#L73-L93
[agent-ci]: https://github.com/ruoxizhnya/tellurion-agent/blob/ccefc09/.github/workflows/ci.yml#L11-L39
[weak-mutator]: https://github.com/ruoxizhnya/tellurion-agent/blob/ccefc09/pkg/ai/gene_pool/integration_test.go#L863-L875
[weak-sorted]: https://github.com/ruoxizhnya/tellurion-agent/blob/ccefc09/pkg/ai/tools/sideeffect_test.go#L98-L109
[weak-rbac]: https://github.com/ruoxizhnya/tellurion-agent/blob/ccefc09/cmd/ai/handlers_rbac_tools_test.go#L102-L123
[kit-integration]: https://github.com/ruoxizhnya/tellurion-kit/blob/0cdc7bc/db/connect_integration_test.go#L1-L50
[kit-ci]: https://github.com/ruoxizhnya/tellurion-kit/blob/0cdc7bc/.github/workflows/ci.yml#L60-L76
[devkit-provenance]: https://github.com/ruoxizhnya/tellurion-devkit/blob/961d590/probes/provenance_test.go#L18-L22
