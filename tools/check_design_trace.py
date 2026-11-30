#!/usr/bin/env python3
"""校验 V2.0 三层文档的可追溯性。

检查项：
1. 高层设计 `V-xx.Pn` 与实现设计 `I-Vxx.Pn` 一一对应，且计数一致；
2. 高层 `E-Vxx-n` 与实现设计 §3 验收矩阵一一对应，且每条都在正文有落点；
3. 每条 `I-` 行具备四要素：仓（落点前缀）、落点、状态、验收（含 E- 编号）。

用法：python tools/check_design_trace.py [--docs 根目录]
退出码：0 全通过；1 有失败项。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

V_POINT = re.compile(r"V-\d{2}\.P\d+")
I_ROW_POINT = re.compile(r"I-V(\d{2})\.P(\d+)")
E_CODE = re.compile(r"E-V\d{2}-\d+")
REPOS = ("core", "data", "analytics", "broker", "risk", "orch", "strategy", "agent", "contracts", "kit", "ui", "docs")
STATUSES = ("复用", "改造", "新建", "挂起")


def read(path: Path) -> str:
    if not path.is_file():
        sys.exit(f"FAIL: 缺少文件 {path}")
    return path.read_text(encoding="utf-8")


def check(high_level: Path, impl: Path) -> int:
    hl = read(high_level)
    doc = read(impl)
    failures: list[str] = []

    hl_points = sorted(set(V_POINT.findall(hl)))
    seen: set[str] = set()
    failures: list[str] = []
    in_section_one = False
    for lineno, line in enumerate(doc.splitlines(), 1):
        if line.startswith("## 1."):
            in_section_one = True
            continue
        if line.startswith("## 2."):
            in_section_one = False
        if not (in_section_one and line.startswith("| I-V")):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 7:
            failures.append(f"L{lineno}: I- 行列数={len(cells)}，应为 7：{cells[0][:24]}")
            continue
        point, _, _, status, landing, _, acceptance = cells
        m = I_ROW_POINT.fullmatch(point)
        if not m:
            failures.append(f"L{lineno}: 点格式非法：{point}")
            continue
        normalized = f"V-{m.group(1)}.P{m.group(2)}"
        if normalized in seen:
            failures.append(f"L{lineno}: 重复点 {point}")
        seen.add(normalized)
        if not any(s in status for s in STATUSES):
            failures.append(f"L{lineno}: {point} 状态非法：{status}")
        if not any(landing.startswith(r) or landing.startswith(f"`{r}") or f"{r}:" in landing for r in REPOS):
            failures.append(f"L{lineno}: {point} 落点缺仓前缀：{landing[:40]}")
        if ":" not in landing and "`" not in landing:
            failures.append(f"L{lineno}: {point} 落点缺具体路径：{landing[:40]}")
        if not E_CODE.search(acceptance):
            failures.append(f"L{lineno}: {point} 验收缺 E- 编号：{acceptance[:40]}")

    i_points = sorted(seen)
    if len(hl_points) != len(i_points):
        failures.append(f"计数不一致：高层 V-xx.Pn={len(hl_points)}，实现 I-Vxx.Pn={len(i_points)}")
    only_hl = sorted(set(hl_points) - set(i_points))
    only_i = sorted(set(i_points) - set(hl_points))
    if only_hl:
        failures.append(f"实现缺少 {len(only_hl)} 个点：{only_hl[:10]}")
    if only_i:
        failures.append(f"实现多出 {len(only_i)} 个点：{only_i[:10]}")

    hl_e = sorted(set(E_CODE.findall(hl)))
    matrix_e = sorted({m for line in doc.splitlines() if line.startswith("| E-V") for m in E_CODE.findall(line)})
    if set(hl_e) != set(matrix_e):
        missing = sorted(set(hl_e) - set(matrix_e))
        extra = sorted(set(matrix_e) - set(hl_e))
        failures.append(f"验收矩阵不齐：缺 {len(missing)} 个 {missing[:10]}；多 {len(extra)} 个 {extra[:10]}")

    body_e = set(E_CODE.findall(doc))
    unbound = sorted(set(hl_e) - body_e)
    if unbound:
        failures.append(f"有 {len(unbound)} 个 E 在实现正文无落点：{unbound[:10]}")

    names_by_e: dict[str, set[str]] = {}
    rows: list[tuple[str, str, str]] = []
    in_s1 = False
    for line in doc.splitlines():
        if line.startswith("## 1."):
            in_s1 = True
            continue
        if line.startswith("## 2."):
            in_s1 = False
        if in_s1 and line.startswith("| I-V"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 7:
                for e in E_CODE.findall(cells[6]):
                    found = re.findall(r"-run (\w+)", cells[6])
                    if found:
                        names_by_e.setdefault(e, set()).update(found)
        if line.startswith("| E-V"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 6:
                rows.append((cells[0], cells[3], cells[4]))
    for eid, kind, command in rows:
        codes = E_CODE.findall(eid)
        if not codes:
            continue
        code = codes[0]
        name = re.search(r"-run (\w+)", command)
        if kind in ("T", "X") and name and name.group(1) not in names_by_e.get(code, set()):
            failures.append(f"{code} 的 §3 入口测试 {name.group(1)} 未出现在 §1 绑定行")
        if kind == "R" and "TestV2Evidence" not in command and "门禁" not in command:
            failures.append(f"{code} 为 [R] 但缺门禁")

    print(f"高层 V 点：{len(hl_points)}；实现 I 点：{len(i_points)}；E 判据：{len(hl_e)}；矩阵行：{len(matrix_e)}")
    print(f"I 行：{len(seen)}")
    if failures:
        print(f"FAIL：{len(failures)} 项")
        for item in failures:
            print(" -", item)
        return 1
    print("PASS：三层追溯闭合")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", default=None, help="tellurion-docs 仓库根目录")
    args = parser.parse_args()
    root = Path(args.docs) if args.docs else Path(__file__).resolve().parent.parent
    return check(root / "docs/design/v2-0-high-level-design.md", root / "docs/design/v2-0-implementation-design.md")


if __name__ == "__main__":
    raise SystemExit(main())
