# v2.0 落地率（按 `V-` 分组）

- 快照时间：2026-12-01（第五轮：`2d5b375` / `970a6dd` / `fb691db` 三笔落地后重算）；数据来源：`v2-0-implementation-design.md` §1 的 `I-` 行 + §3 的 **159** 条 `E-` 行（新增 `E-V35-4`），以及各仓 `reports/v2/` 的**已提交**产物。
- 统计方式：落点路径存在性、`-run` 正则能否在绑定包内匹配到测试函数，由只读脚本扫 12 个仓取得（脚本在临时目录，不入仓）。**没有估数**：凑不齐的档位标「需人工核定」。

## 三档口径（先看这个，再看表）

| 档 | 口径 | 能不能机器判 |
|---|---|---|
| ① 有实现 | `I-` 行落点里至少一个路径今天在仓里存在。**存在 ≠ 完成**，只证明「不是零文件」 | 能 |
| ② 判据入口在位 | `E-` 行的 `-run` **正则**在绑定包的 `_test.go` 里能匹配到至少一个测试函数；`[R]` 行看门禁是否已建 | 能（但只证「入口在」） |
| ② 判据没走空 | 判据真的会因为「改坏」而红 | **不能**——本周三种假绿（零文件扫描、Mock 冒充生产、`-run` 零匹配）都靠人读代码 |
| ③ 端到端可跑通 | 该 `V-` 的完整业务链今天真能走完 | **不能**——无按 `V-` 维度的端到端记录，本表一律标「需人工核定」 |

> 判定 `-run` 必须按**正则**匹配（Go 的 `-run` 不锚定）。本次先按「精确函数名」判过一次，把 `-run TestReconcile` 误判成零匹配（broker `internal/reconcile` 里其实有五条 `TestReconcile_*`）——这类口径错会凭空造出「空转」。该口径已同时写进 [设计缺陷台账](v2-0-design-defect-register.md) 的判据通则。

## 总体

| 项 | 数 | 占比 |
|---|---|---|
| `I-` 点位 | 263（可解析行；§1 实有 275 行，12 行因列数/状态非法未计入，见「校验现状」） | — |
| ① 落点代码存在 | 237 | **90.1%** |
| ② 判据入口在位 | 111 / 160 | **69.4%** |
| ② 判据空转 / 未建 | 0 | 0.0% |
| ② 产物型判据已核（原记「需人工核定」） | 19 | 11.9% |
| ② 需人工核定（第五轮后余量） | 30 | 18.8% |
| ③ 端到端 | 无法统计 | 需人工核定 |

一句话：**零件面约九成；判据面可机器复核 111/160（69.4%），另有 19 条产物型判据经仓内留痕判掉（11.9%），空转为 0；端到端今天仍没有可用的统计口径**——「做到百分之多少」只能按第一档回答；第二档要打折，第三档不能算。

> 与其它会话报来的「109/158」差异只有一处：`fb691db` 新增了 `E-V35-4`（换手日账面），它是可跑判据（`TestTurnoverLedger` 8 条子用例在 `pkg/storage/turnover_ledger_test.go`，无 build tag），因此**入口 +1、分母 +1**；其余三档数字一致。

## 分组表

| V | 点位数 | ①有实现 | ②判据入口在位 | 判据空转/未建 | 需人工核定 | ③端到端 | 卡在哪 |
|---|---|---|---|---|---|---|---|
| V-01 | 5 | 5 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-02 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-03 | 5 | 5 | 2/2 | 0 | 1 | 需人工核定 | 1 条判据只能人工核（无 `-run` / 报告型） |
| V-04 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐（`E-V04-3` 是 `psql` 型，已按产物判）；端到端无记录 |
| V-05 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-06 | 5 | 5 | 2/2 | 0 | 1 | 需人工核定 | 1 条判据只能人工核（无 `-run` / 报告型） |
| V-07 | 5 | 5 | 0/0 | 0 | 3 | 需人工核定 | 3 条判据只能人工核（无 `-run` / 报告型） |
| V-08 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐（`E-V08-3` 双腿已判，见下节）；端到端无记录 |
| V-09 | 6 | 6 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-10 | 5 | 5 | 1/1 | 0 | 2 | 需人工核定 | 2 条判据只能人工核（无 `-run` / 报告型） |
| V-11 | 6 | 6 | 3/3 | 0 | 1 | 需人工核定 | 1 条判据只能人工核（无 `-run` / 报告型） |
| V-12 | 6 | 6 | 5/5 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-13 | 6 | 6 | 1/1 | 0 | 3 | 需人工核定 | 3 条判据只能人工核（无 `-run` / 报告型） |
| V-14 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-15 | 6 | 6 | 0/0 | 0 | 3 | 需人工核定 | 3 条判据只能人工核（无 `-run` / 报告型） |
| V-16 | 7 | 7 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-17 | 7 | 7 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-18 | 6 | 6 | 1/1 | 0 | 2 | 需人工核定 | 2 条判据只能人工核（无 `-run` / 报告型） |
| V-19 | 6 | 6 | 3/3 | 0 | 1 | 需人工核定 | 1 条判据只能人工核（无 `-run` / 报告型） |
| V-20 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-21 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-22 | 6 | 6 | 5/5 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-23 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-24 | 6 | 6 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-25 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-26 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-27 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-28 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-29 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-30 | 6 | 6 | 1/1 | 0 | 2 | 需人工核定 | 2 条判据只能人工核（无 `-run` / 报告型） |
| V-31 | 6 | 6 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-32 | 6 | 6 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-33 | 6 | 6 | 5/5 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-34 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-35 | 6 | 6 | 4/4 | 0 | 0 | 需人工核定 | 入口齐（`E-V35-4` 本回合新判，`TestTurnoverLedger` 八条子用例）；端到端无记录 |
| V-36 | 6 | 6 | 2/2 | 0 | 2 | 需人工核定 | 2 条判据只能人工核（无 `-run` / 报告型） |
| V-37 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-38 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-39 | 6 | 6 | 4/4 | 0 | 1 | 需人工核定 | 1 条判据只能人工核（无 `-run` / 报告型） |
| V-40 | 6 | 6 | 2/2 | 0 | 2 | 需人工核定 | 2 条判据只能人工核（无 `-run` / 报告型） |
| V-41 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-42 | 7 | 7 | 5/5 | 0 | 1 | 需人工核定 | 1 条判据只能人工核（无 `-run` / 报告型） |
| V-43 | 6 | 6 | 2/2 | 0 | 1 | 需人工核定 | 入口齐（`E-V43-1` 两刀留痕已落 `2a8d26f`）；`E-V43-2/3` 门禁未建 |
| V-44 | 7 | 7 | 4/4 | 0 | 2 | 需人工核定 | 2 条判据只能人工核（无 `-run` / 报告型） |
## 14 条「空转」的逐条判定（2026-12-01 复核，实测）

第一轮把 14 条一律记作「门禁未建」，是照抄矩阵行的过期标注。本轮按「`-list` 确认用例存在 → 实跑确认在断言 → 把被测实现改坏确认会红 → 逐字节还原复绿」重判，结论是 **12 条真判据 + 2 条未建**（E-V34-3 于 2026-12-01 第二轮补实现后转真判据）。

复现方式：改坏一律在 `git worktree add <tmp> HEAD` 的独立副本里做（共享工作树只留终态）；每次「改坏 exit=1 → 还原 exit=0」两段都留了输出。

| E-ID | 判定 | 实测判据（今天真跑的） | 改坏后红在哪 |
|---|---|---|---|
| E-V05-2 | 真判据 | `analytics: go test ./internal/analysis -run 'TestContribution\|TestV2Evidence' -count=1` | 「正贡献」判定放宽容差 ⇒ `contribution_test.go:86`（噪声增强 verdict=contributes） |
| E-V05-3 | 真判据 | `data: go test ./internal/catalog -run TestCostLedger -count=1` | `Check` 放行超预算 ⇒ `cost_test.go:52` |
| E-V08-2 | 真判据 | `kit: go test ./statistics/process -run 'TestHMMStability$' -count=1` | 漂移阈值放大 1000 倍 ⇒ `hmm_test.go:468`（均值平移仍判可用） |
| E-V08-3 | 真判据（双腿） | analytics `-run TestRegimeStudyEvidence`；core `go test ./pkg/risk -run TestRegimeRouting -count=1` | 未声明兜底却回落默认包 / 映射缺项静默 / 版本·状态错配放行 / 兜底不标注为兜底 / 装配期不核兜底包存在 ⇒ 五条各自红（独立 worktree @ `16f7cbf`） |
| E-V14-1 | 真判据 | `analytics: go test ./internal/analysis/stress -run 'TestStylizedFacts\|TestBootstrap\|TestGARCH\|TestRegimeConditional\|TestScenarios'` | `Adopted` 恒真 ⇒ `facts_test.go:128`（iid 正态被采用） |
| E-V14-2 | 真判据 | `analytics: go test ./internal/analysis/stress -run 'TestSurvivalEvidence\|TestBootstrap'` | 放宽生存判定式 ⇒ `bootstrap_test.go:190`（手算 3684 / 评估器 5000） |
| E-V24-1 | 真判据 | `analytics: go test ./internal/analysis -run 'TestPlateauNeighborhood\|TestPlateauGrid'` | `StdDev` 放大 2 倍 ⇒ `plateau_neighborhood_test.go:53`（0.5981 vs 0.2991） |
| E-V24-4 | 真判据 | `analytics: go test ./internal/analysis -run TestPlateauOOS` | `Pass` 恒真 ⇒ `plateau_oos_test.go:48`（corr=−1 却通过） |
| E-V26-3 | 真判据 | `analytics: go test ./internal/analysis -run TestSliceReport` | 去掉「缺交易清单必须拒绝」⇒ `slices_report_test.go:60` |
| E-V34-3 | **真判据**（2026-12-01 第二轮补实现） | `analytics: go test ./internal/analysis -run 'TestCapacityCurve\|TestCapacityEvidence'` + `reports/v2/E-V34-3/capacity.md` + 门禁；取数口腿 `core: go test ./pkg/risk -run TestLiquidityADTPort` 与 `core: go test ./pkg/backtest -run TestADTProvider` | ① 网格未见顶却给容量 ⇒ `capacity_test.go:161`（AUM=5e8）；② 把参与率截断当容量 ⇒ `capacity_test.go:77`（1e8 vs 闭式解 1.469e8）与 `:110`（价差 15bps 容量不降）；③ 取数口把缺读数当 0 ⇒ `liquidity_adt_test.go:64`（Known=true 且 ADT=0） |
| E-V37-2 | 真判据 | `analytics: go test ./internal/analysis -run 'TestTCAAggregation\|TestTCAMonthly'` | 分组 `Known` 恒真 ⇒ `tca_aggregate_test.go:69`（lunch 1 笔却下结论） |
| E-V37-3 | 真判据 | `analytics: go test ./internal/analysis -run TestTCAImprovement` | improved 阈值改到 −1e9 ⇒ `tca_improvement_test.go:58` |
| E-V42-4 | 真判据 | `core: go test ./pkg/router -run 'TestBlendOOS'` | `Gain` 改成 blend−blend ⇒ `oos_test.go:67`（`ErrNoOOSGain`） |
| E-V43-1 | **未建** | `reports/v2/E-V43-1/UNCOVERED.md` 已判不可判定 | `shadow_comparison` 无落库/读面、`oos_conclusion` 不落库；`TestV1Gate` 只是 P1 腿 |

一条未建的缺口与重开条件（`E-V08-3`、`E-V34-3` 已于 2026-12-01 转真判据，见上表）：

- `E-V43-1`：已有判定，重开条件按 `UNCOVERED.md` 四条执行，不在此重复。

`E-V34-3` 的余量（已转真判据，但有一点仍未落）：`I-V34.P6` 的 **risk `internal/rule` 流动性参数字典 + contracts `parameter_bounds` 可选字段** 未发版；
本轮落的是 core 侧口径治理（`ADTCaliber` 的版本/窗口/最少观测/陈旧天数未登记即拒）与容量曲线判据。重开条件 = contracts 发版加字段 + risk 补 `TestLiquidityParams`，再把本条绑成双腿。

## 第四轮：下推 11 仓时判掉的 19 条（原「需人工核定」）

判定口径（**没有跑各仓测试**，只按已提交留痕判）：

1. 判据原文的失败条件有可执行面（不是「写个报告就行」）；
2. 仓内**已提交**产物 + 改坏即红的留痕（`mutation.log` 里有非零退出与还原后 exit 0），或仓内台账点名了提交哈希；
3. 产物今天在仓里（`git ls-files` 可查，不是工作区未跟踪文件）。

本轮不进入各仓执行代码，**没跑过的测试不写成跑过**。

| E- | 落点仓 | 依据（可复核路径） |
|---|---|---|
| E-V04-3 | data | `reports/v2/E-V04-3/{report.md,explain.txt,mutation.log}`；改坏在钉版本容器 `tellurion-timescale-verify` 内做（有扩展 / 无扩展两库对照） |
| E-V06-1 | kit | `statistics/process` 随 kit `v0.6.0`（tag `2dcce78` → commit `512b431`）发布，判据 `go test ./statistics/process -run TestParameterRecovery -v`。**无 mutation 留痕**，按「版本已发 + 判据在位」判，强度弱于其余 18 条 |
| E-V14-3 | analytics | `reports/v2/E-V14-3/{reproducibility.md,metrics.json,mutation.log}`：同参两次同一报告身份 / 同一字节，非压力用途 400 拒绝 |
| E-V23-1 | core | `reports/v2/E-V23-1/mutation.log`：8 条前视反例 / 7 组改坏，`e2e/v2` 已建 |
| E-V23-2 | core + data + risk + agent + analytics | 五仓各一份 `reports/v2/E-V23-2/mutation.log`（静态守卫 `TestNoFutureAccess` + 自检腿） |
| E-V29-2 | core + agent | 两腿各一份 `reports/v2/E-V29-2/mutation.log`（core：启动 fail-fast；agent：错误点名 owner） |
| E-V31-2 | core | `reports/v2/E-V31-2/mutation.log`（命中黑名单的买单被拒、卖出放行） |
| E-V31-3 | core | `reports/v2/E-V31-3/mutation.log`（回测名单 PIT，事后名单不得回灌） |
| E-V31-4 | risk | `reports/v2/E-V31-4/{review.md,mutation.log}`（申诉 / 移除须理由 + 审批 + 历史） |
| E-V32-3 | core | `reports/v2/E-V32-3/mutation.log`（盘前缺数据保守降级） |
| E-V35-3 | core | `reports/v2/E-V35-3/{parity.md,mutation.log}`（回测与实盘同一冷静期） |
| E-V39-1 | agent | `reports/v2/E-V39-1/mutation.log` + 提交 `f201362`（只读 Server，写能力拒绝而非降级） |
| E-V39-2 | agent | `reports/v2/E-V39-2/{mutation.log,network-declaration.md}` + 提交 `c643e46` |
| E-V39-4 | agent | `reports/v2/E-V39-4/mutation.log` + 提交 `fabed94`（调用审计 + `ai.mcp_tool_calls`） |
| E-V40-1 | core + agent | `reports/v2/E-V40-1/mutation.log`（core：三态各说各的）+ agent 同目录 `real-stack.log` |
| E-V40-4 | agent | `reports/v2/E-V40-4/mutation.log` + 提交 `e78fd59` / `211903e`（`ai.skill_runs` 成败都记） |
| E-V41-1 | agent | `reports/v2/E-V41-1/mutation.log` + 提交 `9e5c174`（角色越界拒绝） |
| E-V41-2 | agent | `reports/v2/E-V41-2/mutation.log` + 提交 `9e5c174`（证据门槛三态） |
| E-V41-3 | agent | `reports/v2/E-V41-3/mutation.log` + 提交 `9e5c174`（经验库 provenance + 重启后仍成立） |

**受影响的 `V-`（需人工核定：第四轮前 → 后）**：V-04 1→0、V-06 2→1、V-14 1→0、V-23 2→0、V-29 1→0、V-31 3→0、V-32 1→0、V-35 1→0、V-39 4→1、V-40 4→2、V-41 3→0（合计 19 条）。分组表已按此改写。

### 仍判不了的 30 条（点名，不猜）

| 形态 | E- | 为什么判不了 |
|---|---|---|
| 产物型但产物不在仓 | E-V42-5、E-V44-3、E-V44-5 | `E-V42-5` 目录只有 gate-order 的 `mutation.log`，设计要的 `production-models.md` 不在；`E-V44-5` 的 `schedule.md` 缺；`E-V44-3` 的冻结清单未落 |
| 有真判据但缺破坏验证留痕 | E-V43-1 | B4 落地后 ①③ 已齐（`TestProductionStageSource_RealEvidenceStopsAtIdentityV1` 实跑 PASS、名字已进 §1 `I-V43.P5`），但 `mutation.log` 仍是调查期「未执行」空账，② 不满足 |
| 主体在他仓、那条腿未建 | E-V03-1、E-V36-2、E-V36-4、E-V40-2、E-V40-3 | `E-V03-1` 正式判据在 strategy（本仓只交 core 切片）；`E-V36-2` 的账本腿 `TestAckChain` 未建，broker 自述「整体仍未通过」；`E-V36-4` 的 `TestSingleEquitySource` 未建；`E-V40-2` 缺 analytics `SkillReport` 腿；`E-V40-3` 缺 orch 宿主腿 |
| 明写「未覆盖」的挂起点 | E-V07-1、E-V07-2、E-V07-3、E-V15-1、E-V15-2、E-V15-3 | Hawkes / TSFM 未立项，判据无处可挂；这是「未覆盖」，不是「待判」 |
| 门禁未建 | E-V06-3、E-V08-1、E-V10-3、E-V11-2、E-V13-2、E-V13-3、E-V13-4、E-V18-1、E-V18-3、E-V19-4、E-V30-1、E-V30-2、E-V39-3、E-V43-2、E-V43-3 | 矩阵行自述缺断言 / 缺包；建成前不得声称通过。`E-V39-3` 的 `AGENT-V2-W5-MCP-SANDBOX-NETWORK-DECLARATION` 仍 ⏸；`E-V43-2` / `E-V43-3` 连产物目录都没有 |

## 下推 11 仓时发现的漂移（2026-12-01，只登记，未改代码）

| # | 形态 | 事实 | 证据 / 处置 |
|---|---|---|---|
| D-1 | **目标有、实现设计无落点** | ui 仓在 263 条 `I-` / 158 条 `E-` 里**一条落点都没有**，而目标正文 §4 要求它展示证据 / 未评估 / 环境失败 / 对照回退 | 对实现设计 §1/§3 全表按 `ui:` 前缀 grep 零命中；已写进 `tellurion-ui:docs/ARCHITECTURE.md` §9，补点归 docs 仓 |
| D-2 | 设计 §3「现状」列过期 19 条 | 上节 19 条 `E-` 的命令列原写「门禁未建，建成前本条不得声称通过」，而 owner 仓早已建成并留改坏即红记录 | **已订正**：19 条 §3 行改为真实命令 + 证据路径，逐条标「2026-12-01 订正」；类型 `[R]`→`[T]` 共 6 条（`E-V08-2` / `E-V24-4` / `E-V26-3` / `E-V37-3`，以及第二轮按实名对齐后收口的 `E-V05-3` / `E-V42-4`；三条核实见实现设计 §3.1） |
| D-3 | 仓内文档自述现状过期 | core `docs/ARCHITECTURE.md` §10 原文写「`pkg/risk/interfaces.go:95` 仍是 panic stub 且零调用者；`DataVersion` 仍为空串」，实际 `CheckOrder` 已落 `pkg/risk/checkorder.go` 且已接线 | **本轮已订正该句**（core `8429207`）；仍为 stub 的是 `CalculatePosition` / `DetectRegime` / `CheckStopLoss` |
| D-4 | 仓内文档自相矛盾（**跨仓待核项 TC-01**，见下节） | broker `docs/ARCHITECTURE.md` §10 两条都写「2026-12-01 施工完成 … pin 升 `tellurion-contracts`」，版本分别是 `v0.17.0` 与 `v0.12.0`，方向相反 | **docs 仓不裁决**，已转 TC-01 交 broker 自核 |
| D-5 | 目标 §4 与实现设计的边界不一致 | 目标 §4 写「`kit` 无 v2.0 目标增量」，实现设计把 GBM/OU 与 HMM 估计器腿落在 kit | kit 文档已按「以实现设计为准」注明订正；两处正文仍不一致，待 docs 仓统一口径 |
| D-6 | 追踪质量（第二轮已记，仍在） | `E-V06-2` / `E-V09-4` 的「绑定 I-」列写整版 `I-V06` / `I-V09`，不是具体点位 | `v2-0-implementation-design.md` §3 |

## 跨仓待核项（docs 仓只登记，不裁决）

| 编号 | 待核什么 | owner | 关闭条件 |
|---|---|---|---|
| TC-01 | broker `docs/ARCHITECTURE.md` §10 两条「pin 升 `tellurion-contracts`」方向相反（同日，一条 `v0.17.0`、一条 `v0.12.0`） | `tellurion-broker` | 核 `go.mod` 的实际 pin 与两条提交的先后，订正较旧那条的日期或版本号；关闭时两条陈述的版本单调不减且与 `go.mod` 一致 |

## 反向漂移：已补进设计（第二轮）

第一轮列出的三条漂移已各自有了 `I-` 点与 `E-` 判据，不再是「做了没写」：

| 已实现的东西 | 证据 | 现在的位置 |
|---|---|---|
| 闸门「适用集 + 第三态 + 总体 verdict」 | `tellurion:pkg/risk/gate_order.go`、`order_chain.go` + `TestGatePresetGolden` / `TestOrderChainVerdict` | `V-44.P7` / `I-V44.P7` / `E-V44-6`（判定语义独立成点，不再寄生在「后处理顺序」一句话里） |
| 门序身份的接线守卫（已从「零生产写入点」翻成「必须已接线」） | `tellurion:pkg/backtest/clip_provenance_wiring_test.go`（`TestClipProvenanceRequireComparableIsWiredToRecomputeEntry`，含扫描文件数自证） | `V-42.P7` / `I-V42.P7` / `E-V42-6` |
| 受保护约束回填纪律（任意谓词、脏库只 WARN 不击穿启动） | `tellurion-data:internal/schema/guard.go`（`GuardedConstraint.Check`）+ 两条 schema 用例 | `V-16.P7` / `I-V16.P7` / `E-V16-4`（库级不变式只有靠它才能落到存量库） |

另有一条追踪质量问题（不是漂移）：`E-V06-2`、`E-V09-4` 的绑定列写整版 `I-V06` / `I-V09`，不是具体点位，追溯时无法定位到哪一条实现。

## 复现方式

脚本不进仓（`%TEMP%\landing\`）：`scan.py` 扫落点与 `-run` 正则匹配，`agg.py` 按 `V-` 聚合。重跑即可刷新本表；**口径变化必须改脚本，不许改数字**。

## 第六轮：`E-V08-3` 与 `E-V43-1` 重判（2026-12-01 晚）

### `E-V08-3` → 判据成立（三条齐）

1. **命令今天能跑**：core `go test ./pkg/risk -run TestRegimeRouting -count=1` → `ok`（`regime_routing_test.go`，8 组子用例）；analytics `go test ./internal/analysis -run TestRegimeStudyEvidence -count=1` → `ok`（`regime_study_test.go`）。
2. **改坏即红留痕**：`reports/v2/E-V08-3/mutation.log`（core `9da5bda`）——基线 `EXIT=0`；M1 `Validate` 不校验来源、M2 不比对参数摘要、M3 兜底不留 `fallback_reason`、M4 `Routed()` 跳过校验，**四刀各 `exit 1`**；复绿 `exit 0`，且还原文件 sha256 与 `git hash-object` 均与改坏前**逐字节一致**。**强度不均的如实说明**：路由本体的另 5 刀（未声明兜底却回落 / 映射缺项静默 / 版本状态错配放行 / 兜底不标注 / 装配期不核兜底包）只在实现设计 §3 有叙述，**没有逐刀 exit 码**，不计入本条的证据强度。
3. **§1 绑定行含该测试名**：`I-V08.P4` 写 `TestRegimeRouting`、`I-V08.P5` 写 `TestRegimeStudyEvidence`，两条都在。

> **时点归档（我读漏了一条）**：`afdd847`（core 路由腿）落在 **09:53:55**，而我把「门禁未建」写进本文件的提交是 **09:56:33**（`170bb2a`）——**早我 3 分钟**，属我扫完没重扫就读漏，不是对方后补。`16f7cbf`（`on_unknown` 显式化，10:05:56）在 `170bb2a` 之后、`986ad06` 之前；`5d1cf7b`（来源面 + 四刀留痕，11:42:34）在 `986ad06` 之后。两类原因都要如实记：一条是我漏读，两条是真后落。

### `E-V43-1` → 两刀已落，`[T]` 成立

上一轮写「还缺 mutation 两刀」已过期：`reports/v2/E-V43-1/mutation.log` 现为 9362 字节（core `2a8d26f`「读不到降级 / 缺席放行」两刀），已改标 `[T]`。措辞边界不变——**它钉的是「证据面不再挡路」，不是「已经能晋级」**：放行仍被 identity / v1 挡住，`allowed=false` 如实。

### `E-V34-3` → 早已成立，不是本轮变化

`[R]` 型但有实跑命令 + `reports/v2/E-V34-3/capacity.md` + 门禁；ADT 取数口在 core `30a57d2`、容量曲线在 analytics `fedba56`。它一直计在「入口在位」，不在「需人工核定」。

### 第七轮：本小时 6 笔落地的回写（2026-12-01 13:00 前后）

按三条标准逐笔判，结论是**没有任何一笔改变①②的计数**——它们都落在**已计入的行**上，是把「有落点」变成「有实现 + 有证据」，不是把「没有」变成「有」：

| 落地 | 提交 | 对应行 | 判据今天实跑 | 是否改计数 |
|---|---|---|---|---|
| 参与率上限读侧 | contracts `v0.22.0` + `ee81cf9` + risk `80ab909` | 流动性门（`E-V35-3` 一族） | `pkg/risk -run 'TestParticipationCap\|TestManualOrderParticipationCapThreeState'` **PASS** | 否，`E-V35-3` 已在「产物型已判」 |
| 换手门接线 | `f1abda4`（`V-35.P3`） | `I-V35.P3` / `E-V35-3` | `TestTurnoverBudgetMustBeOpened`、`TestTurnoverGateReasonDistinguishesFailures` **PASS** | 否；且**默认配置未开、生产 `evaluated` 仍 2** |
| PIT 审计生产注入 | `eef0cd6` | 沙箱审计 / readyz 三态 | `cmd/analysis -run TestPITAudit` **ok**（含 `OnAssembledEngine`） | 否，该行原就 machine 可判 |
| 直调 gap=0 表态 | `b578b91` | 隔离带零值（`E-V27-*`） | `-run 'TestRunWalkForwardRequiresExplicitIntent\|TestRunIntentIsNotConstructibleByZeroValue\|TestOOSevidenceRunRejectsZeroGap\|TestResearchRunStillRejectsExplicitZeroGap'` **ok** | 否 |
| 影子口径指纹 | `04dd7c3`（`V-25.P2` 第一段） | `E-V25-2` | `internal/champion -run TestStageGate` **ok** | 否，原就 machine |
| `E-V44-1` 真栈证据 | `56b69f2` | `E-V44-1` | `-run 'TestV1Elements\|TestProductionStageSource_RealEvidence'` **ok** | 否，原就 machine；**结论是下调不是通过** |

**为什么计数不变**：① 只看 `I-` 落点路径是否存在，这 6 笔新文件（`cmd/analysis/wiring/turnover_ledger.go` 等）**不在任何 `I-` 行的落点列里**，属于既有落点内的接线与证据；② 只看「判据入口在不在」，这 6 条对应的 `E-` 行原本就计在 machine 侧。所以 ① 仍 237/263、② 仍 111/160——**这一小时的产出提高的是判据强度与生产可达性，不是条目数**。

## 统计口径的已知边界（不靠调阈值）

`scan.py` 连跑两次、`scan.json` 逐条比对 **0 条分歧**——数字是确定的，不存在「随机漂 ±1~2」。唯一的不一致是**系统性**的：`E-V35-4` 的命令列带 `TEST_DATABASE_DSN=… go test …` 前缀，脚本取不到包路径，每次都把它判成「空转」；人工核为入口（`pkg/storage/turnover_ledger_test.go`，8 条 `TestTurnoverLedger*`，无 build tag）。

所以本文件的「空转 0」= **脚本 0 + 人工纠 1**；直接看脚本输出会看到 1 条空转。这一处**不调阈值、不改脚本**，作为口径边界记在这里。

## 校验现状（FAIL 7 → 0）

`python tools/check_design_trace.py` 当前 **PASS**（2026-12-04 复核，2026-12-06 合并后重跑）：原先的「`E-V43-1` 为 `[R]` 但缺门禁」已随改标 `[T]` 消失；`E-V42-7` 的 §3 入口测试 `TestTradingAge` 未进 §1 绑定行已在 `b756469` 补齐（同时新增 §3 `-run` 包路径 vs §1 落点/同名用例包校验，并修掉 core `walkforward/shadow_spec.go` 删除后 `E-V25-1` 的零匹配）。计数与映射（263 `V-` / 263 `I-` / 160 `E-` / 160 矩阵行 / 263 施工单 / 47 边）PASS；`§3 -run` 已校验 **150** 条、标注未执行 **28** 条（不计入通过；`E-V39-3` 转真判据 + 历史订正注不再被误计为「未执行」，故较上一轮 148/37 变化）；`check_doc_links.py` 活跃层 0 断（2026-12-06 实测，条目数随 V3 文档增加而增长，不冻结旧值）。

最后一项（`E-V42-7` 的 `TestTradingAge` 未进 §1）已在 `I-V42.P4` 验收列补齐，且**先核名再补**：`go test ./pkg/risk -list '.*TradingAge.*'` 实际列出 `TestTradingAgeSkipsNonTradingTime` 与 `TestTradingAgeUndecidableSources` 两条——`TestTradingAge` 是**前缀不是函数名**，同批核实的 `TestSessionFreshness*`（5 条）、`TestReferenceQuote*`（2 条）也都是真实存在的用例；§1 里写明「是前缀、实命中哪几条」，不照抄 §3 的写法。

起点是 7 项（`11f1dab` 把 11 条命令改成 `-run` 实测式、类型仍标 `[R]` 引入）。逐条处置：

| E- | 处置 | 依据 |
|---|---|---|
| E-V08-2 | `[R]`→`[T]` | 实跑 `ok`；`mutation-kit.log` 基线 EXIT=0 / 改坏 EXIT=1 / 逐字节还原；测试名在 §1 `I-V08.P6` |
| E-V24-4 | `[R]`→`[T]` | 实跑 `ok`；`mutation.log` exit 0/1；§1 `I-V24.P5` |
| E-V26-3 | `[R]`→`[T]` | 实跑 `ok`；`mutation.log` exit 0/1；§1 `I-V26.P5` |
| E-V37-3 | `[R]`→`[T]` | 实跑 `ok`；`mutation.log` exit 0/1；§1 `I-V37.P5` |
| E-V42-4 | 首轮留红 → 第二轮 `[R]`→`[T]` | 是**命名对不上**而非判据缺失：`-run 'TestBlendOOS'` 是组前缀，`go test -list '.*'` 的实名 6 条里没有该函数；门禁本身由 `TestEnablementRejectsNoGain` 钉。按实名把 §1 / §3 / 测试三方对齐后三条齐（两条命令实跑 `ok`、`mutation.log` M4 exit 1→0）。**没有新写测试函数** |
| E-V05-3 | 首轮留红 → 第二轮 `[R]`→`[T]` | 差的只是 §1 绑定行没写命令；补 `go test ./internal/catalog -run TestCostLedger -count=1` 后三条齐（实跑 `ok`、`mutation.log` 两刀 exit 1→0） |
| E-V43-1 | 第三轮 `[R]`→`[T]`（B4 落地后补齐破坏验证） | ① 实跑 `go test ./cmd/analysis -run TestProductionStageSource_RealEvidenceStopsAtIdentityV1` = PASS；③ 测试名在 §1 `I-V43.P5`；② `reports/v2/E-V43-1/mutation.log` 两刀：M1 `unavailable`→`absent`（含 503 分支返回 nil）6 条断言红、M2 缺席证据放行 5 条断言红，各自 exit 1 → 逐字节还原 → exit 0（core `2a8d26f`） |

`E-V43-1` 那一项已按上面第二刀收口：两刀破坏验证进 `reports/v2/E-V43-1/mutation.log`（core `2a8d26f`），类型改 `[T]`。**这一项转绿没有放宽脚本，也没有改口径**：判据、命令、§1 绑定行一个都没动，变的只有「破坏验证留痕在不在」。它仍不代表「已经能晋级」——`identity` / `v1_elements` 还是 `absent`（见 §3.1 的那条现状）。

### 第五轮：其余 FAIL 的归因（谁负责、等什么）

`970a6dd` / `2d5b375` / `fb691db` 落地后，校验从「1 项红」变成「4 项红」，**都不是本文件或落地率口径的问题**，逐条如下：

| FAIL | 来源 | 事实 | 谁负责 / 等什么 |
|---|---|---|---|
| `L739 I-V34.P5` 行列数=8（应 7） | `970a6dd` | 该行末列 `-run 'TestCapacityCurve\|TestCapacityEvidence'` 的转义竖线把单元格切开；连带「实现 I 点 262 ≠ 高层 263」「缺少点 V-34.P5」「施工单出现未定义点」「§0.3 W2 漏标」四项计数红同源 | 负责：`970a6dd` 那一路（V-34 容量/ADT）。等什么：把该列改成不切分的写法（如 `` `-run 'TestCapacityCurve' -v` ；`-run 'TestCapacityEvidence' -v` ``），修完这四项一起消失 |
| `L740 I-V34.P6` 状态非法「部分」 | `970a6dd` | 该列只接受单一处置（新建/改造/复用/…），「部分」不是合法值 | 同上；应改 `改造` 并把「部分」写进现状列 |
| `E-V08-3` 的 `TestRegimeStudyEvidence` 未进 §1 绑定行 | `2d5b375` | §3 已改为 `[T]` 并要求该测试名，§1 的 `I-V08.P4/P5` 验收列还没写这条命令 | 负责：`2d5b375` 那一路。等什么：在 §1 绑定行补同名命令。**别为了让校验变绿把 §3 退回 `[R]`** |
| `E-V43-1` 为 `[R]` 但缺门禁 | core B4（`496b102`） | 判据已落地且实跑 PASS，缺的是 `reports/v2/E-V43-1/mutation.log` 里的破坏验证留痕 | **已消**：两刀（`unavailable`→`absent` 必红；缺席证据放行必红）已留痕（core `2a8d26f`），该条改 `[T]`，FAIL 归零 |

我上一轮那两处（`I-V43.P5` 的验收命令 + 现状订正、`E-V43-1`/§3.1 的表述）**已在 HEAD**（随 `970a6dd` 一并入仓，工作区无残留），不是任何一项 FAIL 的来源。
