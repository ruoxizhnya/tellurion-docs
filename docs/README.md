---
status: evergreen
last-verified: 2026-12-06
verified-by: 2026-12-06 新增 V3.0 审查与三份承接设计（Vision 承接 / 目标架构 / 迁移计划），并增 ADR-052（平台验收与策略晋级分离，Accepted 非亲签）与 ADR-053（V3 owner/身份边界，Accepted 非亲签）；计数 53 条；此前 2026-12-01 新增 ADR-044~049 并同步索引，计数 49 条 / ODR 001–077；同日新增 v2.0 vision/high-level/implementation 三份设计并更新目标文档导航；2026-12-01 再增 ADR-051（文件湖列式依赖）与 ADR-050（合约与数据模型，经主任授权代裁 Accepted、非亲签），计数 51 条
---

# Quant Lab 文档入口

> **这是文档的唯一详细导航。** 按任务选择层级，按需进入 owner 仓；本页不复制架构正文、12 仓表或施工史。
> 现行、目标和产品阶段分开阅读：目标文档中的“应 / 必须”不代表能力已经落地。

## 第一层：现行基线

| 文档 | 一句话分工 |
|---|---|
| [PRODUCT.md](PRODUCT.md) | 产品为谁服务、解决什么问题，以及功能边界。 |
| [VISION.md](VISION.md) | 长期设计原则、优先级与不可让渡的判断标准。 |
| [SYSTEM-DESIGN.md](SYSTEM-DESIGN.md) | **现行总体设计真相**：分层、主链路、数据归属、边界原则与演进阶梯。 |
| [REPO-MAP.md](REPO-MAP.md) | **现行仓级地图真相**：13 仓职责、schema owner、依赖方向与文档入口。 |
| [ROADMAP.md](ROADMAP.md) | **产品阶段真相**：当前阶段、出口与依赖顺序，不是施工工单。 |

理解现状时以 SYSTEM-DESIGN / REPO-MAP 为准；判断“现在该做什么产品阶段”时看 ROADMAP，不能用目标架构倒推现状。

## 第二层：目标与按需设计

| 文档 | 定位与使用时机 |
|---|---|
| [design/v2-0-vision-register.md](design/v2-0-vision-register.md) | **v2.0 承诺清单（V-01~V-44）**：设计上游与编号真相；每条含要什么、为什么、可观测达成判据、不要求。 |
| [design/v2-0-high-level-design.md](design/v2-0-high-level-design.md) | **v2.0 高层设计（当前）**：逐条对应 V-01~V-44，含七层架构、限界上下文、§0.6 裁决表（14 项恢复 + 7 节重裁 + 6 条 ADR + 3 处挂起 + 27 条补账）与双向追溯矩阵；V-12/V-22/V-33/V-36/V-39/V-42/V-44 已按 ADR-044~049 重写。 |
| [design/v2-0-implementation-design.md](design/v2-0-implementation-design.md) | **v2.0 实现设计（待整段重做）**：现状列、波次、落点表与验收表四张表同时失真（见高层 §0.6.2 与设计链总账），不得据此派单 |
| [design/v2-0-design-defect-register.md](design/v2-0-design-defect-register.md) | **v2.0 设计缺陷台账**：收口各仓证据里暴露的设计侧缺陷（假绿判据、容器口径、清单缺失），每条含影响/修法/状态；修设计前先查此表。 |
| [design/v2-0-target-architecture.md](design/v2-0-target-architecture.md) | **旧 v2.0 目标架构（2026-11 版）**：保留用于差异对照；被 vision 重设计收窄的 14 项已在高层设计 §0.6 裁决，不再作为裁剪依据。 |
| [design/v2-0-as-built-architecture.md](design/v2-0-as-built-architecture.md) | **as-built 现状参考（2026-11-30 快照）**：按代码反推 12 仓拓扑、9 条服务主链与回测数据 schema，并单列文档/代码漂移；用于排障和改动前核对，**不是目标，也不替代 [SYSTEM-DESIGN](SYSTEM-DESIGN.md)**。 |
| [design/v3-0-target-design-whitepaper.md](design/v3-0-target-design-whitepaper.md) | **V3.0 白皮书草案（2026-12-01）**：以完整策略为对象的可信量化实验室；目标提案，不是施工授权。 |
| [design/v3-0-vision-register.md](design/v3-0-vision-register.md) | **V3.0 Vision 承接**：V-01~V-44 的继承/升级/重定义/挂起/取代关系，以及新增 N-01~N-13 承重承诺。 |
| [design/v3-0-target-architecture.md](design/v3-0-target-architecture.md) | **V3.0 目标架构**：业务契约、领域 owner、身份链、读面与 ADR 边界；owner 边界按 ADR-053（Accepted，非亲签）。 |
| [design/v3-0-migration-plan.md](design/v3-0-migration-plan.md) | **V3.0 迁移计划**：P0、M0–M4 的进入/出口、兼容、回退与明确不做；M0 的施工范围与验收以 M0 实现设计为准。 |
| [design/v3-0-m0-implementation-design.md](design/v3-0-m0-implementation-design.md) | **V3.0 M0 实现设计**：协议化研究最小切片的字段、canonical/hash、retrospective/research-only、legacy/unfrozen、存储/API、trial 计数、三态结论与各仓验收；只覆盖 M0-01。 |
| [design/v3-0-m1-implementation-design.md](design/v3-0-m1-implementation-design.md) | **V3.0 M1 实现设计（draft，已授权施工）**：`StrategyDefinition`/`PortfolioPolicy`/`RebalanceDecision` 三形状字段契约、canonical 下沉、fail-closed 矩阵、身份链、Batch/Event 同版本范围、四类归因与 T1–T8 验收；M2–M4 仍未授权。 |
| [reviews/2026-12-06/v2-progress-v3-alignment.md](reviews/2026-12-06/v2-progress-v3-alignment.md) | **V2 进度与 V3 对齐审查**：V2 三档事实、W0–W5、五要素真栈、阻断链、六分支与 V3 全量覆盖矩阵。 |
| [design/agentic-self-maintenance.md](design/agentic-self-maintenance.md) | **独立、可选的维护控制面目标**：面向代码、文档与运行维护；不是现行能力，也不是 v2 研究路线 P0~P3 的前置。 |

其他一次性设计和历史材料不进入日常导航；需要历史时从 ADR 索引中的指针或 git log 溯源。

## 第三层：coding agent 实现路径

从 [core `docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md) 的工单开始，按顺序获取最小必要上下文：

1. **确认任务包**：读取工单 ID、目标 / 非目标、允许范围、验收命令与依赖；没有工单不为目标设计自行立施工项。
2. **定位现行边界**：在 [REPO-MAP](REPO-MAP.md) 找 owner 仓与数据归属，再读 [SYSTEM-DESIGN](SYSTEM-DESIGN.md) 的相关链路 / 原则节。
3. **应用目标门禁**：仅当任务涉及 v2.0，读取 [目标架构](design/v2-0-target-architecture.md) 对应 Phase 的前置、动作与退出门禁；不得把未来态写成现状。V3.0 仍是目标提案：M0 按 [M0 实现设计](design/v3-0-m0-implementation-design.md) 执行；M1–M4 另需单独授权，不得从白皮书自行派单。
4. **展开仓级索引**：通过 [SERVICE-INDEX](SERVICE-INDEX.md) 进入 owner 仓的架构、契约与台账，不依据入口摘要推断实现。
5. **读取仓内规则**：先读 owner 仓根目录 `AGENTS.md` 与其 `docs/README.md`，遵守该仓分支、构建、测试和提交约束。
6. **读取实现契约**：服务仓按需读 `docs/ARCHITECTURE.md` 与 `docs/{db-schema,api-schema,dataflow}.md`；core 改读 [ARCHITECTURE](https://github.com/ruoxizhnya/tellurion/blob/main/docs/ARCHITECTURE.md)、[SPEC](https://github.com/ruoxizhnya/tellurion/blob/main/docs/SPEC.md)、[openapi.yaml](https://github.com/ruoxizhnya/tellurion/blob/main/docs/openapi.yaml) 和 [postgres.go 内联 DDL](https://github.com/ruoxizhnya/tellurion/blob/main/pkg/storage/postgres.go)。
7. **进入代码与测试**：只修改工单允许的路径，运行 owner 仓规定的真实测试与检查，并同步其所属文档。

**发现冲突就停止并报告**：现行与目标、跨仓文档与代码、工单与 owner 规则不一致时，不自行选择真相、不扩大修改范围，也不创建第二份契约。

## 索引与操作入口

| 需求 | 入口 | 状态 / 说明 |
|---|---|---|
| 查 13 仓服务卡、架构、契约与台账 | [SERVICE-INDEX.md](SERVICE-INDEX.md) | 现行；13 仓已全部落地 |
| 查跨领域架构决策 | [ADR.md](ADR.md) → `adr/` | 53 条；编号至 ADR-053，009/010/012/021/022 已归档（042、050、052、053 为授权代裁 `Accepted`、非亲签；044~049 为 2026-12-01 V2.0 设计链裁决；050 为合约与数据模型四类型；051 为文件湖列式依赖选型；052 为平台/策略分离；053 为 V3 owner/身份边界）；历史实施记录 ODR 001–077 仅供溯源 |
| 查测试策略与读数口径 | [TEST.md](TEST.md) | 现行；注意文首读数快照声明 |
| 本地起步、部署、数据依赖与运维 | [guides/local-dev.md](guides/local-dev.md)、[guides/nt-sidecar-operations.md](guides/nt-sidecar-operations.md) | 长期操作指南；一次性排查记录不进导航 |
| 查当前施工顺序与未完成工单 | [core `docs/TASKS.md`](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md) | 唯一跨仓施工台账；本仓 `TASKS.md` 只维护知识库事项 |

## 文档治理

1. **frontmatter**：每份文档必须有 `status`、`last-verified`、`verified-by`；没有复核日期的文档可读但不可信。
2. **状态语义**：`evergreen` = 长期有效且随实现复核；`active` = 当前设计或进行中事项；`archived` = 只读历史快照，不进日常导航。
3. **ADR 只增不改写**：已 Accepted 的决策不得原地改写；被取代时移入既定归档位置，并在原编号留指针。
4. **链接纪律**：本仓内部用相对链接，跨仓一律用完整 GitHub URL；服务契约只索引、不复制。

在仓根目录运行以下检查；前三项及 guides 仓名检查与 CI 同款：

```bash
python tools/check_doc_links.py
python tools/check_doc_counts.py
python tools/check_archive_index.py
python tools/check_guide_refs.py
```

工作区级齐套检查另运行 `python tools/check_repo_docs.py`。归档内容只用于历史溯源，不为日常实现提供现状依据。
