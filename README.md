---
status: evergreen
last-verified: 2026-11-29
verified-by: DOC-NAV（2026-11-29）：入口精简与 v2 导航
---

# tellurion-docs — 总体设计知识库

> 5 分钟了解本仓：[SERVICE.md](SERVICE.md)

本仓回答“整个系统如何设计、边界为何这样切”，不是代码仓，也不复制单仓契约。
详细导航集中在 [docs/README.md](docs/README.md)；这里只提供任务入口与真相分层。

## 四种读法

| 目标 | 入口 |
|---|---|
| **理解现行系统** | [SYSTEM-DESIGN](docs/SYSTEM-DESIGN.md) → [REPO-MAP](docs/REPO-MAP.md)；产品边界看 [PRODUCT](docs/PRODUCT.md) |
| **理解 v2.0 目标** | [v2.0 目标架构](docs/design/v2-0-target-architecture.md)：唯一 v2 目标与阶段门禁，**不是现状** |
| **实现一个任务** | [core 工单](https://github.com/ruoxizhnya/tellurion/blob/main/docs/TASKS.md) → [coding agent 实现路径](docs/README.md) → owner 仓文档与代码 |
| **查决策** | [ADR 索引](docs/ADR.md)；单仓决策在该仓 `docs/adr/`，core 的 ADR-D 从 [SERVICE-INDEX](docs/SERVICE-INDEX.md) 进入 |

## 文档层级与真相源

| 层级 | 唯一真相 / 入口 | 用途 |
|---|---|---|
| **现行架构** | [SYSTEM-DESIGN](docs/SYSTEM-DESIGN.md) + [REPO-MAP](docs/REPO-MAP.md) | 主链路、边界、12 仓职责与数据归属 |
| **v2.0 目标** | [v2.0 目标架构](docs/design/v2-0-target-architecture.md) | 演进取舍、九段门禁与回退 |
| **产品阶段** | [ROADMAP](docs/ROADMAP.md) | 当前产品阶段与依赖顺序；愿景和产品定义分别看 [VISION](docs/VISION.md)、[PRODUCT](docs/PRODUCT.md) |
| **仓级实现** | [SERVICE-INDEX](docs/SERVICE-INDEX.md) → owner 仓 `AGENTS.md` / `ARCHITECTURE.md` / 契约 | 按需展开接口、表、数据流、测试，不在入口复制 |
| **历史** | ADR 索引中的归档指针与 git log | 只用于溯源，不进入日常导航 |

**单一真相源原则**：同一主题只在一处维护。现行架构不复制 v2 目标，产品阶段不由施工史代替；服务仓的 db / api / dataflow 正文留在 owner 仓，本仓只索引。仓清单与完整服务地图见 [REPO-MAP](docs/REPO-MAP.md) 和 [SERVICE-INDEX](docs/SERVICE-INDEX.md)。

## 维护规则

1. **不复制，只索引**：新增内容先确认归属层级，避免第二份真相。
2. **跨仓引用用完整 GitHub URL**：`https://github.com/ruoxizhnya/<repo>/blob/main/<path>`；禁止跨仓相对链接，本仓内部使用相对链接。
3. **frontmatter 必填**：`status`（`evergreen` / `active` / `archived`）、`last-verified`、`verified-by`；未来态必须明确标为 **目标**。
4. **ADR 不原地改写**：被取代时按既有归档与指针流程处理。

## 维护与检查

Python 3.9+，仅标准库；修改文档后至少运行本仓 [tools/check_doc_links.py](tools/check_doc_links.py)，活跃层必须 0 断链。

```bash
python tools/check_doc_links.py
python tools/check_doc_counts.py
python tools/check_archive_index.py
python tools/check_guide_refs.py
```

工作区级 12 仓文档齐套检查（需要 12 仓同级 checkout，不进 CI）：

```bash
python tools/check_repo_docs.py
```
