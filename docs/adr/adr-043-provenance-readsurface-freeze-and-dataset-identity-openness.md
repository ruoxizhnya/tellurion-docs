# ADR-043 · 冻结读面与新数据源开放：provenance 读面不承载数据版本状态

- **Status**: **Accepted**（2026-12-01；主任指令「深入研究后选最优解推进」，本记录按该授权落裁）
- **Date**: 2026-12-01
- **Deciders**: 主任（目标与口径）＋ 执行侧研究（候选对比与实现拆单）
- **Related**: [ODR-075](../archive/odr/odr-075-v2-four-rulings.md) D2（`data_version` 入 `dataset_snapshot_hash`）；[ADR-042](adr-042-readonly-snapshot-and-coarse-screening-boundary.md) D1/D7（快照身份复用、未登记版本不得用于重放一致性判定）；`docs/design/v2-0-target-architecture.md` §5.1/§7；`docs/design/v2-0-as-built-architecture.md` §3.7/§3.8
- **Supersedes**: n/a（本条只定「状态放哪、开放点放哪」，不改 `DatasetSnapshotInput`、hash 算法或既有读面字段）

---

## 1. 背景与卡点

**卡点不是「字段放不下」，是「状态是否该由读面拥有」。**

三处事实（2026-12-01 实测）：

1. **表 14 列、读面 15 键，均无状态列**：`https://github.com/ruoxizhnya/tellurion/blob/main/pkg/persistence/types.go`（`RunProvenanceRecord`，14 列，注释明写列清单由 QT-63 固定）；core DTO 与 orchestration `provenanceView`、contracts `run.ProvenanceView` 逐字对齐为 15 键（`https://github.com/ruoxizhnya/tellurion/blob/main/cmd/analysis/handlers_backtest_provenance.go`、`https://github.com/ruoxizhnya/tellurion-contracts/blob/main/run/run.go`），两侧有 parity 测试钉住。
2. **run 级三态今天只进日志**：`resolved` / `not_configured` / `unregistered`（`https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/dataset_version.go`、`https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/provenance.go`）。取数失败（401/403 / 非 200 / 网络）另立为 run 失败 `ErrDatasetVersionUnavailable`，不是第四种合法状态。
3. **`data_version` 本身是内容寻址的开放格式**：`<频率>:<水位>+n=<行数>#c=<内容指纹>`，形状判据唯一在 data（`https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/serving/version.go` 的 `IsRegisteredDataVersion`）；data 的导出面已经用它**派生** `data_version_registered` 且不落库（`https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/serving/export.go`）。

因此 `CORE-V2-P1A-DATA-VERSION-READSTATUS` 要加的「状态」不是一条新事实，而是两个已有事实的投影：**部署是否接线**（装配事实，与具体 run 无关）＋ **版本串是否为空 / 是否符合登记形状**（数据事实，`data_version` 已进 `dataset_snapshot_hash`）。今天没有真实机器消费者（报表或 agent 按版本过滤 run 的需求在 12 仓台账中不存在），UI 已有「数据版本未登记」文案。

## 2. 候选与判定

| 候选 | 做法 | 主要代价 | 判定 |
|---|---|---|---|
| **A · 状态不落冻结读面，由内容指纹 / 版本派生** | 不加列、不加键；`not_configured` 归部署自证，`resolved/unregistered` 由版本串形状派生；机器需要时从数据域取版本 | 没有「一条字段就能读」的便利；历史 run 的机器可读身份需数据域补登记面 | **采纳** |
| B · 冻结面用可扩展 envelope | `ProvenanceView` 加开放式扩展袋（`extensions` / `metadata`） | 冻结语义从「逐字节对齐」退化为「子集容忍」；每个消费者都要重新验证；扩展点放错层 | 不采纳（§4.1） |
| C · 状态单开一个读面 | core 另开 `GET /…/dataset-identity` 之类端点 | 同一概念拆两条端点、消费者自行 join；core/contracts/orchestration 仍要各加一次 parity 与鉴权；把数据域事实固化进 core 投影 | 不采纳（§4.2） |
| D · 加列 + 第 16 键（原单方案） | 加 `dataset_version` 列 + `data_version_status` 键 | 三仓同批改读面；与 UI 文案重复表达；状态可与版本漂移，形成第二真相 | 不采纳（§4.3） |

## 3. 决策（A）

**D1 · 冻结读面保持 15 键 / 14 列，不承载任何「状态」字段。**

不加 `dataset_version` 列，不加 `data_version_status` / 任何 `*status*` 键。`GET /api/backtest/{id}/provenance` 与编排侧 `run.ProvenanceView` 的字节级对齐继续作为硬约束；出现 status 类键即违约（core 侧以负断言钉住，见 §6 任务 T1）。

**D2 · 状态是派生投影，派生规则唯一（下表）。**

| 事实 | 判据（唯一来源） | 派生状态 |
|---|---|---|
| 本部署未注入 `DatasetVersionResolver` | `Engine.HasDatasetVersionResolver`（`https://github.com/ruoxizhnya/tellurion/blob/main/pkg/backtest/dataset_version.go`） | `not_configured` —— **部署属性**，只出现在启动 / run 日志，不进 run 数据 |
| `data_version` 为空 | data `/datasets/resolve` 返回 200 且 `metadata.data_version == ""` | `unregistered` —— data 的合法缺口；该 run **不得**据 `dataset_snapshot_hash` 声称重放一致性（对齐 ADR-042 D7） |
| `data_version` 非空且符合登记形状 | `serving.IsRegisteredDataVersion`（`https://github.com/ruoxizhnya/tellurion-data/blob/main/internal/serving/version.go`） | `resolved` |
| 取数失败（401/403 / 非 200 / 网络） | `ErrDatasetVersionUnavailable` | 不是状态：run 失败，响亮暴露接线 / 鉴权问题 |

**D3 · 所有权：版本归 data，身份归 core，状态归消费者派生。**

- **data** 拥有版本串的生成、登记语义与形状判据；导出面已按形状派生 `data_version_registered`（先例）。
- **core** 只记录本次 run 的身份（`dataset_snapshot_hash`，六分量已含 `data_version`），不复制版本串、不落状态列；run 级三态日志保留为诊断事实。
- **消费者**（报表 / agent）需要状态时按 D2 派生；需要历史 run 的机器可读版本时，走 **data 域的只读身份面**（按 `dataset_hash` 查），不在 core 读面复制。今天按 hash 的唯一读面是 `GET /datasets/{hash}/export`，它 `Snapshot(hash)` **重新物化当前库内数据**，数据被订正后旧 hash 不可复算 ⇒ 不能冒充历史身份查询；补登记面按「真实消费者出现」挂起（见 §6 任务 T2）。**2026-12-01**：T2 已按该重开条件落地（`GET /datasets/{hash}/identity`，登记即事实、未登记 404 `dataset_identity_not_registered`、不现算当前库）。

**D4 · 「对新数据源开放」落在版本串，不落在读投影。**

新数据源 / 新频率只需产出符合登记形状的 `data_version`（频率段可扩展），`dataset_snapshot_hash` 自动吸收；不需要改 core DTO、contracts 或 orchestration。这与 as-built §3.8 的扩展点分层一致：数据类扩展在数据域，结果面属冻结契约、谨慎扩展，读投影不开袋。

## 4. 为什么不选另外两个（及原单方案）

### 4.1 不选 B（可扩展 envelope）

- **冻结语义被稀释**：今天的价值是三处逐字节对齐（core DTO / contracts / orchestration + parity 测试）。一旦允许开放袋，对齐判据只能退化为「必需键子集相等」，未知键无人校验；「冻结」从此只是口头承诺。
- **扩展点放错层**：envelope 把开放性放进**消费投影**，而真正会变的是数据域的版本语义；正确做法是让版本串自描述（已实现），不是让每个消费者学会解析一个会长的袋子。
- **违反「未触发不建设」**：v2 §5.1「只有实证缺口才修」、§7「范围膨胀时删范围」；今天无消费者，开袋是为假想需求改三仓契约。
- **没解决第二真相**：status 仍会被塞进 envelope，与版本串重复且可漂移。

### 4.2 不选 C（状态单开一个读面）

- **概念被拆开**：「这次 run 用了哪份数据、版本是否可信」是一个概念；拆成两条端点后每个消费者都要两次调用并自行 join，错 join 的组合无人兜底。
- **成本没有变少**：新端点同样要 core + contracts（若编排也要读）+ orchestration 三处对齐、鉴权、用例与破坏验证；只是把「加一个键」换成「加一条路由」。
- **owner 不对**：状态由数据域事实派生；core 再开一条 run 维度读面，等于把数据域事实固化进 core 投影 —— 与「数据高内聚」相反。若将来确实要给机器读，落点应是 **data 的按 hash 身份面**（T2），不是 core 的第二条读面。
- **今天仍无消费者**：C 是「现在就建」，与本轮「不施工」和 v2 触发纪律冲突。

### 4.3 不选 D（加列 + 第 16 键，原单方案）

- **重复表达**：UI 已在字段缺失时渲染「数据版本未登记」，再加机器可读状态是同一件事的第二次表达。
- **第二真相**：状态列可以与版本串不一致（例如写入口径回归 `resolved` 而版本为空），而派生不会。
- **三仓同批代价换不到新能力**：core migration + DTO 16 键 + contracts 形状变更 + orchestration 同批 parity，任一侧漏改即红；换来的只是一个可由版本串算出的值。

## 5. 与 v2.0 宗旨的对应

| 宗旨 | 本条怎么落地 |
|---|---|
| **数据高内聚** | 数据集身份只有一个载体（`dataset_snapshot_hash`，六分量唯一定义在 contracts）；版本真相只在 data；core 不复制版本、不落状态。同一概念不再出现第二个投影。 |
| **对新数据源开放** | 开放点是 `data_version` 的自描述格式与 data 的声明 / 登记机制；新数据源产出合规版本串即可被身份吸收，冻结读面与消费者零改动。 |
| **未触发不建设** | 无机器消费者 ⇒ 不建字段、不建端点；未来需要时在数据域补登记面（挂起单带重开条件）。 |

## 6. 实现拆单（本轮只立单，不施工）

| # | 任务 ID | 仓 | 一句话范围 | 状态 |
|---|---|---|---|---|
| T1 | `CORE-V2-P1A-DATA-VERSION-READSTATUS`（改判，沿用 ID） | core | 不加列 / 不加键；DTO 注释写死 D2 派生口径；新增「读面键集恰为 15 且无 status 类键」负断言；日志三态保留 | 立单 ⬜，按本条施工 |
| T2 | `DATA-V2-DATASET-IDENTITY-READ` | data | 按 `dataset_hash` 查已登记身份的只读面（返回 `data_version` + `data_version_registered`，不返回 bar、不新建 Manifest） | **✅ 2026-12-01（`aab2361`）**：重开条件达成（analytics `E-V06-2` 校准需按 hash 证明「这段行情属于某一版」）；`GET /datasets/{hash}/identity` + 追加式 JSONL 登记（`DATA_DATASET_IDENTITY_DIR`） |

- 原单里「加 `dataset_version` 列 + 第 16 键」的写法**作废**，理由即 §4.3；旧 run 不回填、不重算、不改写。
- contracts / orchestration **本轮不动**：15 键冻结继续有效。
- 派生规则表（§3 D2）是本 ADR 的正文，不另立第二份文档。

## 7. 后果

- **解锁的**：读面冻结不再需要为「状态」反复解冻；数据版本语义变化（新频率、新批次口径）只动 data，不动消费契约。
- **明确接受的缺口**：历史 run 的「版本状态」今天没有**持久、可查询**的机器读面；只有 run 日志（诊断）与 data 导出（可重算、不可冒充历史）。该缺口由 T2 承接，重开条件写死。**2026-12-01 补记**：T2 已落地 —— data 的 `GET /datasets/{hash}/identity` 提供**按 hash 的持久身份查询**（登记即事实、不现算当前库）；「run ↔ 版本状态」的 join 仍由消费方派生（D2），本条 D1 的 15 键冻结不变。
- **风险**：若未来消费者要求「一条 API 拿到状态」，必须回到本条评审（新增数据域读面），不得自行往 `ProvenanceView` 加键。
- **2026-12-01 追加（V-40 锁定块）**：core 的 `CORE-V2-V40-LOCKED-PARAMS-RECORD` 需要回答「这条 run 的锁定参数是怎么验的」。按 D1，该结论**不进** `ProvenanceView`（不新增第 16 键），也**不动** `quant.run_provenance` 的 14 列；本轮落在 core 自己的结果面 `run.backtest_results.locked_params_verification`（三值 `verified` / `unverifiable` / `unrecorded`，写入期强制表态），锁定值原字节仍由 orchestration 的 `run.skill_jobs`（`locked_params_raw` + `locked_params_hash`）与 `run.run_evidence` 承载 —— 本条 D1 的 15 键冻结不变，§7 的「不得自行往 `ProvenanceView` 加键」未被触碰（加的是一条**已有** job 读面上的字段，不是新增数据域读面）。
  **重开条件（可判定）**：一旦出现「必须从 run 的身份面直接读到锁定值（含指纹）」的实证需求（例如审计方要求一次查询同时拿到 15 键与锁定块），回到本条评审，**一次性**把锁定块放进 run 身份面（`quant.run_provenance` 加列，或 run_spec 携带且 `run_spec_hash` 口径不变），core / contracts / orchestration 三仓同批，不得分期，也不得先在别的仓的表上补键。

## 8. References

- v2 目标：`docs/design/v2-0-target-architecture.md` §5.1（先复现再扩展、只有实证缺口才修）、§7（状态只描述证据）、§9
- as-built：`docs/design/v2-0-as-built-architecture.md` §3.7（`data_version` 四段与三态）、§3.8（扩展点分层）
- 现行决策：ODR-075 D2、ADR-042 D1/D7、ADR-039（单一真相 / 只读参考边界）
- 代码：core `pkg/backtest/dataset_version.go`、`pkg/backtest/provenance.go`、`pkg/persistence/types.go`、`cmd/analysis/handlers_backtest_provenance.go`；contracts `run/run.go`、`engine/provenance.go`；data `internal/serving/version.go`、`internal/serving/export.go`、`internal/httpapi/server.go`；orchestration `internal/httpapi/provenance.go`
