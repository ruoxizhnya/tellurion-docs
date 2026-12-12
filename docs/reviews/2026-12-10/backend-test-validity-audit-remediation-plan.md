---
status: active
last-verified: 2026-12-12
verified-by: 2026-12-12 按当前 HEAD 逐条复核审计 P0-1~P0-6、§5~§8 的代码事实（行号以此日为准）；同日 17 单（A1/A2 · B1–B4 · C1–C4 · D1–D5 · E1–E3）全部收口，§3 状态指针已回填「单号 + 仓」，逐单证据见 core `docs/archive/tasks-archive-2026-12.md` §三十；本文件为规划文档，不是施工台账
---

# 后端测试有效性审计 · 修复计划

> 依据：[backend-test-validity-audit.md](backend-test-validity-audit.md)（2026-12-10，含 2026-12-12 订正记录 [§0](backend-test-validity-audit.md#0-订正记录2026-12-12)）
> 性质：**规划文档，不是施工台账**。本文件**不落任何仓的 `docs/TASKS.md` 单号**——按 [本仓 AGENTS.md §4/§6](../../../AGENTS.md)，
> 跨仓施工单唯一台账是 [core `docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md)。
> 批准后由主任按仓立单；本文只回填「状态指针」，不复制单号正文，避免两份真相。
> 现状事实全部经 2026-12-12 按**当前 HEAD** 复核（8 个仓已比审计基线前进，见审计 §0.1）。
> 本文的工作单编号（`A1`…`E3`）是**计划内序号，尚未登记**，不得当作已立单引用。

## 修复时怎么用这份文档

1. **先过裁决**：§5 的八条不裁，`B4` / `D5` / `E2` / `E3` 做不完整（`D1` 卡 `B4` 之外的写面，`E2` 四条各自独立）。
2. **按序取单**：§4 给了依赖图；**可立即并行开工**的是 `A1` / `A2` / `B1` / `B2` / `B3` / `C3`。
3. **开工前核对现状**：§2 每条都带 `blob/main` 链接。**行号锚点会随修复漂移**——以链接打开后的实际代码为准，
   §2 只证明「2026-12-12 时是这样」。
4. **每单先写红测试**：§3 每单都列了「最小反证」。**先让当前实现变红，再修实现或修 oracle**；
   不得只删断言求绿（审计 §10 第二批验收原文）。
5. **验收留证**：按 §3.0 的三件套（命令 + 真实退出码 + 留存件）留证据；管道截断后的输出不算结论。
6. **立单与回填**：在 core `docs/TASKS.md` 立单后，回到本文把该单的**状态指针**（单号 + 仓）补进 §3 对应小节。

---

## 1. Summary

把审计的 P0 与 §5~§8 拆成 **5 条轨道、17 个工作单**：

| 轨道 | 单 | 一句话 |
|---|---|---|
| **A 清场与数据安全** | A1 / A2 | 测试 DSN 强制一次性库；清理只删本测试数据；全仓静态守卫 |
| **B 伪 oracle** | B1 / B2 / B3 / B4 | golden 真断言；dualrun 费用与重复同键；15m 聚合 PIT；RollOver 语义 |
| **C 跨仓链路** | C1 / C2 / C3 / C4 | 技能真实 core 契约；跨仓守卫进 CI；PG 行为测试；真工具链腿 |
| **D 资金面与发布证据** | D1 / D2 / D3 / D4 / D5 | 生产 router 行为；紧急清仓；审计落库；订单写后读回；e2e fail-loud |
| **E 弱测试与未通电门禁** | E1 / E2 / E3 | §7 逐条修；四条孤立门禁接线或标注；数值边界 |

**先做这四条**（低风险、高收益、不需裁决即可落地）：

1. **A2**：给 11 仓加一条「测试里不许出现无 WHERE 的 `DELETE`/`TRUNCATE`/`DROP TABLE`/`DISABLE TRIGGER`」的
   repoguard 静态腿。它是纯静态检查、零行为改动，却能一次性把审计 P0-1 的**全部**清场点（含审计漏掉的
   `champion.v1_freeze_log`、`run.parent_jobs` 等）钉在门禁上。
2. **B2**：dualrun 的费用 mismatch 与重复同键计数。它是**唯一**会让「佣金/印花税漂移仍判 matched」的缺陷，
   且现有测试全绿，改动面局限在 `cmd/dualrun`。
3. **B3**：data 15m 聚合的输入 PIT fail-closed。这是**唯一**会让历史回填数据绕开 PIT 闸门的旁路，
   但必须保住「先聚合后过滤」的半桶纪律（见 §2.3）。
4. **C3**：risk `PutBreaker` / broker 订单恢复 / orchestration 租约两态 / data `ingest.raw` 自建。
   四条都是「Memory 绿、PG 未验」，补的是真库行为而不是新功能。

**必须先裁的设计问题**：`B4` 的 T+1 语义、`D5` 的服务端构建版本核验形态、`E2` 四条门禁各自的接线/标注、
`E3` 的 `consistent` 语义。汇总见 §5。

---

## 2. 开工基线（已核实的现状事实）

### 2.0 验收纪律（所有单共用）

- 判定只认**该工具自己的退出码**：`cmd > file 2>&1; echo "EXIT=$?"`，不要用 `| tail` 之类截断。
- `-run` 正则没匹配上时 go 照样 `EXIT=0` + `[no tests to run]`：先 `grep '^func Test'` 拿真实测试名再跑。
- 报告里写退出码，不只写「passed N」；`no tests` / 空结果**不是通过**，是采集失败。
- 每单的「最小反证」必须**先红**：在修复前把反证测试写进去并跑出非零退出码，留存件记下红的原因。

### 2.1 A 轨：清场与数据安全

| 仓 | 事实 | 位置 |
|---|---|---|
| core | 因子登记测试前后无 WHERE 清空两张表 | [factor_registration_test.go:29-30](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/factor_registration_test.go#L29-L30)、[:37](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/factor_registration_test.go#L37) |
| core | 因子定义测试前后无 WHERE 清空整表 | [factor_definition_test.go:31](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/factor_definition_test.go#L31)、[:34](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/factor_definition_test.go#L34) |
| core | `requireEmptyUsers` 先查非空即 skip，cleanup 仍无 WHERE 删 `users`；检查与删除不同事务 | [bootstrap_test.go:62-74](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/auth/bootstrap_test.go#L62-L74) |
| core | 同一 `DELETE FROM users` 在用例体内还有一处 | [bootstrap_test.go:147](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/auth/bootstrap_test.go#L147) |
| core | analysis 侧有同款 helper | [auth_public_paths_test.go:256-270](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/analysis/auth_public_paths_test.go#L256-L270) |
| core | 冻结链日志被 `DISABLE TRIGGER USER` + 无 WHERE 清空（审计漏项） | [freeze_pg_test.go:38-44](https://github.com/ruoxizhnya/tellurion/blob/main/internal/champion/freeze_pg_test.go#L38-L44)、[:100](https://github.com/ruoxizhnya/tellurion/blob/main/internal/champion/freeze_pg_test.go#L100) |
| core | 编排队列两张表被 `TRUNCATE ... CASCADE`（审计漏项；注释自称独占测试库但无强制） | [wire_e2e_test.go:39-52](https://github.com/ruoxizhnya/tellurion/blob/main/internal/orchestrationworker/wire_e2e_test.go#L39-L52) |
| core | `truncateAll` 对四张业务表做 `TRUNCATE ... RESTART IDENTITY CASCADE`（integration tag + Docker） | [integration_test.go:205-220](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/integration_test.go#L205-L220) |
| core | 迁移守卫用例里有 `DROP TABLE` | [migrate_guard_integration_test.go:32](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/migrate_guard_integration_test.go#L32)、[:202](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/migrate_guard_integration_test.go#L202) |
| core | DSN helper 只读 `TEST_DATABASE_DSN`，不校验一次性库名/schema/`_test` 后缀；但**已有**跳过登记与包末汇总 | [dbenv.go](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/testenv/dbenv.go) |

### 2.2 B 轨：伪 oracle

| 仓 | 事实 | 位置 |
|---|---|---|
| core | golden 断言是 `InDelta(exp.TotalReturn, 0.18, 0.15)`，fixture 期望值本身就是 `0.18` | [invariants_test.go:506](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/invariants_test.go#L506)、[momentum-5stock-1yr.json:28-33](https://github.com/ruoxizhnya/tellurion/blob/main/testdata/momentum-5stock-1yr.json#L28-L33) |
| core | 该用例**没有权益曲线**：`RecordDailyValue` 只在最后一天调用一次；信号回放分支丢弃全部 `ExecuteTrade` 错误 | [invariants_test.go:402-509](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/invariants_test.go#L402-L509) |
| core | `reconcileTrades` 只产出 `matched` / `go_only` / `nt_only`，**没有任何分支产出 `mismatch`**；费用只进 `Detail` 字符串 | [diff.go:112-174](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/dualrun/diff.go#L112-L174) |
| core | 同键重复按 Go 侧全部条数计入 `MatchedTrades`；NT 侧多出的同键重复被**整条丢弃**（审计漏项） | [diff.go:139-168](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/dualrun/diff.go#L139-L168) |
| core | 门禁消费 `Kind=="mismatch"`，生产侧唯一产出者是测试手工构造 | [gate.go:153](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/dualrun/gate.go#L153)、[gate_test.go:168](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/dualrun/gate_test.go#L168) |
| core | fills 腿两侧共用 `MatchedTrades` | [gate.go:167-168](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/dualrun/gate.go#L167-L168) |
| core | `RollOver(50,100)` 期望新昨日 100、旧 50 直接丢弃；该函数**无生产调用方** | [settlement_test.go:33-40](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/settlement/settlement_test.go#L33-L40)、[settlement.go:36](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/settlement/settlement.go#L36) |

### 2.3 C 轨：跨仓链路

| 仓 | 事实 | 位置 |
|---|---|---|
| data | 15m 路径走 `ReadBars`（无 PIT），随后 `Aggregate`；1d/1m 走 `ReadBarsAsOf` 且 `DroppedUnknown>0` 报错 | [aggregator.go:143-176](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/serving/aggregator.go#L143-L176) |
| data | `Aggregate` 不看输入 `VisibleAt`，按 bucket 结束时间重新赋可见时刻 | [aggregate.go:123-147](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/normalize/aggregate.go#L123-L147) |
| data | `ReadBars` 对 NULL `visible_at` **不做过滤**，零值原样带回 | [bars.go:33-46](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/store/bars.go#L33-L46) |
| data | 「先聚合后过滤」是**明示设计**（半桶不得提前放行），有测试钉住 | [bars.go:56-57](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/store/bars.go#L56-L57)、[aggregator_test.go:398](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/serving/aggregator_test.go#L398) |
| data | 证据 PG 测试只建市场相关临时 schema，不自建 `ingest.raw` | [write_pg_test.go:25-63](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/store/write_pg_test.go#L25-L63) |
| orchestration | 技能夹具是 `{"strategy_id":"s-1","start_date":"2026-01-01"}`，原样拼进 core 请求体 | [skills_test.go:30-37](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/internal/httpapi/skills_test.go#L30-L37)、[client.go:245-267](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/internal/coreskill/client.go#L245-L267) |
| core | 异步形状必须 `strategy_id` + `universe` 两件套，缺 `universe` 直接 400 | [backtest_request_mode.go:82-95](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/analysis/backtest_request_mode.go#L82-L95) |
| core | 异步入口返回 202 + `job_id`（不是 `id`） | [handlers_backtest.go:351-367](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/analysis/handlers_backtest.go#L351-L367) |
| orchestration | `parseOutcome` 只认 `id`，无 `id` 判 `core_response_invalid`（不可重试） | [client.go:206-237](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/internal/coreskill/client.go#L206-L237) |
| orchestration | `DefaultTimeout = 30s`，生产装配**未覆盖** | [client.go:27-28](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/internal/coreskill/client.go#L27-L28)、[main.go:573](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/cmd/orchestrationservice/main.go#L573) |
| orchestration | 非 owner 写回用例命中的是终态检查；注释写 `ErrLeaseLost` 而断言是 `ErrInvalidTransition` | [skilljobs_test.go:143-167](https://github.com/ruoxizhnya/tellurion-orchestration/blob/main/internal/pgstore/skilljobs_test.go#L143-L167) |
| risk | `PutBreaker` 的 PG 实现含 `ON CONFLICT` + 冲突回读 + 载荷比较；**全仓无任何测试引用它** | [pgstore.go:592-640](https://github.com/ruoxizhnya/tellurion-risk/blob/main/internal/pgstore/pgstore.go#L592-L640) |
| broker | `xtp_test` 用内存 `durableStore` 冒充持久实现 | [xtp_test.go:11](https://github.com/ruoxizhnya/tellurion-broker/blob/main/internal/gateway/xtp_test.go#L11) |
| agent | 两个跨仓守卫找不到 core 文件即 skip；CI 不 checkout core、不设 `TELLURION_OPENAPI` / `TELLURION_CORE` | [openapi_contract_test.go:52-76](https://github.com/ruoxizhnya/tellurion-agent/blob/main/pkg/ai/client/openapi_contract_test.go#L52-L76)、[schema_core_drift_test.go:73-93](https://github.com/ruoxizhnya/tellurion-agent/blob/main/pkg/aistore/schema_core_drift_test.go#L73-L93) |
| agent | `schema_core_drift_test.go` 的注释仍称「CI 会 checkout core」，与当前 CI 相反 | [schema_core_drift_test.go:17](https://github.com/ruoxizhnya/tellurion-agent/blob/main/pkg/aistore/schema_core_drift_test.go#L17) |
| agent | 另有两条对拍腿依赖未启动的 `ANALYSIS_URL` | [mutation_registry_test.go:28](https://github.com/ruoxizhnya/tellurion-agent/blob/main/pkg/ai/gene_pool/mutation_registry_test.go#L28)、[explore_index_universe_integration_test.go:30](https://github.com/ruoxizhnya/tellurion-agent/blob/main/cmd/ai/explore_index_universe_integration_test.go#L30) |
| kit | 真 PG/Redis 测试带 `integration` tag，CI 只跑普通 `go test` 与 `-race` | [connect_integration_test.go](https://github.com/ruoxizhnya/tellurion-kit/blob/main/db/connect_integration_test.go)、[ci.yml:60-76](https://github.com/ruoxizhnya/tellurion-kit/blob/main/.github/workflows/ci.yml#L60-L76) |
| strategy | 真 TinyGo 编译腿默认 skip；CI 未提供 `STRATEGY_TINYGO_IMAGE` | [real_test.go:81-95](https://github.com/ruoxizhnya/tellurion-strategy/blob/main/internal/compile/real_test.go#L81-L95) |
| devkit | 目标仓缺失时以 `inconclusive` 名义 skip，`go test` 退出 0 | [provenance_test.go:18-22](https://github.com/ruoxizhnya/tellurion-devkit/blob/main/probes/provenance_test.go#L18-L22) |

### 2.4 D 轨：资金面与发布证据

| 仓 | 事实 | 位置 |
|---|---|---|
| core | 生产 router 装配测试只比 handler 数量（**有记录的原因**：`AuditMiddleware` 在 auth pool 为 nil 时 panic，发请求需真库） | [route_policy_rev17_test.go:372-388](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/analysis/route_policy_rev17_test.go#L372-L388) |
| core | 审计中间件测试只测 `isMutating` 布尔值 | [middleware_test.go:394-403](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/auth/middleware_test.go#L394-L403) |
| core | emergency flatten 只测 5xx 响应体不泄漏内部错误 | [handlers_rev23_test.go:80-99](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/analysis/handlers_rev23_test.go#L80-L99) |
| core | 订单列表用例名含 `NonEmpty`，实际只测空列表 | [handlers_risk_execution_test.go:350-367](https://github.com/ruoxizhnya/tellurion/blob/main/cmd/analysis/handlers_risk_execution_test.go#L350-L367) |
| core | `E2E_FORCE_SKIP` 在 require-stack 判断之前 `os.Exit(0)`，两者同时出现无冲突检测 | [integration_test.go:84-88](https://github.com/ruoxizhnya/tellurion/blob/main/e2e/tests/integration_test.go#L84-L88) |
| core | 不设 `E2E_REQUIRE_STACK=1` 时整套 0 条用例退出 0（2026-12-09 opt-in） | [integration_test.go:103-107](https://github.com/ruoxizhnya/tellurion/blob/main/e2e/tests/integration_test.go#L103-L107) |
| core | 缺栈 + require-stack 已 `os.Exit(1)`（2026-12-01 收紧） | [integration_test.go:110-126](https://github.com/ruoxizhnya/tellurion/blob/main/e2e/tests/integration_test.go#L110-L126) |
| core | 鉴权形态分支：带 `E2E_SERVICE_TOKEN` 已 fail-loud；**不带 token 仍 `os.Exit(0)` 且不读 require-stack** | [integration_test.go:138-156](https://github.com/ruoxizhnya/tellurion/blob/main/e2e/tests/integration_test.go#L138-L156) |
| core | `seedReferencePrice` 三处 skip 不看 require-stack | [integration_test.go:462-491](https://github.com/ruoxizhnya/tellurion/blob/main/e2e/tests/integration_test.go#L462-L491) |
| core | 手工单链在 401/403/503 时 skip（即使 require-stack=1）；只有「响应无 `risk_chain`」分支 fail | [manual_order_chain_e2e_test.go:341-397](https://github.com/ruoxizhnya/tellurion/blob/main/e2e/v2/manual_order_chain_e2e_test.go#L341-L397) |
| core | e2e 代码中无 build commit / 镜像 revision / engine version 核验；`make e2e` 只重置锚点后跑测试 | [Makefile:129-144](https://github.com/ruoxizhnya/tellurion/blob/main/Makefile#L129-L144) |
| core | HTTP 成交回执无条件 `Fee=&reported`，缺键被写成非 nil 的 0 | [fills.go:42-60](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/brokerhttp/fills.go#L42-L60) |
| core | 账本侧的未知费用拒绝分支因此不可达 | [live_ledger.go:414](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/trading/live_ledger.go#L414) |

### 2.5 E 轨：弱测试与未通电门禁

| 仓 | 事实 | 位置 |
|---|---|---|
| core | 空窗口聚合用例无任何断言 | [walkforward_test.go:121-125](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/walkforward/walkforward_test.go#L121-L125) |
| core | 日志级别用例只验「不 panic」（nop logger） | [manager_test.go:258-267](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/alert/manager_test.go#L258-L267) |
| core | webhook 满队列用例发 100 条后不检查丢弃/入队/接收/阻塞 | [manager_test.go:269-290](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/alert/manager_test.go#L269-L290) |
| core | 基本面历史用例唯一断言是 `len(history) >= 0` | [postgres_test.go:128-139](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/postgres_test.go#L128-L139) |
| core | 权重裁决的买单用例持仓全为 0；唯一带 `PositionValue` 的是平仓路径 | [checkorder_test.go:117-130](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/checkorder_test.go#L117-L130)、[:259-275](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/risk/checkorder_test.go#L259-L275) |
| agent | 变异器用例 `err == nil` 只 `Logf` | [integration_test.go:862-875](https://github.com/ruoxizhnya/tellurion-agent/blob/main/pkg/ai/gene_pool/integration_test.go#L862-L875) |
| agent | 排序用例排序副本后不比较原序列 | [sideeffect_test.go:98-109](https://github.com/ruoxizhnya/tellurion-agent/blob/main/pkg/ai/tools/sideeffect_test.go#L98-L109) |
| agent | RBAC 正例只断言「不是 403」 | [handlers_rbac_tools_test.go:102-113](https://github.com/ruoxizhnya/tellurion-agent/blob/main/cmd/ai/handlers_rbac_tools_test.go#L102-L113) |
| data | 质量门 `EvaluateQuality` 无非测试调用点 | [gate.go:267-294](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/ingest/gate.go#L267-L294) |
| data | 两态一致性 `AuditConsistency` 无非测试调用点 | [consistency.go:121-126](https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/evidence/consistency.go#L121-L126) |
| strategy | V2 晋升门 `EvaluateV2Gate` 无非测试调用点 | [v2_gate.go:58-80](https://github.com/ruoxizhnya/tellurion-strategy/blob/main/internal/asset/v2_gate.go#L58-L80) |
| broker | TCA 发布闸 `GateForTCA` 无非测试调用点 | [gate.go:77-105](https://github.com/ruoxizhnya/tellurion-broker/blob/main/internal/reconcile/gate.go#L77-L105) |
| analytics | Brinson 只校验两张基准 map 整体非空（注释却自称 fail-closed） | [upstream_contract.go:36-54](https://github.com/ruoxizhnya/tellurion-analytics/blob/main/internal/analysis/upstream_contract.go#L36-L54)、[attribution.go:102-122](https://github.com/ruoxizhnya/tellurion-analytics/blob/main/internal/analysis/attribution.go#L102-L122) |
| analytics | 洗牌确定性用例只比 Mean/StdDev（对排列不变） | [montecarlo_test.go:42-54](https://github.com/ruoxizhnya/tellurion-analytics/blob/main/internal/analysis/montecarlo_test.go#L42-L54) |
| analytics | `actualVsExpectedConclusion` 只特判 `unavailable`；`incomplete` 落入 `consistent` | [actual_vs_expected_report.go:495-511](https://github.com/ruoxizhnya/tellurion-analytics/blob/main/internal/analysis/actual_vs_expected_report.go#L495-L511) |

---

## 3. 工作单

> 每单四件套：**目标** / **落点** / **最小反证（先红）** / **验收**。
> 「状态指针」一栏已于 2026-12-12 回填（单号 + 仓）；17 单的施工记录与逐单证据在 core `docs/archive/tasks-archive-2026-12.md` §三十。

### A1 · TEST-DSN 一次性库强制与最小范围清理（P0，轨道 A）

- **目标**：`pkg/testenv` 在 DSN 层拒绝非一次性库；所有清场改为只删本测试创建的数据。
- **落点**：core `pkg/testenv/dbenv.go`；`pkg/storage/factor_registration_test.go`、`factor_definition_test.go`；
  `pkg/auth/bootstrap_test.go`；`cmd/analysis/auth_public_paths_test.go`；`internal/champion/freeze_pg_test.go`；
  `internal/orchestrationworker/wire_e2e_test.go`。
- **最小反证**：① 设一个指向**非 `_test` 库**的 DSN，断言 helper 直接 `t.Fatalf`（当前会照常连接）；
  ② 在隔离空库插入 sentinel 行（不属于本测试），跑完用例后断言 sentinel 仍在（当前会被删）。
- **验收**：`cd tellurion && go test ./pkg/testenv/... ./pkg/storage/... ./pkg/auth/... ./internal/champion/... -count=1`
  带 `TEST_DATABASE_DSN` 指向隔离库，退出码 0 且 sentinel 留存件在。
- **依赖**：无。**风险**：改 DSN 校验会打到本机开发库（`postgres://…/tellurion`）——必须先确认本机
  `TEST_DATABASE_DSN` 指向哪个库，再决定是收紧还是给显式逃生阀。
- **状态指针**：core `152ce64`（A1 与 A2 同笔提交；含 `pkg/testenv/dbenv.go` 一次性库校验与 `internal/repoguard/test_db_cleanup_scope_test.go`）。

### A2 · 全 11 仓无 WHERE 清表静态守卫（P0，轨道 A）

- **目标**：把「测试里不许无范围清表」变成门禁，而不是靠人记得。
- **落点**：core `internal/repoguard/` 新增一条腿；其余 10 仓按各自护栏习惯落（contracts / kit / devkit
  体量小，可只做一次性扫描 + 台账登记）。
- **最小反证**：往任一 `_test.go` 里临时加一行无 WHERE 的 `DELETE FROM x`，断言护栏用例变红。
- **验收**：`cd tellurion && go test ./internal/repoguard/... -count=1` 退出码 0；且对 §2.1 表中每一行给出
  「已改 / 已豁免 + 豁免理由」的对账表。
- **依赖**：与 A1 同批（守卫先上，A1 的改动才不会漏）。**风险**：豁免清单会变长（迁移守卫的 `DROP TABLE`、
  integration tag 的 `truncateAll`），必须逐条写理由，不许整文件豁免。
- **状态指针**：core `152ce64`；data `9653716`；risk `6f42b07`；analytics `a0b4db6`；agent `b93660b`；strategy `c80d81b`；broker `65915b0`；orchestration `a899b7a`（contracts / kit / devkit 一次性扫描零命中；对账表见 core `docs/archive/tasks-archive-2026-12.md` §30.2 / §30.3）。

### B1 · golden 收益真断言（P0，轨道 B）

- **目标**：让 golden 用例真正读回测产出的净值/收益/费用，而不是比较两个常量。
- **落点**：core `pkg/backtest/invariants_test.go:402-509` + `testdata/momentum-5stock-1yr.json`。
- **最小反证**：① 把 fixture 的 `expected_output.total_return` 改成 `0.99`，当前用例**仍绿**（证明它读不到实际收益）；
  ② 令买入后现金不减少，当前用例**仍绿**。
- **实现要点**：本单必须同时补权益曲线（当前 `RecordDailyValue` 只在最后一天调用一次），
  并把信号回放分支丢弃的 `ExecuteTrade` 错误接住；期望值改成**独立固定的 golden 向量**，
  保留「成交数不少于标的数」作为前置检查而不是替代收益断言。
- **验收**：`go test ./pkg/backtest -run '^TestGolden_Momentum5Stock1Yr$' -count=1` 退出码 0，
  且在反证 ①② 下退出码非 0。
- **依赖**：无。**风险**：真断言会暴露真实收益与 fixture 期望的差距——**不许为了让测试变绿去改期望值**，
  差距本身就是要报的结论。
- **状态指针**：core `24cf923`（真实收益 `0.01277552046747` / 终值 `1012775.5205`，与 fixture 原期望 `0.18` 的差距按「不许改期望值」保留为结论）。

### B2 · dualrun 费用 mismatch 与重复同键双向计数（P0，轨道 B）

- **目标**：同键两侧费用矛盾要产生 `mismatch`；同键重复成交按 `min(go, nt)` 计 matched，多出的进单侧差异。
- **落点**：core `cmd/dualrun/diff.go:112-174`、`gate.go:150-188`、对应测试。
- **最小反证**：① 同键同量价、Go 费用 5 / NT 费用 9，经 `buildReport` 应产生 `Kind:"mismatch"`（当前不产生）；
  ② 同键 Go 2 条 / NT 1 条，matched 应为 1、多出的一条进 go-only（当前两侧都算 2）；
  ③ **对称场景**：Go 1 条 / NT 2 条，nt 侧多出的一条不得被静默丢弃（当前被丢）。
- **验收**：`go test ./cmd/dualrun/... -count=1` 退出码 0，且三条反证在修复前各自非零退出。
- **依赖**：无。**风险**：`mismatch` 一旦真能产出，会让历史双跑报告变红——那是**预期结果**，
  需要先确认门禁阈值表（`k15-dualrun-report.md` §2）是否要同步。
- **状态指针**：core `c87433a`（费用容差 0.005 产出 `mismatch`；同键按 `min(go, nt)`、多出侧计单侧差异，含 NT 侧）。

### B3 · data 15m 聚合输入 PIT fail-closed（P0，轨道 B）

- **目标**：缺 knowledge time 的分钟输入**不得**生成可过滤的 15m bar。
- **落点**：data `internal/normalize/aggregate.go:123-147`、`internal/serving/aggregator.go:143-176`。
- **最小反证**：构造一条 09:30 分钟 bar、`VisibleAt` 为零，请求 15m 且 `as_of` 晚于 bucket 结束，
  断言返回 `ErrVisibleAtMissing`（当前会生成新的可见时间并继续）。
- **实现约束（硬）**：**不得**改成对 1m 走 `ReadBarsAsOf` —— 「先聚合后过滤、半桶不得提前放行」是明示设计，
  有 `TestResolve_AggregatesBeforePITFiltering` 钉住。可行做法是聚合前校验全部输入行的可见性，
  或从输入的可信 `VisibleAt` 推导桶可见时间（取桶内最晚）。
- **验收**：`go test ./internal/normalize/... ./internal/serving/... -count=1` 退出码 0，
  且 `TestResolve_AggregatesBeforePITFiltering` 仍绿。
- **依赖**：无。**风险**：若历史分钟数据本身大量缺 `visible_at`，本单会把它从「静默通过」变成「整批拒收」——
  需先跑一次存量数据体检，再决定是否分批修数据。
- **状态指针**：data `a92023e`（`ErrVisibleAtMissing`；bucket 可见时间取 `max(派生, 桶内最新输入)`，「先聚合后过滤」纪律保留）。

### B4 · settlement `RollOver` 语义（P1，轨道 B，需裁决）

- **目标**：让 oracle 与 tracker 的「旧昨日仓 + 当日仓」口径一致，或明确删除该共享原语。
- **落点**：core `pkg/settlement/settlement.go:36`、`settlement_test.go:33-40`。
- **事实**：`RollOver` 目前**无生产调用方**，因此这不是已复现的现网 T+1 故障。
- **最小反证**：`RollOver(50, 100)` 在「旧昨日仓 + 当日仓」口径下应保留 150（当前返回 100）。
- **验收**：按裁决结果二选一 —— 统一语义后用例绿；或删除函数与用例并登记退役。
- **依赖**：**裁决 §5.1**。**风险**：低（无生产调用方），但删改共享原语要先确认没有仓外引用。
- **状态指针**：core `2bc83ab`（裁决 = 删除 `RollOver` 与三条用例并登记退役；`t1_test.go` 按 tracker 口径演算）。

### C1 · orchestration 技能使用真实 core 请求/响应契约（P0，轨道 C）

- **目标**：技能提交链路按真实 core 的形状走通，而不是按 fake core 的形状。
- **落点**：orchestration `internal/coreskill/client.go`（`parseOutcome` / `DefaultTimeout` / 请求体）、
  `cmd/orchestrationservice/main.go:573`（超时装配）、`internal/httpapi/skills_test.go`。
- **最小反证**：① 夹具原样下发到真 core 形状判别器，断言 400 `async backtest requires universe`（当前 fake 不会回 400）；
  ② 真实 202 + `job_id` 响应经 `parseOutcome` 应成功挂到 run（当前判 `core_response_invalid`）。
- **契约测试矩阵**：`strategy_id + universe` → 202 `job_id`；legacy 同步请求 → 200 `id + completed`；
  400/409/失败结论与错误码；30 秒以上、10 分钟以内的合法响应；重试时同一 job 的 `Idempotency-Key` 不变。
- **验收**：`go test ./internal/coreskill/... ./internal/httpapi/... -count=1` 退出码 0。
- **依赖**：无（core 侧形状已稳定）。**风险**：改 `parseOutcome` 会改变失败语义（当前「无 id = 不可重试」），
  必须同时裁决「202 异步腿要不要轮询」——若不轮询，`job_id` 只能算「已受理」而不是「已完成」。
- **状态指针**：orchestration `64f1ace`（裁决：202 不轮询，`completed` = 已受理；`skillSubmitTimeout = 2m`）。

### C2 · agent 跨仓守卫进入可执行 CI，skip 不再记成通过（P1，轨道 C）

- **目标**：openapi / schema drift / 表达式对拍三条守卫要么真跑，要么显式记为「未验证」。
- **落点**：agent `.github/workflows/ci.yml`、`pkg/ai/client/openapi_contract_test.go`、
  `pkg/aistore/schema_core_drift_test.go`、`pkg/ai/gene_pool/mutation_registry_test.go`。
- **最小反证**：把 CI 里的守卫步骤改成「找不到 core 即 `exit 1`」，当前仓库状态下该步必红。
- **实现要点**：优先改为「用已发布 contracts + 仓库内 core schema 快照」而不是 checkout core（保持单仓可构建 R1/R2）；
  同时修掉 `schema_core_drift_test.go:17` 那条已过期的注释。
- **验收**：CI 里出现一条独立 job，守卫真跑且 skip 会让该 job 非零退出。
- **依赖**：需要先确定 core schema 快照的**更新机制**（谁在 core 改动时刷新快照）。
- **状态指针**：agent `7bbf7fc`（`tools/core_snapshot` 生成/`-check` 校验 + `cross-repo-guards` CI job，SKIP 即红；快照 21 表 / openapi 7603 行）；快照伪名修正 `a534530`（动态建表语句的 `IF` 不再被当成表名）。

### C3 · PG 行为测试补齐（P1，轨道 C）

- **目标**：把 Memory 覆盖的写路径在真库上各验一遍。
- **落点与最小反证**：
  - risk `internal/pgstore/pgstore.go:592-640` `PutBreaker`：同键重放、同键不同载荷冲突、reason/NULL、并发同键；
  - broker `internal/gateway` + `internal/ackstore`：`PgStore` 接入完整 `PlaceOrder` / replay / HTTP 错误映射，
    「PG 落盘失败仍为 unknown」「拒单回执跨 store 实例恢复」「同 ID 不同载荷」；
  - orchestration `internal/pgstore/skilljobs_test.go`：非 owner 写入在「原 worker 仍持有效租约」与「租约已过期」
    两种状态下分别被拒（当前只覆盖终态）；
  - data `internal/store/write_pg_test.go`：由测试自建 `ingest.raw`（或显式依赖统一 fixture）。
- **验收**：四仓各自 `go test ./... -count=1` 带 DSN 退出码 0，且新增用例在无 DSN 时**显式 skip**（不假绿）。
- **依赖**：A1（DSN 约束先落，避免新用例继承旧清场风险）。**风险**：broker 需要 `BROKER_TEST_DSN` 指向真库。
- **状态指针**：risk `004486c`；broker `e224cf6`；orchestration `ac56c5c`；data `6f00be1`。

### C4 · 真工具链腿进入 CI 或明确 nightly（P2，轨道 C）

- **目标**：kit 的 `integration` tag 与 strategy 的真 TinyGo 编译不再是「CI 里不参与编译 / 默认 skip」。
- **落点**：kit `.github/workflows/ci.yml`、`db/connect_integration_test.go`；strategy `internal/compile/real_test.go`。
- **最小反证**：CI 里加 `-tags=integration` 与 `STRATEGY_TINYGO_IMAGE`，当前状态下两条腿分别「未编译」与「skip」。
- **验收**：要么进 CI（带服务依赖），要么立一条 nightly 并把结果接成可查证据；**不得**继续留在「无人跑」状态。
- **依赖**：CI runner 是否可用 Docker（strategy 需要拉 tinygo 镜像）。
- **状态指针**：kit `f0736ab`（`integration` CI job：postgres:16 + redis:7，`--- SKIP` 即红）；strategy `a1a901c`（`tinygo-nightly.yml`，cron + 手动，SKIP 即红）。

### D1 · 生产 router 鉴权/能力/第二态写门行为测试（P1，轨道 D）

- **目标**：证明生产装配的闸门真的拦请求，而不是只数 handler。
- **落点**：core `cmd/analysis/route_policy_rev17_test.go:372-388` + 真实 `buildRouter`。
- **最小反证**：对完整 `buildRouter` 发 viewer 写请求、无能力令牌请求、第二态写请求，
  断言状态码且业务 handler 零调用（当前用例只比 handler 数量，换成同数量空壳仍绿）。
- **实现约束**：该用例现在只数 handler 是**有记录的原因**（`AuditMiddleware` 在 auth pool 为 nil 时 panic）。
  本单必须连同真库腿一起做，否则仍是同一条假绿。
- **验收**：`go test ./cmd/analysis/... -count=1` 带 DSN 退出码 0。
- **依赖**：C3 的 DSN 约束。**风险**：中等（要装配真 auth pool）。
- **状态指针**：core `e1d1bea`（生产 router 真库闸门腿：viewer 403 / trader 410 / 无能力令牌 403 / 第二态 503 且 `/metrics` 200）。

### D2 · emergency flatten 的 token / confirmation / reason 与成功副作用（P1，轨道 D）

- **目标**：双重确认被删、空 token 被误接受、成功未调用 trader 都要能变红。
- **落点**：core `cmd/analysis/handlers_rev23_test.go:80-99` 及同 handler 其他用例。
- **最小反证**：错误/缺失 token 与 confirmation 必须拒绝且 trader **零调用**；成功路径只调用一次并透传结果。
- **验收**：`go test ./cmd/analysis/... -run 'EmergencyFlatten' -count=1` 退出码 0（先确认 `-run` 匹配到用例）。
- **依赖**：无。**风险**：低。
- **状态指针**：core `8db8afc`（7 条拒绝路径 trader 零调用、disabled 503 零调用；成功仅一次 + reason + `latency_ms`）。

### D3 · 审计中间件落库断言（P1，轨道 D）

- **目标**：一次变更请求产生且只产生一条字段完整的审计记录（身份、状态、body hash）。
- **落点**：core `pkg/auth/middleware_test.go:394-403`。
- **最小反证**：漏挂中间件、删除 `RecordAudit`、丢失身份/状态/body hash 任一项，当前用例仍绿。
- **验收**：`go test ./pkg/auth/... -count=1` 带 DSN 退出码 0。
- **依赖**：与 D1 共用真库腿。
- **状态指针**：core `8148ba3`（一次 POST 恰一行、`payload_hash=sha256(body)`、400 也落库、GET 零行）。

### D4 · 订单创建 / 列表 / GET / 撤单的写后读回（P1，轨道 D）

- **目标**：把名不副实的列表用例补成真行为。
- **落点**：core `cmd/analysis/handlers_risk_execution_test.go:350-367`。
- **最小反证**：建单后断言列表非空、GET 字段、撤单调用与状态变化（当前只测空列表）。
- **验收**：`go test ./cmd/analysis/... -run 'ExecutionHandler' -count=1` 退出码 0。
- **依赖**：无。**风险**：低。
- **状态指针**：core `003397d`（空列表 → 创建 → 列表字段 → GET → 撤单 → 两侧均 `cancelled`，fake `cancelCalls==1`）。

### D5 · e2e require-stack fail-loud 与服务端构建版本核验（P1，轨道 D，需裁决）

- **目标**：发布前拿到退出码 0 时，至少有一条关键验证真的跑过，且服务端由当前提交构建。
- **落点**：core `e2e/tests/integration_test.go`、`e2e/v2/manual_order_chain_e2e_test.go`、`Makefile:129-144`。
- **最小反证**（当前全部成立）：
  ① `E2E_FORCE_SKIP=1` + `E2E_REQUIRE_STACK=1` 同时出现 → 应直接报参数冲突（当前 `os.Exit(0)`）；
  ② require-stack 下「栈要求鉴权且未提供 token」→ 应非零退出（当前 `os.Exit(0)`）；
  ③ require-stack 下 `seedReferencePrice` 缺 DSN / 连不上 / 写入失败 → 应非零退出（当前 `t.Skip`）；
  ④ require-stack 下手工单链 401/403/503 → 应非零退出（当前 `t.Skip`）；
  ⑤ 服务端 build commit / 镜像 revision / engine version 与被测提交不符 → 应非零退出（当前无任何核验）。
- **验收**：结果显式分 `PASS / FAIL / INCONCLUSIVE`；require-stack 下任何关键 skip、鉴权形态不符、
  依赖不可用或版本不匹配都非零退出。
- **依赖**：**裁决 §5.2**（版本核验形态：读服务端 `/version`、注入 `COMMIT`、还是由部署侧保证）。
- **状态指针**：core `a2383c3`（裁决：`main.Commit` + `/healthz.commit` + `E2E_EXPECT_COMMIT`；e2e 三态 PASS/FAIL/INCONCLUSIVE，缺栈/缺 commit/不一致均 exit 1）。

### E1 · §7 弱测试逐条修（P2，轨道 E）

- **目标**：把「名字大于断言」的用例改成真断言或改名。
- **落点与要点**：
  - core `walkforward_test.go:121-125`：断言零窗口保持零值/明确状态，并为非空窗口保留独立手算期望；
  - core `manager_test.go:258-267`：捕获日志输出并断言级别、消息与未知级别处理；
  - core `manager_test.go:269-290`：暴露可观察计数或用阻塞通道，断言队列容量与丢弃行为；
  - core `postgres_test.go:128-139`：自灌不同日期记录，断言顺序、字段、区间与空结果；
  - agent `integration_test.go:862-875`：固定 seed 与输入，明确应成功还是应返回 `no valid mutation`；
  - agent `sideeffect_test.go:98-109`：用 `sort.StringsAreSorted` 并比较，或改名为统计测试；
  - agent `handlers_rbac_tools_test.go:102-113`：断言 200、结构化结果与工具执行次数。
- **验收**：各仓 `go test` 对应用例退出码 0；每条都要能说清「改坏实现会红」。
- **依赖**：无。**风险**：低，但**不许**用「删断言」的方式求绿。
- **状态指针**：core `3e581e4`；agent `60cbf5b`。

### E2 · 四条孤立门禁：接线或明确标注（P2，轨道 E，需裁决）

- **目标**：`EvaluateQuality`（data）、`AuditConsistency`（data）、`EvaluateV2Gate`（strategy）、
  `GateForTCA`（broker）四条各自二选一。
- **落点**：见 §2.5 表。
- **最小反证**：任选一条，在生产入口处临时绕过门禁，断言端到端用例变红（当前无生产调用方，故无从红起）。
- **验收**：接线的一条要有端到端反证；标未接线的一条要在报告、任务台账与验收材料中写明「未接线工具/目标能力」，
  **不得**把这些测试作为「能力已生效」的关闭证据。
- **依赖**：**裁决 §5.3**（四条各自独立）。
- **状态指针**：data `7f3cd16`；strategy `b46c8a1`；broker `b1f3f6b`（裁决 = 标注「未接线」；重开条件见 core `docs/TASKS.md` §一 `CORE-V2-GATES-UNWIRED`）。

### E3 · 数值边界与结论语义（P2，轨道 E，部分需裁决）

- **落点与最小反证**：
  - analytics `upstream_contract.go:36-54`：单个行业缺权重或收益时必须 fail-closed（当前按零值计算）；
    同时修掉自称 fail-closed 的注释与实现不一致；
  - analytics `montecarlo_test.go:42-54`：比较固定排列、种子向量或顺序相关指纹（当前 Mean/StdDev 对排列不变）；
  - analytics `actual_vs_expected_report.go:495-511`：`incomplete` 不得得到 `consistent`（当前落入 default）。
- **验收**：`go test ./internal/analysis/... -count=1` 退出码 0。
- **依赖**：`consistent` 语义需 **裁决 §5.4**。
- **状态指针**：analytics `828d91f`（裁决：`coverage=incomplete` ⇒ `ConclusionInconclusive`；另含逐持仓行业校验与排列层蒙特卡洛验证）。

---

## 4. 依赖与顺序

```text
A2（静态守卫） ──┬─→ A1（DSN 约束 + 最小范围清理） ──┬─→ C3（PG 行为测试）
                 │                                    └─→ D1 / D3（真库腿）
                 └─→ （守卫先行，A1 的改动不会漏）

B1 / B2 / B3 / C1 / C2 / D2 / D4 / E1  ← 无前置依赖，可并行

B4 ← 裁决 §5.1
D5 ← 裁决 §5.2
E2 ← 裁决 §5.3（四条独立）
E3 ← 裁决 §5.4（仅结论语义那一条）
C4 ← CI runner 能力（Docker）
```

**建议波次**：

1. **波次 1（无裁决、可并行）**：A2 → A1；B1；B2；B3；C1；D2；D4；E1。
2. **波次 2（依赖波次 1 的 DSN 约束）**：C3；D1；D3。
3. **波次 3（需裁决后开工）**：B4；D5；E2；E3；C2；C4。

---

## 5. 需主任裁决清单

| # | 裁决事项 | 卡住的工作单 | 现状事实 |
|---|---|---|---|
| 1 | T+1 rollover 语义：`RollOver` 是「旧昨日仓 + 当日仓」还是「当日仓顶替旧仓」 | B4 | 该函数无生产调用方，不是已复现故障 |
| 2 | e2e 如何核验「栈由当前提交构建」：读服务端 `/version` / 注入 `COMMIT` / 由部署侧保证 | D5 | 2026-12-09 已改为 opt-in，但代码里没有任何版本核验 |
| 3 | 四条孤立门禁各自「接线」还是「标为未接线」 | E2 | 四条均无任何非测试调用点 |
| 4 | `actual-vs-expected` 的 `consistent` 是否允许 `incomplete/unavailable` | E3 | 当前只特判 `unavailable`，`incomplete` 落入 `consistent` |
| 5 | 成交回执缺费用字段 = 「通道确认零费用」还是「费用未知」 | D4 关联项（跨仓契约） | HTTP 适配层目前把缺键写成非 nil 的 0，绕过账本拒绝分支 |
| 6 | 同批 ETL 同键异内容是否允许 first-wins | 与 B3 同批的数据侧 | `DeduplicateWithCount` 无条件保留首条；注释把冲突交给写面，写面是否真 fail-loud 未核 |
| 7 | 同 payload、不同 citation 坐标的 evidence 幂等语义 | 与 C3 的 data 腿相关 | 当前冲突比较集中在 payload |
| 8 | `pkg/api` 版本/弃用中间件是否仍是产品承诺 | 无（可独立处置） | 唯一引用者是 repoguard 的「待统一接线」登记 |

---

## 6. 本计划不做的事

- **不评价策略收益**，不把覆盖率当有效性结论（审计非目标原文）。
- **不在本仓立施工单**：单号一律落 core `docs/TASKS.md`，本文只回填状态指针。
- **不重跑全量套件作为验收**：验收只认 §3 各单点名的命令 + 真实退出码。
- **不改业务口径**：B1 的真实收益与 fixture 期望的差距要**报出来**，不许改期望值求绿；
  B2 的 mismatch 一旦产出，历史双跑报告变红是预期结果。
- **不做破坏性验证**：所有「最小反证」都以**新增测试**的形式落地，不在共享工作树改坏实现再还原。
- **不覆盖审计未列的模块**：审计 §11.2 已声明未逐行读完全部测试代码；本计划只承接已确认的发现。
