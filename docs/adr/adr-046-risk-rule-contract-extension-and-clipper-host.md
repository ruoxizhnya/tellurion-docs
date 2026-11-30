# ADR-046 · 风控规则契约扩展与裁剪器宿主：`contracts/risk` 扩三族，core 进程内执行

- **Status**: **Accepted**（2026-12-01；主任指令「V2.0 设计链六条关键决策立 ADR，按 vision 优先裁决，状态 Accepted」，本记录按该授权落裁）
- **Date**: 2026-12-01
- **Deciders**: 主任（裁决口径与验收标准）；执行侧研究（代码取证与迁移拆单）
- **Related**: V-31 / V-32 / V-33 / V-34 / V-35 / V-36；`docs/design/v2-0-vision-register.md` §V-31~§V-36；ADR-040（风控快照形状唯一真相 = `contracts/risk`）；ADR-039（指标权威）；`tellurion-contracts/risk`、`tellurion:pkg/risk`、`tellurion-risk:internal/rule`
- **Supersedes**: n/a。不推翻 ADR-040 的「形状唯一真相」，本条是在同一形状上演进；`DomainSnapshotHash` 域标签不变。

---

## 1. 背景与问题

`contracts/risk` 把规则类型冻结为四类（`position_sizing` / `stop_loss` / `regime` / `take_profit`），并要求选中 scope 内**四类各恰好一条**。V-31（治理黑名单）、V-32（隔夜风险预算）、V-33（硬参数边界）三族新规则既不在这个枚举里，也没有扩展方式；V-33 的裁剪器还被落在 `risk:internal/rule`——core 不能 import risk 的 internal 包，且既有护栏禁止 core 回连 risk 服务。结果是「W1/W4 三族规则无处安放」与「唯一裁剪器物理不可施工」同时成立。

## 2. 事实与取证（2026-12-01 实测）

| 事实 | 证据 |
|---|---|
| 规则类型是冻结枚举，新增类型 = MINOR，改既有取值语义 = breaking | `tellurion-contracts:risk/snapshot.go:49-70`（`RuleType` 与 `ruleTypes` 映射） |
| `ValidateScope` 要求选中 scope 内四类各恰好一条；缺一类或同类多条即拒 | `tellurion-contracts:risk/scope.go:19-55` |
| 快照 hash 覆盖 `rule_id/revision/scope/type/params/version_hash`，按 `rule_id` 排序；域标签 `v1` 逐字节冻结 | `snapshot.go:142-207`、`:41`（`DomainSnapshotHash`） |
| 旧读者遇未知类型 fail-closed（`Verify` 直接拒） | `snapshot.go:184-187` |
| core 的 `PolicyFromSnapshot` 对四类规则做穷尽解码，缺任一类拒；未知类型拒 | `tellurion:pkg/risk/policy.go:106-193`（尤其 `:137-171`） |
| core 的订单级裁决只测数量 / 停牌 / 单票权重，不测参数包 | `tellurion:pkg/risk/checkorder.go:149`；`PolicyFromSnapshot` 的参数字典在 `:69-96` |
| core 不能 import risk internal，且「无 RiskManager 时回连 risk 服务」已被护栏钉死 | `tellurion:pkg/backtest/risk_remote_fallback_guard_test.go:45-61,118` |
| risk 服务是规则真相与审批面，core 是最终订单裁决面 | ADR-040；`docs/design/v2-0-target-architecture.md` §2/§3（旧目标，但该边界与现行一致） |

## 3. 候选与判定

| 候选 | 做法 | 判定 |
|---|---|---|
| A · 在 `contracts/risk` 扩展三族新规则，core 执行 | 新增 `governance_blacklist` / `overnight_budget` / `parameter_bounds`；四类旧规则保持「各恰好一条」，新族可选 | **采纳** |
| B · 不扩 contracts，另开一份 JSON/表 | 新族不受快照 hash 覆盖，出现第二真相 | 否决（§5.1） |
| C · 把新语义塞进既有四类的 params | 参数字典未知键 fail-closed；`position_sizing` 无法表达黑名单/隔夜预算 | 否决（§5.2） |
| D · 裁剪器放 `risk:internal/rule` | core 不可 import；回连 risk 被护栏禁止；唯一入口物理不存在 | 否决（§5.3） |

## 4. 决策

### D1 · 契约扩展：新增三族可选规则，旧四类不变

在 `contracts/risk` 的 `RuleType` 增加且仅增加三个值：

| 新类型 | 承载 | 关键 params（内容寻址字段） |
|---|---|---|
| `governance_blacklist` | V-31 治理黑名单 | `list_id`、`list_version_hash`、`as_of`、`source_policy`；名单条目本身按 `list_version_hash` 内容寻址，不在快照里内联全量标的 |
| `overnight_budget` | V-32 隔夜风险开关 | `threshold_set_version`、`exposure_cap_multiplier`、`leverage_cap`、`conservative_default`（缺数据时默认降仓，不是放行） |
| `parameter_bounds` | V-33 硬参数边界 | `max_position_weight`、`max_leverage`、`stop_loss_min` / `stop_loss_max`、`industry_exposure_cap`、`style_exposure_cap`、`daily_turnover_cap`、`bounds_version` |

**不变量**：

1. 旧四类仍要求「选中 scope 内各恰好一条」；新三族是**可选**，出现时至多一条/类/scope，出现即必须严格解码。
2. 未知类型、未知 params 键、缺 `version_hash` 一律 fail-closed。
3. `DomainSnapshotHash` 保持 `v1`：旧快照的字段集与编码未变，历史 `risk_rules_hash` 继续有效；新族只在新快照里增加被 hash 覆盖的规则行。**不升 v2**，避免无谓作废全历史 hash。

### D2 · 校验分层：旧口径保留，新口径单独校验

- `ValidateScope` 继续只校验旧四类的「各恰好一条」，语义不变（存量调用方零改动）。
- 新增扩展校验（消费方执行）：新三族出现时校验「至多一条/类/scope + params 词典 + 版本哈希」；旧读者遇新类型由 `Verify` 的未知类型分支 fail-closed。
- **部署顺序是硬约束**：先升级读者（core / risk 的解析侧），再允许写入侧产出新族快照；否则旧 core 会在 `Verify` 拒收，表现为「规则不可用」而不是「降级放行」。

### D3 · 裁剪器宿主 = core 进程内，唯一入口在参数包进入处

- 新增 core `pkg/risk` 的确定性裁剪器（例如 `clipper.go`），只依赖 `contracts/risk` 的纯形状，不 import risk internal、不发起远程调用。
- 裁剪器是**参数包**的唯一入口：人工参数、模型/路由输出、策略配置在进入执行前必须过它；`CheckOrder` 继续只做订单级裁决（数量/停牌/单票权重），两者不得互相替代。
- 所有参数路径必须调用裁剪器；用静态护栏证明无旁路（AST 扫描生产源码中「参数包进入执行前」的调用点）。
- 裁剪规则版本化：`bounds_version` 进入快照 hash 与 provenance；改边界 = 新版本，不得原地改。

### D4 · 黑名单与隔夜的执行路径

- **黑名单**：risk 服务是名单真相与审批面；core 通过快照拿到 `list_version_hash` 与 `as_of`，按哈希解析名单内容。名单缺失/哈希不符/解析失败 ⇒ **fail-closed**（拒绝该标的或拒绝开跑），不得静默当作「无名单」。
- **隔夜预算**：core 在开盘前把规则作为当日策略覆盖层应用；若所需数据缺失，按 `conservative_default` 降仓（V-32 判据 4），不得使用「缺数据即放行」。
- 两族都走同一快照通道（`PolicyFromSnapshot` 的扩展），不新增 core → risk 的运行时依赖。

### D5 · 与 V-34 / V-35 / V-36 的边界

- V-34 的参与率/ADT 约束与 V-35 的换手预算、V-36 的熔断阈值，若需要进入规则面，复用本条的扩展机制（新增类型）或作为 `parameter_bounds` 的字段；**不得**另开第二份规则文件。
- 熔断的净值/回撤定义归 ADR-048；本条只承接「阈值作为规则」的形状，不定义指标公式。

## 5. 被否决的方案与理由

### 5.1 否决「不扩 contracts、另开 JSON/表」

- 新族不受 `risk_rules_hash` 覆盖，回测结果无法钉住「当时用的是哪一版黑名单/边界」。
- 出现第二份规则真相；core 与 risk 各自解析，审计无法判断哪份生效。

### 5.2 否决「塞进既有四类 params」

- 参数字典是 `DisallowUnknownFields` 严格解码；加键即拒，不改契约就装不下。
- `position_sizing` 的语义是仓位规模，不是黑名单/隔夜预算；同一类型承载多义会破坏 `PolicyFromSnapshot` 的穷尽解码与审计。

### 5.3 否决「裁剪器放 risk internal」

- core 无法 import `tellurion-risk/internal/rule`（Go internal 规则）。
- 既有护栏禁止 core 在缺 RiskManager 时回连 risk 服务（`risk_remote_fallback_guard_test.go`）；把唯一裁剪器放 risk 等于让「唯一入口」物理不可达。
- risk 服务仍是规则真相与审批面；执行必须留在 core 的进程内，符合「最终订单由 core 裁决」的边界。

### 5.4 否决「把裁剪器接到 `CheckOrder`」

- `CheckOrder` 判的是**订单**（数量/停牌/单票权重），V-33 要裁的是**参数包**（杠杆、止损区间、行业暴露、换手）；语义不同。
- `CheckOrder` 的生产调用点在订单提交路径（`tellurion:pkg/trading/interfaces.go:141`、`cmd/analysis/handlers_execution.go:226`），不在参数包入口；「全路径覆盖」不能靠它证明。

## 6. 后果与验收

- **解锁的**：V-31/V-32/V-33 三族规则有形状可落；V-34/V-35/V-36 的阈值可以复用同一扩展机制；裁剪器有物理落点。
- **代价**：`contracts/risk` MINOR 升级；core 与 risk 的解析侧需先升级；新族快照对旧 core 不可读（fail-closed，部署顺序必须遵守）。
- **验收（可证伪）**：
  1. 旧快照（仅四类）在扩展前后产出**同一** `risk_rules_hash`（golden vector 对拍）；改 `DomainSnapshotHash` 一个字符 ⇒ 对拍红。
  2. 含三族各一条的快照可 `Verify` 并严格解码；把某族 params 加一个未知键 ⇒ 拒。
  3. 裁剪器性质测试：任意输入经裁剪后必在 `parameter_bounds` 内；摘掉任一参数路径的裁剪调用 ⇒ 静态护栏红。
  4. 黑名单命中标的被拒；名单哈希不符/缺失 ⇒ 拒绝，不静默放行。
  5. 隔夜数据缺失 ⇒ 默认降仓路径生效；构造「缺数据仍放行」⇒ 用例红。
- **不做**：本条不施工、不改设计文档；具体 params 字典、扩展校验函数与工单由后续实现设计承接。

## 7. 与既有决策的关系

- **ADR-040**：`contracts/risk` 仍是形状唯一真相；risk 服务的 `Bundle`/`ParseBundle`/`ForScope`/审批仍私有不迁。
- **ADR-039**：本条不定义任何指标；熔断阈值依赖的净值/回撤见 ADR-048。
- **ADR-042**：黑名单/隔夜若引用数据集快照，复用 `dataset_snapshot_hash` 与 `visible_at`，不新建 PIT 框架。
- **V-31/V-32/V-33**：本条只裁「契约形状 + 宿主 + 版本纪律」；盘前扫描、公告提取、阈值校准等实现细节仍在各自设计节。

## 8. References

- vision：`docs/design/v2-0-vision-register.md` §V-31（L501-512）、§V-32（L514-526）、§V-33（L528-539）
- 高层：`docs/design/v2-0-high-level-design.md` §V-31~§V-33（L672-721）
- 契约：`tellurion-contracts:risk/snapshot.go:41-70,121-207`、`risk/scope.go:19-55`
- 代码：`tellurion:pkg/risk/policy.go:69-193`、`pkg/risk/checkorder.go:149`、`pkg/backtest/risk_remote_fallback_guard_test.go:45-61,118`
- 既有决策：`adr-040-risk-snapshot-single-source.md:16-31`
- 审查：`tellurion/reports/v2-design-review-v23-v33-2026-12-01.md` §V-31~§V-33、§5.1；`v2-0-design-chain-master-verdict-2026-12-01.md` §5.5 A-08 / P0-5
