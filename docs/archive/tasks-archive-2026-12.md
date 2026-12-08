---
status: archived
last-verified: 2026-12-08
verified-by: "DOC-V3-M3-WRITEBACK 关闭时归档；原文逐字搬入，关闭说明附后"
---

# TASKS 归档 — tellurion-docs（2026-12）

> **本文件是 `docs/TASKS.md` 的历史归档，进 git、不删除**。收录范围 = 2026-12 已收口（✅）的任务原文与关闭说明；标题与正文按原文保留，关闭说明另起段落，不改写原任务的目标 / 边界。

> **检索方式**：`grep -n "<任务 ID>" docs/archive/tasks-archive-2026-12.md`。

## 检索索引

| ID | 标题 | 收口日期 | 证据 |
|---|---|---|---|
| DOC-V3-M3-WRITEBACK | V3.0 M3 设计与三段收口回写 | 2026-12-08 | [M3a 报告](../reviews/2026-12-08/v3-m3a-result.md) / [M3b 报告](../reviews/2026-12-08/v3-m3b-result.md) / [M3 收口报告](../reviews/2026-12-08/v3-m3-result.md) / [看板](../V3-HANDOFF/07-阶段进度看板.md) / [M3 设计偏差登记](../design/v3-0-m3-implementation-design.md) |

---

## 原文归档

### DOC-V3-M3-WRITEBACK · V3.0 M3 设计与三段收口回写（施工中）

- **目标**：M3a / M3b / M3c 各段收口时，把实际提交、tag、验收输出与未做项回写到 [M3 实现设计](../design/v3-0-m3-implementation-design.md)、[看板](../V3-HANDOFF/07-阶段进度看板.md) 与 `docs/reviews/2026-12-XX/v3-m3*-result.md`。
- **当前事实（2026-12-08）**：M3 已获用户施工授权；设计 `approved`；施工单已登记到 contracts / orchestration / core / strategy / analytics 各仓 `docs/TASKS.md`；**M3a 收口（`docs/reviews/2026-12-08/v3-m3a-result.md`）、M3b 收口（`…/v3-m3b-result.md`）已回写**；M3b 施工偏差 8 条已登记到设计 §4.4 之后的「M3b 施工偏差登记」；M3c（T11–T15）待开工。
- **验收**：每段一份结果报告（`05` §7 模板，含「未做/未验证」）；出口 4 条逐条映射测试名与 commit；设计偏差回写设计文档；文档工具链 4 条 EXIT=0。
- **边界**：只做文档回写与状态同步；不改业务仓代码；不用「存在」冒充「通过」，未跑项如实写未跑。
- **关闭条件**：M3 出口 4 条均可复核且阶段门 7 条全过；关闭时移入归档。

## 关闭说明（2026-12-08，T15b 文档回写）

- **交付**：[M3 收口报告](../reviews/2026-12-08/v3-m3-result.md)（`05` §7 模板 + 出口 4 条映射 + 阶段门 7 条 + 16 条破坏验证清单 + 未做/未验证）；[看板](../V3-HANDOFF/07-阶段进度看板.md) M3 行与 contracts 版本行回写；[M3 设计](../design/v3-0-m3-implementation-design.md) 新增「M3c 施工偏差登记」6 条（+ 契约层 `rollback_to` / `superseded` 两条澄清指针）。
- **出口判定**：`01` §7.3 四条中 #1 / #2 / #4 判「可复核（in-process）」、**#3 判 partial**（五维 / 再验证 / 退役可查，**漂移面无实现**）；阶段门（`05` §8）7 条全过（#1 带边界）。
- **为什么不写「M3 完成」**：出口 #3 的能力面缺口（漂移）与「真栈 e2e / 跨仓 HTTP 联调 / `-race` / CI 未跑」都不是纪律问题，而是**判据未全跑**；按 `05` §8 注的「未跑即未完成」口径，本单以「实现完成、验收部分未跑」关闭。
- **范围事实**：本单只改文档，未碰任何代码仓；除 contracts（`v0.31.0` 已推 main + tag）外，strategy / core / orchestration / analytics 的 M3c 提交仍只在本地（ahead 3 / 9 / 6 / 7）。
- **文档工具链**：`check_doc_links` / `check_doc_counts` / `check_archive_index` / `check_guide_refs` / `check_design_trace` 五条均 EXIT=0（末行见收口报告）。
