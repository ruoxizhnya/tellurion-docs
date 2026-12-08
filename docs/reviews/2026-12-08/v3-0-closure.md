# V3.0 收口结论：P0 + M0–M4

> 日期：2026-12-08。口径：本报告只写**本轮或台账记录中真跑过的**证据；未跑项在 §5 独立成节，
> 不折成通过。逐阶段细节见各阶段报告，本文件只做汇总与判据映射。
> V3 规划范围 = **P0 + M0 + M1 + M2 + M3 + M4**，无 M5 及以后。

---

## 1. 「V3 完成」的定义

本仓（docs）与各代码仓采用同一判据，缺一不可：

1. 每个阶段的**出口证据逐条**能指到 commit / 测试名 / 报告节（不是设计目标名）；
2. 每个阶段的**阶段门 7 条**（`05` §8）过；
3. 出口与阶段门里凡「未跑」的，必须**如实登记为未跑**（`environment_failed` / `未触发`），
   不得用「有代码 / 有测试」冒充「已验」；
4. 跨阶段遗留（偏差、既有红、DDL 缺口）有登记与重开条件（本报告 §5 / §6）。

满足以上四条 ⇒ 阶段可判「完成（带边界）」。**带边界不等于完成**：边界项必须在 §5 列清。

## 2. 逐阶段状态

| 阶段 | 判定 | 收口报告 | 关键落点 | 边界（见各报告） |
|---|---|---|---|---|
| **P0** 基线稳定与裁决 | **done** | 审查 §6 + `f435309` | 六分支登记并全部合入；ADR-052 / ADR-053 Accepted；旧读面兼容约束（迁移计划 §9） | 无 |
| **M0** 协议化研究 | **done（带边界）** | [v3-m0-result.md](../2026-12-07/v3-m0-result.md) | contracts `v0.25.1`；orchestration 主账 + replay + 计数；agent 协议回测腿真跑 | 冻结策略未被 agent 消费（实跑 `expression_template`）；成本 / seed 无落点；`passed` 无真实触发（仅单测） |
| **M1** 完整策略与确定性组合 | **done（带边界）** | [v3-m1-result.md](../2026-12-07/v3-m1-result.md) | contracts `v0.26.0` / `v0.26.1`；core T3–T5 + `e2e/v3m1`；orchestration 同版本绑定；analytics 差异归因 | 出口 #2 仅装配层；无真实 Batch run 绩效（`environment_failed`，无行情栈） |
| **M2** 独立晋级与 ForwardPaper | **完成（带边界）** | [v3-m2-result.md](../2026-12-07/v3-m2-result.md) | contracts `v0.27.0` / `v0.28.0`；五仓 T0–T9 十腿 | 出口 #3 partial（FP 比较报告未产出，真栈无行情）；真栈 e2e / CI / compose 接线 / UI 未做 |
| **M3** 双跑 / 监控 / 退役 | **实现完成、验收部分未跑** | [v3-m3a](v3-m3a-result.md) / [m3b](v3-m3b-result.md) / [m3](v3-m3-result.md) | contracts `v0.29.0` / `v0.30.0` / `v0.31.0`；core 执行器 + 五维 + 八类源；orchestration 控制面；analytics 报告；strategy 八态 | 出口 #3 原判 partial（漂移面无实现）→ **Phase 0 补口**：漂移 owner 裁给 core 计算（`b72d851`，`TestBuildRunMonitorReport_DriftEvidenceCoordinates`）、analytics M4 T5 承载渲染（`2678147`）；据此 #3 改判**可复核（in-process）**，M3 报告原文不回改、以本条为准。真栈 e2e / 跨仓 HTTP 联调未跑 |
| **M4** 可选模型与 challenger（主干） | **完成（带边界）** | [v3-m4-result.md](v3-m4-result.md) | contracts `v0.32.0`（`model` 五形状）；strategy 四表复用八态；orchestration 预注册闸 + `run_evidence(kind=model_evaluation)`；core `pkg/model` 宿主 + 基线 + 回退 + `e2e/v3m4`；analytics 扣费后增量 / 漂移 / 归因报告 | **Tier 2（GBDT/DL、生成式、路由、蒸馏）未启动**（设计 §3 闸门未产出实测痛点表，无证据不开工，D-1）；生产接线在本轮补齐（§3）；真栈 e2e `environment_failed` |

> M0–M3 的逐条出口 / 阶段门映射见对应报告的 §1–§2；本表不复制。

## 3. 本轮补上的唯一实现缺口：M4 T4 生产接线

M4 T4 的交付含「`pkg/backtest` / `cmd/paperday` 接入」，此前装配层一律传 `nil` ——
宿主在、没通电。本轮补齐（core `bb1a6e4`，施工单 `CORE-V3-M4-MODEL-WIRING`）：

| 位置 | 改动 | 判据 |
|---|---|---|
| `pkg/bootstrap/model.go` | `LoadModelHost` / `BindModelEnv`：`model.*` → contracts 五形状；派生字段现算 | `TestLoadModelHost*`（未启用 nil / 半配置拒 / 字段非法拒 / plugin 拒 / 回基线且指纹稳定 / env-only） |
| `pkg/backtest` | `SetModelDecider`（与 `WithModelDecider` 同源）；空 `stock_pool` 跳过并 Warn | `TestDecideModelAtRunStartSkipsEmptyStockPool` |
| 装配四处 | `BuildBacktestEngine` / strategy-runtime Init / walk-forward 窗口工厂 / `cmd/paperday`（`MODEL_*`）；`nil` 不注入 | 编译期 + `go test ./cmd/analysis/... ./cmd/paperday/...`；typed-nil 由「nil 不注入」写法规避 |
| 配置 | `config/analysis-service.yaml` 注释态 `model:` 示例 | 配置文件仍可被现有配置用例加载 |

**语义边界不变**：`Predictor` 恒 `nil` ⇒ 启用后每次推理如实记 `model_unavailable` 并回确定性基线，
启动日志 WARN 点名「模型族未接」；模型分数仍**未进入**选股 / 下单热路径。

## 4. 跨仓版本台账（V3 收口时）

| 仓 | origin/main | 下游可依赖 tag |
|---|---|---|
| tellurion-contracts | `d63dadd` | **`v0.32.0`** |
| tellurion-kit | `0cdc7bc` | `v0.8.0` |
| tellurion（core） | `bb1a6e4` | — |
| tellurion-strategy | `ee53aea` | — |
| tellurion-orchestration | `99c9add` | — |
| tellurion-analytics | `0237f13` | — |
| tellurion-data / broker / risk / agent | 本轮未实测，沿用上一轮值（看板 §4） | — |

## 5. 未做 / 未验证（不写通过）

1. **真栈 e2e / 跨仓 HTTP 联调**：**核心侧已补验**（§9：真栈 + 真引擎 run + M2/M3 端点 + M4 拒起，
   `git` 侧证据按状态码/库内原值列出）；**跨仓 HTTP 编排链（orchestration → core 日调度 / 停止条件 /
   `run_evidence` 落行）仍未跑**，见 §9.7。
2. **Tier 2 模型族**：**未触发**（不是「没做完」）。M4 设计 §3 的进入闸门要求「实测痛点表 + 简单基线 +
   预注册对照」，该表未产出、族类未选，按 D-1 不开工。
3. **M2 出口 #3（FP 比较报告）**：partial，缺真栈行情；重开条件见 M2 报告 §5。
4. **M1 真实 Batch run 绩效**：`environment_failed`（本轮只跑单次同步回测，未跑 Batch 绩效口径）。
5. **CI**：core `b1599f1` 的 run 48074085469 **六个 job 全绿**（Build & Test / NT sidecar / Docker image /
   Doc link / Dual-run / agent-compat）；此前 Doc link 之红已由 `b1599f1` 修掉。
6. **既有遗留**（非 V3 引入、已登记）：strategy `ee53aea` commit 标题 BOM；
   orchestration 后台调度 / 并发首写唯一索引未做；agent 冻结策略未消费。

## 6. 重开条件（什么时候需要回来）

| 事项 | 重开条件 |
|---|---|
| 跨仓 HTTP 编排链（orchestration → core 日调度 / 停止条件 / `run_evidence`） | 有 orchestration 控制面可用的隔离栈（`full` + `orchestration-worker`）；core 侧端点已验（§9.4） |
| Tier 2（GBDT/DL / 生成式 / 路由 / 蒸馏） | 产出实测痛点表 + 选定族类 + 预注册对照方案（设计 §3），并按设计 §10 Tier 2 另立施工单 |
| 模型分数进热路径 | 族内推理落地并通过预注册 OOS（扣费后增量 > 0）之后 |
| FP 比较报告（M2 #3） | 真栈可跑前瞻 paper + 有可比基线 run |

## 7. 计数口径纠正（必须留痕）

`tellurion-docs/tools/check_design_trace.py` 的「V 点 / I 点 / E 判据 / 矩阵行」计数**固定扫 V2 文档**
（V2 vision 台账 + V2 追溯矩阵）。本报告与 V3 收口**不引用**那组数字（历史引用中的
`V 263 / I 263 / E 160` 属 V2 口径，与 V3 完成度无关）。V3 的判据是 §1 的四条 + §2 的逐阶段映射。

## 8. 复现命令（最小集）

```bash
# core：全量（隔离库，不碰活栈库）
cd tellurion
TEST_DATABASE_DSN='postgres://postgres:postgres@127.0.0.1:5432/tellurion_core_m4_test?sslmode=disable' \
  go test ./... -count=1 -race
TEST_DATABASE_DSN='…/tellurion_core_m4_test?sslmode=disable' \
  go test -tags=integration ./pkg/storage/... ./pkg/backtest/... -count=1

# core：M4 接线判据
go test ./pkg/bootstrap/... -run TestLoadModelHost -count=1 -v
go test ./pkg/backtest/... -run TestDecideModelAtRunStart -count=1 -v

# docs 工具链
python tools/check_design_trace.py      # 注：扫 V2 文档，V3 完成度不以此为据
```

---

## 9. 真栈验收（2026-12-08 补跑，收口后追加）

> 本节回答 §5 第 1 条「真栈 e2e = `environment_failed`」。**本轮真起栈、真打端点、真落库**，
> 判据是状态码 + 响应体 + 库内原值，不是「有测试」。仍未验的部分照旧写未验（见 §9.6）。

### 9.1 栈与镜像

| 项 | 实况 |
|---|---|
| core 镜像 | `tellurion-core:head`，`Dockerfile.service --build-arg BUILD_COMMIT=b1599f1`（HEAD `b1599f1`） |
| 兄弟镜像 | 八仓全部按各仓 HEAD 重建：data `3f1c445` / broker `155f3cd` / agent `ca93dbc` / risk `3823683` / strategy `ee53aea` / analytics `0237f13` / orchestration `99c9add` |
| compose | `-p tellurion-next` + 根 `docker-compose.yml` + `deploy/compose/isolated-test.override.yml`，`--profile full`（9 容器全 healthy） |
| 临时覆盖（`%TEMP%`，**不进仓**） | ① `RISK_SERVICE_RESOLVE_ENABLED=true` + `RISK_SERVICE_RESOLVE_URL=http://risk:8089`（不开则所有 run 以 `risk_rules_unavailable` 失败，E-V44-3）；② `data-service.TUSHARE_TOKEN=""`（见 §9.5 外仓阻塞） |
| 库 | 隔离 PG `127.0.0.1:15432`（库 `tellurion`，卷 `tellurion-next_next-pgdata`），`core_schema_migrations` **130** 行、`max(version)=130`；`run.backtest_results` 618 行 |
| 就绪 | `GET :8085/readyz` → `{"checks":{"database":"ok","sandbox_pit_audit":"ok","schema":"ok"},"status":"ready"}`；`risk /resolve` 200；`data /healthz` 200 |

### 9.2 最小行情夹具（隔离库，非部署库）

3 只票（`000001.SZ` / `000002.SZ` / `600000.SH`）× 2026-06-01–2026-07-31 工作日（45 天），
价格确定（`close = base + drift × 序号`），写入 `market.trading_calendar` / `market.ohlcv_daily_qfq` /
`public.ohlcv_daily_qfq` / `market.stocks`。**诚实登记**：灌夹具时脚本按日期区间 `DELETE` 了隔离库中
该区间的既有行（`market.ohlcv_daily_qfq` 242,740 行、`market.trading_calendar` 61 行）——只影响
隔离卷，部署库未触碰；该卷可用 `down -v` 归零重建。

### 9.3 baseline run（真引擎，不是造行）

`POST :8085/api/backtest`（`strategy=momentum`、`lookback_days=10`、`top_n=2`、`initial_capital=1000000`、
`locked_params` 三项）→ **200 `completed`，14 笔成交，45 行逐日权益**，`run_id=670887f8-8bac-421a-a101-0f012f9fd548`。
`quant.run_provenance` 原值：

```text
run_id            = 670887f8-8bac-421a-a101-0f012f9fd548
risk_rules_hash   = 84a95d7db8e10e6cd4c4324325eed03940f648071e08e1fe0043cd66c6516b2d  ← 与 risk 侧 /resolve 逐字节相同
dataset_snapshot  = 75311dc0c23333ecc1d1750562bc81c66a3954d80185c5e95a75de497dd7b1a0
engine_version    = b1599f1（BUILD_COMMIT 注入生效，不是 devel）
```

### 9.4 M2 / M3 端点（`cmd/paperday`，宿主机 `127.0.0.1:18086` 连隔离库）

| 端点 | 输入 | 实测 | 判据 |
|---|---|---|---|
| `POST /api/paper/run-day` | `trading_day=2026-07-31` | **200** `state=running`、`data_gap_days=0`、`filled=0`、`initial_equity=1006874.5923965924` | 权益按当日收盘 mark-to-market 成功 |
| 同上（同日重打） | 同一 body | **200**，响应体与首次逐字节相同 | 按日幂等：不重复推进 |
| 同上（乱序） | `trading_day=2026-07-30` | **409** `paper_day_out_of_order` | 回退拒绝 |
| 同上（无 bar 日） | `trading_day=2026-08-03` | **200** + `data_gap_days=2`（= 持仓票数），`state` 不变 | 三态诚实：缺口不折成失败 |
| `POST /api/paper/revalidation-sources` | 带 `baseline`（真 `dataset_snapshot_hash` / 故意不同的 `label_version` / `engine_version=b1599f1` / `contracts_version=v0.32.0` / `dormant_after_days=7`） | **200**，八类三态齐全：`snapshot_changed=not_fired`、`label_changed=fired`、`dependency_upgraded=fired`、`dormant_restart=not_fired`，其余四类 `unavailable` + 逐条 reason | 机械比较生效；读不到的类不冒充未触发 |
| `POST /api/paper/actual-vs-expected` | `period=[2026-06-01, 2026-08-03]` + v1 容差表 | **200** `coverage=complete`、`unresolved=[]`，五维全 `present`：`exposure` 2/2 `within`；`fills` 0/14 `exceeded`；`returns` 0.137018/1.006875 `exceeded`；`risk` 0.862982/0 `exceeded`；`stability` 2/0 `exceeded` | 五维成对计算 + 容差裁决可复核 |
| 同上（周期不含最新推进日） | `period=[2026-06-01, 2026-07-31]`（paper 已推进到 08-03） | **200** `coverage=unavailable`，五维各带 reason「权益状态停在…不在监控周期内」 | 不拿周期外权益充当本期实际值 |

库内原值（推进后的状态行）：

```text
quant.paper_equity: paper-v3-realtstack | equity=137960 | last_day=2026-08-04
  positions={"000001.SZ":6000,"600000.SH":5200} | peak_equity=1006874.5923965924 | last_gap_days=2
```

### 9.5 M4 模型接线与 fail-closed（同一份 `pkg/bootstrap.LoadModelHost`，两处入口各验一次）

| 场景 | 入口 | 实测 |
|---|---|---|
| 合法 `MODEL_*`（`gbdt` / `onnx` / 三个 `baseline` / seed=7） | `cmd/paperday`（18087） | 启动日志含 `artifact_hash=76ffbd8c…25a12eaa`、`serving_id=0922b32f…f29516`、`fallback_policy_ref=model-fallback://cccc…/08cb1962…f336bff`、`determinism_seed=7`，并有 Warn「模型族未接（Predictor=nil）」 |
| 同一组 env | analysis-service 容器 | 启动日志同上，另有一条「模型推理宿主已接入回测引擎（V3 M4 T4）」 |
| 启用后推进一天 | `run-day 2026-08-04`（18087） | **200**，日志 `model_path=fallback` / `model_cause=model_unavailable` / `model_action=baseline` / `model_decision_digest=d33b7802…279364` |
| 启用后跑回测 | `POST /api/backtest`（`run_id=b9d6fc78-e145-48ba-9d0d-205a3d1b537e`） | **200 `completed`，14 笔成交**，日志 `model_path=fallback` / `model_cause=model_unavailable` / `model_action=baseline` / digest `561e99b6…4de5731b` |
| `MODEL_ARTIFACT_FORMAT=onnx-plugin` | `cmd/paperday` | **拒起**，`exit status 1`，fatal「format=\"onnx-plugin\" 含 plugin：不得走插件加载…」 |
| 同上 | analysis-service 容器 | **`Exited (1)`**，fatal「kernel: model: 推理宿主装配被拒…kernel assembly failed」 |

### 9.6 验收中发现的缺陷：两条已修，一条留残留

**（a）data-service 在 `TUSHARE_TOKEN` 有值时拒起 —— 已修（data `185314d`，`DATA-MACRO-UNIT-ROW`）**

`tellurion-data` `3f1c445` 启动即退出：

```text
data-service wiring failed: ingest: required numeric field has no declared unit:
tushare_macro.macro_series.value is required but declares no unit
(undetermined; refusing to default to share/yuan …)
```

根因是 `DATA-SCHEMA-UNIT-GATE`（data `759b7b3`）与 `tushare_macro` 的 schema 互斥：`value` 必填 float
却没声明单位，而宏观序列的单位本就随指标而变（`%` / 指数点 / 亿元 / 汇率），单值枚举表达不了。
既有用例全走 `Transports{}`（关闸态只记 warning），所以 CI 一直是绿的。

修法：新增一等声明 `SchemaField.UnitFromRow`——数值列显式声明「单位随行」，同 schema 必须有一列
必填 string 的 `unit` 承载每行单位，与静态 `Unit`/`SourceUnit`/`Scale` 互斥（同时声明即语义矛盾，拒收）。
macro adapter 按此声明。判据：`TestRegisterConnectors_EnabledPathsPassUnitGate`（启用态注册）+
四条声明自洽用例；破坏验证在独立 worktree 做两条（改回「必填无单位」⇒ 启用态红；跳过校验 ⇒ 三条拒收红）。
真栈复核：非空 token 下 `data-service Healthy`、`/healthz` 200（修复前同一条命令是 wiring failed）。

**（b）core 只读行情表用裸名，静默读空表 —— 已修（core `1adc43b`，`CORE-MARKET-SCHEMA-QUALIFY`）**

部署库与隔离栈里 `public.ohlcv_daily_qfq` 都是 **0 行**（D4 物理搬迁留下的空壳），真数据在
`market.ohlcv_daily_qfq`（部署库实测 9,781 行）。本仓不设 `search_path`，而 `pkg/marketdata/router.go`
与 `cmd/dualrun` 用裸表名 ⇒ 永远读 public 空表，**不报错、只返回空集**；`cmd/paperday` 会把每个持仓
记成 `data_gap_days`，看起来像「行情没到」。**§9.2/§9.4 的 run-day 证据之所以能用，是因为夹具当时
同时写进了 `public`——那是测试姿态，不是生产姿态**，这一点必须写清。

修法：两个表名常量与 dualrun 的 `FROM` 显式限定 `market.`；`pkg/testenv` 的四张镜像表从 `public`
搬到 `market` schema，四处真库用例同步改限定名（测试与生产走同一条 SQL）。判据：marketdata/paperday/
backtest 真库腿全绿；破坏验证把表名退回裸名 ⇒ 三条用例红、还原复绿；真栈复核 `run-day 2026-10-15`
（该日裸名 0 行、`market.` 2 行）→ `data_gap_days=0`。

**（c）同缺陷的另两个入口（同一笔修复里补掉，不是新问题）**

修 `pkg/marketdata` 后再跑 CI，暴露了同一缺陷的另两处：① `pkg/expression` 的字段可用性探测
（四张依赖表常量 → 三张 `market.` 限定、`stock_fundamentals` 保持裸名因为它归 core；
`pkg/storage.TableHasRows` 增加 `schema.table` 支持）；② `tools/ci/seed_alignment_fixture.sql`
的建表/插入仍写 `public`，导致 Dual-run 门禁读 `market.ohlcv_daily_qfq` 报 `relation does not exist`。
两处都已改到 `market`，CI 首轮红即这两条，说明**这张门的覆盖面是有效的**。

**（d）同时修掉的既有 CI 红（外仓）**：`tellurion-data` main 从 2026-12-07 起 Staticcheck 一直红
（`internal/sync/reference_test.go` 的 `field rows is unused`，U1000），与本轮验收无关但挡着「CI 全绿」，
data `f2498a9` 删掉该字段后 CI 已绿（run [48085683067](https://github.com/ruoxizhnya/tellurion-data/actions/runs/48085683067)）。

### 9.7 仍未验（不折成通过）

1. **跨仓 HTTP 编排链**：orchestration `POST /api/paper/*` 控制面 → core `run-day` 的每日调度、停止条件触发、
   `run_evidence` 落行**未跑**（本轮只验 core 侧端点被直接调用）。
2. **analytics / strategy / orchestration 的真栈读面**：未在真栈上验（各自只跑过 in-process 判据）。
3. **worker（`--profile orchestration-worker`）异步链**：未起、未验。
4. **模型族内推理**：仍 `Predictor=nil`，本轮验证的是「回退 + 留痕 + 拒起」，不是「模型出分」。
5. **CI**：core `b1599f1` 的 run [48074085469](https://github.com/ruoxizhnya/tellurion/actions/runs/48074085469)
   六个 job 全绿（Build & Test / NT sidecar / Docker image / Doc link / Dual-run / agent-compat），同步记入 §5 第 5 条。
