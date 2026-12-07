---
status: evergreen
type: review
last-verified: 2026-12-07
verified-by: "M2 施工收口；数字来自 2026-12-07 本机实测与各仓 origin/main"
---

# V3.0 M2 实施结果回写：独立晋级与 ForwardPaper（2026-12-07）

> **结论先行**：M2 五类工作（双重复核、`EvidenceBundle`、晋级阶梯、`ForwardPaper` 控制面、冠军冻结）已全部落地；出口 5 条中 **4 条 done（进程内判据腿）、1 条 partial**（FP 与 Shadow 的「比较口径可复核」只到控制面 + 预注册 + 停止条件，真实对照报告未产出）；阶段门 7 条通过。**M2 阶段完成（带边界）**：全程 in-process / 专用测试库，真栈 e2e 未跑（无行情栈，与 M1 同因）。
>
> 本报告只写「本轮真跑过什么」；未跑项在 §5 独立成节。

## 1 结论（一句话）

M2 阶段完成（出口 #3 partial：FP 比较口径只到控制面），阶段门 7 条通过；`event_kernel` 仍 absent、比较报告与真栈 e2e 未做，M3 不得由本报告自动启动。

## 2 各仓交付

| 仓 | `origin/main` | 本轮提交 | tag | 证据（实测） |
|---|---|---|---|---|
| tellurion-docs | `4a594d7`→本轮 | `99461a4` T0 设计冻结稿 + `4a594d7` canonical 序对齐 + 本报告 | — | 文档工具链 4 条 EXIT=0 |
| tellurion-contracts | `f081d2c` | `88dd71d` T1a（bundle/promotion）、`f081d2c` T1b（review/forwardpaper/frozen） | **`v0.27.0`**、**`v0.28.0`** | build/vet/test/gofmt 全绿；四护栏绿；导出面 770→804→848；golden 手工 canonical 对拍 |
| tellurion-orchestration | `aa4157f` | `a12cf4a` T2（bundle+三类报告证据）、`e5024fc` T3（晋级账本+阶梯门禁）、`2b2f933` T7（FP 控制面）、`aa4157f` T9（e2e 判据腿） | — | 全仓 test 全绿（20+ 包）；T3/T4 DSN 腿真库实跑；T9 七条用例 + 12 条破坏验证 |
| tellurion-strategy | `1826d75` | `1826d75` T4（定义读面+冻结节） | — | 全绿；DSN 腿 `tellurion_strategy_test` 实跑 3 条 PASS |
| tellurion-analytics | `7ebc143` | `2497134` T6a（diff 持久化）、`7ebc143` T6b（双链报告） | — | 全绿；同输入幂等同 hash 实测 |
| tellurion（core） | `3a9678b` | `3a9678b` T8（paperday runner + Migration 082） | — | 无 DSN 红集与 HEAD 逐条一致（零新增红）；DSN 腿 `tellurion_paperday_test` 实跑（迁移零重放 + 状态腿） |

**破坏验证（23 条，全程真做）**：contracts 4+3、orchestration 3+3+3+3、strategy 3、analytics 2+2、core 3。每条「改坏 → 真红 → 逐字节还原（SHA256 前后一致）→ 复绿」。

## 3 M2 出口 5 条判定（`01` §6.3）

| # | 出口 | 判定 | 依据 / 缺口 |
|---|---|---|---|
| 1 | 缺证据 / `unavailable` / `absent` 不能晋级 | **done（in-process）** | T3 准入行逐项点名（`missing_evidence` + 类目名）；T9 `TestV3M2MissingEvidenceBlocksPromotion`；`unavailable` 不借 absent（T2 契约级 coverage 机械派生 + T9 用例 3） |
| 2 | 失败可回退；回退后仍能读旧证据 | **done（in-process）** | T3 相邻回退 + 审计三件套；T9 `TestV3M2RollbackKeepsOldEvidenceReadable`（bundle 逐字段前后一致 + 历史 5 行在案）；T4 解冻缺审计 400 |
| 3 | ForwardPaper 与 Shadow 分开，比较口径可复核 | **partial** | 分开：T7 FP 独立表/端点/生命周期，不读写影子车道；预注册 `spec_hash` + 停止条件闭集 + 停止只触发一次（T9 实测）。**缺口**：同窗口/成本/风险/基线的**对照报告**未产出——runner v1 是 buy-and-hold 无成交（T8），tracking_error/cost_drift 缺测，analytics 侧比较报告不在本期；真栈行情缺失（与 M1 同因） |
| 4 | champion 冻结节含策略版本、制品 hash、协议/证据引用 | **done（in-process）** | T4：`set_hash`/`freeze_id` 契约复算、字段逐项 Validate、指向未登记定义 409、冻结期写入拒（登记不同定义 / deprecate 冻结版本） |
| 5 | 平台验收可在负结论下通过；未达判据不得晋级 | **done（in-process）** | T9 `TestV3M2NegativeConclusionStillValidPlatform`：OOS `passed=false` ⇒ 平台面正常、仅拒晋级（无 5xx） |

## 4 阶段门 7 条

1. 出口证据有可复核 commit/报告/测试名 —— **通过**（§2/§3）。
2. 未把「存在」当「通过」 —— **通过**（出口 #3 写 partial；in-process 与真栈全程分列）。
3. 未跑项未写成已通过 —— **通过**（§5）。
4. 旧对象仍可读仍标 legacy —— **通过**（V2 `strategy_definitions` 表、promote 门禁、core 三级闸门一字未动；`legacy_factor_stage` 边界在 T0 §C-1 登记）。
5. 无第二权威 —— **通过**（bundle 不落表；迁移/复核只追加；canonical 只在 contracts；`evidence_id`/`set_hash` 全部契约复算）。
6. 破坏验证真做并逐字节还原 —— **通过**（23 条，SHA256 前后一致）。
7. 未越「明确不做」清单 —— **通过**（无自动晋级/放量/真钱/XTP/事件内核/`risk.*` 写入/RBAC 扩角色/学习型组合）。

## 5 未做 / 未验证（必须显式列出）

| 项 | 状态 | 说明 |
|---|---|---|
| 真栈 e2e（跨进程全链） | **未跑** | 无行情栈、8080–8086 无服务；与 M1 同因（environment_failed 口径，不算平台缺陷） |
| FP 真实日循环 | **未跑** | `cmd/paperday` smoke 通过（healthz/readyz/鉴权/spec 校验），但无真实行情与编排进程联动 |
| FP 对照报告（同窗口/成本/风险/基线比较） | **未做** | 出口 #3 的 partial 根因；归 M3 双跑或独立 analytics 单 |
| CI | **未跑到本轮 commit** | 各仓本轮提交均无 CI 结果；不得写「CI 通过」 |
| PG 腿 | **部分实跑** | T3（orch_m1 库）、T4（strategy_test）、T8（paperday_test）真库实跑；T7 FP 生命周期 PG 腿 SKIP（无 DSN）；SKIP 不计通过 |
| `paperday` 调仓/成交/现金腿 | **不做（v1 边界）** | buy-and-hold 期末持仓 mark-to-market；`tracking_error`/`cost_drift` 缺测如实不触发；调仓与对照口径归 M3+ |
| UI 只读面（T10） | **未做** | 可选单，未授权不开工 |
| compose / 部署接线 | **未动** | paperday（:8086）与 `CORE_PAPER_URL`/`STRATEGY_SERVICE_URL` 的编排接线留运维单 |
| M1 遗留 | **未触碰** | `risk.risk_events` 写入面（risk 仓）、`event_kernel`（ADR-044 K2–K4）、`POST /api/execution/orders` 的 `decision_id` 调用方改造清单 |

## 6 与设计的偏差

| # | 偏差 | 性质 |
|---|---|---|
| 1 | bundle `content_hash` 字段序 counts 在 items 前 | 实现冻结时与 T0 文字序不同，已回写 T0（`4a594d7`），以契约为准 |
| 2 | T3 `→champion_candidate`/`→frozen_champion` 的 FP 判据由 T7 接线（设计原写 T3 内置） | 分工细化；判据不变 |
| 3 | T8 runner v1 = buy-and-hold 无成交（设计未定执行语义） | C-5 的最小诚实实现；边界在 core `docs/SPEC.md` §7 登记 |
| 4 | 复核「approver」的 chain 允许任意值（契约 Chain 只有 investment/technical） | 身份三元组按（chain,role）解析，approver 的 chain 不参与分离判据；已写进 T3 服务注释 |
| 5 | orchestration 生产装配 `DefinitionReader`/FP runner 走 env（`STRATEGY_SERVICE_URL`/`CORE_PAPER_URL`） | T2 端口 + T7 客户端，未配置时如实 unavailable/503 |

## 7 复跑命令

```bash
# contracts（v0.27.0 / v0.28.0）
cd /c/Users/ruoxi/Workspace/tellurion-contracts && go test ./... -count=1 -p 1
# orchestration（T2/T3/T7/T9）
cd /c/Users/ruoxi/Workspace/tellurion-orchestration && go test ./... -count=1 -p 1
go test ./internal/v3m2e2e -count=1 -v          # 7 条判据腿
# strategy（T4）
cd /c/Users/ruoxi/Workspace/tellurion-strategy && go test ./... -count=1 -p 1
# analytics（T6a/T6b）
cd /c/Users/ruoxi/Workspace/tellurion-analytics && go test ./... -count=1 -p 1
# core（T8；无 DSN 的既有红是 fail-loud）
cd /c/Users/ruoxi/Workspace/tellurion && go build ./... && go test ./cmd/paperday/... ./pkg/storage/... -count=1
```

---

**一句话交接**：M2 阶段完成（出口 4 done + #3 partial：FP 比较报告未产出），阶段门 7 条通过；23 条破坏验证全还原；真栈 e2e / CI / compose 接线 / UI 未做已如实登记；M3（双跑、监控、退役）需另行授权。
