---
status: evergreen
type: how-to
last-verified: 2026-12-12
verified-by: 2026-12-12 F10 第 4 项订正：① §3 Go 行 1.25 → 各仓 `go.mod` 实读（10 仓 `go 1.26.11`，contracts 仍 `1.25`）；② §3 Redis 行标注「已无消费方」（2026-11-12 删除 go-redis，`REDIS_URL` 全链路无读取点；`local-infra.sh` 仍会启动）；③ 删除「容器那半构建不出来」的过期阻断（`Dockerfile.service` 现只 build analysis/worker/dualrun/paperday，core `Makefile` 的 `build-data` 目标 2026-11-11 已删）；④ §4 compose 服务数三个 → 12 个并补端口。此前 2026-11-13 DOC-19：§5.6 标注 `docker-compose.e2e.yml` 已于 2026-11-11 删除、覆盖层并入基础 compose。此前 2026-11-11 代码-文档对齐审计订正：① core 已 `require` contracts `v0.9.0` / kit `v0.3.0`（§1「core 不 require 两个库仓」、§2 的 `v0.6.0`/`v0.1.1` 已废）；② 生产 `:8081` 由 `tellurion-data:cmd/dataservice` 提供（core `cmd/data` 于 2026-11-08 删除，§5.1 的 `go run ./cmd/data` 已删）；③ §5.4 端口表补六服务 8087–8091；④ `make build` 今天会失败 —— core `Makefile` 仍保留 `build-data: cmd/data/Dockerfile`，该目录已删（core 侧待修项，本文只如实描述）。此前 2026-10-26 复测订正 ①：agent 已删 `replace tellurion => ../tellurion`（S3，QT-07 ⑥）；② core 已 `require` contracts `v0.6.0` / kit `v0.1.1`（走 tag，无 `replace`）；③ `Dockerfile.service` 的 `go build ./cmd/strategy` 行已删除（现只 build `./cmd/data` / `./cmd/analysis`）；④ agent 的本地/CI 构建不再需要 core 同级或 `go mod edit -replace`。此前 DOC-08 改 12 仓口径，逐项回实仓取证 —— ① checkout 集与同级约束（core `docker-compose.yml` 的 `context: ../tellurion-agent`）；
  ② `go.work` 在 12 仓 `.gitignore` 里各有一条（本机 `Get-ChildItem -Recurse -Filter go.work` 实测 0 个）；
  ③ 当时 core **不 require** 两个库仓；④ 各仓测试文件数实测（core 438 / agent 89 / contracts 23 / kit 29 /
  ui 38 vitest + 23 e2e spec）；⑤ 当时实测到一处真阻断：`Dockerfile.service` 在
  `go build ./cmd/strategy`（该目录 REV-16 已删）；⑥ agent 的 `cmd/ai` 读 `config/ai-service.yaml`
  且 `LoadConfig` 缺文件即 Fatal，而 agent 仓没有 `config/` 目录 —— 必须给 `CONFIG_PATH`；
  ⑦ Go 侧无 dotenv 加载器（`grep godotenv` 零命中），`.env` 只由 compose 读，而
  `pkg/storage.BuildDSN` 在密码为空时返回 `ErrEmptyDBPassword` ⇒ 原生跑法必须 `export
  DATABASE_PASSWORD`（原文「cp .env 然后 go run」跑不起来）；⑧ `Makefile` 的 `build` 目标
  现在只含 `build-analysis` / `build-data`（`git grep '^build' Makefile` 实测），原文
  「`make build` 会失败因为仍在 build 已删目录」已不成立 —— 真正的障碍是本机没装 `make`。
---

# 本地开发指南（12 仓）

> 只写**当前确实可用**的步骤。遇到与本文不符的情况，以代码为准并回来更新本文。
>
> 本仓不复制各仓的构建细节：单仓的「怎么构建 / 边界 / 禁止」以**该仓 `AGENTS.md`** 为准，
> 本文只回答分仓之后新出现的问题 —— **同时 checkout 哪些仓、`go.work` 怎么用、
> 跨仓起栈的顺序与坑**。仓名与 module path 的唯一真相源是
> [core `repo-inventory.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/design/qt-decoupling/repo-inventory.md)。

---

## 1. 先决定你要 checkout 几个仓

十二仓不是「全都要」。按你要做的事选最小集：

| 你要做的事 | 必须 checkout | 为什么 |
|---|---|---|
| 改回测引擎 / 后端 API / 存储 | `tellurion`（core） | 自足：core 已 `require` contracts `v0.9.0` / kit `v0.3.0`（走 tag、无 `replace`），`go build ./...` 单仓就能过 |
| 加前端页面 / 跑 e2e | + `tellurion-ui` | `web/` 与 `e2e/` 只在 ui 仓，core 里没有 |
| 动 AI 实验员 / 工具注册表 | + `tellurion-agent` | 同级目录**可选**：S3 后已无 `replace`，`go build` 不要求 core 同级 |
| 改跨边界类型 / 横切工具 | + `tellurion-contracts` / + `tellurion-kit` | 契约与工具库各自单仓可构建 |
| 用数据 / 策略 / 风控 / 分析 / 编排 / 交易网关六服务 | 要起哪个就 checkout 哪个 | 六仓**均已实装**（各自 `cmd/*service`）；core 侧已接 data（只读面）、strategy（`resolve`，空 `strategy_ref` 不触发）、risk（`resolve` 快照，出厂开）、orchestration（新 run 排队）、broker（通道，默认 Mock）；analytics **有意不接**（ADR-0005）。生产 `:8081` 由 `tellurion-data` 提供，不是 core |
| 改本仓文档 | 只本仓 | 门禁是链接检查 + 跨仓引用检查（见 §6） |

推荐的工作区形态：

```
Workspace/
├── tellurion/              ← core（application）
├── tellurion-agent/        ← AI 实验员
├── tellurion-ui/           ← 前端 + e2e
├── tellurion-contracts/    ← 库：port / DTO / 四契约
├── tellurion-kit/          ← 库：横切工具
└── tellurion-docs/         ← 本仓
```

> ✅ **同级约束已全部解除（2026-10-26）**：core `docker-compose.yml` 已删
> `additional_contexts: core=.`，ai-service 只以 `../tellurion-agent` 为构建上下文；
> `tellurion-agent:go.mod` 的 `replace tellurion => ../tellurion` **已随 S3 删除**（QT-07 ⑥），
> 源码编译与镜像构建都不再要求 core 同级。

---

## 2. `go.work` 怎么用

**今天它是可选的**（这一点和很多「多仓联调」直觉相反，所以写清楚）：

- core 已 `require` `github.com/ruoxizhnya/tellurion-contracts v0.9.0` / `tellurion-kit v0.3.0`
  （走 tag，无 `replace`），单仓 `go build ./...` / `go vet ./...` 就能过 —— **不需要**
  `go.work`，只有要同时改库仓源码时才用。
- agent **不再**靠 `replace` 指向本地 core（S3 已删，零 import core），同样不需要 `go.work`。

**什么时候它会变成必需**：要**同时改** core / agent 与 contracts / kit 的源码（而非只用已发 tag）时：

```bash
cd tellurion
go work init . ../tellurion-contracts ../tellurion-kit
go env GOWORK          # 非空 = 已启用；空 = 没用 workspace
```

三条纪律（跨仓规则 C1/C2，见 ADR-034）：

1. **`go.work` / `go.work.sum` 不入库** —— 十二仓的 `.gitignore` 各有一条。
2. **CI 与 Docker 没有它** —— 它们按 `go.sum` 拉真实版本，这正是「别人机器上构建行为一致」的来源。
3. **`replace` 指向仓外路径 = CI 红**（白名单今天为空；agent 那条过渡 `replace` 已随 S3 删除）。要复用的形状进
   `tellurion-contracts`，不要新造 core client。

---

## 3. 环境要求

| 项 | 版本 | 用在哪 |
|---|---|---|
| Go | **1.26.11** | core / agent / kit / data / strategy / risk / analytics / orchestration / broker / devkit 十仓 `go.mod` 一致；`tellurion-contracts` 仍 `1.25` |
| PostgreSQL | **17.5**（宿主机原生） | core（`~/.workbuddy/binaries/postgres/`） |
| Redis | **7.4.11**（宿主机原生） | **已无消费方**：2026-11-12 删除 go-redis、`REDIS_URL` 全链路无读取点；`tools/local-infra.sh` 仍会启动它（脚本历史行为），不起不影响任何服务 |
| Node | 22 | `tellurion-ui:web/` 与 `tellurion-ui:e2e/` |
| Python | **3.12+**（`nt-sidecar` 的硬要求）；本仓检查脚本仅标准库、语法下限 3.9 | core 的 `nt-sidecar/`、本仓的检查脚本 |

> ⚠️ **Go 不在 PATH**：本机现有 `C:\Users\ruoxi\sdk\go1.25.0` 与桌面安装的
> `C:\Users\ruoxi\AppData\Local\Programs\go1.25.14`，任选其一进 PATH：
> ```bash
> export PATH="/c/Users/ruoxi/AppData/Local/Programs/go1.25.14/bin:$PATH"
> ```
> PowerShell 里是 `$env:PATH="C:\Users\ruoxi\AppData\Local\Programs\go1.25.14\bin;$env:PATH"`。
> 两个安装都是 1.25 工具链；各仓 `go.mod` 钉 `go 1.26.11`，靠 `GOTOOLCHAIN=auto`（默认）
> 自动切到缓存/下载的 1.26.11 构建。

---

## 4. 起基础设施

数据库（以及已无消费方的 Redis）是**宿主机原生安装**，不是容器（2026-09-25 定案，理由见 core
`docker-compose.yml` 文件头）；**应用服务仍然全在容器里**。这条形态没随拆仓改变 ——
变的只是「哪些服务在哪个仓里被构建」。

**今天两条路都能走**：整栈容器（`tools/local-stack.sh start`，见下）或只起原生库 + 服务用 `go run`（§5）：

```bash
cd tellurion                 # 下面所有相对路径都以 core 仓根为基准
cp .env.example .env         # 一次性；**只有 compose 会读它**（见下面的注记）
tools/local-infra.sh start   # 原生 PostgreSQL 17.5 + Redis 7.4.11（均显式绑回环）
tools/local-infra.sh status  # 读真实 netstat 断言只绑回环（AUD-13 运行时那一半）
```

> ⚠️ **`.env` 不会自动进 `go run` 的进程环境**：本仓 Go 代码没有任何 dotenv 加载器
> （`grep godotenv` 零命中），`.env` 只由 `docker-compose` 自己读。所以 §5 的原生跑法
> **必须显式 export** 需要的变量，否则 `pkg/storage.BuildDSN` 会以
> `database password is empty` 直接 Fatal（`config/*.yaml` 的 `password` 是空串，这是有意的）。

`tools/local-stack.sh {start|stop|status}` 是「原生 + 容器」整栈的统一入口，它做的四步与
**为什么不能只看 `up` 的退出码**：

1. 探 Docker 引擎**是否真的活着**（Docker Desktop 在本机**会自发退出**，此后所有 docker
   命令都报管道不存在，读起来像路径问题而不是「引擎没了」）；
2. `tools/local-infra.sh start`（原生 PostgreSQL 17.5；Redis 已无消费方，脚本仍会顺带启动并验 PONG）；
3. `docker-compose up -d`（构建 analysis/worker/dualrun/paperday 等镜像；历史阻断已清除，见本节末）；
4. **等健康 + 端口体检** —— 判据是 HTTP 探针全通（`up` 返回 0 只代表容器被创建了），
   再读真实 `netstat` 断言已发布端口只绑回环（AUD-13 运行时那一半，见 [ADR-025](../adr/adr-025-auth-exposure-publish-layer.md)）。

`docker-compose.yml` 里现在有 **12 个服务**：`data-service`(:8081) / `analysis-service`(:8085) /
`ai-service`(:8086) / `analytics`(:8087) / `orchestration`(:8088) / `risk`(:8089) /
`strategy`(:8090) / `broker`(:8091) / `paperday`(:8092)，以及不发布端口、由上游拉起的
`worker` / `dualrun` / `nt-sidecar`。**旧的 `strategy-service`(:8082) 已于 REV-16 删除**；
前端 `web`(:8080) 由 `tellurion-ui` 自己的镜像提供，不在 core 的 compose 里。

### 容器构建的历史阻断（已清除）

2026-10 前后容器那半确实红过两处：`Dockerfile.service` 里遗留的 `go build ./cmd/strategy`
（REV-16 删除该目录后未同步），以及 core `Makefile` 的 `build-data` 目标
（SVC-CORE-DATA-RETIRE 删 `cmd/data` 后未同步）。两者都已清除：`Dockerfile.service` 现在只
build `analysis` / `worker` / `dualrun` / `paperday` 四个二进制；`Makefile` 的 `build` 目标
现在等于 `build-analysis`；data-service 镜像由 `tellurion-data` 仓发布。
**本文只核实到代码侧一致；Docker 引擎本身能否起来仍取决于本机 Docker Desktop。**

---

## 5. 跑服务（原生）

三个仓各自在**自己的仓根**跑，且都要注意配置文件路径（`LoadConfig` 读不到文件是
`Fatal`，不是降级）。

### 5.1 core

```bash
cd tellurion

# 原生跑法不读 .env —— 密码必须显式给，否则 BuildDSN 以 ErrEmptyDBPassword 退出
export DATABASE_PASSWORD=postgres

# analysis：本地 open-access —— AUTH_INSECURE=true + server.host 必须是回环
# （config/analysis-service.yaml 的 server.host 是 0.0.0.0，容器形态需要它，
#   原生跑法必须覆盖成回环，否则拒绝启动）
AUTH_INSECURE=true SERVER_HOST=127.0.0.1 go run ./cmd/analysis   # :8085

# 数据面不在 core：8081 由 tellurion-data 提供（core 已无 `cmd/data`）
# cd ../tellurion-data && DATABASE_URL=... TUSHARE_TOKEN=... go run ./cmd/dataservice   # :8081

go run ./cmd/dualrun -strategy bh   # 双跑对账；需侧车 + 真库，见 nt-sidecar-operations.md §1.2
```

连接串：`postgres://postgres:postgres@127.0.0.1:5432/tellurion?sslmode=disable`
（库名 **`tellurion`**；建表在 `tellurion:pkg/storage/postgres.go` 的
`migrationStatements()`，首次连接时按序执行，**没有**版本表 / down / 执行记录）。

`cmd/dualrun` 是**引擎的验收门**（CI `align-gate`），不是生产服务：它必须在同一进程里
链接 `pkg/backtest` 与 `pkg/backtest/nautilus` 两套内核，所以 2026-10-20 裁决**留 core**，
不迁 `tellurion-orchestration`。**`nautilus.Runner` 没有回退分支**（`tellurion:pkg/backtest/nautilus/runner.go`
文件头写死 fail-closed）—— 侧车不可用时显式报 `kernel "nautilus" unreachable`，不会静默换成
go 内核的结果。

### 5.2 agent（AI 实验员，:8086）

```bash
cd tellurion-agent
export DATABASE_PASSWORD=postgres     # 同 §5.1：agent 也走 BuildDSN，不读 .env
CONFIG_PATH=config/ai-service.yaml go run ./cmd/ai
```

> **`CONFIG_PATH` 已可用本仓副本**：2026-10-26（J 组 `SVC-AGENT-G0`）起 agent 仓
> 自持 `config/ai-service.yaml`（内容取自 core、逐值一致）；`cmd/ai` 的默认路径
> 正是 `config/ai-service.yaml`，所以在仓根直跑可以不显式给 `CONFIG_PATH`。
> 容器形态由同仓 `deploy/compose.yaml` 挂 `CONFIG_PATH=/app/config/ai-service.yaml`；
> Dockerfile 已无 `COPY --from=core`，单仓 `docker build .` 即可。
>
> ✅ core `docker-compose.yml` 的 ai-service `entrypoint` 已同步为
> `/app/deploy/wait-for-deps.sh`（2026-10-26；`docker compose build ai-service` 实测成功）。
> ~~core 侧同步前不能用 core compose 起 ai-service（跨仓腿）~~ 已解除。
>
> ~~agent 的 `cmd/ai` 仍 `import` core 的 `pkg/*`（`replace` 过渡态）~~ → **已于 2026-10-25 S3 消除**（零 import core、无 `replace`）。

### 5.3 ui（前端，:5173 dev）

```bash
cd tellurion-ui/web
npm ci                       # 用 ci 而非 install：lockfile 不同步时直接失败
npm run dev                  # :5173，Vite 只代理 /api → http://localhost:8085
```

### 5.4 端口一览

| 端口 | 谁 | 说明 |
|---|---|---|
| 8080 | `tellurion-ui` 的 nginx | SPA + `/api` 反代（`tellurion-ui:deploy/nginx-spa.conf`） |
| 8081 | `tellurion-data` 的 `cmd/dataservice` | 数据服务（core 已无 `cmd/data`） |
| 8085 | core `cmd/analysis` | 主 API 网关（含风控与执行裁决，进程内） |
| 8086 | agent `cmd/ai` | copilot / pipeline / explore / tools 四族 |
| 8087 | `tellurion-analytics` 的 `cmd/analyticsservice` | 只读分析（core 不调用） |
| 8088 | `tellurion-orchestration` 的 `cmd/orchestrationservice` | job / batch / walkforward |
| 8089 | `tellurion-risk` 的 `cmd/riskservice` | 规则真相源 + 监控 |
| 8090 | `tellurion-strategy` 的 `cmd/assetservice` | 策略资产 |
| 8091 | `tellurion-broker` 的 `cmd/brokergateway` | 交易通道（Mock） |
| 5173 | Vite dev server | 仅开发 |
| 9100 | core `nt-sidecar` | Nautilus 侧车，运维见 [nt-sidecar-operations.md](nt-sidecar-operations.md) |
| 5432 / 6379 | 原生 PG / Redis | 无 TimescaleDB（只是 Warn）、Redis 无 `requirepass` |

### 5.5 鉴权：两种姿势，默认 open-access

**① 带鉴权（任何非本机部署都必须）**：`export JWT_SECRET=$(openssl rand -hex 32)`。
生效后 `/api/*` 要 `Authorization: Bearer <access_token>`，token 从 `POST /api/auth/login` 拿。
既不给密钥、也不开 `AUTH_INSECURE` 时服务直接拒绝启动（`auth: JWT secret missing`）。

首个管理员在浏览器里建（[ADR-026](../adr/adr-026-first-admin-bootstrap-and-spa-auth.md)）：
`GET /api/auth/status`（公开）→ `bootstrap_required=true` 时登录页显示「创建首个管理员」→
`POST /api/auth/bootstrap`（公开，**只在 `users` 表为空时可用**）→ 拿 token 进控制台。
**窗口此后永久关闭**，同一端点一律 403；之后建号只走 `POST /api/auth/admin/users`。

**② 无鉴权的本地模式（开发默认）**：必须 `AUTH_INSECURE=true`，**外加**二者之一 ——

```bash
# (a) 原生跑法：进程直接绑回环
AUTH_INSECURE=true SERVER_HOST=127.0.0.1 go run ./cmd/analysis

# (b) 容器跑法：容器必须绑 0.0.0.0 才能被转发，于是判据换成「发布层」
AUTH_INSECURE=true AUTH_INSECURE_EXPOSURE=loopback-published
```

两条都不满足时豁免**无效**（照样拒绝启动）—— 否则等于把回测与下单接口开给整个局域网。
`AUTH_INSECURE_EXPOSURE` 的取值必须**逐字**等于 `loopback-published`：拼错按「没声明」
处理（fail closed）。声明本身不提供保证，保证来自两处机器校验：
core `tools/check_deploy_consistency.py` 的检查 3c（静态）+ `tools/local-stack.sh status`
（运行时 netstat）。决策见 [ADR-025](../adr/adr-025-auth-exposure-publish-layer.md)。

> ⚠️ **`/api/auth/status` 被限流豁免**（与 `/health` 同理），否则前端分不清「被限流」与
> 「未认证」。名单在 `tellurion:pkg/bootstrap/server.go` 的 `RateLimitExemptPaths`
> （`cmd/analysis/setup.go` 以 `rateLimitExemptPaths` 引用它），护栏
> `tellurion:cmd/analysis/rate_limit_exempt_test.go`。**别把 `/api/auth` 前缀整个放开** ——
> `/api/auth/login` 与 `/api/auth/refresh` 必须继续限流（口令爆破的第一道闸）。

### 5.6 e2e 必须是 open-access

`tellurion-ui:e2e/playwright.config.ts` 的 `BACKEND_URL` 默认 `http://localhost:8085`，
Playwright 与 `tellurion-ui:e2e/tests/rbac-open-access.spec.ts` **都不带 token**。所以整套
e2e 只能打一个 open-access 的栈；开了鉴权的形态只成立 `e2e/tests/auth-login-flow.spec.ts`。

限流也要放宽（整套 e2e 从 `127.0.0.1` **一个 IP** 出量，API 密集段必然撞 100/min）：
用**命令行 env 覆盖**，**不要**改默认值 —— 原先的 e2e 覆盖层
（`docker-compose.e2e.yml`，2026-11-11 已删除）已并入基础 compose，只剩这一个旋钮：

```bash
cd tellurion
DATABASE_NAME=tellurion_e2e \
RATE_LIMIT_PER_MINUTE=100000 \
ORCHESTRATION_URL=http://orchestration:8088 \
docker compose --profile full --profile orchestration-worker up -d --build
```

代价写在该文件头：这个姿势下 e2e **不再覆盖**「限流生效」，那条由
`cmd/analysis/rate_limit_exempt_test.go` 的对照组与 `rate_limit_budget_test.go` 守。

---

## 6. 本地复现 CI（每仓各一套）

十二仓的 CI **互不 checkout**（唯一例外是 core→agent 的编译护栏）。所以「本地复现 CI」
= 在**对应仓根**跑那一套：

| 仓 | 本地同款命令 |
|---|---|
| `tellurion` | `go build ./...` · `go vet ./...` · `GOOS=windows go vet ./...` · `gofmt -l .` · `go test ./... -count=1 -race -coverprofile=coverage.out` + `go run ./tools/coveragegate …` · `python tools/check_doc_links.py` · `python tools/check_deploy_consistency.py` · `python tools/check_repo_autonomy.py --self-test && python tools/check_repo_autonomy.py`；另两条 job：`cd nt-sidecar && python -B -m unittest discover -s tests -t .`、`go run ./cmd/dualrun -strategy bh -gate`（后者要侧车 + 已灌库） |
| `tellurion-agent` | `go build ./...` · `go vet ./...` · `go test ./... -count=1`（**不再需要 core 同级**；S3 已删 `replace`，CI 也不 checkout core） |
| `tellurion-contracts` | `gofmt -l .` · `go build ./...` · `go vet ./...` · `go run ./tools/check_api_surface` · `go run ./tools/check_release_matrix` · `go test ./... -count=1` |
| `tellurion-kit` | 同 contracts，但 `check_api_surface` 换成 `go run ./tools/check_scope`；`check_release_matrix` **两条都在** |
| `tellurion-ui` | `cd web && npm ci && npm run lint && npm run typecheck && npm test`（e2e job 在 CI 里是手动触发） |
| `tellurion-docs`（本仓） | `python tools/check_doc_links.py` · `python tools/check_guide_refs.py` · `python tools/test_check_guide_refs.py` · `python tools/check_repo_docs.py` |

> 两个库仓的「单仓可自证」是 R1/R2 判据：**任何一步需要别的仓的源码目录才过，就是边界画错了**
> —— 停下来修边界，**不要**加 `replace ../xxx` 绕过。
>
> `check_repo_docs.py` 与 `check_guide_refs.py --workspace` 都是**工作区级**工具：它们要看见
> 12 个仓目录，而 CI 只 checkout 自己，所以**不进 CI**（前者已在 DOC-07 登记，后者同此定位）。

---

## 7. 测试

```bash
# core（storage 层需要 PG 在跑，否则会 t.Skip —— 跳过不是通过）
cd tellurion && go test ./... -count=1

# 各仓的 test 文件数（实测快照，2026-10-22；要当前值就自己数）
#   core 438（不含 e2e/2）· agent 89 · contracts 23 · kit 29 · ui 38 vitest / 23 e2e spec
```

> 跑 core 全仓测试前把 Go 的 bin 目录放进 `PATH`，并设 `GOPROXY=off` —— 见
> [TEST.md](../TEST.md) §2.0「本机运行前置」。缺前者会让需要子进程 `go build` 的用例
> 找不到 `go`，缺后者会让它联网解析 import 而挂到超时。

---

## 8. 已知陷阱（会浪费你时间的坑）

| 坑 | 现象 | 处置 |
|---|---|---|
| **容器构建必红（历史，已清除）** | `docker-compose up` 曾在 `go build ./cmd/strategy` 处失败；`make build` 曾在 `build-data` 处失败 | 两处均已修：REV-16 删目录 + `Dockerfile.service` 同步删行；`build-data` 目标 2026-11-11 删除（见 §4「容器构建的历史阻断」） |
| **在 agent 仓直接 `go run ./cmd/ai`** | `Failed to read config file` 后 Fatal | agent 已自持 `config/ai-service.yaml`，仓根直跑即可；若自定义路径才给 `CONFIG_PATH` |
| **原生跑法报 `database password is empty`** | 拷了 `.env` 却没用 —— Go 侧不加载 dotenv | `export DATABASE_PASSWORD=postgres`（`.env` 只服务 compose） |
| ~~**agent 被放到别处**~~ | ~~编译期 `replace tellurion => ../tellurion` 解析失败~~ | 已解除（S3 删 `replace`，agent 零 import core） |
| **`web/` 在 core 里找不到** | `cd web` 报目录不存在 | 前端在 `tellurion-ui:web/`，2026-10-09 已拆出 |
| **`pkg/ai` 在 core 里找不到** | 同上 | AI 层在 `tellurion-agent:pkg/ai/` |
| **存储测试"通过"但其实没跑** | 连不上库时 `testStore()` 会 `t.Skip` | 起 Postgres 再跑；`go test -v` 看 SKIP 数 |
| **新库是空的** | 少数依赖预置数据的测试在空库下 `t.Skip` | 起 PG 并跑一次数据同步；多数存储层测试已「自灌自证」 |
| **Windows 特有的测试失败** | 写死 POSIX 路径（`/tmp`）在 Windows 下语义不同 | 新增测试用 `t.TempDir()` |
| **本机没有 `make`** | `make build` 报 `command not found`（Windows + Git Bash 未装 make） | 用 `go build ./...`；跨仓护栏用 `sh tools/ci/agent_compat.sh`。装了 `make` 的话 `make build` 现在等价 `make build-analysis`（`build-data` 目标 2026-11-11 已删） |
| **容器里连不上数据库/缓存** | 应用日志 `connection refused` 指向 `localhost:5432` | 容器内必须用 `host.docker.internal`；漏注入时 `check_deploy_consistency.py` 检查 3 会报 |
| **服务起不来：`Failed to connect to PostgreSQL`** | 连不上库是 `logger.Fatal()`、**没有重试** | 先 `tools/local-infra.sh status`；容器启动由 `deploy/wait-for-deps.sh` 有界等待 |
| **服务起不来：`auth: JWT secret missing`** | 没密钥就拒绝启动 | 见 §5.5（① 带鉴权 或 ② 本地无鉴权） |
| **`go.work` 混进提交** | CI 的 C2 判据红 | `.gitignore` 已挡，别 `git add -f` |
| **改了文档没跑链接检查** | 本仓 CI 唯一门禁就是它 | `python tools/check_doc_links.py` + `check_guide_refs.py` |

---

## 9. 前端（在 `tellurion-ui`，不在 core）

```bash
cd tellurion-ui/web
npm run dev                      # :5173
npm run typecheck && npm test    # 38 个测试文件 / vitest
```

Dev 下 Vite 只代理 `/api`（`tellurion-ui:web/vite.config.ts`），因此缺少 `/api` 前缀的调用会 404。

**鉴权相关（ADR-026）**：`tellurion-ui:web/src/api/client.ts` 是全前端唯一的 HTTP 出口，
`Authorization: Bearer` 在那里注入一次；**没有 token 时不带头**（这是 open-access 形态与
加鉴权之前「逐字节相同」的依据）。401 的处理是「换令牌 → 重放」，结局分三态
（`refreshed` / `rejected` / `unavailable`）——只有服务端明确拒绝才算会话失效，断网不登出。

**姿势探测也是四态**（`tellurion-ui:web/src/stores/auth.ts`）：`unknown` / `open-access` /
`anonymous` / `unavailable`。后两者**不能合并**：`anonymous` 是「后端**说了**要凭据」，
`unavailable` 是「后端**没说话**」（429 / 5xx / 断网）。合并的后果是一次限流把已登录用户
弹到登录页。

```bash
# ⚠️ Windows 下别直接跑 node_modules/.bin/vitest（POSIX 脚本，报 WinError 193）：
cd tellurion-ui/web && node node_modules/vitest/vitest.mjs run src/api/client.auth.test.ts
```