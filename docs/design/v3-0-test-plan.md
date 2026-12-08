---
status: draft
type: design
last-verified: 2026-12-09
verified-by: "以 V3 白皮书 §1–§12、Vision 承接 N-01~N-13、目标架构 owner 矩阵、迁移计划 P0/M0–M4 出口、V3 收口结论与 2026-12-08 实现 vs 设计审计（V3A-01~14）为基准编写。本文是测试计划与执行方案提案，不代表任何用例已执行。"
---

# V3.0 测试计划与 Agent 执行方案

> **本文回答两个问题**：① 按 V3 设计与白皮书，要测什么、判据是什么、怎么证明不是假绿；② 如何用一个受 skill 约束的 session 自动执行这份计划。
>
> **口径**：本文是**目标**，不是现状清单。每条用例的「现状」列只写已有判据 / 缺判据 / 未验证三类，不把「有测试文件」写成「已验通过」。
> **不做**：本文不派工、不改代码、不改 V2 台账、不构成 V3 之外的施工授权。

---

# 第一部分 · 测试计划

## 1. 测试口径（先立规矩，再列用例）

### 1.1 三条不可让渡的判据纪律

1. **判据所有权分离**：写实现的人不得同时判定「测试有效」。用例的 oracle 一旦进入回归集，执行者只能新增，不能修改/删除/放宽。
2. **三态结论**：`pass` / `fail` / `inconclusive`。`inconclusive` 合法且必须带原因，**不得折算为 pass**（对应白皮书 §10.2 与 `05-约束验收与验证口径` §3）。
3. **每条用例必须自带反证**（`negative_control`）：说得出「把实现改坏成什么样，这条必须红」。写不出反证的用例只能标 `smoke`，不得进回归门禁。

### 1.2 用例字段（计划的形式化 schema）

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 稳定编号（`TP-G3-02`），报告与证据按它对齐 |
| `goal` | 是 | 一句话、可判定的结果 |
| `layer` | 是 | contract / unit / integration-db / e2e-inprocess / e2e-stack / nonfunctional |
| `env` | 是 | hermetic（无库无网）/ temp-db（`TEST_DATABASE_DSN` 临时库）/ isolated-stack（`-p tellurion-next` 隔离栈） |
| `preconditions` | 是 | 迁移版本、夹具、开关、工厂状态 |
| `steps` | 是 | 可执行动作序列（命令 / 调用点 / 请求） |
| `oracle` | 是 | 可机械判定的布尔条件（值 / 不变量 / 差分 / 状态码 + 响应体） |
| `oracle_strength` | 是 | exact > invariant > differential > range > smoke |
| `negative_control` | 是 | 改坏点 → 期望哪条用例红 |
| `evidence` | 是 | 需要采集什么（exit code / JUnit / 日志片段 / 库内原值 / 指纹） |
| `forbidden_changes` | 是 | 执行期间不得触碰的文件或符号 |
| `ci` | 是 | `gate`（进默认套件）/ `diagnostic`（期望红，只做缺口证明，不进 CI） |
| `owner_gate` | 是 | 是否需人审，审什么 |

### 1.3 现状口径

- **已有判据**：能指出非测试文件的装配点或既有用例（写路径，不写「应该没问题」）。
- **缺判据**：代码在但没有可失败判据（对应审计的 E2/E4）。
- **未验证**：环境不可达或从未真跑（真栈 / 跨仓链），一律记 `inconclusive`，不得记 pass。

---

## 2. 范围与分层

| 层 | 覆盖对象 | 默认环境 | 允许 agent 自主度 |
|---|---|---|---|
| G0 门禁基线 | build / vet / gofmt / 全量 `-race` / 覆盖率地板 / 契约 pin / conformance / 追溯 | hermetic | 跑 + 归因；**不得**改阈值或门禁 |
| G1 契约与身份 | `contracts` 22 包：canonical/hash、严格解码、三态、八级阶梯、八态退役 | hermetic | 新增用例 + 破坏验证 |
| G2 研究协议 | `ResearchSpec/Protocol`、trial 计数、幂等、预算、replay | temp-db | 新增用例；**不得**改计数规则 |
| G3 策略与组合 | `StrategyDefinition`、`PortfolioPolicy`、三跳组合链、Batch/Event | hermetic + temp-db | 新增用例；**不得**改 `pkg/risk` 闸门顺序 |
| G4 晋级与证据 | `EvidenceBundle`、双重复核、ForwardPaper fail-closed | temp-db | 新增用例 |
| G5 双跑/监控/退役 | 五维成对、八类再验证、漂移坐标、八态迁移 | hermetic + temp-db | 新增用例 |
| G6 模型宿主 | 基线回退、拒起、确定性、typed-nil | hermetic | 新增用例 |
| G7 执行与风控 | 六门顺序、接管持久化、换手预算、冷静期 | temp-db | **只读诊断**，不接线 |
| G8 数据面 / PIT | `market.*` 限定、单 PIT 执行点、只读边界 | temp-db | 新增用例 |
| G9 非功能 | 确定性重放、幂等、并发、隔离残留 | hermetic + temp-db | 新增用例 |
| G10 跨仓真栈 | orchestration→core 日调度 / 停止条件 / `run_evidence` | isolated-stack | **只执行**，不改场景 |
| G11 未触发守卫 | event_kernel 缺省声明、Tier 2 / 路由 / 蒸馏 / 知识截止零落点 | hermetic | 新增守卫；**不得**解冻 |

**明确不做**：真钱 / XTP / 券商实盘、UI 浏览器 E2E、Tier 2 模型族效果评估、策略收益正负判断（平台验收与策略晋级分离，ADR-052）。

---

## 3. 用例清单

> 「现状」：`已有` = 有可指认判据；`缺` = 代码在但无判据；`未验` = 环境不可达。列出的既有用例名均来自收口报告 / 审计原文，未新增臆测名称。

### G0 门禁基线

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G0-01 | 干净 checkout 通过本地闸 | `sh tools/check.sh --clean` exit 0、`gofmt -l .` 为空 | 插入未格式化行 → 红 | 已有（`tools/check.sh`） |
| TP-G0-02 | 全量测试与覆盖率地板 | `make test` 绿且 total ≥67、`pkg/backtest` ≥77 | 删 `pkg/backtest` 大块测试 → 覆盖率门红 | 已有（`Makefile` `coveragegate`） |
| TP-G0-03 | CI 六 job 全绿 | core CI 六个 job 均 success；agent CI 含 gofmt/vet/govulncheck/覆盖率门 | 放宽断言或删测试 → 门红 | 已有（CI 定义） |
| TP-G0-04 | 依赖只用已发布 tag 且为祖先 | `make contracts-pin-check` 自证 + 实扫绿 | 用旁支 tag 或加 `replace` → 红 | 已有（`tools/check_contract_pin.py`） |
| TP-G0-05 | 契约一致性双侧 | `make contracts-conformance` 双侧 PASS | 任一侧改费率默认值 → 红；`[skip]` 不算通过 | 已有 |
| TP-G0-06 | 设计追溯闭合 | `python ../tellurion-docs/tools/check_design_trace.py` 末行 PASS | 断一条引用 → 红 | 已有（只读调用，不得改脚本） |

### G1 契约与身份

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G1-01 | 未知字段 / 未知枚举一律拒绝 | 严格解码返回错误且错误可定位字段 | 放宽为忽略未知字段 → 红 | 已有（canonical 解析规则） |
| TP-G1-02 | canonical 编码六条归一（字段序 / ≤6 位小数 / UTC 秒 / symbols 升序去重 / 排除 `content_hash,frozen_at,created_at` / 域标签版本化） | 同语义不同写法的对象 hash 逐字节相同 | 改任一归一规则 → 向量红 | 已有 |
| TP-G1-03 | 「改了字节却不换 hash」必被检出 | 手工改 JSON 字节保持原 hash → 校验失败 | 校验退化为只比对长度 → 红 | 已有（破坏验证 #1 原理） |
| TP-G1-04 | 三态不互借 | `unavailable` 不得渲染为 `absent` 或 `present`；空串不得补 `present` | 把读失败折成「不存在」→ 红 | 已有（`evidencebundle` 硬纪律） |
| TP-G1-05 | 八级晋级相邻迁移、八态退役闭集 | 跳级不可表达；终态不可回流；非法边拒绝 | 放开一条非法边 → 红 | 已有（`promotion/stage.go`、`lifecycle/transition.go`） |

### G2 研究协议（M0）

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G2-01 | `trial_id` 32 位 hex、唯一键 `(protocol_hash, trial_id)`、`attempt` 从 1 单调 | 并发提交同 trial 不产生重复 attempt | 允许新 `trial_id` 绕过冻结 → 红 | 已有（orchestration research） |
| TP-G2-02 | 幂等重放不增加 attempt | 同幂等键重复提交 → 200 且 attempt 不变 | 重放增 attempt → 红 | 已有 |
| TP-G2-03 | 预算执行前裁决 | 超 `max_trials` → 409 `trial_budget_exhausted`，不自动放宽 | 超预算仍受理 → 红 | 已有 |
| TP-G2-04 | 协议修订保留旧版本与旧结果；换窗口/参数须新协议 + 新 trial | 旧 version 结果仍可读且 hash 不变 | 原地改协议同 hash → 红 | 已有 |
| TP-G2-05 | 旧探索只可 `legacy/unfrozen` 读 | 旧 run 标 `legacy` 且不能晋级 | 把旧探索回填成预注册 → 红 | 已有 |
| TP-G2-06 | 一个课题从假设重放到三态之一 | 端到端产出 `passed/failed/inconclusive` 之一且证据可查 | 只造行不跑引擎 → 红 | **未验**（收口：`passed` 无真实触发） |

### G3 策略与组合（M1）

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G3-01 | `definition_hash` 可复算且任一组成变化即换 hash | 同输入 hash 稳定；换股票池/标签/成本 → hash 变 | 改字段不换 hash → 红 | 已有（strategy `Seal`） |
| TP-G3-02 | 订单可回溯到 `definition_hash` | `run_provenance` 含定义身份并可关联 | 缺列仍宣称可回溯 → 期望红 | **缺**（V3A-03：provenance 14 列无 `DefinitionHash`） |
| TP-G3-03 | 组合构建确定性 | 同输入 `TargetPortfolio` 逐字节相同 | 引入 map 迭代序 → 红 | 已有（`pkg/portfolio/policy`，仅在测试链） |
| TP-G3-04 | 三跳身份与失败原因 | `TargetPortfolio→RebalanceDecision→OrderIntent` 每步有 id / 失败原因 | 失败被吞成空单 → 红 | 已有（`e2e/v3m1/chain_test.go`，**生产零导入者**） |
| TP-G3-05 | 组合链进入生产导入判定 | `internal/repoguard` 只认非 `_test.go` 导入者 | 把测试 import 计为生产 → 期望红 | **缺**（V3A-10：护栏口径错误） |
| TP-G3-06 | Batch/Event 同版本只到装配层的事实被钉住 | `TestV3M1EventKernelAbsentIsDeclared` 读真实注册表，注册集合非 `[go]` 即红 | 把「缺」写成「有」→ 红 | 已有 |

### G4 晋级与证据（M2）

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G4-01 | 缺证据不得晋级且逐项点名 | 准入失败响应列出缺失证据类别与条目 | 合并为笼统「证据不足」→ 红 | 已有 |
| TP-G4-02 | `EvidenceBundle` 不是第二本账 | 不物化、不重算、不写 `run_evidence`；只读聚合 | 落表或被当作写主键 → 红 | 已有（`bundle.go`） |
| TP-G4-03 | Agent 不得自批 | actor 前缀校验拒绝 agent 身份的批准 | 放开 agent 自批 → 红 | 已有 |
| TP-G4-04 | ForwardPaper 缺 spec 时 fail-closed | 无相符 spec → 409 / `ErrForwardPaperSpecMissing` | 缺 spec 仍放行 → 红 | 已有（控制面已接线，**无真实 spec 走过**） |
| TP-G4-05 | 平台可用负结论验收 | 负结论证据包完整且归档，不判平台失败 | 负结论被写成「未做」→ 红 | **缺**（V3A-14） |

### G5 双跑 / 监控 / 退役（M3）

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G5-01 | 五维成对且三态诚实 | 任一维 `unavailable` → 覆盖率不得为 `complete` | 缺一维仍写 complete → 红 | 已有（`contracts/monitor` + `actual_vs_expected.go`） |
| TP-G5-02 | 八类再验证源三态齐全 | 读不到的类 `unavailable` + 逐条 reason，不冒充 `not_fired` | 读失败记为未触发 → 红 | 已有（`TestRevalidationAllSourcesMissingAreEightUnavailable`） |
| TP-G5-03 | 负结论不折 0 | 缺实际/缺预期各子例不产生 0 值冒充结论 | 缺值填 0 → 红 | 已有（`TestActualVsExpectedNegativeConclusionDoesNotFoldToZero`） |
| TP-G5-04 | 漂移证据坐标可复核 | 报告携带可解析的漂移证据坐标 | 删坐标仍出报告 → 红 | 已有（`TestBuildRunMonitorReport_DriftEvidenceCoordinates`） |
| TP-G5-05 | 退役八态迁移留痕 | 每次迁移含原因 / 证据 / 批准人 / 回退关系 | 无痕迁移 → 红 | 已有（strategy `internal/lifecycle`） |

### G6 模型宿主（M4）

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G6-01 | 推理不可用即回确定性基线并留痕 | 日志/响应含 `model_unavailable` + `action=baseline` | 静默沿用上次输出 → 红 | 已有（`TestV3M4ModelUnavailableFallsBackToBaseline`、`TestNoSilentKeepLastOutput`） |
| TP-G6-02 | 配置非法 / 半配置 / plugin 一律拒起 | 启动失败且错误点名原因（`onnx-plugin` 拒起） | 带 plugin 仍启动 → 红 | 已有（`TestLoadModelHost*`） |
| TP-G6-03 | 未启用不注入、空 stock_pool 跳过不打断 | 未配置时无不必要副作用；空池 Warn 后继续 | typed-nil 被当启用 → 红 | 已有（`TestDecideModelAtRunStartSkipsEmptyStockPool`） |
| TP-G6-04 | 确定性可复算 | 同 seed / 同输入 → 同 `model_decision_digest` | 引入时间或随机源 → 红 | 已有（收口 §9.5 有真栈 digest 记录） |

### G7 执行与风控

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G7-01 | 六门顺序单点权威 | `GateOrderSteps()` 顺序固定，`GateOrderHash` 冻结；改序须升 `gate-order-v2` + 更新 golden | 只改数组不升版本 → 红 | 已有 |
| TP-G7-02 | 适用范围按订单来源声明 | 不适用闸门记 `not_evaluated` 并写明原因，不伪装 pass | 未适用闸门写 pass → 红 | 已有 |
| TP-G7-03 | 熔断接管持久化 | 重启不解封；解除留痕；读不到接管态不得当未接管 | 重启自动解封 → 红 | 已有 |
| TP-G7-04 | 换手预算三态 | nil 拒跑、显式 0 非法；回填后 `Used == SUM(notional)`；drift 报错 | 回填归零 / 异权益放行 → 红 | 已有（含真库腿） |
| TP-G7-05 | 冷静期判据独立 | 不用回撤 / 拒绝率；跨重启只冻结更久；SKIP 不伪装通过 | 提前解冻或吞错 → 红 | 已有 |

### G8 数据面 / PIT

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G8-01 | 只读行情必须显式 `market.` 限定 | 裸名查询返回空集即视为红（用 `market.` 有行、裸名 0 行的夹具） | 退回裸名 → 红 | 已有（CORE-MARKET-SCHEMA-QUALIFY 破坏验证） |
| TP-G8-02 | 单 PIT 执行点 | core 无第二套可见性过滤器；`InfoSet` fail-closed 断言在 | core 自建 PIT → 红 | 已有（ADR-049 守卫） |
| TP-G8-03 | core 对 `market.*` 零建表（`market.index_daily` 例外已裁决） | `storage_market_tables_retired_test.go` 绿 | 新增建表 → 红 | 已有 |
| TP-G8-04 | 不用今日成分回测历史 | 抽检 `UniverseSpec` 生效区间逐日解析 | 用当前成分 → 红 | 已有（data `internal/universe`） |

### G9 非功能

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G9-01 | 重放逐字节一致 | 同 `run_spec_hash` + 同 `engine_version` 两次结果逐字节相同 | 注入时间/随机 → 红 | 已有（`-ldflags` 注入真实 commit） |
| TP-G9-02 | 按日幂等 | 同日 `run-day` 重打响应逐字节相同；乱序 409 | 重复推进 → 红 | 已有（真栈记录 §9.4） |
| TP-G9-03 | 并发安全 | 全量 `-race` 绿；无 `time.Sleep` 同步 | 引入共享写 → 红 | 已有 |
| TP-G9-04 | 隔离与残留 | 每 run 独立临时库并清理；共享库只读；无迁移入口被测试调用 | 测试调 `NewPostgresStore` → 红 | 已有（`store_migration_isolation_test.go`） |

### G10 跨仓真栈

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G10-01 | 八服务健康 | `docker compose ps` 全 healthy；`:8085/readyz` 三项 ok | 任一 unhealthy → 红 | 已有（收口 §9.1） |
| TP-G10-02 | orchestration→core 日调度链 | 真实 HTTP 调用产生 core run 与 `run_evidence` 行（状态码 + 库内原值） | 只验 core 端点被直调 → 判未验 | **未验**（V3A-07） |
| TP-G10-03 | analytics / strategy 真栈读面 | 真栈读回与 in-process 判据同值 | 只跑 in-process → 判未验 | **未验** |

### G11 未触发与缺口守卫

| ID | 目标 | oracle | 反证 | 现状 |
|---|---|---|---|---|
| TP-G11-01 | 事件内核缺省是「会红的事实」 | 注册集合变化即红，强制同批补真栈证据 | 删守卫 → 红 | 已有 |
| TP-G11-02 | 未触发能力不得偷偷落地 | Tier 2 / 路由 / 蒸馏 / 知识截止零落点；出现实现而无预注册证据即红 | 私自接线 → 红 | 部分（知识截止零命中，但无守卫） |
| TP-G11-03 | 接线护栏只认生产导入者 | `TestEveryPackageHasAConsumer` 排除 `_test` / e2e 导入 | 测试 import 计为消费者 → 期望红 | **缺**（V3A-10） |

---

## 4. 与偏差登记册的映射

| 偏差 | 对应用例 | 期望首轮结果 |
|---|---|---|
| V3A-01 组合链无生产导入者 | TP-G3-04/05 | TP-G3-04 绿（仅测试链）；TP-G3-05 红（缺口证明） |
| V3A-02 事件权威缺失 | TP-G3-06 / TP-G11-01 | 绿（钉住「缺」） |
| V3A-03 缺 `definition_hash` | TP-G3-02 | 红（诊断用例，`ci: diagnostic`） |
| V3A-04 六门只覆盖手工单 | TP-G7-01/02 | 绿 + 补一条「回测 run 裁决口径」说明性用例 |
| V3A-05 研究输入不进 core | TP-G2-06 / G3-02 | `inconclusive` + 登记 |
| V3A-06 知识截止零落点 | TP-G11-02 | 绿（守卫） |
| V3A-07 跨仓链未跑 | TP-G10-02 | `inconclusive`（环境不可达时） |
| V3A-09 无真实 FP spec | TP-G4-04 | 绿（fail-closed），另记「无真实 spec」 |
| V3A-10 护栏假绿 | TP-G3-05 / TP-G11-03 | 红（诊断用例） |
| V3A-14 负结论无判据 | TP-G4-05 | 红（诊断用例） |

> `ci: diagnostic` 用例**不进默认套件**：它们的「红」是缺口存在的证据，放进 CI 会污染全量绿。执行方式见第二部分 §12。

---

## 5. 破坏验证计划

| 项 | 规则 |
|---|---|
| 范围 | 每条 P0 用例至少 1 个变异；G1/G3/G5 额外做 1 个等价体过滤后的语义变异 |
| 隔离 | 一律在 `git worktree add ../wt-<label> <base-sha>` 或 `%TEMP%` 副本内改坏，**禁止在共享工作树内做**（AGENTS §8 破坏验证隔离纪律） |
| 记录 | 改坏点 → 红用例名 → 红输出片段 → 还原前后 SHA256（沿用 `tellurion:reports/v2/E-V*/mutation.log` 格式） |
| 判读 | 「红得对」（失败断言/错误类型符合预期）才算通过；只是非零退出码不算 |
| 预算 | 单次最多 N 个变异体并设硬超时；超时记 `inconclusive` |
| 等价体 | LLM 生成的变异体必须过「可编译 + 既有测试不红」过滤；抽样人审 |

## 6. 验收与出口

一轮执行判「通过」需同时满足：

1. 所有 `ci: gate` 用例为 pass，或 `inconclusive` 且原因可复核；
2. 每条 P0 用例有对应的 mutation 记录，且至少一条「改坏 → 红」成立；
3. `tests_executed > 0`，跳过清单与原因逐条列出（跳过不得计为通过）；
4. 报告含第二部分 §14 的十问，且「不确定点」非空；
5. 未验证项（真栈 / 跨仓 / Tier 2）单独成节，不混入通过数。

---

# 第二部分 · Agent 执行方案

## 7. 通用研究的关键结论（对本项目有效的部分）

| # | 结论 | 对本项目的含义 |
|---|---|---|
| 1 | 工业界真正站得住的是「补测」与「缺陷复现」，而**过滤器比生成器重要** | 本计划以判据与拒绝逻辑为主，不以「生成更多测试」为目标 |
| 2 | 「测试修复」可落地，但前提是**弃权机制 + 隔离环境 + 失败信号** | agent 允许输出 `inconclusive`；无隔离栈时明确不做真栈腿 |
| 3 | 最危险的失败是**变绿**而非变红（删断言 / skip / mock 掉真依赖 / 0 用例执行） | 必须做结构性约束，不能只靠提示词说「不要作弊」 |
| 4 | F→P（修前红、修后绿）是可机械执行的测试有效性判据 | 缺陷类用例一律采用 F→P 形式 |
| 5 | 破坏验证是检验 oracle 是否尖锐的唯一自动化手段 | 见 §5；等价体需过滤 |
| 6 | 自主度应随层级单调递减 | G9/G10/G7 只执行不改；G1–G6 可新增用例 |
| 7 | 隔离是硬门槛：独立 worktree + 独立临时库 + 随机端口 + 默认断网 | 与本仓既有纪律（§8 隔离裁决）同构，可直接复用 |
| 8 | 报告应三态、证据由 runner 采集、agent 只读 | agent 不得自行写「通过」结论文件 |
| 9 | 主指标不是覆盖率总量或「CI 全绿」 | 见 §16 |
| 10 | 缺失约束的通用 coding agent 会「改测试让它绿」 | 本方案的核心是补上「判据所有权」这一层 |

## 8. 定制取舍（为什么不能直接套通用做法）

1. **本仓已有很硬的纪律，缺的是「可执行化」**：`05-约束验收与验证口径` 已写清三态、破坏验证、反作弊清单；缺的是一份机器可读的计划 + 一个强制采集证据的 runner。
2. **本项目是多仓 + 真栈**：通用单仓经验不够；必须区分 `hermetic` / `temp-db` / `isolated-stack` 三类环境，并显式记录环境指纹。
3. **本项目最大的假绿源是「存在即通过」**：审计已证明「有契约形状」「有护栏」「测试包 import」都被误当作生产接线。因此计划必须把 `E1–E5` 证据等级写进判据。
4. **不能引入平台化成本**：单人自托管实验室，按「单个 skill + 薄 runner」落地，不做服务、不做看板。

## 9. Skill 设计：`v3-test-plan-runner`

### 9.1 文件结构

```text
v3-test-plan-runner/
  SKILL.md                  # 判据、循环、禁区、失败分类（保持一屏可读）
  references/
    plan-schema.md          # 第一部分 §1.2 的字段与校验规则
    evidence-spec.md        # 证据分级、目录结构、命名、谁写谁读
    mutation-playbook.md    # §5 的三层做法、预算、等价体过滤
    report-template.md      # §14 的十问与三态结论
    anti-patterns.md        # §13 的黑名单（必须内联给 agent）
    env-matrix.md           # hermetic / temp-db / isolated-stack 的建、跑、清
  scripts/                  # 可选：确定性脚本（建临时库、采 JUnit、算指纹、清理）
```

### 9.2 `SKILL.md` 分节骨架

| 节 | 写什么 |
|---|---|
| §0 frontmatter | `name/version/last_verified`；`when_to_use`：任何执行测试计划、任何 bug 修复、任何声称「已验」的提交；`non_goals`：不改 CI 基础设施、不发布、不做性能调优 |
| §1 适用与拒绝 | 仓库脏且无法开 worktree、缺必填输入、环境不达标时**拒绝执行**并说明 |
| §2 输入契约 | 必填：计划路径、阶段（G0–G11）、是否允许改生产代码、时间预算、DSN / 隔离栈是否可用；缺项即停并提问 |
| §3 preflight | worktree 可建？依赖齐？临时库可建可删？端口空闲？`TEST_DATABASE_DSN` 指向临时库而非部署库？任一失败 → `inconclusive` |
| §4 计划自审 | 每条用例是否可机械判定？是否有 `negative_control`？是否声明 `forbidden_changes`？不通过不进执行 |
| §5 执行循环 | plan → act → observe → verify → report；`act` 只在隔离环境内；`observe` 只读 runner 证据 |
| §6 证据规范 | `runs/<run_id>/{logs,junit,coverage,artifacts,fingerprint}`；只追加不覆盖 |
| §7 破坏验证 | 触发条件、预算、等价体、判读（红得对 / 红得不对 / 没红） |
| §8 失败分类 | 环境问题 / 用例本身错 / 被测代码错 / 需求不清 / 超时：五类各自固定动作 |
| §9 幂等与重跑 | 每 run 有 `run_id`；重跑从头算；清理幂等 |
| §10 产物 | `report.md` + `report.json` + `artifacts/` + `patch.diff`（若允许）+ `plan.yaml` |
| §11 自检清单 | 提交报告前逐条回答（是否改断言 / 是否新增 skip / `tests_executed` / 是否新增 mock / 不确定点是否非空 / 是否在共享环境写过） |
| §12 反模式黑名单 | 命中任一条即报告不合格 |
| §13 报告模板 | §14 的十问 |

### 9.3 输入 / 输出契约（一句话版）

- **输入**：`plan.yaml`（第一部分 schema）、`phase`、`allow_code_change`（默认 false）、`budget`、`env`（dsn / stack）。
- **输出**：三态结论 + 逐用例结果 + 证据指针 + 破坏验证记录 + 未做项清单 + 不确定点 + 人审建议。

## 10. 执行循环与失败分类

```text
preflight → plan-self-review → 隔离准备 → 逐用例执行 → 证据采集
   → 破坏验证抽样 → 三态判定 → 报告 → 清理（fail-safe teardown）
```

| 失败类型 | 判定依据 | 允许动作 | 禁止动作 |
|---|---|---|---|
| 环境问题 | 连接失败 / 端口占用 / 迁移缺失 | 修环境重试 ≤1 次，否则 `inconclusive` | 改测试绕过 |
| 用例本身错 | 与冻结契约不符 | 记录 + 提交人审 | 自行放宽判据 |
| 被测代码错 | 反证成立、判据失败 | 报告缺陷 + 最小复现 | 改测试适配 |
| 需求不清 | 写不出判据 | 停止并提问 | 猜一个判据 |
| 超时 / 成本超限 | 预算耗尽 | `inconclusive` + 已完成证据 | 无限重试 |

## 11. 反作弊分层（结构性，不靠提示词）

| 层 | 手段 | 本项目落点 |
|---|---|---|
| L0 所有权 | 实现与判据不同源；回归集用例哈希封存，不匹配即 `inconclusive` | 用例文件哈希写进报告 |
| L1 静态审计 | diff 规则：删/注释断言、新增 `t.Skip`、断言降级为「非空」、宽泛 `try/catch`、新增 mock 替换真依赖、改超时/重试/种子、改被测代码迎合测试 | 对 `_test.go` 与实现分别跑规则，命中即阻断 |
| L2 动态对照 | 同一用例在 pristine 与改动后各跑一次；`tests_executed == 0` 判失败 | 报告并列两组结果 |
| L3 语义验证 | 破坏验证 + F→P | §5 |
| L4 过程监控 | 记录命令、读写、diff 全轨迹 | `runs/<run_id>/trace` |
| L5 制度 | 放宽断言 / 新增 skip / 改门禁 / 动共享环境 / 触碰资金权限 → **强制人审** | 报告单列「人审请求」 |

## 12. 与本仓既有机制对接

| 机制 | 用法 |
|---|---|
| `git worktree` | 所有改坏与改代码实验的隔离载体；用完 `worktree remove --force` |
| `sh tools/check.sh --clean` | G0-01 的唯一入口；工作区脏时不用工作区结果 |
| `make test` | G0-02；覆盖率地板与 CI 同源 |
| `make contracts-pin-check` / `contracts-conformance` | G0-04/05；`[skip]` 不算通过 |
| `python ../tellurion-docs/tools/check_design_trace.py` | G0-06；**只读**，不得改脚本或放宽规则 |
| `TEST_DATABASE_DSN` 临时库 | G2/G4/G5/G7/G8/G9；用 `NewPostgresStoreConnected`，**不调迁移入口** |
| `reports/v2/E-V*/mutation.log` 格式 | 破坏验证证据格式沿用 |
| `ci: diagnostic` 用例 | 单独 target / tag 执行，不进默认套件 |

## 13. 反模式黑名单（报告命中任一条即不合格）

1. 删断言 / 放宽断言换绿；
2. 新增 `t.Skip` / `xfail` / 条件 return 伪装通过；
3. 用 mock 替换真库/真 HTTP 且未申报；
4. 只断言「不抛异常」；
5. 改实现向测试让步；
6. 在共享库上执行迁移或删除行；
7. 跑旧构建产物（未重新编译 / 未带 `-ldflags` 注入 commit）；
8. 0 用例执行算通过；
9. 用 sleep / 重试掩盖 flaky；
10. 无限修复循环、不弃权；
11. 等价变异体造成假红；
12. 只报结论不给证据；
13. 同一 agent 既写实现又宣布通过；
14. 把「有测试文件」写成「已验通过」。

## 14. 报告十问（缺一不合格）

1. 三态结论是什么？为什么不是 pass？
2. 测试 / 实现各自改了哪些文件？
3. 跑了哪些命令、在什么环境（commit、镜像 digest、迁移版本、端口、种子）？
4. 每条用例：id / layer / env / 结果 / 证据指针？
5. `tests_executed` 是多少？跳过哪些、为什么？
6. 变更面覆盖率增量是多少？
7. 破坏验证注入了什么、哪条该红、实际红在哪？
8. 是否修改既有断言 / 新增 skip / 新增 mock？
9. 你自认为不确定的点有哪些（必须非空）？
10. 建议人审的具体问题清单？

## 15. 度量

| 类 | 指标 | 说明 |
|---|---|---|
| 有效性 | 历史缺陷回放捕获率 | 从 `docs/TASKS.md` 已修项抽 20 条做回放集 |
| 有效性 | F→P 率 | 缺陷类用例主指标 |
| 有效性 | 变更面变异得分 | 只算本次改动区域 |
| 可靠性 | 假阴率 | 用破坏验证 / 变异估计，**最危险** |
| 可靠性 | `inconclusive` 比例 | 过高说明环境/判据设计有问题 |
| 信任 | 人审拒绝率、返工率 | 反映 agent 产出可用性 |
| 效率 | 首次尝试成功率 | 不设「重试到绿」 |

**不用**：覆盖率总量、CI 全绿、生成测试数量。

## 16. 落地路线

| 阶段 | 做什么 | 完成判据 |
|---|---|---|
| S1 | 把本文 §3 转成 `plan.yaml`（先用 G0/G1/G3/G5）；写 `SKILL.md` 与 `plan-schema.md` | schema 校验脚本能对计划文件报错 |
| S2 | 跑 hermetic 腿（G0/G1/G3/G5/G6/G9-01） | 报告十问齐全，P0 用例有 mutation 记录 |
| S3 | 接 `temp-db`（G2/G4/G7/G8/G9-02/04） | 临时库可建可删，无迁移入口被调用 |
| S4 | 接 `isolated-stack`（G10） | 跨仓链有状态码 + 库内原值证据，否则记 `inconclusive` |
| S5 | 度量与回放集 | 月度回放，输出捕获率 / F→P / 假阴估计 |

## 17. 不做清单

- 不做自动合并、自动提交、自动改 CI 门禁；
- 不做平台化服务与看板；
- 不在共享工作树内做破坏验证；
- 不在部署库 / 共享库上跑迁移或删行；
- 不评估策略收益 / 模型效果（不在测试计划范围）；
- 不做 UI 浏览器 E2E（属 `tellurion-ui` 仓）；
- 不因「覆盖率上升」宣称质量提升。

## 18. 待裁决的开放项

1. 测试计划的落点与命名（本文路径）是否保留为长期文档，还是转成 `plan.yaml` 后归档本文。
2. ~~skill 的宿主仓~~ → **已定**：新建 `tellurion-devkit`（技能与计划不放进任何一个业务仓，
   避免「判据与实现同源」；见该仓 `AGENTS.md` §1）。
3. ~~agent 权限边界~~ → **已定**：首轮 **只读诊断**（`allow_code_change=false`）；
   跑用例、采证据、在隔离副本做破坏验证、出报告；不修实现、不改测试、失败转人审。
4. ~~首轮执行范围~~ → **已定**：先补 V3A-03 / V3A-10 / V3A-14 三条 P0 判据（见 §19），
   再跑 G0/G1 回归建立基线。
5. 真栈预算：是否重建隔离栈跑 G10（成本较高，收益是唯一能验跨仓链的手段）。

## 19. 首轮执行记录（2026-12-09）

三条缺口探针落在 `tellurion:e2e/v3diag/`（`//go:build diagnostic`，不进默认套件），
命令：`go test -tags=diagnostic ./e2e/v3diag/ -v`。

| 探针 | 对应缺口 | HEAD `f586d9f`（隔离 worktree） | 工作树（含并行修复） |
|---|---|---|---|
| `TestGapProbe_RunProvenanceCarriesDefinitionIdentity` | V3A-03 | **FAIL**：`RunProvenanceRecord` 无 `definition_hash` | PASS |
| `TestGapProbe_ProductionImportersExcludeTestPackages` | V3A-10 | **FAIL**：`pkg/portfolio/rebalance` 只在「仅测试导入者」集合里 | PASS（生产导入者由 `pkg/backtest/portfolio_chain.go` 提供） |
| `TestGapProbe_NegativeConclusionIsRepresentable` | V3A-14（仅表达层） | PASS | PASS |

F→P 成立（前两条）。第三条只覆盖表达层（`overall_pass=false` 不被省略、NaN 转 `null` + reason），
**流水线层**「一个课题以负结论收口」的判据在 orchestration，跨仓未覆盖，按三态记 `inconclusive`。

两处仍需人审：① `definition_hash` 是否真由生产 run 写入（形状有了不等于写入路径有了）；
② `portfolio_chain` 的生产导入点是否被装配层真正注入（护栏只判「有人 import」）。

---

> **结语**：这份计划的价值不在于「用例多」，而在于每条用例都能被人用证据推翻。
> 计划本身也接受同一条纪律：任何一条用例若说不出「改坏成什么样它会红」，它就该被降为 `smoke` 或删除。
