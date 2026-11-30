# v2.0 设计缺陷台账（设计侧）

- 归属：`docs/design/`，与 [v2.0 实现设计](v2-0-implementation-design.md) 同层；**只登记设计侧缺陷**，施工侧的实现/证据问题留在各仓 `reports/`。
- 用途：把散落在各仓证据里的「设计写法导致假绿 / 口径错位 / 清单缺失」集中收口，避免同一缺陷被多个施工会话重复发现、重复解释，也避免修设计时漏项。
- 维护规则：编号一旦分配不复用；修法落地后把「状态」改为 `已修（提交号）`；无法本轮修的写 `挂起（重开条件）`，不得留空。

## 台账

| 编号 | 缺陷 | 发现于（证据） | 影响 | 修法 | 状态 |
|---|---|---|---|---|---|
| DD-01 | `E-V16-3` 判据命令指向空跑包：§3 与 §1 `I-V16.P4` 都写 `go test ./internal/schema -run TestPITContract -v`，而实现与用例都在 `internal/normalize` | `tellurion-data:reports/v2/E-V16-3/design-defect.md`（D-18 会话登记） | 该命令零匹配仍 exit 0，「PIT 三时间」可在无任何断言的情况下变绿，判据无证明力；同族风险波及全部 `[T]` 项 | 两处命令统一改为 `go test ./internal/normalize -run TestPITContract -v`，并在 §3 行内注明承载用例 `data:internal/normalize/pit_contract_test.go` | 已修（§1 `I-V16.P4` 与 §3 `E-V16-3`） |
| DD-02 | `-run` 形态判据缺「用例确实存在」的取证点：`go test -run` 零匹配 exit 0 被当作通过 | §3 全表自查；2026-12-01 逐包 `git grep "func TestV2Evidence"`：analytics `internal/analysis`、risk `internal/event`、risk `internal/rule` **命中 0**，orch `internal/champion` 目录未建；另见 DD-01 | 多条 `[R]` 项（E-V05-2/3、E-V14-2、E-V24-1/3、E-V26-3、E-V32-4、E-V43-1 等）在对应仓上门禁形同虚设，「门禁绿」不能证明报告受管；同一假绿已在 `TestV2Evidence` 与 `TestPITContract` 上各撞一次 | ① §3 已加「`-run` 取证通则」（必须给出用例文件命中或「至少匹配一条用例」断言）；② 各仓在首次跑该 `[R]` 项时必须补 `TestV2Evidence` 或包内等价守卫，并把包路径与用例文件写回 §3 该行；③ `tools/check_design_trace.py` 增加「§3 `-run` 的包路径须与 §1 落点仓/包一致」静态校验 | ①已修；②挂起（重开条件：对应仓首个 `[R]` 项开工）；③挂起（重开条件：工具改造单） |
| DD-03 | `E-V04-3` / `E-V44-1` 容器口径偏差：设计 `I-V04.P2` 写「生产库 hypertable」，`E-V04-3` 只列 `psql` 三查；证据实际取自隔离验证容器与临时库 | `tellurion-data:reports/v2/E-V04-3/report.md` §2（载体 `tellurion-timescale-verify`、`timescale/timescaledb:2.17.2-pg16`、`TEMPLATE template0` 空库 + 28800 行合成样本）、§6.1（`cmd/dataservice` 未接 `timescale.Boot`）；`tellurion-data:reports/v2/E-V44-1/UNCOVERED.md` | ①「生产库已装扩展且已转 hypertable」不能由该证据推出，判据读起来却是生产口径；②启动 fail-closed 只由包语义保证，进程装配未验；③`E-V44-1` 产物在 §3（湖/宽表/引擎/防火墙四项 + 门禁）与 §4（往返 + 身份 + 24 项矩阵摘要）两处写法不一致，宽表腿目前 `UNCOVERED` | ①判据里写明取证载体（容器名 + 镜像 digest + 库名）与「验证容器 ≠ 生产库」的等价边界；②把「启动接线」从 `I-V04.P2` 拆成独立 `I-`/`E-`，用「扩展缺失 → 进程退出」取证；③统一 `E-V44-1` 产物清单为 ADR-047 D6 六项格式，§3/§4 同文 | 挂起（重开条件：主任裁决「验证容器证据可否等效生产」，或启动接线单立项；本轮只登记不改 `I-V04.P2`/`E-V44-1` 判据） |
| DD-04 | D-02 把 `I-V04.P2` 的「生产库 hypertable」收窄到 5 张表，设计未写入选/排除判据 | `tellurion-data:reports/v2/E-V04-3/report.md` §4（实测 `create_hypertable` 报 `cannot create a unique index without the column "trade_date"`；11 张自增主键/业务主键表待主键改造） | 设计读作「全量时序表已宽表化」，实际只 `market.{ohlcv_minute,realtime_quote,ohlcv_daily_qfq,global_ohlcv,daily_basic}` 5 张；不加注会被后续会话当成漏做或已做 | 在 §1 `I-V04.P2` 落点/失败列补「入选三判据（有时间轴列、主键/唯一约束含该列、观测流非参考数据）+ 首切片 5 张 + 其余 11 张走 `internal/schema` 主键改造单」；不为凑满而扩本单范围 | 已登记，设计表待统稿补注（挂起：重开条件 = 下一次 `I-V04.P2` 相关统稿） |
| DD-05 | 24 项清单未枚举，`E-V05-1` 的「24 行」无权威对表依据 | `tellurion-data:reports/v2/E-V05-1/report.md` §1（设计只规定「24 项 × 九列」，未逐条列出，施工侧按「已接入 14 + 设计点名缺口 10」构造）、§5（运维侧取值待 `E-V44-1` 补齐） | 矩阵虽可 diff，但口径由施工侧推定；若设计后续补枚举将产生返工，也存在「为凑 24 行而凑项」的风险；W3 边际贡献评估（`I-V05.P3`）会直接引用该清单 | 设计侧补 24 项枚举附表，或明确授权 `internal/catalog.DefaultRegistry().CSV()` 为唯一清单并冻结；W3 开工前做一次清单对表，差异写回本台账与 `coverage-matrix.csv` | 挂起（重开条件：W3 `I-V05.P3` 开工前对表） |

## 与验收矩阵的关系

- 本台账不替代 §3：每条缺陷修完后，§3 与 §1 的对应行必须同文（DD-01 即此类）。
- 判据形态变了但台账未更新，视为缺陷复发；`tools/check_design_trace.py` 只校验名称一致与门禁存在，不能替代 `-run` 取证通则（DD-02）。
