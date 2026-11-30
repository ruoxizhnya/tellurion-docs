# ADR-051 · 文件湖列式依赖选型与 mmap 可证伪门槛：`parquet-go/parquet-go` v0.33.0

- **Status**: **Accepted**（2026-12-01；主任裁决「选 `parquet-go/parquet-go`，不用 arrow-go」，理由「设计要 mmap 零拷贝读，arrow-go 的 Go 侧在这一点不占优且依赖面大」；本记录按该授权落裁并登记可证伪阈值）
- **Date**: 2026-12-01
- **Deciders**: 主任（选型与阈值口径）；执行侧取证（版本、API 形态、依赖面实测）
- **Related**: V-04 / V-04a / V-21；`docs/design/v2-0-vision-register.md` §V-04、§V-04a；`docs/design/v2-0-high-level-design.md` §V-04.P1；`docs/design/v2-0-implementation-design.md` `I-V04.P1` / `I-V04.P5`；ADR-047（存储拓扑：Parquet 文件湖同属 V1 五要素）、ADR-043（provenance 与 `dataset_snapshot_hash`）
- **Supersedes**: n/a。本条不推翻任何既有 ADR；只把「文件湖用哪个列式库、钉哪个版本、mmap 主张怎么证伪」写死。

---

## 1. 背景与问题

V-04a 要求研发态是「不可变 Parquet/Arrow 列式文件湖，按时间/标的分区，Schema 演进不重写历史，支持 mmap 级扫描」；高层设计 §V-04.P1 进一步写成「Arrow 零拷贝读取」。实现设计把落地切成 `I-V04.P1`（`data:internal/lake/`，含 `reader_mmap.go`，要求 mmap 读数与堆读数逐字节一致）与 `I-V04.P5`（导出 Parquet）。

三件事此前没有裁决，导致 D-01 无法开工：

1. **库**：Parquet 的 Go 侧实现至少有 `parquet-go/parquet-go` 与 `apache/arrow-go/v18` 两条路，两者都宣称支持 Parquet 读写，但"零拷贝"的落点完全不同；
2. **版本**：Parquet 写入的编码/压缩选择与读取路径都绑定库版本行为，不钉版本则历史文件的 hash 稳定性无法判定；
3. **"零拷贝"的可证伪口径**：设计里只有"支持 mmap 级扫描"这种不可判措辞，没有阈值，等于没有验收。

## 2. 事实与取证（2026-12-01 实测）

| 事实 | 证据 |
|---|---|
| data 在引入前**零** parquet/arrow 依赖 | `tellurion-data` HEAD `8ffb707` 的 `go.mod` 对 `parquet\|arrow` 零命中 |
| 选定库最新发布 `v0.33.0`（2026-11-28T17:33:07Z，`proxy.golang.org` 命中，非 direct VCS） | `https://proxy.golang.org/github.com/parquet-go/parquet-go/@latest`；`go list -m -json` 的 `Version`/`Time`/`Origin` |
| 该版本 module 要求 `go 1.26.0`，本仓 `go 1.26.11` 满足 | `parquet-go@v0.33.0/go.mod` 第二行；`go version go1.26.11 windows/amd64` |
| **库本身不提供 mmap**，mmap 必须由调用方给出 `io.ReaderAt` | 模块源码 `mmap\|Mmap` 全仓仅 1 处命中，且是测试文件 `encoding/delta/byte_array_guard_linux_amd64_test.go:15`；公共入口为 `file.go:74 func OpenFile(r io.ReaderAt, size int64, options ...FileOption) (*File, error)` |
| 引入后 data 净增 **8 行 require**（1 direct + 7 indirect） | `go.mod`：`parquet-go v0.33.0`（direct）+ `brotli` / `klauspost/compress` / `google/uuid` / `bitpack` / `jsonlite` / `lz4/v4` / `go-geom`（indirect）；`x/sys`、`protobuf` 本仓原来已有 |
| 被否方案 `arrow-go/v18` 最新 `v18.9.0`（2026-11-13T18:34:26Z）依赖面 65 行 | `https://proxy.golang.org/github.com/apache/arrow-go/v18/@v/v18.9.0.mod`：25 条 direct（含 `google.golang.org/grpc`、`gonum.org/v1/gonum`、`modernc.org/sqlite`、`substrait-go/v8`、`hamba/avro/v2`、`pterm`）+ 40 条 indirect |
| 引入后 `go list -m all` 无 arrow 命中 | `go list -m all \| Select-String "arrow"` 零命中 |

## 3. 候选与判定

| 候选 | 做法 | 判定 |
|---|---|---|
| A · `parquet-go/parquet-go` v0.33.0 + 调用方 mmap | Parquet 读写全走该库；读路径把文件字节 mmap 后以 `io.ReaderAt` 交给 `OpenFile` | **采纳**（§4） |
| B · `apache/arrow-go/v18` | 用 Arrow 的 Parquet 实现，读路径走 Arrow 内存格式 | 否决（§5.1） |
| C · 两个库都引，Arrow 供进程内计算、parquet-go 供文件格式 | 双实现互补 | 否决（§5.2） |
| D · 自研 Parquet 编解码 | 只保最小列式子集 | 否决（§5.3） |

## 4. 决策

**D1 · 文件湖的列式依赖唯一 = `github.com/parquet-go/parquet-go`，钉死 `v0.33.0`。**

- 版本以 `tellurion-data` `go.mod` 中该行（`github.com/parquet-go/parquet-go v0.33.0`）为唯一真相；本 ADR 正文的版本串与 `go.mod` 必须**逐字节一致**，不一致即验收红。
- `go.sum` 随仓入库；该版本的 `Sum = h1:iDe13lcW6t0mnZWPqKqWccNa5GdP/L9GNNyzlr8JqNY=`（防"同名不同码"的伪版本替换）。
- 不得引入第二列式库（含任何 `arrow` 模块）：`go list -m all` 出现 arrow 即红。

**D2 · 换版本或换库 = 新 ADR，升级不得静默。**

- 任何版本变更（含 patch）与任何库替换，都必须新开一条 ADR（`Supersedes: ADR-051`），并在其中说明历史文件可读性与 hash 稳定性的核验方式；不得在同一 PR 里"顺手升级"。
- 理由：Parquet 文件一旦写出即为不可变历史（V-04a），解码/压缩实现的行为差异会直接改变回读结果的字节与 hash；`E-V04-1`（"导出 hash 稳定"）的判据依赖版本钉死。

**D3 · "零拷贝"的落点是文件字节，不是解码后的列值。**

- 读路径形态固定为：调用方 mmap 文件 → 以 `io.ReaderAt` + `size` 调 `parquet.OpenFile` → 读取 row group / column chunk。库不替调用方做 mmap（§2），所以"支持 mmap"是调用方与库的**接口约定**，不是库的开关。
- 因此本 ADR 把设计文档里"Arrow 零拷贝读取"的承诺**收窄并施工化**为：扫描时文件字节不经堆拷贝，由页缓存直供解码器。解码到 Go 值仍会分配，这部分不计入零拷贝主张，也不得拿它冒充零拷贝。
- 该收窄不降低 V-04a 的可观测判据（按 PIT 导出列式快照、新增因子零 DDL、两态身份一致），只改变实现载体：Parquet 文件格式本身即跨语言，需要跨语言交换时不依赖 Arrow 内存布局。

**D4 · mmap 主张可证伪：阈值 `mmap 读 B/op < 堆读 B/op 的 50%`。**

- 判据命令（由 D-01 落地时执行，本条只登记）：`go test ./internal/lake -bench BenchmarkMmapRead -benchmem -run '^$'`，产物落 `reports/v2/E-V04-1/bench-mmap.txt`，其中必须同时含同数据集、同语义（`os.ReadFile` + `bytes.Reader` + `OpenFile`）的堆读基线 `BenchmarkHeapRead` 数字。
- 达成：mmap 的 `B/op` < 堆读 `B/op` × 50% ⇒ 零拷贝主张成立，D-01 按 mmap 路径交付。
- **未达成：本条 mmap 零拷贝主张视为被证伪。** 处置固定为：实现回退为"堆读 + 页缓存"，并由**新 ADR**记录否定结论与回退理由。本 ADR 已 Accepted，按仓库纪律不得原地改 Status 或正文（`tellurion-docs:AGENTS.md` §3.5），否定结论一律走新 ADR，原编号留指针。
- 未达成时 D-01 的交付顺序也固定：先在新 ADR 落定前按堆读路径交付 `I-V04.P1`（`TestParquetRoundTrip` 不受影响），不得为了"看起来达成"而调整计时口径、剔除分配、或把文件字节的分配挪到被测函数之外。

**D5 · 依赖入仓即可用，但首次落地前必须有 tidier 锚点。**

- `go mod tidy` 会移除"未被任何包 import"的 require；而 `internal/lake` 由 D-01 才落地。为避免 D-01 开工前依赖被 tidy 静默抹掉（并让 ADR↔`go.mod` 一致性断言随机变红），本仓以一个 `//go:build tools` 的 import 锚点持有该依赖：`tellurion-data:tools/deps.go`。
- 该锚点只做版本持有，不参与编译产物；D-01 让 `internal/lake` 真正 import 后即可删除，删除不属于决策变更。

## 5. 被否决的方案与理由

### 5.1 否决 `apache/arrow-go/v18`

- **mmap 这一点不占优**：本项目读路径是 `Parquet 文件 → Go 结构/列值`，没有第二个引擎需要共享 Arrow 内存布局。Arrow 的零拷贝价值在"Arrow 进程间/IPC 零反序列化"，而本项目没有跨语言、跨进程共享列向量的场景；为读 Parquet 而引入 Arrow 内存格式，等于买了一个用不上的能力，却仍要自己 mmap（Arrow 的 Go 侧同样不替调用方映射文件）。
- **依赖面实测**：`v18.9.0` 的 `go.mod` 25 direct + 40 indirect（含 grpc / gonum / modernc sqlite / substrait / avro / pterm），而 parquet-go 只给本仓净增 8 行 require。同一条读路径，前者把数据仓拖进一整套计算与 RPC 依赖。
- **边界**：data 仓只做数据面与湖读写，不做列式计算；引入 Arrow 计算栈会把"计算"这类职责带进数据仓，与 ADR-037/ADR-039 的职责划分冲突。

### 5.2 否决"两库并存"

- 两套实现读同一批 Parquet 文件，任何一方对 Schema 演进/压缩编码的处理差异都会变成"同一文件两种读法"，`TestMmapEquivalence` 的同语义基线失去唯一性。
- 两库都引即依赖面取并集，与 5.1 的理由相乘。

### 5.3 否决"自研 Parquet 编解码"

- Parquet 是列式格式事实标准，自研只做子集会让"外部工具/别的语言可读"这一条消失，而跨语言可读正是选 Parquet 而非自研二进制格式的初衷。
- 压缩编码（snappy/zstd/lz4）、dictionary/page 编码、统计页脚都是长期兼容负担，不是本项目的差异化能力。

### 5.4 否决"不钉版本、跟最新"

- 不可变文件湖与 `E-V04-1`（导出 hash 稳定）都需要"同一份数据在任意时刻回读出同一结果"；版本漂移使这条判据不可判定（改版本会改解码行为，无法区分"数据变了"与"库变了"）。

## 6. 后果与验收

- **解锁的**：D-01（`I-V04.P1`）可以直接开工，`TestMmapEquivalence` / `BenchmarkMmapRead` 有明确判据；D-04（`I-V04.P5`）的 Parquet 导出有唯一格式实现；`E-V04-1` 的"导出 hash 稳定"有了版本前提。
- **代价**：net +8 行 require；`go-geom`/`jsonlite` 等随 parquet-go 进来的依赖只在用到 geo/JSON 扩展时才编入产物；mmap 的跨平台实现（Windows `CreateFileMapping` / unix `mmap`）由 `internal/lake` 承担，且必须有"映射失败回退堆读并记录"的路径（`I-V04.P1` 出口判据）。
- **验收（可证伪，本条只登记、不执行 D-01 的部分）**：
  1. `go list -m github.com/parquet-go/parquet-go` 输出 `v0.33.0`，与 `go.mod` 该行、与本 ADR §4.D1 的字符串逐字节一致；改任一处 ⇒ 一致性断言红。
  2. `go list -m all | Select-String "arrow"` 零命中；引入第二个列式库 ⇒ 红。
  3. `go mod tidy` 前后该 require 不消失（D5 的锚点有效）；删掉锚点后 tidy ⇒ 红（要求 D-01 前不得删）。
  4. `parquet.OpenFile` 的实际依赖面与本 ADR §2 的 8 行一致；多出行 ⇒ 说明换了版本，按 D2 走新 ADR。
  5. 阈值判据见 D4；未达成则按 D4 的处置走，**不得**把"未达成"写成"通过"。
- **不做**：本条不写任何 `internal/lake` 代码（归 D-01）、不改 `internal/serving`（归 D-04）、不改设计文档正文（"Arrow 零拷贝读取"的措辞收窄由本条承担，设计文档待 D-01 落地时随验收矩阵一并复核）。

## 7. 与既有决策的关系

- **ADR-047**：Parquet 文件湖同属 V1 五要素；本条只选实现库，不改"生产宽表 = TimescaleDB hypertable"的拓扑裁决。
- **ADR-043**：provenance 与 `dataset_snapshot_hash` 不因换库而变；Parquet 写入的编码选择需进 manifest（`I-V04.P1` 的 manifest 字段），但**不**进 provenance 读面。
- **ADR-040 / ADR-046**：风控快照形状与本条无关。
- **设计文档措辞**：vision §V-04a 的"支持 mmap 级扫描"保留；高层 §V-04.P1 的"Arrow 零拷贝读取"按 D3 收窄为"mmap 直读文件字节 + 堆解码"，属实现载体调整，不改承诺判据。

## 8. References

- vision / 高层 / 实现：`docs/design/v2-0-vision-register.md` §V-04（L58）、§V-04a（L146）；`docs/design/v2-0-high-level-design.md` §V-04.P1（L271）；`docs/design/v2-0-implementation-design.md` `I-V04.P1`（L269）、`I-V04.P5`（L273）、`E-V04-1`（L946）
- 代码（data 仓）：[`go.mod`](https://github.com/ruoxizhnya/tellurion-data/blob/main/go.mod)、[`tools/deps.go`](https://github.com/ruoxizhnya/tellurion-data/blob/main/tools/deps.go)、[`reports/v2/E-V04-1/vendor.md`](https://github.com/ruoxizhnya/tellurion-data/blob/main/reports/v2/E-V04-1/vendor.md)
- 上游：`https://github.com/parquet-go/parquet-go/blob/v0.33.0/file.go#L74`（`OpenFile` 签名）；`https://proxy.golang.org/github.com/parquet-go/parquet-go/@latest`；`https://proxy.golang.org/github.com/apache/arrow-go/v18/@v/v18.9.0.mod`
- 派单与裁决：`tellurion/reports/v2-0-w1-dispatch-prep-2026-12-01.md` §4 `W1-03`（`V2-W1-03-PARQUET-VENDOR` ＝ F0-4）
