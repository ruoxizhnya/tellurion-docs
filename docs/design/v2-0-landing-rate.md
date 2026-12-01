# v2.0 落地率（按 `V-` 分组）

- 快照时间：2026-12-01（第三轮：14 条「空转」逐条复核后重算）；数据来源：`v2-0-implementation-design.md` §1 的 263 条 `I-` 行 + §3 的 158 条 `E-` 行。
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
| `I-` 点位 | 263 | — |
| ① 落点代码存在 | 237 | **90.1%** |
| ② 判据入口在位 | 106 / 158 | **67.1%** |
| ② 判据空转 / 未建 | 3 | 1.9% |
| ② 需人工核定（多为报告/产物型判据，无 `-run` 可查） | 49 | 31.0% |
| ③ 端到端 | 无法统计 | 需人工核定 |

一句话：**零件面约九成，判据面约三分之二，端到端今天没有可用的统计口径**——「做到百分之多少」只能按第一档回答；第二档要打折，第三档不能算。

## 分组表

| V | 点位数 | ①有实现 | ②判据入口在位 | 判据空转/未建 | 需人工核定 | ③端到端 | 卡在哪 |
|---|---|---|---|---|---|---|---|
| V-01 | 5 | 4 | 3/3 | 0 | 0 | 需人工核定 | 1 个点落点文件不存在 |
| V-02 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 落点与判据入口齐；端到端无栈上记录 |
| V-03 | 5 | 5 | 2/3 | 0 | 1 | 需人工核定 | 1 条判据只能人工核 |
| V-04 | 6 | 6 | 3/4 | 0 | 1 | 需人工核定 | 1 条判据只能人工核 |
| V-05 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-06 | 5 | 5 | 1/3 | 0 | 2 | 需人工核定 | 2 条判据只能人工核 |
| V-07 | 5 | 2 | 0/3 | 0 | 3 | 需人工核定 | 5 点全挂起（Hawkes 未立项），3 点无落点 |
| V-08 | 6 | 6 | 1/3 | 1 | 1 | 需人工核定 | 1 条实现缺：`I-V08.P4` 的 regime→参数包路由 `pkg/risk` 未写（E-V08-3） |
| V-09 | 6 | 6 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-10 | 5 | 4 | 1/3 | 0 | 2 | 需人工核定 | 1 点无落点；2 条判据只能人工核 |
| V-11 | 6 | 6 | 3/4 | 0 | 1 | 需人工核定 | 1 条判据只能人工核 |
| V-12 | 6 | 6 | 5/5 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-13 | 6 | 6 | 1/4 | 0 | 3 | 需人工核定 | 判据多为报告型，3 条只能人工核 |
| V-14 | 6 | 6 | 2/3 | 0 | 1 | 需人工核定 | 入口齐；端到端无记录 |
| V-15 | 6 | 0 | 0/3 | 0 | 3 | 需人工核定 | 6 点全挂起（TSFM 未立 ADR / 无推理运行时） |
| V-16 | 7 | 6 | 4/4 | 0 | 0 | 需人工核定 | 1 点无落点（`schema/contract.go` 待建）；ADR-050 未 Accepted |
| V-17 | 7 | 7 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-18 | 6 | 6 | 1/3 | 0 | 2 | 需人工核定 | 2 条判据只能人工核 |
| V-19 | 6 | 5 | 3/4 | 0 | 1 | 需人工核定 | 1 点无落点 |
| V-20 | 6 | 5 | 3/3 | 0 | 0 | 需人工核定 | 1 点无落点 |
| V-21 | 6 | 5 | 3/3 | 0 | 0 | 需人工核定 | 1 点无落点 |
| V-22 | 6 | 6 | 5/5 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-23 | 6 | 6 | 1/3 | 0 | 2 | 需人工核定 | 2 条判据只能人工核 |
| V-24 | 6 | 6 | 4/4 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-25 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-26 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-27 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；隔离带/锁已落地，端到端无栈上记录 |
| V-28 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-29 | 6 | 6 | 2/3 | 0 | 1 | 需人工核定 | 1 条判据只能人工核 |
| V-30 | 6 | 4 | 1/3 | 0 | 2 | 需人工核定 | 2 点无落点 |
| V-31 | 6 | 6 | 1/4 | 0 | 3 | 需人工核定 | 3 条判据只能人工核 |
| V-32 | 6 | 6 | 3/4 | 0 | 1 | 需人工核定 | 1 条判据只能人工核 |
| V-33 | 6 | 4 | 5/5 | 0 | 0 | 需人工核定 | 2 点无落点（`Clip` 唯一入口待接线） |
| V-34 | 6 | 5 | 2/3 | 1 | 0 | 需人工核定 | 1 点无落点；E-V34-3 实现缺（analytics 无 `capacity.go`） |
| V-35 | 6 | 6 | 2/3 | 0 | 1 | 需人工核定 | 1 条判据只能人工核 |
| V-36 | 6 | 5 | 2/4 | 0 | 2 | 需人工核定 | 1 点无落点 |
| V-37 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-38 | 6 | 6 | 3/3 | 0 | 0 | 需人工核定 | 入口齐；端到端无记录 |
| V-39 | 6 | 5 | 1/5 | 0 | 4 | 需人工核定 | 1 点无落点；4 条判据只能人工核 |
| V-40 | 6 | 6 | 0/4 | 0 | 4 | 需人工核定 | 4 条判据只能人工核（锁定块/产物型） |
| V-41 | 6 | 6 | 0/3 | 0 | 3 | 需人工核定 | 3 条判据只能人工核 |
| V-42 | 7 | 4 | 5/6 | 0 | 1 | 需人工核定 | `pkg/router` 已建 P3/P4 融合腿；P1/P2/P5/P6 无落点；启用门禁按四条件仍标不可判（缺 V2 参数包） |
| V-43 | 6 | 5 | 0/3 | 1 | 2 | 需人工核定 | `orch:internal/champion` 未建；E-V43-1 未建（证据面不可得，见 `reports/v2/E-V43-1/UNCOVERED.md`）；P3 挂起 |
| V-44 | 7 | 7 | 4/6 | 0 | 2 | 需人工核定 | 落点在；五要素真实证据未跑（E-V44-1 需真实栈 + 报告） |

## 14 条「空转」的逐条判定（2026-12-01 复核，实测）

第一轮把 14 条一律记作「门禁未建」，是照抄矩阵行的过期标注。本轮按「`-list` 确认用例存在 → 实跑确认在断言 → 把被测实现改坏确认会红 → 逐字节还原复绿」重判，结论是 **11 条真判据 + 3 条未建**。

复现方式：改坏一律在 `git worktree add <tmp> HEAD` 的独立副本里做（共享工作树只留终态）；每次「改坏 exit=1 → 还原 exit=0」两段都留了输出。

| E-ID | 判定 | 实测判据（今天真跑的） | 改坏后红在哪 |
|---|---|---|---|
| E-V05-2 | 真判据 | `analytics: go test ./internal/analysis -run 'TestContribution\|TestV2Evidence' -count=1` | 「正贡献」判定放宽容差 ⇒ `contribution_test.go:86`（噪声增强 verdict=contributes） |
| E-V05-3 | 真判据 | `data: go test ./internal/catalog -run TestCostLedger -count=1` | `Check` 放行超预算 ⇒ `cost_test.go:52` |
| E-V08-2 | 真判据 | `kit: go test ./statistics/process -run 'TestHMMStability$' -count=1` | 漂移阈值放大 1000 倍 ⇒ `hmm_test.go:468`（均值平移仍判可用） |
| E-V08-3 | **未建（实现缺）** | analytics 腿真跑：`-run TestRegimeStudyEvidence`；core 腿**不存在** | 缺 `pkg/risk` 的 regime→参数包路由代码本身，`TestRegimeRouting` 无处存在；「路由失败默认防守包」无法验证 |
| E-V14-1 | 真判据 | `analytics: go test ./internal/analysis/stress -run 'TestStylizedFacts\|TestBootstrap\|TestGARCH\|TestRegimeConditional\|TestScenarios'` | `Adopted` 恒真 ⇒ `facts_test.go:128`（iid 正态被采用） |
| E-V14-2 | 真判据 | `analytics: go test ./internal/analysis/stress -run 'TestSurvivalEvidence\|TestBootstrap'` | 放宽生存判定式 ⇒ `bootstrap_test.go:190`（手算 3684 / 评估器 5000） |
| E-V24-1 | 真判据 | `analytics: go test ./internal/analysis -run 'TestPlateauNeighborhood\|TestPlateauGrid'` | `StdDev` 放大 2 倍 ⇒ `plateau_neighborhood_test.go:53`（0.5981 vs 0.2991） |
| E-V24-4 | 真判据 | `analytics: go test ./internal/analysis -run TestPlateauOOS` | `Pass` 恒真 ⇒ `plateau_oos_test.go:48`（corr=−1 却通过） |
| E-V26-3 | 真判据 | `analytics: go test ./internal/analysis -run TestSliceReport` | 去掉「缺交易清单必须拒绝」⇒ `slices_report_test.go:60` |
| E-V34-3 | **未建（实现缺）** | 无 `capacity.go`、无 `reports/v2/E-V34-3/`、无 `TestLiquidityParams` | 容量曲线、最大容量、瓶颈、参数治理都还没写；`TestParticipationCap` 只测单次截断，不能顶替 |
| E-V37-2 | 真判据 | `analytics: go test ./internal/analysis -run 'TestTCAAggregation\|TestTCAMonthly'` | 分组 `Known` 恒真 ⇒ `tca_aggregate_test.go:69`（lunch 1 笔却下结论） |
| E-V37-3 | 真判据 | `analytics: go test ./internal/analysis -run TestTCAImprovement` | improved 阈值改到 −1e9 ⇒ `tca_improvement_test.go:58` |
| E-V42-4 | 真判据 | `core: go test ./pkg/router -run 'TestBlendOOS'` | `Gain` 改成 blend−blend ⇒ `oos_test.go:67`（`ErrNoOOSGain`） |
| E-V43-1 | **未建** | `reports/v2/E-V43-1/UNCOVERED.md` 已判不可判定 | `shadow_comparison` 无落库/读面、`oos_conclusion` 不落库；`TestV1Gate` 只是 P1 腿 |

三条未建的缺口与重开条件：

- `E-V08-3`：**实现缺**，不是判据缺。重开条件 = `I-V08.P4` 在 `pkg/risk` 落码并补 `TestRegimeRouting`，本条改绑双腿。
- `E-V34-3`：**实现缺**。重开条件 = `I-V34.P5` 落码（容量曲线用例）+ `I-V34.P6` 参数治理用例，再按「报告 + 门禁」重绑。
- `E-V43-1`：已有判定，重开条件按 `UNCOVERED.md` 四条执行，不在此重复。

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
