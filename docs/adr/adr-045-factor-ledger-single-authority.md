# ADR-045 · 因子账本唯一权威：core `pkg/mining` 持有生命周期，`strategy/internal/asset` 不承载因子

- **Status**: **Accepted**（2026-12-01；主任指令「V2.0 设计链六条关键决策立 ADR，按 vision 优先裁决，状态 Accepted」，本记录按该授权落裁）
- **Date**: 2026-12-01
- **Deciders**: 主任（裁决口径与验收标准）；执行侧研究（代码取证与迁移拆单）
- **Related**: V-11 / V-13 / V-19 / V-43；`docs/design/v2-0-vision-register.md` §V-13；`docs/design/v2-0-high-level-design.md` §0.6、§V-13；ADR-037（因子值按需求值）、ADR-038（因子派生表归 core）、ADR-028 §6（因子定义目标形态，**Proposed**）；`tellurion:pkg/mining`、`tellurion-strategy:internal/asset`
- **Supersedes**: n/a。不推翻 ADR-037 / ADR-038；本条只裁决「因子生命周期账本住哪里、哪一条是权威」，并把 ADR-028 §6 的方向限定为「定义与账本整体迁移，不拆半」。

---

## 1. 背景与问题

V-13 要求因子生命周期 `draft → screened → validated → approved → production → retired`，转正必须带证据包，`approved` 后无需发版即可在回测与生产读取，支持回滚，草稿 fail-closed。设计链把 P1/P2/P5/P6 落在 `strategy/internal/asset`，同时又计划新建 `FactorLifecycle`，但对 core 里已经存在的 `pkg/mining` 登记账本**只字未提**。

于是出现两条（甚至三条）账本：`strategy/internal/asset` 的制品状态机、core `pkg/mining` 的 `RegistrationBook`、以及设计里准备新建的 `FactorLifecycle`。V-13 的「唯一权威」与「登记即参与计算」在这种分裂下无法成立。

## 2. 事实与取证（2026-12-01 实测）

| 事实 | 证据 |
|---|---|
| core 已有因子登记账本：按 `(因子名, 版本哈希)` 登记、审计、回滚、解析「最新在册版本」与「历史钉住版本」 | `tellurion:pkg/mining/registration_book.go:31-194`（`Register` / `Rollback` / `ResolveEffective` / `ResolvePinned` / `Audit`） |
| 账本可从库回读重建，具备重启语义 | `registration_book.go:51-70`（`NewRegistrationBookFrom`，注释明写「如从库回读」）；持久化表 `factor_definitions` / `factor_registrations` / `factor_registration_audit`（`tellurion:pkg/storage/postgres.go:427-500`） |
| 登记有闸门：结构校验 + 注册表表达式闸门（公式可解析 / L1 / identifier ↔ 输入双向相等） | `registration_book.go:78-114`（`Register` 调 `NewRegistry`）；`pkg/mining/registry.go` |
| 挖掘流水线已存在：候选 → 沙箱 → 治理 → 登记 | `tellurion:pkg/mining/pipeline.go:92-112`（`Pipeline` / `NewPipeline`）；`pkg/mining/mining.go:1-25`（闭环与边界） |
| 但 `pkg/mining` **未接入任何 cmd** | 四段审查实测：`pkg/mining` 在 `cmd/` 无引用，仅命中 repoguard 与 kernel 边界测试 |
| `strategy/internal/asset` 的对象是**策略制品**，不是因子 | `tellurion-strategy:internal/asset/model.go:15-51`：`Carrier`（builtin/dsl/wasm/so/external）、`Status`（built→validated→promoted/rejected/deprecated）；包注释「只回答这份 artifact 是什么，不算信号、不做运行时」 |
| 因子定义、公式、版本哈希当前由 core 持久化；求值在 core 按需完成 | `tellurion:pkg/storage/factor_definition.go`；ADR-037 §2.1、D2；ADR-038 D1（`factor_returns`/`ic_analysis` 归 core） |
| ADR-028 §6 的目标是「定义住 strategy、求值在 core」，但 ADR-028 仍是 **Proposed**；ADR-037 D4 只把「定义在 core」标为**过渡**，迁移单未立、无排期 | `adr-028-tiered-extension-of-strategy-expression-capability.md` 索引状态 `Proposed`；`adr-037-factor-value-ownership.md:78-80,140` |

**结论**：今天真正具备「登记 / 回滚 / 审计 / 版本钉住」语义的账本只有 `pkg/mining.RegistrationBook`；`strategy/internal/asset` 是另一个对象的账本。设计把它当因子账本，是**域错配**；再新建 `FactorLifecycle` 则是**第三本账**。

## 3. 候选与判定

| 候选 | 做法 | 判定 |
|---|---|---|
| A · 扩 `strategy/internal/asset` | 把因子状态挂到策略制品 `Status` 上 | **否决**：一个枚举承载两个对象的生命周期；策略制品没有「因子证据包 / approved / production」语义；审计无法区分「策略转正」与「因子转正」 |
| B · 扩 core `pkg/mining` | 在既有 `RegistrationBook` 上增加因子生命周期、证据包与状态守卫 | **采纳**：唯一已有账本；与定义/求值同仓；表达式闸门不复制 |
| C · 新建 `FactorLifecycle` | 与 `pkg/mining` 并存的第三套 | **否决**：双/三账本；「哪本算登记」不可判定；与 A-07 / D-06 同一病 |

## 4. 决策

**D1 · 因子生命周期的唯一权威账本是 core `pkg/mining`（含其持久化表）。**

权威形态 = `pkg/mining.RegistrationBook`（进程内投影）+ `public.factor_registrations` / `factor_registration_audit`（持久化真相）。进程内对象不得单独作为权威：重启后必须从库重建，重建失败即 fail-closed，不得以空账本继续跑。

**D2 · 生命周期是账本上的一条独立记录，不复用策略制品的 `Status`。**

- 因子状态：`draft → screened → validated → approved → production → retired`，按 `(因子名, 版本哈希)` 记录；每次迁移写审计（谁、何时、依据哪份证据）。
- `strategy/internal/asset` 的 `built/validated/promoted/rejected/deprecated` **只服务策略制品**，不得承载因子状态；V-13 设计里落在 `strategy/internal/asset` 的条目全部改指 `pkg/mining`。
- 一个因子版本在任一时刻只有一个状态；未知状态、缺证据的迁移一律拒绝（fail-closed）。

**D3 · 登记驱动计算，版本钉住可复现。**

- 求值时按 `(因子名)` 解析**最新在册（active）版本**，按 `(因子名, 版本哈希)` 解析**历史钉住版本**；`draft` / 未批准版本不参与任何回测或生产计算。
- `approved` 后无需发版即可被回测/生产读取：消费点按名解析，版本哈希进入 `run_spec` / provenance；同一 run 的因子版本集合可复现。
- 不在本条恢复任何数据库因子值写者（ADR-037 D2/D3 不变）；登记驱动的是**定义与解析**，不是物化值。

**D4 · 回滚是账本操作，不是代码回滚。**

- 回滚把指定版本标记为 `rolled_back`：新引用不再命中；历史钉住引用仍按哈希命中（保证历史回测可复现）。
- 回滚必须带 actor 与 reason；缺任一项拒绝。
- 回滚后触发一致性校验（当前 run 的因子版本集合是否仍可解析）；解析不到即 run 失败，不静默降级。

**D5 · 证据包与审批是 `approved` 的前置。**

`approved` 迁移必须携带：精验报告、5+1 验证结果、样本外指标、数据快照身份、定义/表达式哈希、审批人。证据缺失或「未评估」不得折算为通过；证据包落 orchestration 的证据坐标，账本只存引用与哈希。

**D6 · `pkg/mining` 必须真正接线，不能继续「存在但无人用」。**

- 生产路径必须有读账本的入口（回测 run setup / 生产求值点），否则「登记即参与计算」不成立。
- `pkg/mining` 的挖掘流水线继续做候选生成与沙箱；它写入账本必须走 D1 的同一账本，不得在流水线内另建内存账本作为权威。

**D7 · ADR-028 §6 的定义迁移若启动，账本随定义整体迁移，不得拆半。**

本条不排期、不启动该迁移。将来迁移时：定义内容、版本哈希、账本、审计**一起**搬；任何时点只允许一条权威账本，禁止 core 与 strategy 同时可写。迁移前 core `pkg/mining` 是唯一权威；迁移后 strategy 是唯一权威，core 账本转为只读投影或删除写路径。

> **为什么这不是「迁就现状」**：本条没有把 V-13 的目标降级。它选择的是「账本与定义/求值同域」这一 vision 判据（登记即参与计算、单一语义实现）在 v2.0 时点唯一可验证的落点。若只把账本搬到 strategy、定义与求值留在 core，必然出现两种结果之一：复制 `pkg/expression` 的登记闸门（双语义），或让 strategy 的每次登记依赖 core 的远程校验（跨仓依赖 + 新端点）。两条都会让 V-13 判据 4（登记即参与计算）更难成立。ADR-028 §6 的整体迁移方向未被否定，只是被要求「整体搬，不拆半」。

**D8 · 与 V-11 / V-19 / V-43 的边界。**

- V-11 海选：候选登记走同一账本，不新建第二个登记入口；「海选不直接转正」由状态机保证。
- V-19 FeatureMap：特征键的 owner/版本来自账本解析，不复制一份目录真相。
- V-43 三阶段准入：V2 参数包/V3 蒸馏是策略资产与模型资产，**不是因子账本**；不得把参数包状态塞进因子生命周期。

## 5. 被否决的方案与理由

### 5.1 否决「扩 `strategy/internal/asset`」

- **对象错**：`asset` 管的是策略载体与 artifact（`Carrier`/`Status`），它的 `validated/promoted` 指制品可用，不是因子证据通过。
- **生命周期错**：策略制品没有 `screened / approved / production / retired` 的因子语义；硬挂上去会让同一字段在不同对象上有两种解释。
- **审计错**：策略转正与因子转正混在一条审计流里，无法回答「这个因子凭哪份证据上线」。

### 5.2 否决「新建 `FactorLifecycle`」

- **双账本**：与 `pkg/mining` 并存后，「哪个算登记」没有判定；V-13 的「唯一权威」直接失效。
- **闸门复制或绕过**：新账本要么复制 `pkg/expression` 的登记闸门（双实现、双真相），要么不校验（绕过），两条都不可接受。
- **与既有资产冲突**：`pkg/mining` 已有 `RegistrationBook` + 审计 + 回滚；新建等于把已验证的语义再写一遍。

### 5.3 否决「把账本放数据库表、不要进程内对象」

- 表是持久化真相，但求值路径需要按名解析与生命周期判定；没有进程内投影就会把每次解析变成跨进程查询，且难以在 run 内保证同一版本集合。
- 现有 `NewRegistrationBookFrom` 已经提供「从库回读重建」的形态，扩它比另起一套便宜且可验证。

### 5.4 否决「用 `factor_cache` 当账本」

- `factor_cache` 已于 2026-11-12 删除（`CORE-FACTOR-CACHE-RETIRE`，Migration 066），且 ADR-037 明确它是退役遗留/读模型，不是账本。

## 6. 后果与验收

- **解锁的**：V-13 的生命周期、证据、回滚、fail-closed 有唯一落点；V-11 的登记入口二选一有了答案；V-19 的特征键 owner/version 有单一来源。
- **代价**：`pkg/mining` 必须接线并补持久化重建、生命周期迁移与证据包字段；`strategy/internal/asset` 从 V-13 设计中退出（设计回写不在本轮）。
- **验收（可证伪）**：
  1. `draft` / 未批准版本在回测中被拒绝；构造一个 draft 被解析成功 ⇒ 用例红。
  2. `approved` 后无需改代码，回测按名解析到新版本；摘掉解析接线 ⇒ 用例红。
  3. 回滚后新引用不命中、历史钉住引用仍命中；两种引用各一条断言。
  4. 重启后从库重建账本，版本集合与重启前一致；重建失败 ⇒ 启动失败。
  5. 同一 `(名, 版本哈希)` 重复登记被拒；改内容不改哈希被拒（版本纪律）。
- **不做**：本条不施工、不改设计文档；`pkg/mining` 的接线、持久化与生命周期字段由后续工单承接。

## 7. 与既有决策的关系

- **ADR-037**：因子值按需求值、`factor_cache` 退役、定义目标形态的方向不变；本条只把「账本」与「定义/求值」绑定在同一时点，禁止拆半迁移。
- **ADR-038**：`factor_returns` / `ic_analysis` 归 core 不变；本条的账本在 core，与派生表同域。
- **ADR-028 §6**：仍是 `Proposed` 的方向，不因本条变成已批准；本条只规定「若迁移，必须整体迁移」。
- **ADR-041**：AI 因子工具面不新造端点；账本读写走 core 既有面，不因本条新增幽灵端点。

## 8. References

- vision：`docs/design/v2-0-vision-register.md` §V-13（L265-276）
- 高层：`docs/design/v2-0-high-level-design.md` §V-13（L330-344）
- 代码：`tellurion:pkg/mining/registration_book.go:31-194`、`pkg/mining/pipeline.go:92-112`、`pkg/mining/registry.go`、`pkg/storage/factor_definition.go`、`pkg/storage/postgres.go:427-500`、`tellurion-strategy:internal/asset/model.go:15-51`
- 既有决策：`adr-037-factor-value-ownership.md:57-80,140`、`adr-038-factor-derived-tables-ownership.md:29`、`adr-028-tiered-extension-of-strategy-expression-capability.md`（Proposed）
- 审查：`tellurion/reports/v2-0-design-audit-V12-V22-2026-12-01.md` §2.2（V-13 A5/A6）、`v2-0-design-chain-master-verdict-2026-12-01.md` §3.1 V-13、§5.5 A-07 / P0-4
