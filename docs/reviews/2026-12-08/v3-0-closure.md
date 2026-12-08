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

1. **真栈 e2e / 跨仓 HTTP 联调**：`environment_failed`。本机无隔离栈在跑；即使起栈，也要有模型制品
   才能验「模型路径生效」——今天只有确定性基线可执行。
2. **Tier 2 模型族**：**未触发**（不是「没做完」）。M4 设计 §3 的进入闸门要求「实测痛点表 + 简单基线 +
   预注册对照」，该表未产出、族类未选，按 D-1 不开工。
3. **M2 出口 #3（FP 比较报告）**：partial，缺真栈行情；重开条件见 M2 报告 §5。
4. **M1 真实 Batch run 绩效**：`environment_failed`（无行情栈）。
5. **CI**：本轮为本地实测（core 全量 `-race` 带隔离库 `EXIT=0`、真库腿
   `-tags=integration ./pkg/storage/... ./pkg/backtest/...` 全绿）；CI 由推送后的流水线判定。
6. **既有遗留**（非 V3 引入、已登记）：strategy `ee53aea` commit 标题 BOM；
   orchestration 后台调度 / 并发首写唯一索引未做；agent 冻结策略未消费。

## 6. 重开条件（什么时候需要回来）

| 事项 | 重开条件 |
|---|---|
| 真栈 e2e（M2 / M3 / M4） | 有隔离 compose 栈 + 数据服务行情 + 至少一份模型制品 |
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
