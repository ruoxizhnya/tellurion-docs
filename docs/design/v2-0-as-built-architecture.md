---
status: active
last-verified: 2026-11-30
verified-by: DOC-V2-AS-BUILT（2026-11-30）：按 12 仓 main 快照静态取证；未连接真实数据库核对表存在性
---

# Tellurion V2.0 As-Built 设计架构

> **文档性质**：as-built（按代码现状反推），不是目标愿景。每条关键结论都指到具体文件/行号；凡是"目标态"会显式标注。
>
> **代码快照**：2026-11-30，`main` 分支。

| 仓 | HEAD | 角色 |
|---|---|---|
| `tellurion` | `f68b050` | core：分析入口、回测引擎、结果/溯源真相 |
| `tellurion-contracts` | `61b45be` | 编译期契约：请求/响应、hash、ABI 常量 |
| `tellurion-kit` | `7251d9d` | 编译期公共库：HTTP、鉴权、DB、探针 |
| `tellurion-data` | `d619082` | 行情数据面：接入、归一、存储、数据集解析 |
| `tellurion-agent` | `b41f628` | AI 实验：explore、pipeline、生成链 |
| `tellurion-analytics` | `87c57f1` | 只读分析：指标参考实现、归因、敏感性、蒙特卡洛 |
| `tellurion-risk` | `dd9ed3b` | 风控规则、快照、事件、熔断、监控 |
| `tellurion-strategy` | `2965f82` | 策略资产生命周期：源码、编译、制品、promote、resolve |
| `tellurion-orchestration` | `08ff6d4` | 任务面：队列、租约、父作业、证据、产物账本 |
| `tellurion-broker` | `2fb1f63` | 执行网关：下单/撤单/账户/持仓/成交/结算 |
| `tellurion-ui` | `31bcb54` | 前端 SPA + nginx 静态托管与 `/api` 反代 |
| `tellurion-docs` | `2be9f37` | 架构/ADR/设计文档（本文件所在仓） |

引用约定：`仓:路径:行号`，例如 `tellurion:pkg/backtest/engine.go:595`。

**取证方法**：静态读代码/DDL/compose/服务卡，未连接真实数据库做表存在性核对；凡"表不存在"的判断均指**运行时迁移不创建**，不是对某个部署库的实测。行号以快照为准，代码移动后请按符号名搜索。

**目录**

- [0. 十句话结论](#0-十句话结论)
- [1. 高层设计](#1-高层设计)：拓扑 / 服务矩阵 / 同步路径 / 异步路径 / 鉴权 / 降级 / V2 落点
- [2. 各 Service 内部工作图](#2-各-service-内部工作图)：core / data / agent / analytics / risk / strategy / orchestration / broker / ui
- [3. 关键部位的 Data Schema](#3-关键部位的-data-schema)：run / result / trades·equity / provenance / artifacts / 扩展性
- [4. 本次发现并已订正的文档/代码不一致](#4-本次发现并已订正的文档代码不一致)：8 条全部订正，无需改代码或裁决
- [5. 下一步](#5-读这份文档的下一步)

---

## 0. 十句话结论

1. **12 个仓里只有 8 个 HTTP 服务 + 1 个 worker + 1 个静态前端**；`contracts`、`kit` 是编译期库，`docs` 无运行时。
2. **服务间协议只有两种**：HTTP/JSON（含 SSE 长连接）和 PostgreSQL（pgx）。没有消息队列、没有 gRPC；异步靠"数据库队列 + worker 租约"实现。
3. **真相边界分裂但清楚**：`tellurion` 拥有回测结果与输入身份；`tellurion-orchestration` 拥有任务生命周期；`tellurion-data` 拥有行情与数据版本；`tellurion-risk` / `tellurion-strategy` / `tellurion-agent` / `tellurion-analytics` 各自拥有自己的 schema。
4. **回测有两条路径**：legacy 同步（请求内跑完、请求内落库）和 `mode=async`（提交编排、worker 领取、结果面落库）。默认栈没起编排，异步直接 503；起了编排但没起 worker 时，作业停在 `pending`。
5. **AI explore 走的是同步回测**，不是异步作业：`HTTPBacktestRunner` 直接 `POST /api/backtest` 并要一份完整结果（`tellurion-agent:cmd/ai/http_runner.go:83-102`）。
6. **结果面是宽 JSONB，不是关系型明细表**：`run.backtest_results.result` 里同时装指标、`portfolio_values`、`trades`；没有 `trades`/`equity` 独立表。
7. **溯源是双账本**：core 写 `quant.run_provenance`（14 列：13 个身份/hash/参数列 + `created_at`，面向"同参复现"查询）；orchestration 写 `run.run_artifacts`（一组身份 hash + artifact 指针，面向任务证据）。
8. **可扩展性分层**：新增"同一数据类的新范围/新标的"接近零改动；新增"一类数据"要动 6 处；新增"一个可计算因子"**不是零改动**——库里的登记账本不驱动回测计算。
9. **鉴权不是一套**：core 是三态（有密钥 / 回环降级 / 显式放开），其余服务多数仍是"无密钥 + 回环即开放"；broker 只给写面加 token，读面靠端口隔离。
10. **文档与代码有 8 处可证实的漂移，已在本轮全部订正**；均为纯文档错误，没有需要改代码或登记裁决的项（详见 §4）。

---

## 1. 高层设计

### 1.1 运行时拓扑

```mermaid
flowchart TB
    subgraph Human["人"]
        UI["tellurion-ui<br/>nginx :8080<br/>SPA + /api 反代"]
    end

    subgraph Core["tellurion（core）"]
        API["analysis-service<br/>:8085 HTTP/JSON"]
        WK["worker<br/>无监听 / profile=orchestration-worker"]
    end

    subgraph Svc["独立服务"]
        DATA["data-service<br/>:8081"]
        AGENT["ai-service<br/>:8086"]
        RISK["risk<br/>:8089 / profile=full"]
        STRAT["strategy<br/>:8090 / profile=full"]
        ORCH["orchestration<br/>:8088 / profile=full"]
        ANALYTICS["analytics<br/>:8087 / profile=full"]
        BROKER["broker<br/>:8091"]
    end

    PG[("PostgreSQL :5432<br/>db=tellurion<br/>schemas: run / quant / public / market / ingest / risk / strategy / ai / analysis / broker")]

    UI -->|"HTTP /api/*"| API
    API -->|"反向代理 /api/{copilot,pipeline,explore,tools}"| AGENT
    API -->|"HTTP /datasets/*、/ohlcv/*、/api/sync/*"| DATA
    API -->|"POST /api/risk/resolve"| RISK
    API -->|"GET /api/strategies/{id}/resolve"| STRAT
    API -->|"HTTP /api/broker/*"| BROKER
    API -->|"POST /api/runs/jobs"| ORCH

    WK -->|"claim / heartbeat / result / artifacts"| ORCH
    WK -->|"HTTP 行情 + /datasets/resolve"| DATA
    WK -->|"HTTP /api/risk/resolve"| RISK
    WK --> PG

    AGENT -->|"POST /api/backtest（同步）"| API
    AGENT -->|"HTTP 日历 / 窗口 bars"| DATA
    AGENT --> PG

    ANALYTICS -->|"GET /api/backtest/{id}/report"| API
    ANALYTICS -->|"GET /datasets/*"| DATA
    ANALYTICS -->|"POST/GET /api/runs/parents（敏感性父作业）"| ORCH
    ANALYTICS --> PG

    RISK --> PG
    STRAT --> PG
    BROKER --> PG
    DATA --> PG
    ORCH --> PG
    API --> PG
```

关键事实：

- **UI 只连 core**。nginx 把 `/api` 整体反代到 `analysis-service:8085`（`tellurion-ui:deploy/nginx-spa.conf:32,54`）；AI 四族、数据同步进度也由 core 逐跳反代，不让浏览器跨服务。
- **core 启动依赖 broker**：`cmd/analysis` 装配期无条件构造执行通道，broker 不可用则 analysis 拒起（`tellurion:docker-compose.yml:107-115`；`tellurion:cmd/analysis/kernel_wiring.go`）。
- **默认栈只含** PG、data、analysis、agent、broker；risk/strategy/analytics/orchestration 在 `full` profile，worker 在 `orchestration-worker` profile（`tellurion:docker-compose.yml:386-388,464-465,495,520,555`）。
- **compose 里的发布端口**都带 `127.0.0.1:` 前缀；容器内绑 `0.0.0.0` 只用于 Docker 端口转发（`tellurion:docker-compose.yml:72-91`）。UI 不在 core compose 内，单独用镜像的 nginx `:8080`。
- **没有外部消息总线**。异步任务 = `run.backtest_jobs` 表 + `SKIP LOCKED` 领取 + 租约续期；事件回传 = risk 的批量 HTTP；审计 = `audit.message_log` 表。

### 1.2 服务/端口/职责/数据所有权

| 服务 | 监听 | 入口 | 主要出站 | 拥有 schema/表 | 运行时影响面 |
|---|---|---|---|---|---|
| `analysis-service` | `:8085` | UI、agent、analytics | data、risk、strategy、broker、orchestration、PG | `run.backtest_results`、`quant.run_provenance`、`quant.run_analysis_artifacts`、`quant.strategy_state`、`public.factor_*`、`market.index_daily` | `critical` |
| `worker` | 无 | orchestration 队列 | data、risk、PG | 写 `run.backtest_results`、`quant.run_analysis_artifacts` | 异步回测 |
| `data-service` | `:8081` | core、agent、analytics、人（运维） | 上游数据源、PG | `ingest.*`、`market.*`（25 张物理表） | 回测输入 `critical` |
| `ai-service` | `:8086` | 经 core 反代；少量直连 | core、data、LLM、PG | `ai.*` | `degrading`：AI 不可用不影响回测 |
| `risk` | `:8089` | core（run 前/事件回传）、人 | PG | `risk.*` | 开启 resolve 时回测 `critical` |
| `strategy` | `:8090` | core、编译 worker、人 | 编译服务、PG、制品目录 | `strategy.*` | 非空 `strategy_ref` 时关键 |
| `orchestration` | `:8088` | core、worker、analytics、人 | PG | `run.backtest_jobs`、`run.run_artifacts`、`run.batch_runs`、`run.walk_forward_reports` | 异步路径 `critical` |
| `analytics` | `:8087` | 人直连、core/data/orchestration 作为被调上游 | core、data、orchestration、PG | `analysis.*` | `none`：不在主回测链，core 不调它 |
| `broker` | `:8091` | core | PG（仅 ack 表）、柜台（当前 mock） | `broker.order_acks` | core 启动依赖 |
| `tellurion-ui` | `:8080` | 浏览器 | core | 无表 | `degrading`：只影响人操作 |

> `contracts` / `kit` 不监听端口：它们被编进各服务的二进制。跨仓共享靠**版本 pin**，不是网络调用。

### 1.3 同步路径

#### A. 同步回测（legacy，仍被 agent 使用）

```mermaid
sequenceDiagram
    participant C as 调用方（agent / 脚本 / UI）
    participant A as analysis-service :8085
    participant G as EngineRegistry
    participant E as backtest.Engine
    participant D as data-service :8081
    participant R as risk :8089
    participant P as PostgreSQL

    C->>A: POST /api/backtest（同步信封，无 mode=async）
    A->>A: 解析 market → kernel；ValidateRunSpec
    A->>G: Resolve(kernel)
    G-->>A: EngineRunner
    A->>E: RunBacktest(ctx, req)
    E->>D: /datasets/resolve + /api/v1/ohlcv/bulk + 日历
    D-->>E: bars / calendar / data_version
    E->>R: POST /api/risk/resolve（resolve_enabled 时）
    R-->>E: snapshot + risk_rules_hash
    E->>E: 日循环、撮合、指标
    E->>P: SaveRunProvenance（quant.run_provenance）
    A->>P: SaveBacktestResult（run.backtest_results）
    A-->>C: BacktestResponse（status 三值）
```

代码位置：

- 路由与模式判别：`tellurion:cmd/analysis/handlers_backtest.go:109-122`。
- 同步分支保留 `Deprecation: true` 响应头：`tellurion:cmd/analysis/handlers_backtest.go:188-192`。
- 内核路由 fail-closed：`tellurion:cmd/analysis/handlers_backtest.go:214-219`。
- 引擎入口：`tellurion:pkg/backtest/engine.go:595`。
- 结果面写入：`tellurion:pkg/storage/backtest_results.go:91-133`。

#### B. 数据同步（独立于回测）

```mermaid
sequenceDiagram
    participant U as UI / 运维
    participant A as analysis-service :8085
    participant D as data-service :8081
    participant W as data sync worker
    participant S as 上游数据源
    participant P as PostgreSQL

    U->>A: POST /api/sync/jobs
    A->>D: 反向代理 POST /api/sync/jobs
    D->>P: INSERT ingest.sync_jobs
    D-->>U: 202 job
    W->>P: 领取作业
    W->>S: Fetch（connector）
    W->>W: normalize + ETL + Validate/Gate/Dedup
    W->>P: BulkInsert → market.*（visible_at 闸门）
    U->>A: GET /api/sync/jobs/{id}/progress（SSE）
    A->>D: 透传 SSE
```

- 路由表：`tellurion-data:internal/httpapi/server.go:129-191`。
- 作业/worker：`tellurion-data:internal/sync/worker.go:35-140`。
- 写入映射：`tellurion-data:internal/store/write.go:151`。
- 可见性锚点：`tellurion-data:internal/schema/visible_at.go:14-44`。

### 1.4 异步回测路径

```mermaid
sequenceDiagram
    participant U as UI
    participant A as analysis-service :8085
    participant O as orchestration :8088
    participant W as worker
    participant D as data-service :8081
    participant R as risk :8089
    participant E as Engine
    participant P as PostgreSQL

    U->>A: POST /api/backtest {mode:"async", strategy_id, universe}
    A->>A: classifyBacktestRequest + ValidateRunSpec + buildAsyncRunSpec
    alt ORCHESTRATION_URL 未配置
        A-->>U: 503（无本地队列可回退）
    else 已配置
        A->>O: POST /api/runs/jobs
        O->>P: INSERT run.backtest_jobs
        O-->>A: 202 {job_id, status}
        A-->>U: 202 {job_id, queued}
        W->>R: POST /api/risk/resolve（进程启动时冻结 policy）
        W->>O: POST /api/runs/workers/{id}/claim
        O-->>W: run_spec + lease
        W->>W: 心跳 / 续租
        W->>D: /datasets/resolve + bulk bars
        W->>E: RunBacktest
        W->>P: SaveRunProvenance + SaveBacktestResult
        W->>O: POST /api/runs/jobs/{id}/result
        W->>O: POST /api/runs/jobs/{id}/artifacts（身份 hash + artifact 指针）
        U->>A: GET /api/backtest/{id}
        A->>P: read result + provenance
        A-->>U: 结果 / invalid_reasons / provenance
    end
```

- 无编排即 503，**没有第二真相**：`tellurion:cmd/analysis/handlers_backtest.go:143-151`。
- worker 循环：`tellurion:cmd/worker/main.go:173-188`；执行器写入结果面：`tellurion:internal/orchestrationworker/executor.go:135-150`。
- 编排 worker 路由：`tellurion-orchestration:internal/httpapi/workers.go:67-76`。
- 队列 DDL（两轴状态、租约、幂等键）：`tellurion-orchestration:internal/queue/ddl.go:20-62`。

**默认部署的真实行为**：`ORCHESTRATION_URL` 缺省为空（`tellurion:docker-compose.yml:185`），所以默认栈里 `mode=async` 直接 503；必须 `--profile full` 起编排、再显式注入 URL，异步链路才成立。worker 还要额外 `--profile orchestration-worker`。

**溯源不对称（as-built 缺口）**：worker 启动时确实从 risk 拉 policy 并 `SetRiskManager`（`tellurion:cmd/worker/main.go:86-90`），但**没有注入 `RiskRulesProvider`**（`:74-76` 注释明确"risk rules 取数口属 analysis 装配细节，worker 今天不搬"）。因此异步 run 的 `quant.run_provenance.risk_rules_hash` 走 `not_configured` 空值分支（`tellurion:pkg/backtest/provenance.go:103-110`），而同步 run 会写入真实 hash。这是当前实现的不对称，不是设计意图；判断"同参复现"时不能假设异步结果带规则身份。

### 1.5 鉴权与信任边界

| 面 | 机制 | 代码/配置 | 现状要点 |
|---|---|---|---|
| core HTTP | JWT（access/refresh）+ 角色 `viewer/trader/admin/service` | `tellurion:cmd/analysis/route_policy.go:21-150`；`tellurion:config/analysis-service.yaml:34-61` | 三态：有 `JWT_SECRET` 全闸；无密钥+回环 → 写面/受保护端点 503；显式 `AUTH_INSECURE*` → 放开并 WARN；非回环无密钥 → 拒起 |
| `POST /api/backtest` | `Service` 档，any-of：service 与原本可调的 trader/admin | `tellurion:cmd/analysis/route_policy.go:97-108` | service token **不能**等值于下单权 |
| 服务间 | `Authorization: Bearer <service token>` | risk/strategy/data/orchestration 的 policy 表 | 由 `issue_service_token.go` 签发 `role=service` |
| data-service | JWT 或回环开放 | `tellurion:docker-compose.yml:152-158` | 空 `JWT_SECRET` + `loopback-published` = 开放 |
| agent | 两态，必须显式 `AUTH_INSECURE=true` | `tellurion:docker-compose.yml:306-314` | 与 core 三态尚未对齐，compose 里仍写死 true |
| risk/strategy/analytics/orchestration | kit 启动闸；无密钥 + 回环发布 = 开放 | `tellurion:docker-compose.yml:476-482` 等 | full 四仓的三态改造尚未落地 |
| broker | 仅写面校验 `BROKER_SERVICE_TOKEN` | `tellurion-broker:internal/httpapi/httpapi.go:70-98` | 未设 token → 写面 503；**读面（查单/持仓/成交/结算）无 token**，靠端口隔离 |
| UI | 不自带鉴权，登录换 core token | `tellurion-ui:SERVICE.md:62-66` | 凭据失效回登录；无本地假数据兜底 |

### 1.6 降级矩阵（as-built）

| 故障 | 回测同步 | 回测异步 | 其它 | 依据 |
|---|---|---|---|---|
| data-service 不可达 | 失败（取数/溯源解析失败） | worker 失败，`result_status=failed` | 同步作业失败 | `tellurion:pkg/backtest/dataset_version.go:21-37`；`provenance.go:237-245` |
| data-service 未接线 | 可跑，`data_version` 记空并标 `not_configured` | 同左 | — | `dataset_version.go:103-121` |
| data 无版本登记 | 可跑，标 `unregistered`（WARN） | 同左 | — | 同上 |
| risk 开启 resolve 且不可达 | run 失败（拒绝无规则身份的结果） | 同左 | 事件/监控不可用 | `tellurion:pkg/backtest/provenance.go:206-213` |
| risk resolve 关闭 | 用代码内置默认策略；provenance 记空 hash | 同左 | — | `analysis-service.yaml:171-192` |
| 非空 `strategy_ref` 且 strategy 关闭/不可达 | 拒绝（fail-closed） | 同左 | 内置策略不受影响 | `tellurion:cmd/analysis/wiring/strategy_asset.go:135` |
| orchestration 缺失 | 不受影响 | **503** | 批量/走查不可用 | `handlers_backtest.go:143-151` |
| worker 缺失 | 不受影响 | 作业停在 `pending` | — | `handlers_backtest.go:176-184` |
| broker 不可达 | **core 启动失败**（装配期依赖） | 同左 | — | `docker-compose.yml:107-115` |
| analytics 不可达 | 不受影响 | 不受影响 | 报告/归因/敏感性不可用 | `SYSTEM-DESIGN.md:81`；服务卡 `impact:none` |
| agent 不可达 | 不受影响 | 不受影响 | core 的 AI 反代 502 | `tellurion:cmd/analysis/handlers_ai_proxy.go` |
| PG 不可达 | `/healthz` 仍 200；`/readyz` 503；业务失败 | 同左 | 全部失败 | `tellurion:docs/openapi.yaml:120-123` |
| UI 不可达 | 不受影响 | 不受影响 | 人无法操作 | `tellurion-ui:SERVICE.md:87` |

### 1.7 V2.0 在主链上的落点

| V2 能力 | 现状 | 证据 |
|---|---|---|
| 数据版本身份 `1d:<水位>+n=<行数>#c=<指纹>` | 已落地；解析失败不猜语义 | `tellurion-data:internal/serving/version.go:11-34` |
| dataset / run_spec 双 hash | 已落地；日历哈希与 data 侧对拍 | `tellurion-contracts:engine/provenance.go:152-178,192-237` |
| 编排任务面 + 租约 + 证据 | 已落地 | `tellurion-orchestration:internal/queue/ddl.go:27-82` |
| 结果面单一写者 | worker 写；core 本地 `backtest_jobs` 已退役 | `tellurion:cmd/worker/main.go:159-163` |
| 分析产物扩展面 | `quant.run_analysis_artifacts`（`kind` 可扩展） | `tellurion:pkg/storage/analysis_artifacts.go:41-52` |
| UI 溯源展示、环境失败列 | 已落地：`ProvenancePanel` 读 `/api/backtest/{id}/provenance`；审阅页环境失败单列 | `tellurion-ui:web/src/components/backtest/ProvenancePanel.vue:2-49`；`web/src/components/review/VerdictBars.vue:24-46` |
| 订单/成交/持仓持久化 | **目标表未建**（内存 mock + ack 表） | `tellurion-broker:docs/db-schema.md:81-82` |
| analytics 进主链 | **未进**：core 权威、analytics 只读参考 | `SYSTEM-DESIGN.md:81` |

---

## 2. 各 Service 内部工作图

### 2.1 core / analysis-service

**入口**：Gin `:8085`；`/healthz` 存活、`/readyz` 就绪（`tellurion:cmd/analysis/main.go:359-363`）。

```mermaid
flowchart TB
    A["HTTP 请求"] --> B{"路径族"}
    B -->|"/api/backtest"| C["BacktestHandler"]
    B -->|"/api/factor-analytics"| F["FactorAnalyticsHandler"]
    B -->|"/api/sync/*、/api/{copilot,pipeline,explore,tools}"| X["反向代理"]
    B -->|"/api/evidence、/api/ohlcv"| X
    C --> D{"同步 or 异步"}
    D -->|"同步"| E["EngineRegistry.Resolve → Engine.RunBacktest"]
    D -->|"mode=async"| O["buildAsyncRunSpec → orchestration Submit"]
    E --> P1["marketdata HTTPProvider"]
    P1 --> DS["data-service"]
    E --> R["risk resolve（可选）"]
    E --> S["strategy resolve（非空 ref 时）"]
    E --> G["日循环：信号→撮合→组合→指标"]
    G --> H["provenance sink"]
    H --> PG1[("quant.run_provenance")]
    G --> R1[("run.backtest_results")]
    O --> OR[("run.backtest_jobs（编排仓）")]
    X --> EXT["data / ai-service"]
```

**主链路（同步）**：

1. `POST /api/backtest` 先按形状判别同步/异步，混用字段 400（`handlers_backtest.go:119-126`）。
2. 同步分支把 `market` 解析成内核名，未登记市场 400 点名，不静默回退（`:202-207`）。
3. `ValidateRunSpec` 拒绝未知 `engine_params`（`:210-213`）。
4. `EngineRegistry.Resolve` 未注册内核直接 400（`:214-219`）。
5. 引擎内：取日历/票池 → 复权锚点 → 写 provenance → 日循环 → 指标/结果（`engine.go:595,1189,1224,1421-1434`）。
6. 结果写 `run.backtest_results`，并发/重试按 `run_id` 覆盖，保留首次 `created_at`（`backtest_results.go:86-133`）。

**异步链路**：只提交任务，不执行；`tasks == nil` 时 503（`handlers_backtest.go:143-151`）。

**读面**：`GET /api/backtest/{id}`、`/{id}/monitor`、`/{id}/report`、`/{id}/trades`、`/{id}/equity`、`/{id}/export/{format}`、`/compare`、`/{id}/provenance`（`handlers_backtest.go:340-509`；`handlers_backtest_provenance.go:70`）。`trades`/`equity` 是从结果 JSONB 里切数组，不查独立表。

**落库**：`run.backtest_results`、`quant.run_provenance`、`quant.run_analysis_artifacts`、`quant.strategy_state`、`public.factor_definitions/factor_registrations`、`market.index_daily`。

### 2.2 data-service

**入口**：`net/http` + Go 1.22 ServeMux，`:8081`；探针只有 `/healthz`/`/readyz`，`/health` 已摘除（`server.go:129-136`）。

```mermaid
flowchart TB
    A["GET /datasets/resolve"] --> B["serving.Aggregator.Resolve"]
    B --> C["calendar / universe / bars / version ports"]
    C --> PG[("market.* + ingest.*")]
    B --> D["universe_hash + calendar_hash + dataset_snapshot_hash"]
    D --> E["data_version 1d:...+#c=..."]
    E --> F["JSON 响应"]
    A2["GET /datasets/{hash}"] --> G["读快照 / 导出"]
    G --> PG
    W["POST /api/sync/jobs"] --> Q[("ingest.sync_jobs")]
    Q --> WK["sync worker"]
    WK --> F1["connector.Fetch"]
    F1 --> N["normalize（PIT / 频率聚合）"]
    N --> AS["assembly：Validate/Gate/Dedup"]
    AS --> S["store.BulkInsert"]
    S --> PG
```

**读链**：

- `/datasets/resolve`：解析票池、窗口、频率、版本、日历、复权锚点，算 `dataset_snapshot_hash`（`internal/serving/aggregator.go:84-178`）。
- 版本四段：`<频率>:<水位>+n=<行数>#c=<内容指纹>`；内容指纹补"改一行不改水位/行数"的盲区（`version.go:11-34`）。
- `/datasets/{hash}` 读快照；`/datasets/{hash}/export` 只读导出（ADR-042）（`server.go:139-143`）。

**写链**：

- 数据点的唯一写面 `POST /ingest/points`，归一后的点进入装配闸门（`server.go:144-146`）；原文证据另走 `POST /api/ingest/raw` 与读面 `/api/evidence`（`server.go:148-153`），不在 sync worker 内写。
- 作业/调度：`POST/GET /api/sync/jobs`、`/progress`（SSE）、`/workers`、`/scheduler/stats`、`/schedules`（`server.go:171-190`）。
- 25 张物理表：`TableNames()`（`internal/schema/schema.go:38-65`）。
- A 集 12 张加 `visible_at`；B 集用现成 `as_of`；C 集显式豁免（`visible_at.go:5-56`）。
- 新类型写入必须登记 `ConnectorDeclaration`（DataType/TimeSemantics/VisibleField/Frequency）并补 `writeSpecs`（`internal/ingest/declaration.go:37-48`；`internal/store/write.go:151`）。

**降级**：未接上游时 sync job 失败；回测侧仍可按已有历史数据跑，但 `/datasets/resolve` 失败会让 core run 失败。

### 2.3 agent / ai-service

**入口**：Gin `:8086`；core 反代 `/api/{copilot,pipeline,explore,tools}`（`tellurion:cmd/analysis/handlers_ai_proxy.go:17-20,73-77`）。

```mermaid
sequenceDiagram
    participant UI as 浏览器（经 core）
    participant AG as ai-service :8086
    participant PL as pipeline
    participant BR as HTTPBacktestRunner
    participant CORE as analysis-service
    participant DATA as data-service
    participant AI as LLM
    participant P as PG（ai.*）

    UI->>AG: POST /api/explore/runs
    AG->>AG: 建 run 状态 + goroutine
    AG->>PL: Execute / ExecuteAsync
    PL->>AI: 生成策略/参数（可选）
    PL->>BR: RunBacktestWithParams
    BR->>CORE: POST /api/backtest（同步信封）
    CORE-->>BR: BacktestResponse
    BR-->>PL: domain.BacktestResult
    PL->>P: ai.experiments（每次尝试）
    AG-->>UI: GET /runs/{id}/stream（SSE）
    UI->>AG: steer / ask / mark
    AG->>P: ai.explore_marks / adoption_ledger
```

- 路由：`POST /api/explore/runs`、`GET /runs/{id}`、`GET /runs/{id}/stream`、`POST /runs/{id}/stop`、`steer`、`attempts/{seq}/ask`、`attempts/{seq}/mark`、`GET /review/pending`（`tellurion-agent:cmd/ai/handlers_explore.go:245-260`）。
- 管线执行：`pipeline.Execute`（`pkg/ai/pipeline/pipeline.go:383`）；控制循环：`loop.Controller.Run`（`pkg/ai/loop/loop.go:251`）。
- 回测适配：`HTTPBacktestRunner.run` 用同步请求；若响应是 `pending/running` 且无结果，直接报"没有可用结果"，**不轮询作业**（`cmd/ai/http_runner.go:83-102`）。
- 取数：`windowBars` 直连 data-service；实验日志/成本/干预台账落 `ai.*`（`cmd/ai/main.go:113-119,167`；`docs/db-schema.md:19-31`）。
- 因子工具：无因子计算能力时显式 `ErrFactorCapabilityUnavailable`，不做假实现。

**降级**：agent 挂了只影响 AI 实验；core 的 AI 反代返回 502，回测/风控/交易不受影响。

### 2.4 analytics

**入口**：`net/http` `:8087`；8 个分析端点全部 `requireAuth`（`internal/httpapi/api.go:62-72,96-99`）。

```mermaid
flowchart TB
    A["POST /api/analysis/{metrics|benchmark|attribution|sensitivity|montecarlo|correlation}"] --> B["analysis.Service"]
    B --> C["读 run 结果 / 基准 / 行情"]
    C --> R1["core GET /api/backtest/{id}/report"]
    C --> R2["data GET /datasets/resolve + /datasets/{hash}"]
    C --> R3["orchestration POST/GET /api/runs/parents（敏感性）"]
    B --> D["纯函数计算（无时钟/随机，MC 必带 seed）"]
    D --> E["PutReport + 子表"]
    E --> PG[("analysis.reports / sensitivity_runs / mc_runs / attribution")]
    A2["GET /reports/{id}、/export"] --> PG
```

- 上游：core 报告读面 `GET /api/backtest/{id}/report`（`internal/upstream/upstream.go:130`）；data 的 `/datasets/*`（`:260-273`）。
- 表：`analysis.reports`、`analysis.benchmarks`、`analysis.sensitivity_runs`、`analysis.mc_runs`、`analysis.attribution`（`docs/db-schema.md:18-24`）。
- 结果不可变：应用层同键同内容 no-op、异内容冲突；DB 触发器兜底（`docs/db-schema.md:28`）。
- **不在主回测链**：core 仍是指标权威；analytics 只提供只读参考、报告/导出（`SYSTEM-DESIGN.md:81`）。

**降级**：analytics 不可用不影响回测；敏感性父作业依赖 orchestration，编排缺失时该端点失败。

### 2.5 risk

**入口**：`net/http` `:8089`；路由表与 policy 表双向对拍（`internal/httpapi/api.go:75-109`）。

```mermaid
flowchart TB
    A["POST /api/risk/rules"] --> B[("risk.rule_defs")]
    A2["PUT /rules/{id}"] --> C[("risk.rule_revisions（draft）")]
    A3["POST /rules/{id}/approve"] --> C
    C --> D["active revision"]
    D --> E["POST /api/risk/resolve"]
    E --> F["canonical snapshot JSON"]
    F --> G[("risk.rule_snapshots（内容寻址）")]
    G --> H["返回 snapshot + risk_rules_hash"]
    I["POST /api/risk/events（core 异步回传）"] --> J[("risk.risk_events")]
    J --> K["GET monitor/exposure、alerts、evaluate"]
    L["POST /api/risk/breakers"] --> M[("risk.circuit_orders")]
```

- 规则/版本/快照：`risk.rule_defs` / `rule_revisions` / `rule_snapshots`（`docs/db-schema.md:17-19,32-36`）。
- 快照内容寻址：`risk_rules_hash` 为主键；同 hash 不同内容拒收（`:32-36`）。
- 事件：`risk.risk_events` 主键 `(run_id, order_id, event_seq)`，批量事务，重复算 duplicate（`:21,42-49`）。
- 熔断：`risk.circuit_orders` 幂等键 `breaker_id`（`:22,50-52`）。
- `risk.limits` 是遗留空表，限额真相在 `rule_snapshots.rules[].params`（`:20,40-41`）。

**与 core 的边界**：core 只拿快照 + hash，裁决仍在 core 进程内；`risk_rules_hash` 进 `run_spec_hash`（`tellurion:pkg/backtest/provenance.go:206-213`；`tellurion:cmd/analysis/wiring/risk_rules.go:46`）。事件回传 `events_enabled` 出厂 **false**，默认栈不产生 `risk.risk_events` 写入（`tellurion:config/analysis-service.yaml`）。

### 2.6 strategy

**入口**：`net/http` `:8090`；5 条公开读 + 8 条受保护写 + 2 个探针（`internal/httpapi/api.go:56,112-133`）。

```mermaid
flowchart TB
    A["POST /api/strategies"] --> B[("strategy.strategy_definitions")]
    C["PUT /{id}/source"] --> D[("strategy.strategy_versions（version_hash）")]
    E["POST /{id}/build"] --> F[("strategy.strategy_build_jobs（queued）")]
    F --> G["编译服务"]
    G --> H["POST /internal/.../artifacts"]
    H --> I[("strategy_artifacts + artifact_blobs")]
    H --> J["POST /internal/.../builds/{job_id}（succeeded/failed）"]
    I --> K["POST /versions/{hash}/validate"]
    K --> L["POST /versions/{hash}/promote"]
    L --> M[("strategy_promotions（append-only）")]
    N["GET /api/strategies/{id}/resolve"] --> O["active artifact + audit"]
    O --> P["core strategy gate"]
```

- 13 个业务端点 + 探针：`api.go:56,114-132`。
- 表：definition / version / artifact / blob / build job / promotion（`docs/db-schema.md:20-23`）。
- 激活约束：builtin 允许 `active_version_hash` 非空而 `active_artifact_hash` 为空；wasm/so 必须同时有 artifact（`docs/db-schema.md:26-29`）。
- 制品内容寻址：`(strategy_id, artifact_hash)`，同版本同工具链不允许第二份字节（`:31-33`）。
- 编译失败码是机器可读枚举（`compile_failed` / `compile_unavailable` / `payload_too_large` / `artifact_invalid` / `compile_timeout`）（`:36-37`）。

**与 core 的边界**：core 内置策略在本地 registry；非空 `strategy_ref` 只走 strategy `resolve` 取身份，未推进/无审计即拒绝（`tellurion:cmd/analysis/wiring/strategy_asset.go:135`）。

### 2.7 orchestration

**入口**：`net/http` `:8088`；任务面 + worker 面 + 父作业/回放/证据/产物（`internal/httpapi/api.go:146-175`）。

```mermaid
sequenceDiagram
    participant C as core / analytics
    participant O as orchestration
    participant P as PG
    participant W as worker

    C->>O: POST /api/runs/jobs（idempotency_key + run_spec）
    O->>P: INSERT run.backtest_jobs（request_hash/canonical）
    O-->>C: 202
    W->>O: POST /api/runs/workers（注册能力）
    W->>O: POST /api/runs/workers/{id}/claim
    O->>P: UPDATE ... WHERE status='pending' SKIP LOCKED
    O-->>W: run_spec + lease_until
    W->>O: POST /api/runs/jobs/{id}/lease（续租）
    W->>O: POST /api/runs/jobs/{id}/result
    O->>P: 更新 status/result_status/result_uri
    W->>O: POST /api/runs/jobs/{id}/artifacts
    O->>P: UPSERT run.run_artifacts
    C->>O: GET /api/runs/{id}/provenance
    O->>P: read backtest_jobs ⋈ run_artifacts
```

- 路由：`POST/GET /api/runs/jobs`、`GET/DELETE /api/runs/jobs/{id}`、`POST /api/runs/parents`、`POST /api/runs/replays`、`GET /api/runs/{rest...}`、`POST /api/runs/jobs/{id}/artifacts`、`POST /api/runs/jobs/{id}/correlation-evidence`（`api.go:146-170`）。
- worker 面：`GET/POST /api/runs/workers`、`heartbeat`、`claim`、`drain`、`lease`、`result`、`cancel-ack`（`workers.go:67-76`）。
- 任务两轴状态：`status`（pending/running/cancelling/completed/failed/cancelled）+ `result_status`（completed/invalid/failed，可空）（`queue/ddl.go:27-48`）。
- 幂等：`idempotency_key` 唯一；`request_hash = sha256(request_canonical)`，避免 JSONB 数字规范化导致同请求不同 hash（`queue/ddl.go:20-32,49-51`）。
- 产物冻结最小集：身份 hash + artifact 指针，不存 `status`（`queue/ddl.go:64-82`）。
- 批量/走查：`run.batch_runs`、`run.walk_forward_reports`（`queue/ddl.go:84-110`）。

**边界**：编排只派活、不解释结果；结论只在 core 结果面（`SYSTEM-DESIGN.md:81`）。

### 2.8 broker

**入口**：`net/http` `:8091`；路由挂在 `/api/broker/`（`internal/httpapi/httpapi.go:69-81`）。

```mermaid
flowchart TB
    A["POST /api/broker/orders"] --> B["requireToken（写面）"]
    B --> C["gateway.PlaceOrder"]
    C --> D["Mock 撮合（内存 map/Fills）"]
    D --> E[("broker.order_acks（幂等映射）")]
    F["GET /orders/{id}、/positions、/account、/fills、/settlement"] --> G["读面（无 token，端口隔离）"]
    G --> D
    H["DELETE /orders/{id}、POST /emergency-flatten"] --> B
```

- 写面：下单/撤单/紧急平仓；读面：查单、持仓、账户、成交、结算（`httpapi.go:72-79`）。
- 写鉴权：未设 `BROKER_SERVICE_TOKEN` → 503 `writes_disabled`；token 不匹配 → 401（`:83-98`）。
- 幂等：`(AccountID, ClientOrderID)` + `AckStore.Reserve` 原子判定（`tellurion-broker:docs/db-schema.md:76`）。
- 数据：订单/成交/持仓在 Mock 内存，**没有 DDL**；唯一表 `broker.order_acks` 只存幂等映射（`:81-83`）。
- `EmergencyFlatten` 当前未实现，返回 `not_supported`，不伪造成功（`:77`）。

**与 core 的边界**：core 的 `pkg/brokerhttp` 调 broker；`BROKER_CHANNEL=mock|live` 必须显式声明，启动时用 `/version.channel` 对拍，live 对 mock 拒绝启动（`tellurion:config/analysis-service.yaml:23-32`）。

### 2.9 UI

**入口**：nginx `:8080`；静态 SPA + `/api` 反代（`tellurion-ui:deploy/nginx-spa.conf:32,54`）。

```mermaid
flowchart TB
    A["浏览器"] --> B["nginx :8080"]
    B -->|"静态资源"| C["Vue SPA"]
    B -->|"/api/*"| D["analysis-service :8085"]
    C --> E["router：/login、/、/backtest、/backtest/compare、/walkforward、/paper-trading、/screener、/strategy-lab、/explore、/review、/data-sync、/alerts、/compliance、/system-admin、/evidence、/factors"]
    E --> F["api client（同源，无 baseURL 跨域）"]
    F --> B
    D --> G["core 内部链路 / 反代"]
```

- 路由清单以 `web/src/router/index.ts:9-134` 为准；核心页面：回测（含对比）、走查、模拟盘、选股、策略实验室、AI 探索、审阅、数据同步、告警、合规、系统管理、证据、因子、登录。
- 前端不直连 data/agent/analytics/risk/strategy/orchestration；所有请求同源打到 core，core 再反代。
- 无本地假数据兜底；凭据失效回登录（`SERVICE.md:64`）。
- 不自带探针；可用性 = 静态资源 + core `/api`（`SERVICE.md:71`）。

**降级**：UI 挂只影响人操作，已提交作业继续跑。

---

## 3. 关键部位的 Data Schema

### 3.1 回测数据总览

```mermaid
erDiagram
    run_backtest_jobs ||--o| run_run_artifacts : "1:0..1（身份 hash 证据）"
    run_backtest_jobs ||--o| run_backtest_results : "1:0..1（按 run_id 对齐，无外键）"
    run_backtest_results ||--o| quant_run_provenance : "1:0..1（按 run_id 对齐，无外键）"
    run_backtest_results ||--o{ quant_run_analysis_artifacts : "1:N（run_id + kind）"
    run_backtest_results ||--o{ quant_strategy_state : "1:N（run_id；PK 是 strategy_id+run_id+shard_key）"

    run_backtest_jobs {
        text id PK
        text idempotency_key
        char request_hash
        jsonb request_json
        text request_canonical
        text status
        text result_status
        int priority
        int attempts
        text worker_id
        timestamptz lease_until
        text result_uri
    }
    run_backtest_results {
        varchar run_id PK
        varchar result_status
        jsonb result
        text error_message
        timestamptz created_at
        timestamptz finished_at
        timestamptz detail_purged_at
    }
    quant_run_provenance {
        varchar run_id PK
        varchar run_spec_hash
        varchar dataset_snapshot_hash
        varchar artifact_hash
        varchar version_hash
        text strategy_ref_input
        jsonb params_json
        varchar params_hash
        bigint seed
        varchar kernel
        varchar engine_version
        varchar fill_timing
        varchar risk_rules_hash
    }
    quant_run_analysis_artifacts {
        varchar run_id PK
        varchar kind PK
        varchar dataset_hash
        varchar artifact_hash
        jsonb payload
    }
    run_run_artifacts {
        text run_id PK
        text strategy_ref
        text dataset_snapshot_hash
        text risk_rules_hash
        text artifact_uri
        text artifact_hash
        text version_hash
        text run_spec_hash
        text params_hash
        jsonb params_json
        bigint seed
        text kernel
        text engine_version
        text fill_timing
    }
    quant_strategy_state {
        text strategy_id PK
        text run_id PK
        text shard_key PK
        timestamptz ts
        bytea state
        text state_schema_version
        text artifact_hash
        text abi_version
        text run_identity_hash
    }
```

> 注意：这些表之间**没有数据库外键**（除 `run.run_artifacts → run.backtest_jobs`）。跨库归属导致不能建 FK，一致性靠写路径和读路径的联表条件保证。

### 3.2 任务面：`run.backtest_jobs`

DDL：`tellurion-orchestration:internal/queue/ddl.go:27-48`。

| 列 | 作用 |
|---|---|
| `id` | run_id，全链路主键 |
| `idempotency_key` | 提交幂等；唯一部分索引（`WHERE NOT NULL`） |
| `request_hash` | `sha256(request_canonical)`，身份字节锚点 |
| `request_json` | JSONB，可查询；**不能**拿来复算 hash（数字会被规范化） |
| `request_canonical` | 原始 canonical 字节，读路径复算 hash 用 |
| `status` | 生命周期：pending/running/cancelling/completed/failed/cancelled |
| `result_status` | K9 三值：completed/invalid/failed；`NULL` = 还没结论 |
| `priority`/`attempts`/`max_attempts` | 调度与重试 |
| `worker_id`/`lease_until` | 领取与租约；过期可被重新领取 |
| `cancel_requested` | 协作式取消 |
| `result_uri` | 结果指针；worker 写 `backtest:<run_id>`，读方按 run_id 走 core，不解析该串（`tellurion:internal/orchestrationworker/executor.go:178-182`） |

领取顺序：`priority DESC, created_at ASC, id ASC`，部分索引只覆盖 `status='pending'`（`ddl.go:52-59`）。

### 3.3 结果面：`run.backtest_results`

DDL：`tellurion:pkg/storage/backtest_results.go:43-58`（Migration 063；`finished_at`/`detail_purged_at` 由后续迁移追加，读写 SQL 见 `:111-124`）。

| 列 | 作用 |
|---|---|
| `run_id` | 主键；与任务面/溯源面按值对齐 |
| `result_status` | CHECK 三值 |
| `result` | `BacktestResponse` 的 JSONB；**明细和指标在同一列** |
| `error_message` | 只装真实错误；`invalid` 不在这里 |
| `created_at` / `updated_at` | 首次写入 / 最近重写 |
| `finished_at` | 完成时刻（保留期按它算） |
| `detail_purged_at` | 明细已清理标记；区分"从未有明细"与"已按策略清理" |

`result` 里装的是 `contracts.BacktestResponse`（`tellurion-contracts:engine/contracts.go:239-303`）：

| 组 | 字段 |
|---|---|
| 身份/状态 | `id`、`status`、`strategy`、`strategy_git_hash`、`start_date`、`end_date`、`started_at`、`completed_at`、`error` |
| 指标 | `total_return`、`annual_return`、`sharpe_ratio`、`sortino_ratio`、`max_drawdown`、`max_drawdown_date`、`win_rate`、`total_trades`、`win_trades`、`lose_trades`、`avg_holding_days`、`calmar_ratio` |
| 明细 | `portfolio_values[]`、`trades[]`、`stock_pool[]`、`initial_capital` |
| 口径/质量 | `fill_timing`、`invalid_reasons[]`、`universe_max_size`（指针：`nil`=未评估，`0`=明确为空）、`known_bias[]` |

**关键设计**：

- `trades` / `equity` **不是独立表**，是结果 JSON 的数组。`GET /{id}/trades`、`/{id}/equity` 只是切数组，因此无法对单笔成交做 SQL 关联/聚合。
- `status` 三值是唯一成功判据；`invalid` 是"跑完了但结果无效"，不进 `error`。
- `universe_max_size` 用指针区分"未知"和"空票池"，避免把未知编码成 0 制造假红灯。

### 3.4 溯源面：`quant.run_provenance`

DDL：`tellurion:pkg/storage/run_provenance.go:42-62`。

| 列 | 作用 |
|---|---|
| `run_id` | 主键 |
| `run_spec_hash` | 全部决定性输入的指纹；同参复现查询走它的索引 |
| `dataset_snapshot_hash` | 数据快照身份（六分量） |
| `artifact_hash` | 策略制品字节身份；内置策略为空串 |
| `version_hash` | 人读版本标签；不是执行真相 |
| `strategy_ref_input` | 调用方输入的 strategy_ref 原文 |
| `params_json` / `params_hash` | 生效参数（默认 ⊕ 覆写）及其 hash |
| `seed` | 随机源；默认 0 且必须显式 |
| `kernel` / `engine_version` | 实际执行内核与引擎版本 |
| `fill_timing` | 成交时点口径；空值 = 未知（历史结果） |
| `risk_rules_hash` | 规则快照身份 |

**幂等边界**：同 `run_id` 且四 hash 全同 → 允许重写；任一 hash 不同 → `ErrRunProvenanceConflict`（`run_provenance.go:64-97`）。这是"同 hash 不同结果"的最后防线。

**hash 组合**：

```mermaid
flowchart LR
    U["universe 集合"] --> UH["universe_hash"]
    W["窗口 start/end"] --> DH
    F["频率"] --> DH
    V["data_version"] --> DH
    CAL["交易日轴（保序）"] --> CH["calendar_hash"]
    ADJ["复权口径 + 锚点摘要"] --> DH
    UH --> DH["dataset_snapshot_hash"]
    CH --> DH
    S["start/end/capital/risk_free"] --> RSH
    A["artifact_hash + version_hash + 生效参数"] --> RSH
    P["票池/index"] --> RSH
    FT["fill_timing"] --> RSH
    K["kernel + engine_version"] --> RSH
    FEE["费用/滑点/交易规则"] --> RSH
    RR["risk_rules_hash"] --> RSH
    DH --> RSH["run_spec_hash"]
    ADJ2["复权锚点 digest 集合"] --> RSH
    SEED["seed"] --> RSH
```

- `DatasetSnapshotInput` 六分量：票池、窗口、频率、`data_version`、`calendar_hash`、`adjustment_basis`（`tellurion-contracts:engine/provenance.go:152-178`）。
- `RunSpecInput` 把 dataset hash、risk hash、artifact、参数、费用、交易规则、锚点、seed 全部纳入（`:192-237`）。
- **为什么 calendar 必须进 dataset hash**：日历补一个节假日但 OHLCV 没变，T 的推进序列会变、结果会变（`:110-116`）。
- **为什么锚点进 run_spec 而不是 dataset**：锚点按 run 区间冻结，换区间就换一组锚点（`:131-140`）。

### 3.5 证据面：`run.run_artifacts`

DDL：`tellurion-orchestration:internal/queue/ddl.go:64-82`。主键 `run_id`，外键到 `run.backtest_jobs(id)`；存一组身份 hash（run_spec / dataset / risk / artifact / version / params）+ artifact 指针 + 参数/种子/内核，**不存 status**。

与 `quant.run_provenance` 的关系：**双账本，不是重复**。

| 维度 | `quant.run_provenance`（core） | `run.run_artifacts`（orchestration） |
|---|---|---|
| 面向 | 同参复现、结果解释 | 任务证据、跨服务读面 |
| 主键 | `run_id` | `run_id`（FK 到 job） |
| 额外 | `strategy_ref_input`、`risk_rules_hash`、`fill_timing` | `artifact_uri`、`params_json`、`seed` |
| 写入者 | core 引擎（同步）/ worker（异步） | worker 经 orchestration API |
| 读面 | `GET /api/backtest/{id}/provenance` | `GET /api/runs/{id}/provenance` |

### 3.6 扩展面：`quant.run_analysis_artifacts`

DDL：`tellurion:pkg/storage/analysis_artifacts.go:41-52`。

```sql
run_id, kind, dataset_hash, artifact_hash, payload JSONB, created_at
PRIMARY KEY (run_id, kind)
```

- `kind` 是开放的 `VARCHAR(32)`，没有枚举 CHECK；新增一种分析产物**不需要迁移**，只需新增一个 `kind` 常量与读写 handler。
- 当前 `kind`：`portfolio-snapshot`、`factor-exposures`（`tellurion:internal/analysisartifact/contract.go:15-16`）。
- 幂等：同 `(run_id, kind)` 且 `artifact_hash` 相同 → 原行；不同 → 冲突（`analysis_artifacts.go:55-80`）。
- **这是"扩展新结果数据"的首选位置**：结果面 `BacktestResponse` 是冻结契约，不宜加字段；分析产物用 `kind + JSONB` 吸收新分析类型。

### 3.7 行情输入：`market.*` 与数据版本

- 回测唯一进数口径：`market.ohlcv_daily_qfq`（1d）；1m 原样，15m 由 1m 实时聚合不物化（`tellurion-data:docs/dataflow.md:38`）。
- `visible_at`：A 集 12 张表加列；写入时由装配层盖；读取时按 `as_of` 过滤，缺列整批拒收（`visible_at.go:12-27`；`dataflow.md:39`）。
- `data_version` 四段：`<频率>:<水位>+n=<行数>#c=<内容指纹>`；水位取该频率表 `MAX(时间列)`，行数取全表，指纹取本次返回数据的确定性编码 sha256 前 16 位（`version.go:11-34`）。
- 数据版本进 `dataset_snapshot_hash`；core 不自己编版本号（`tellurion:pkg/backtest/provenance.go:324-331`）。
- `data_version` 三态：`not_configured`（本部署未接解析器）、`unregistered`（200 但空）、可用；401/403/网络失败 → run 失败（`dataset_version.go:103-152`）。

### 3.8 可扩展性：新增因子 / 新增数据类 / 新增结果

#### A. 新增一个因子

先看"因子"在哪几层：

| 层 | 载体 | 是否驱动计算 |
|---|---|---|
| 冻结名册 | `contracts/domain.FactorType` + `ParseFactorType` | 是：不在名册 → 无法被策略引用 |
| 计算定义 | `domain.BuiltinFactorDefinitions`（编译进 core） | 是：`builtinFactorDef` 只读它 |
| 治理账本 | `public.factor_definitions` + `public.factor_registrations` | **否**：启动时由代码单向同步进库 |
| 派生执行 | `pkg/backtest/factor_derive.go` | 是：leaf/formula 现场求值；code/pending fail-closed |

结论：

1. **只登记一个新版本、不要求回测计算** → 0 代码。`POST /api/factor/registrations` 写 `factor_registrations` + audit；但 `builtinFactorDef` 不读库，回测结果不会变（`tellurion:pkg/backtest/factor_derive.go:93-104`）。
2. **让一个新因子在回测里被计算** → 至少 2 处代码：
   - `tellurion-contracts/domain/factor.go`：名册/枚举（若名字是新的）；
   - `tellurion/pkg/domain/factor_def_seed.go`：`BuiltinFactorDefinitions` 增加定义（公式 + 输入字段 + 口径 + lookahead）；
   - 若需要新输入字段：还要在 data 侧新增数据类并让 core 能读到；
   - 若是 code 型：core 必须有 Go 出口，否则 `derivableFactorDef` 返回 false，覆盖度闸 fail-closed（`factor_derive.go:106-116`）。
3. **完全不改代码的"新因子"只存在于**：已有名册 + 已有定义 + 已有输入字段，仅换参数/窗口/策略引用。这不是新因子，是新配置。

**边界**：`public.factor_definitions` 是治理投影，不是执行真相。`cmd/analysis/main.go:65` 启动时把编译期种子写入库；反向不成立。文档/读者若把"定义入库"理解为"登记即参与计算"，会与代码不符；执行真相以 §3.8.A 的编译期种子为准。

#### B. 新增一类数据

以 data-service 为准，新增一个 `data_type` 要动 6 处：

| # | 位置 | 改什么 |
|---|---|---|
| 1 | `tellurion-data:internal/ingest/declaration.go` | `ConnectorDeclaration`：DataType / TimeSemantics / VisibleField / Frequency |
| 2 | `tellurion-data:internal/transport/*` + `internal/normalize` | connector 的 `SupportedTypes`、拉取与字段映射 |
| 3 | `tellurion-data:internal/schema/*.go` + `TableNames()` | 新表 DDL、列、索引；`TableNames` 必须登记（否则测试红） |
| 4 | `tellurion-data:internal/store/write.go:151` | `writeSpecs`：表名、列、主键、数值列、日期列 |
| 5 | `tellurion-data:internal/schema/visible_at.go` | A/B/C 集归属；A 集加 `visible_at`，B 集指定现成锚点，C 集写豁免理由 |
| 6 | `tellurion-data:internal/serving/*` + core `pkg/marketdata` | 若要进回测：新增读 port、provider 方法、引擎消费点 |

**接近零改动的部分**：

- 同一 `data_type` 下新增标的/日期/批次：0 代码，走 `POST /api/sync/jobs`。
- 新增一个 `kind` 分析产物：0 迁移（JSONB + 开放 kind）。
- 新增一个市场/内核：注册表 + 路由，不改数据 schema（但要改引擎/插件）。

**不接近零改动的部分**：

- 新物理表必须同时改 DDL、`TableNames()`、`writeSpecs`、可见性集合、可能的读 port；漏一处就有测试红或静默不可见。
- 回测只认 `ohlcv_daily_qfq`；新数据类要进回测，必须改 core 的取数/provider 与引擎，不能只落库。

#### C. 新增一个结果指标 / 分析产物

| 需求 | 改哪里 | 改动量 |
|---|---|---|
| 新分析产物（组合快照、因子暴露、归因中间件） | `quant.run_analysis_artifacts` 新增 `kind` + handler | **0 迁移**，只加代码 |
| 新回测汇总指标 | `contracts.BacktestResponse` 加字段（冻结契约，需评审）+ core 计算 + UI 展示 | 跨仓，非零 |
| 新交易明细字段 | `domain.Trade` + 结果 JSON | 跨 contracts/core/UI |
| 新 run 级参数 | `RunSpecInput` + `ValidateRunSpec` + 可选 provenance 列 | 会改变 `run_spec_hash`，必须升域标签 |

**结论**：V2.0 的扩展性不是"任何新东西都零改动"，而是**把扩展点放在正确的层**：分析类 → `run_analysis_artifacts`；数据类 → data registry；因子 → contracts/core 种子；结果面 → 冻结契约，谨慎扩展。

### 3.9 保留期与生命周期

| 数据 | 保留策略 | 证据 |
|---|---|---|
| `run.backtest_results` 明细（`portfolio_values`/`trades`） | 默认 90 天清理，保留行与汇总结论 365 天；`detail_purged_at` 标记 | `tellurion:pkg/storage/run_retention.go:44-48,105-127` |
| `quant.run_provenance` | 明细阶段只作为 run 引用来源；run 汇总到期（365 天）随 `run.backtest_results` 一起删除 | `tellurion:pkg/storage/run_retention.go:42-48,406-409` |
| `quant.run_analysis_artifacts` | 不主动清理；算 run 引用 | 同上 |
| `run.run_artifacts` | 随任务保留；算 run 引用 | 同上 |
| `analysis.reports` 等 | 90 天 | `tellurion-analytics:docs/db-schema.md:38-43` |
| `broker.order_acks` | 90 天（暂定），只删已 ack 的行 | `tellurion-broker:docs/db-schema.md:91-93` |

> 保留期清理对"目标表未建"的 `quant.orders` / `fills` / `positions` / `risk_events` / `recon_report` 做了存在性守卫：表不存在不算引用（`run_retention.go:111-127`）。这不是 bug，但说明这些表在当前库确实不存在。

---

## 4. 本次发现并已订正的文档/代码不一致

> **处置状态（2026-11-30）**：D1–D8 全部是纯文档错误，已按 `docs-governance` 直接订正；没有需要改代码或需要裁决的项，因此本轮不新增台账任务。下面保留"订正前表述 → 代码事实"的对照，便于审计；每条末尾给出订正落点。

| 编号 | 订正落点 | 状态 |
|---|---|---|
| D1 | `SYSTEM-DESIGN.md` §5 `quant` 行 | 已订正 |
| D2 | `SYSTEM-DESIGN.md` §4 回测"今天"列 | 已订正 |
| D3 | `SYSTEM-DESIGN.md` §5 `public` 行 | 已订正 |
| D4 | `tellurion-data:docs/dataflow.md` §1 因子边（两处） | 已订正 |
| D5 | `tellurion:docker-compose.yml` `ORCHESTRATION_URL` 注释 | 已订正 |
| D6 | `SYSTEM-DESIGN.md` §5 `risk` 行 | 已订正 |
| D7 | `tellurion-data:docs/db-schema.md` §9.4 历史句 | 已订正 |
| D8 | `tellurion-ui:SERVICE.md` §6 分诊 | 已订正 |

以下每条都经过代码核对。按影响面排序。

### D1（高）`SYSTEM-DESIGN` 把 quant 运行态表写成"运行态真相"，实际无运行时 DDL、无写者

- 订正前文档：`tellurion-docs:docs/SYSTEM-DESIGN.md:97` 写 "`quant` … 运行态真相：订单/成交/持仓/组合快照/对账/`risk_events`"。
- 代码：broker 文档明确 "订单 / 成交 / 持仓仍是**目标表·未建**……现状登记 core `quant`"（`tellurion-broker:docs/db-schema.md:82`）；`run_retention.go:120` 注释 "契约样本里有、core 迁移当前不创建；存在才检查"；`pkg/storage` 的迁移里没有 `quant.orders` / `fills` / `positions` / `portfolio_snapshot` / `risk_events` / `recon_report` 的 `CREATE TABLE`。
- 影响：按文档做容量/备份/权限规划会规划到不存在的表；`SYSTEM-DESIGN` 的"今天"列与 broker 的"目标态"列互相矛盾。
- 订正（已执行）：把 `SYSTEM-DESIGN.md:97` 改成"目标态（未建）"，或把已裁决的目标表从"运行态真相"移到"目标态"。

### D2（高）`SYSTEM-DESIGN` 说行情有"HTTP 客户端 / 本地 PG 两条实现"，实际只接线 HTTP

- 订正前文档：`SYSTEM-DESIGN.md:78` "读行情（`pkg/marketdata`：HTTP 客户端 / 本地 PG 两条实现）"。
- 代码：`PGProvider` 的所有方法都是 `panic("contract stub: not implemented")`（`tellurion:pkg/marketdata/interfaces.go:101-142`）；生产装配只构造 HTTP provider 指向 data-service。
- 影响：排障时会以为可以回退本地 PG；实际没有第二条读链，data-service 挂了就是取数失败。
- 订正（已执行）：把"两条实现"改为"HTTP 生产实现；PGProvider 是契约 stub"。

### D3（高）`SYSTEM-DESIGN` 说 `factor_returns` / `ic_analysis` 零写者，实际有生产写路径

- 订正前文档：`SYSTEM-DESIGN.md:99` "`factor_returns`/`ic_analysis` 零写者"。
- 代码：`POST /api/factor-analytics/compute` 注册在管理面（`tellurion:cmd/analysis/route_policy.go:47-50`），`internal/factoranalytics/computer.go:312-317` 明确 `SaveFactorReturnBatch` / `SaveICEntryBatch` 写两张表；storage 侧也有对应 SQL。
- 影响：按"零写者"做退役/迁移会误删活跃写路径；因子分析 compute 及报告读取会失败。
- 订正（已执行）：改为"有写者，唯一入口是管理面 compute"；若要退役，先下线端点与读写面。

### D4（中）dataflow 说 core 仍在转发 `/api/factors/:name`，实际返回 410

- 订正前文档：`tellurion-data:docs/dataflow.md:35` "core `cmd/analysis` 的 `/api/factors/:name` 仍转发到本仓 `/factors/:name`，而本仓已按裁-14 撤掉该路由 ⇒ 这条边目前未接线"；`:40` 重复同一说法。
- 代码：`tellurion:cmd/analysis/handlers_proxy.go:267-270` 注册该路径但直接返回 `410 factor_http_surface_retired`，并说明"no factor evaluation endpoint is provided (ADR-041)"；`SYSTEM-DESIGN.md:99` 也写"已退役并返回 410"。
- 影响：按 dataflow 会以为存在"半接线代理"，实际是显式退役壳；也会误判 core 还在向 data 发请求。
- 订正（已执行）：把 dataflow 的"仍转发"改为"410 退役壳，不产生跨仓调用"。

### D5（中）compose 注释说未配编排时"维持本地旧路径"，代码是 503

- 订正前文档/配置：`tellurion:docker-compose.yml:180-184` "未设置 = 维持本地旧路径"。
- 代码：异步分支在 `tasks == nil` 时直接 503，注释写明"core 的本地队列已退役，没配 `ORCHESTRATION_URL` 时**没有**可回退的第二真相"（`tellurion:cmd/analysis/handlers_backtest.go:143-151`）。
- 影响：按 compose 注释会以为默认栈能跑异步；实际默认栈异步 503，必须起编排。
- 订正（已执行）：改注释为"未设置 = 异步 503（无本地回退）"。

### D6（中）`SYSTEM-DESIGN` 说 risk `resolve_enabled` 出厂 true，统一栈默认是 false

- 订正前文档：`SYSTEM-DESIGN.md:93` "`resolve_enabled` 出厂 **true**"。
- 代码/部署：`config/analysis-service.yaml:190` 确实是 `true`，但 `docker-compose.yml:255` 用 `${RISK_SERVICE_RESOLVE_ENABLED:-false}` 覆盖为 **false**；注释解释是为了默认栈开箱即起，full 里要显式设 true。
- 影响：按文档以为"开箱有风控规则身份"，实际统一栈默认用代码内置默认策略，provenance 的 `risk_rules_hash` 为空。
- 订正（已执行）：区分"二进制默认"与"统一栈默认"；在 `SYSTEM-DESIGN` 注明 compose 覆盖。

### D7（低）data 文档表数 22 vs 25

- 订正前文档：`tellurion-data:docs/db-schema.md:306` 写 "22 张目标表搬迁"；同文件 `:46`、`:248` 写 "25 张"。
- 代码：`TableNames()` 返回 25 张（4 ingest + 21 market，`internal/schema/schema.go:38-65`）。
- 影响：历史记录句，不影响运行；但会让"到底多少张"对不上。
- 订正（已执行）：把 `:306` 标注为"X1d 当时搬迁 22 张；此后新增 3 张，现为 25 张"。

### D8（低）UI 文档把 `/api/health` 当探针，canonical 是 `/healthz`

- 订正前文档：`tellurion-ui:SERVICE.md:90` "`/api/health` 是否 200"。
- 代码：core 的 canonical 存活探针是 `/healthz`；`/health` 与 `/api/health` 是 deprecated alias，响应带 `Warning` 指向 `/healthz`（`tellurion:cmd/analysis/main.go:359-363`；`healthz_test.go:36-54`）。
- 影响：功能仍可用，但排障口径不是 canonical；未来 alias 退役会误导。
- 订正（已执行）：UI 文档改用 `/healthz`。

### 已核实为"看起来不一致、实际一致"的两条（避免误报）

- **`run.backtest_jobs` 在 core compose 注释里仍被提到**：core 的本地表已 DROP（Migration 065），注释是迁移说明；实际写入在 orchestration。不是双写。
- **`market.index_daily` 仍由 core 建表**：与 `SYSTEM-DESIGN.md:91,135` 一致；core 只保留这一条 market DDL，其余 market 表归 data。

---

## 5. 读这份文档的下一步

- 要改回测结果形状：先看 §3.3 的冻结契约与 §3.6 的扩展面，优先走 `run_analysis_artifacts`。
- 要新增因子：先看 §3.8.A 的四层，确认是"治理登记"还是"执行计算"；后者必须改 contracts + core 种子。
- 要新增数据类：按 §3.8.B 的 6 个检查点逐项改，漏 `TableNames()` / `writeSpecs` / `visible_at` 会分别触发测试红、写不进去、PIT 读不到。
- 要改异步链路：先确认 `ORCHESTRATION_URL`、worker profile、租约与结果面写者，避免把"编排只派活"改成"编排解释结果"。
- 要动鉴权：core 三态与其余服务二态不是同一套；broker 读面无 token 是现状，不是遗漏。

---

### 附：关键证据索引

| 主题 | 文件 |
|---|---|
| 同步/异步回测入口 | `tellurion:cmd/analysis/handlers_backtest.go:109-219` |
| 引擎主循环/结果 | `tellurion:pkg/backtest/engine.go:595,1189,1224,1421-1434` |
| 结果面 DDL/读写 | `tellurion:pkg/storage/backtest_results.go:43-133` |
| 溯源 DDL/幂等 | `tellurion:pkg/storage/run_provenance.go:42-105` |
| hash 分量 | `tellurion-contracts:engine/provenance.go:104-237` |
| 数据版本 | `tellurion-data:internal/serving/version.go:11-34` |
| dataset 解析 | `tellurion-data:internal/serving/aggregator.go:84-178` |
| 数据表注册 | `tellurion-data:internal/schema/schema.go:38-65` |
| 可见性集合 | `tellurion-data:internal/schema/visible_at.go:5-56` |
| 写入映射 | `tellurion-data:internal/store/write.go:151` |
| 任务队列 DDL | `tellurion-orchestration:internal/queue/ddl.go:20-110` |
| worker 路由 | `tellurion-orchestration:internal/httpapi/workers.go:67-76` |
| 风控路由/快照 | `tellurion-risk:internal/httpapi/api.go:83-109`；`docs/db-schema.md:17-52` |
| 策略端点/资产 | `tellurion-strategy:internal/httpapi/api.go:112-133`；`docs/db-schema.md:20-43` |
| AI explore | `tellurion-agent:cmd/ai/handlers_explore.go:245-260`；`cmd/ai/http_runner.go:83-102` |
| 分析报告 | `tellurion-analytics:internal/httpapi/api.go:62-72`；`docs/db-schema.md:18-43` |
| broker 路由/鉴权 | `tellurion-broker:internal/httpapi/httpapi.go:69-98` |
| UI 反代/路由 | `tellurion-ui:deploy/nginx-spa.conf:32,54`；`web/src/router/index.ts` |
| 部署/端口/profile | `tellurion:docker-compose.yml:106-580` |
