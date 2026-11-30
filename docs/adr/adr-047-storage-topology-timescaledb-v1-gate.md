# ADR-047 · 存储拓扑：恢复 TimescaleDB hypertable 为 V1 硬要求（Parquet 文件湖同列）

- **Status**: **Accepted**（2026-12-01；主任指令「V2.0 设计链六条关键决策立 ADR，按 vision 优先裁决，状态 Accepted」，本记录按该授权落裁）
- **Date**: 2026-12-01
- **Deciders**: 主任（裁决口径与验收标准）；执行侧研究（代码取证与迁移拆单）
- **Related**: V-04 / V-21 / V-44；`docs/design/v2-0-vision-register.md` §V-04（L147-156）、§V-44（L673-684）；`docs/design/v2-0-high-level-design.md` §0.6（L83：恢复双轨存储为 V1 硬要求）、§V-04、§V-44；ADR-002（TimescaleDB vs. Vanilla PostgreSQL，Superseded）；ADR-016（多源数据架构，已按 hypertable 描述 `realtime_quote` / `ohlcv_minute`）
- **Supersedes**: **ADR-002**（本条重新采纳 ADR-002 的 Option A，并把它从「选型建议」升级为 V1 硬门禁；ADR-002 的 Superseded 记录保留为历史）

---

## 1. 背景与问题

V-44 把「① Parquet 文件湖；② TimescaleDB 宽表；③ 强类型 MarketBar 事件驱动引擎；④ 硬风控防火墙；⑤ 单一稳健参数高原上的样本外正期望」写成 V1 五要素，缺一不算 V1；V-04 也把「研发态 Parquet/Arrow 文件湖 + 生产态 PostgreSQL + TimescaleDB 宽表」列为存储隔离的目标形态。但实现设计同时写着「不引入 Parquet/TimescaleDB」，`adr-002-timescaledb.md` 状态是 **Superseded**，`docker-compose.yml` 明确「无 TimescaleDB」，core 的 `migrate()` 今天不建任何 hypertable。

结果是 V-44 五要素②（TimescaleDB 宽表）与判据 1（五要素逐项有验收证据）在设计上不可通过；若按现状把 V1 口径改成「原生 PG 分区」，就是**为了迁就实现而改写 vision**，正是高层 §0.6 明确拒绝的做法。

## 2. 事实与取证（2026-12-01 实测）

| 事实 | 证据 |
|---|---|
| vision 把 Parquet 文件湖与 TimescaleDB 宽表写进 V1 定义 | `v2-0-vision-register.md:676`（V-44 五要素）、`:147-156`（V-04b） |
| 高层已裁决「恢复双轨存储为 V1 硬要求」，理由是 vision §7.4 | `v2-0-high-level-design.md:83`（§0.6 表） |
| ADR-002 状态为 **Superseded**，裁决记录写明「生产库从未安装 TimescaleDB（`pg_extension` 只有 `plpgsql`）」 | `adr-002-timescaledb.md:4-5,23-37` |
| compose 明确「无 TimescaleDB（只是 Warn，已实测可建表）」 | `tellurion:docker-compose.yml:33-35` |
| core `migrate()` 今天**不建任何 hypertable**；`market.*` 除 core 自持的 `index_daily` 外由 data 拥有，data 侧也未建 hypertable；`market.index_daily` 是普通表 | `tellurion:docs/ARCHITECTURE.md:157,172-176`；`tellurion-data:internal/schema/market.go`（grep `hypertable` 0 命中） |
| ADR-016（Accepted）已经把 `realtime_quote` / `ohlcv_minute` 描述为 hypertable | `adr-016-multi-source-data-architecture.md:196-197` |
| 现行设计链的 README 把 `v2-0-target-architecture.md` 标为「旧 v2.0 目标架构」，不再作为裁剪依据；其「原生 PostgreSQL」口径已被高层 §0.6 改判 | `docs/README.md:31`；`v2-0-high-level-design.md:78-83` |

**结论**：这不是「TimescaleDB 选错了」，而是「选了但没落地」；v2.0 把落地写进 V1，继续用 Superseded + Warn 降级会让 V1 永远不可通过，并让文档与运行环境持续相反。

## 3. 候选与判定

| 候选 | 做法 | 判定 |
|---|---|---|
| A · 恢复 TimescaleDB，落 V1 硬门禁 | 装扩展、建 hypertable、V1 验收查真实扩展与执行计划；ADR-002 的 Option A 重新采纳 | **采纳** |
| B · 保持原生 PG 分区，把 V1 口径改为「原生 PG 分区 + 可选 hypertable」 | 改 vision 的 V1 定义以迁就现状 | **否决**（违反「vision 优先」；§5.1） |
| C · 保持 Superseded + best-effort Warn | 文档承诺与运行能力继续相反；V1 门禁不可判定 | **否决**（§5.2） |
| D · 两套拓扑并行（原生 PG 与 TimescaleDB 各自作为 V1 基线） | 两套存储身份、两套查询计划、两套验收 | **否决**（§5.3） |

## 4. 决策

**D1 · TimescaleDB hypertable 是 V1 生产宽表的唯一目标形态。**

V1 的「时序宽表」= PostgreSQL 内核 + TimescaleDB 扩展的 hypertable。允许使用原生列、JSONB、压缩与连续聚合；**不允许**用「原生 PG 普通表/分区表」替代 V1 的 hypertable 要求。Parquet 文件湖同属 V1 五要素，不得降级为非目标。

**D2 · ADR-002 的 Option A 重新采纳，状态关系写清。**

- 本条 **Supersedes ADR-002**；ADR-002 的 Superseded 正文保留为历史，索引行改为「Superseded by ADR-047」。
- ADR-002 当年的保留条件（「数据量再上一个量级时重新评估，届时翻回 Accepted」）由本条承接：V1 就是那个触发点。
- 不升 `dataset_snapshot_hash` 的六分量，也不改 `run_spec_hash` 口径：hypertable 是**物理存储形态**，不改变逻辑内容与数据集身份。

**D3 · 环境与部署：扩展必须真实安装，缺扩展 fail-closed。**

- 开发、测试、V1 验收、生产必须使用同一 PostgreSQL 大版本与同一 TimescaleDB 扩展版本；版本号写进部署文档与验收记录。
- V1 profile 启动或迁移时，若 `timescaledb` 扩展缺失或版本不符 ⇒ **失败并给出修复命令**，不得 Warn 后继续跑。
- 非 V1 profile（纯研究/离线）可以显式声明「不要求 TimescaleDB」，但该声明必须出现在启动日志与 run provenance，不能默认静默降级。

**D4 · schema owner 各自建 hypertable，跨 schema 不代建。**

- `market.*` 的时序表（除 core 自持的 `index_daily` 外）由 **data** 在其 migrations 中建 hypertable。
- `market.index_daily` 与 core 自持的 `quant.*` / 必要的 `public.*` 时序簿记由 **core** 在其 migrations 中建 hypertable。
- 每个 schema 仍只有一个写者；不新增跨 schema DDL，不把 hypertable 建到别人的 schema。

**D5 · 迁移与回滚必须先在副本上验证。**

- 新表/空表：直接 `create_hypertable`。
- 存量表：先在副本上验证 `create_hypertable(..., migrate_data => true)` 的耗时、锁与回滚；生产迁移须有备份、维护窗口与可执行的还原步骤。
- 迁移后必须验证：数据行数一致、抽样内容一致、`EXPLAIN` 命中 chunk exclusion、旧查询路径不回归。
- 回滚：以备份还原或经演练的表重建为准；**不允许**把「删 hypertable 元数据」当作无风险回滚。

**D6 · V1 验收查真实证据，不查「命令没报错」。**

V-44 判据 1 的通过判据至少包含（针对五要素②）：

1. `SELECT extname FROM pg_extension` 含 `timescaledb`；
2. `timescaledb_information.hypertables` 列出约定的表；
3. `EXPLAIN` 显示时间范围查询发生 chunk exclusion；
4. 迁移/回填后的行数与抽样内容与迁移前一致；
5. Parquet 文件湖与宽表的同一 `dataset_snapshot_hash` 内容一致（V-21 的判据）。

任一条缺失即「未覆盖」，不得写成「通过」。

**D7 · 外部阻塞的处置。**

若宿主/许可/运维条件确实无法安装扩展，V1 **保持阻塞**；解除阻塞的合法路径是：先解决安装条件，或另立新 ADR 并取得主任明确裁决后修改 V1 定义。**禁止**在实现设计或工单里把 V1 悄悄改成「原生 PG 分区」。

## 5. 被否决的方案与理由

### 5.1 否决「改 V1 口径为原生 PG 分区」

- vision V-44 明确写 TimescaleDB 宽表；高层 §0.6 已裁决「恢复五要素 V1 定义，不能被实现现状改写」。
- 改口径会让 V-04/V-21/V-44 三条 vision 同时失去可判定对象；「vision 优先」要求这里改实现，不是改目标。

### 5.2 否决「保持 Superseded + best-effort Warn」

- 现状是「文档写 hypertable、环境没有、代码 Warn 后继续」，三方相反；V1 门禁永远不可判定。
- best-effort 会让「未覆盖」被读成「通过」，与 v2.0 §7.1 的状态口径冲突。

### 5.3 否决「两套拓扑并行」

- 两套存储身份与两套查询计划会让 V-21 的「两态内容 hash 一致」出现两个基线；V1 不知道以哪套为准。
- 并行还会让「生产查询不依赖文件湖」这条判据无法单点验证。

### 5.4 否决「把 hypertable 当纯性能选项，V1 不查」

- V-44 把「宽表」写成 V1 五要素之一；不查等于把五要素降为四要素，属于改变目标。

## 6. 后果与验收

- **解锁的**：V-04/V-21/V-44 的存储判据有真实对象；ADR-016 对 hypertable 的描述重新与运行环境一致；V1 门禁可判定。
- **代价**：部署需安装扩展并锁定版本；存量表迁移需要维护窗口与回滚演练；data 与 core 各自补 hypertable migrations；Parquet 文件湖仍要独立建设（本条不代替 V-04 的列式侧）。
- **风险**：TimescaleDB 的许可与运维复杂度是真实成本；本条接受该成本，因为 vision 已把它写进 V1，而不是把它当作可选优化。
- **验收（可证伪）**：
  1. 在未装扩展的环境启动 V1 profile ⇒ 启动失败并打印修复命令；装上后 ⇒ 启动成功。
  2. 删掉一个 hypertable 元数据/换回普通表 ⇒ V1 验收红；恢复 ⇒ 绿。
  3. 同一份数据迁移前后 `dataset_snapshot_hash` 不变；抽样内容逐字节一致。
- **不做**：本条不施工、不改设计文档；compose/部署、migrations、验收脚本由后续工单承接。

## 7. 与既有决策的关系

- **ADR-002**：被本条 Supersedes；其 Option A 的论证重新生效，Superseded 记录保留为历史。
- **ADR-016**：继续有效；其 hypertable 描述与本条一致。
- **ADR-042 / ADR-043**：快照身份与 `data_version` 口径不变；hypertable 是物理形态，不改变身份。
- **ADR-039**：指标权威不变；存储形态不改变指标公式。
- **高层 §0.6**：本条的直系依据；设计回写（把实现设计的「不引入 TimescaleDB」改为「V1 硬要求」）不在本轮。

## 8. References

- vision：`docs/design/v2-0-vision-register.md` §V-04（L142-160）、§V-44（L673-684）
- 高层：`docs/design/v2-0-high-level-design.md` §0.6（L76-95）、§V-04（L165-179）、§V-44（L919-936）
- 既有决策：`adr-002-timescaledb.md:1-42`、`adr-016-multi-source-data-architecture.md:196-197`
- 代码/环境：`tellurion:docs/ARCHITECTURE.md:172-176`、`tellurion:docker-compose.yml:33-35`、`tellurion-data:internal/schema/market.go`
- 审查：`tellurion/reports/v2-0-solidity-review-v34-v44-2026-12-01.md` §V-44（C-1）、`v2-0-design-chain-master-verdict-2026-12-01.md` §5.5 A-01 / P0-6
