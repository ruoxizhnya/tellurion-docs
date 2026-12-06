#!/usr/bin/env python3
"""校验 V2.0 三层文档的可追溯性与施工一致性。

检查项：
1. 高层设计 `V-xx.Pn` 与实现设计 `I-Vxx.Pn` 一一对应，计数一致；
2. 高层 `E-Vxx-n` 与 §3 验收矩阵一一对应，且每条在正文有落点；
3. 每条 `I-` 行具备四要素：仓、落点、状态、验收（含 E- 编号）；
4. 每个 `I-` 在 §2.2 施工单中**恰好**出现一次（零个或多个均报错）；
5. §2.1 边表与各节“依赖（DAG）”正文的边方向一致（反向即报错）；
6. §1 行内引用的文件路径真实存在：现状列一律检查，落点列仅 `复用/改造` 检查
   （`新建/挂起` 与 `reports/` 产物不校验；正文标注“新增/新建”的路径视为计划，不校验）；
7. §0.3 Mermaid 波次节点与 §2.2 施工单逐点一致（漏标/多标/整节写法与拆分冲突均报错）；
8. `[T]/[X]` 的 §3 入口测试必须出现在绑定行，`[R]` 必须有门禁；`e2e/v2` 命令必须标 `[X]`；
9. §3 含 `go test … -run` 的命令，其包路径必须与 §1 绑定行的落点/同名用例包一致
   （`cmd/` 装配层、`internal/repoguard` 门禁与 `e2e/v2` 例外）；
   标注「门禁未建 / 挂起 / 未覆盖」的命令只计入未执行数，不当作已通过；
   同一命令若同时声称「已实跑 / exit 0」，按伪报执行报错。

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
STATUSES = ("复用", "改造", "新建", "挂起")
REPOS = {
    "core": "tellurion",
    "data": "tellurion-data",
    "analytics": "tellurion-analytics",
    "broker": "tellurion-broker",
    "risk": "tellurion-risk",
    "orch": "tellurion-orchestration",
    "strategy": "tellurion-strategy",
    "agent": "tellurion-agent",
    "contracts": "tellurion-contracts",
    "kit": "tellurion-kit",
    "ui": "tellurion-ui",
    "docs": "tellurion-docs",
}
FILE_TOKEN = re.compile(r"([A-Za-z0-9_./-]+\.(?:go|py|ts|tsx|js|md|json|csv|sql|ya?ml|toml))(?::\d+)?")
EDGE = re.compile(r"I-V(\d{2})\.P(\d+)\s*→\s*I-V(\d{2})\.P(\d+)")


def read(path: Path) -> str:
    if not path.is_file():
        sys.exit(f"FAIL: 缺少文件 {path}")
    return path.read_text(encoding="utf-8")


def expand(token: str, universe: dict[str, set[int]] | None = None) -> list[str]:
    """展开 `I-V02.P1/P2/P4`、`I-V28.P1~P6`、`I-V33.P1/P3~P6`、`I-V17.*` 形式。"""
    vm = re.match(r"I-V(\d{2})\.\*$", token)
    if vm:
        return [f"V-{vm.group(1)}.P{i}" for i in sorted(universe.get(vm.group(1), set()))] if universe else []
    m = re.match(r"I-V(\d{2})\.P(\d+)(.*)$", token)
    if not m:
        return []
    v, first, rest = m.group(1), int(m.group(2)), m.group(3)
    if not rest:
        return [f"V-{v}.P{first}"]
    out: list[str] = []
    if rest.startswith("~P"):
        end = int(re.match(r"~P(\d+)", rest).group(1))
        out.extend(f"V-{v}.P{i}" for i in range(first, end + 1))
        rest = "/" + rest.split("/", 1)[1] if "/" in rest else ""
        if not rest:
            return out
    else:
        out.append(f"V-{v}.P{first}")
    if not rest.startswith("/"):
        return []
    for part in [p for p in rest.split("/") if p]:
        r = re.fullmatch(r"P(\d+)~P(\d+)", part)
        if r:
            out.extend(f"V-{v}.P{i}" for i in range(int(r.group(1)), int(r.group(2)) + 1))
        elif re.fullmatch(r"P(\d+)", part):
            out.append(f"V-{v}.{part}")
    return out


def parse_waves(doc: str, universe: dict[str, set[int]]) -> dict[str, list[str]]:
    waves: dict[str, list[str]] = {}
    for line in doc.splitlines():
        m = re.match(r"\| (W\d) \| (.*)$", line)
        if not m:
            continue
        wave, body = m.group(1), m.group(2)
        for token in re.findall(r"`(I-V[^`]+)`", body):
            for point in expand(token, universe):
                waves.setdefault(point, []).append(wave)
    return waves


MERMAID_NODE = re.compile(r'^\s*(W\d)\["([^"]+)"\]')


def parse_mermaid_waves(doc: str) -> dict[str, set[str]]:
    """解析 §0.3 Mermaid 波次节点，返回 {波次: {V-xx.Pn 或 V-xx.*}}。"""
    waves: dict[str, set[str]] = {}
    for line in doc.splitlines():
        m = MERMAID_NODE.match(line)
        if not m:
            continue
        body = m.group(2).split("<br/>", 1)[-1]
        points: set[str] = set()
        for raw in body.replace("·", " ").split():
            token = re.sub(r"[^V\d.P0-9/,\-]+$", "", raw.split("（")[0])
            tm = re.fullmatch(r"V-(\d{2})(?:\.([P\d/,\-]+))?", token)
            if not tm:
                continue
            version, spec = tm.group(1), tm.group(2)
            if spec is None:
                points.add(f"V-{version}.*")
                continue
            for part in spec.split("/"):
                for piece in part.split(","):
                    if not piece:
                        continue
                    rng = re.fullmatch(r"P(\d+)-P(\d+)", piece)
                    if rng:
                        points.update(f"V-{version}.P{i}" for i in range(int(rng.group(1)), int(rng.group(2)) + 1))
                    elif re.fullmatch(r"P\d+", piece):
                        points.add(f"V-{version}.{piece}")
        waves[m.group(1)] = points
    return waves


def check_mermaid(doc: str, waves: dict[str, list[str]], i_points: list[str], failures: list[str]) -> None:
    mermaid = parse_mermaid_waves(doc)
    if not mermaid:
        failures.append("§0.3 未找到 Mermaid 波次节点，无法校验波次图与施工单一致")
        return
    by_wave: dict[str, set[str]] = {}
    for point, assigned in waves.items():
        for wave in assigned:
            by_wave.setdefault(wave, set()).add(point)
    for wave, listed in sorted(mermaid.items()):
        section = by_wave.get(wave, set())
        explicit = {p for p in listed if not p.endswith(".*")}
        whole = {p[:-2] for p in listed if p.endswith(".*")}
        for version in sorted(whole):
            members = {p for p in i_points if p.startswith(f"{version}.")}
            if not members <= section:
                failures.append(f"§0.3 {wave} 写了整个 {version}，但 §2.2 把 {sorted(members - section)[:5]} 拆到了别的波次")
        missing = sorted(section - explicit - {p for p in i_points if p.split(".")[0] in whole})
        if missing:
            failures.append(f"§0.3 {wave} 漏标 {len(missing)} 个点位：{missing[:6]}")
        extra = sorted(explicit - section)
        if extra:
            failures.append(f"§0.3 {wave} 多标 {len(extra)} 个点位（§2.2 不在该波次）：{extra[:6]}")


def parse_section_edges(doc: str) -> list[tuple[str, str, int]]:
    edges: list[tuple[str, str, int]] = []
    for lineno, line in enumerate(doc.splitlines(), 1):
        if "**依赖（DAG）**" not in line:
            continue
        for a, b, c, d in EDGE.findall(line):
            edges.append((f"V-{a}.P{b}", f"V-{c}.P{d}", lineno))
    return edges


def parse_table_edges(doc: str) -> set[tuple[str, str]]:
    edges: set[tuple[str, str]] = set()
    in_s21 = False
    for line in doc.splitlines():
        if line.startswith("### 2.1"):
            in_s21 = True
            continue
        if line.startswith("### 2.2") or line.startswith("## 3."):
            in_s21 = False
        if not in_s21 or not line.startswith("| I-V"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 3:
            continue
        left = expand(cells[0].strip("` "))
        right_tokens = re.findall(r"I-V\d{2}\.P\d+(?:[/~][P0-9~/]+)?", cells[1])
        right: list[str] = []
        for token in right_tokens:
            right.extend(expand(token))
        for a in left:
            for b in right:
                edges.add((a, b))
    return edges


def resolve(token: str, prefix: str | None, workspace: Path) -> Path | None:
    token = token.lstrip("./")
    candidates: list[str] = [token]
    head, _, tail = token.partition("/")
    if head in REPOS and tail:
        candidates.append(tail)
    if prefix in REPOS:
        for cand in candidates:
            candidate = workspace / REPOS[prefix] / cand
            if candidate.exists():
                return candidate
    for repo in REPOS.values():
        for cand in candidates:
            candidate = workspace / repo / cand
            if candidate.exists():
                return candidate
    return None


BRACE_PATH = re.compile(r"([A-Za-z0-9_./-]*)\{([A-Za-z0-9_.,/-]+)\}([A-Za-z0-9_./-]*)")
PLAN_WORDS = ("新增", "新建", "不存在", "未建", "待建", "产物", "未覆盖")


def cell_path_tokens(cell: str) -> list[tuple[str, int]]:
    """抽出单元格里的路径引用；`{a,b}.go` 花括号必须先展开，否则会被漏检。"""
    tokens: list[tuple[str, int]] = []
    spans: list[tuple[int, int]] = []
    for m in BRACE_PATH.finditer(cell):
        spans.append(m.span())
        for part in m.group(2).split(","):
            if part:
                tokens.append((m.group(1) + part + m.group(3), m.start()))
    masked = cell
    for start, end in spans:
        masked = masked[:start] + " " * (end - start) + masked[end:]
    for m in FILE_TOKEN.finditer(masked):
        tokens.append((m.group(1), m.start()))
    return tokens


def check_paths(doc: str, workspace: Path, failures: list[str]) -> None:
    in_s1 = False
    for lineno, line in enumerate(doc.splitlines(), 1):
        if line.startswith("## 1."):
            in_s1 = True
            continue
        if line.startswith("## 2."):
            in_s1 = False
        if not (in_s1 and line.startswith("| I-V")):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 7:
            continue
        status = cells[3]
        for index in (2, 4):
            cell = cells[index]
            if index == 4 and status in ("新建", "挂起"):
                continue
            seen_tokens: set[str] = set()
            for token, start in cell_path_tokens(cell):
                if token in seen_tokens:
                    continue
                seen_tokens.add(token)
                if any(ch in token for ch in "{}*~$<>") or "/" not in token:
                    continue
                if token.startswith(("reports/", "docs/guides")):
                    continue
                context = cell[max(0, start - 60) : start]
                window = cell[max(0, start - 24) : start + len(token) + 24]
                if any(word in window for word in PLAN_WORDS) or "无 " in context:
                    continue
                prefix_match = re.search(
                    r"(?:（|\()?(core|data|analytics|broker|risk|orch|strategy|agent|contracts|kit|ui|docs)(?:）|\))?:\s*`?$",
                    context,
                )
                prefix = prefix_match.group(1) if prefix_match else None
                if prefix is None:
                    tail_prefix = re.match(
                        r"^\s*[（(](core|data|analytics|broker|risk|orch|strategy|agent|contracts|kit|ui|docs)[）)]",
                        cell[start + len(token) :],
                    )
                    prefix = tail_prefix.group(1) if tail_prefix else None
                path = resolve(token, prefix, workspace)
                if path is None or not path.exists():
                    failures.append(f"L{lineno}: 引用路径不存在 {token}（{prefix or '未标仓'}）")


RUN_CMD = re.compile(r"go test\s+(\S+)\s+-run\s+(\S+)")
RUN_UNEXECUTED = ("门禁未建", "挂起", "未覆盖")
# 标注「未执行」的命令不得同时写「已实跑/exit 0」——那是把不可判写成通过。
RUN_EXECUTED_CLAIM = ("已实跑", "实跑 PASS", "exit 0", "EXIT=0")
# 历史订正注（「原写「门禁未建」已过期」）说的是过去，不是当前标注，必须先摘掉再判。
RUN_CORRECTION_NOTE = re.compile(r"原(?:写|为)「[^」]*」已过期")
# `internal/repoguard` 是仓级门禁、`e2e/v2` 是跨仓装配层：两者都不是被测单元包，
# 但 `-run` 命令指它们时仍属合法取证点。
CROSS_CUTTING_PKGS = {"internal/repoguard", "e2e/v2"}
ASSEMBLY_PREFIX = "cmd/"
PATH_LIKE = re.compile(r"[a-z0-9_]+(?:/[a-z0-9_.-]+)+")


def landing_pkg_dirs(cell: str) -> set[str]:
    """从 §1 落点单元格抽包目录（去反引号；支持 `{a,b}.go` 与裸包名）。"""
    text = cell.replace("`", "")
    dirs: set[str] = set()
    for raw in re.findall(r"[A-Za-z0-9_./-]+", text):
        token = raw.rstrip("/.")
        if "/" not in token:
            continue
        if FILE_TOKEN.fullmatch(token):
            dirs.add(token.rsplit("/", 1)[0])
        elif PATH_LIKE.fullmatch(token):
            dirs.add(token)
    return dirs


def _test_names(raw: str) -> set[str]:
    """`-run` 取值可能是 `'A\\|B'`、`TestX$`；拆成正则分支并去锚点。"""
    text = raw.strip("`'\"")
    names: set[str] = set()
    for part in re.split(r"\\?\|", text):
        part = part.strip("`'\"^$")
        if part:
            names.add(part)
    return names


def _bound_points(bound: str, universe: dict[str, set[int]]) -> list[str]:
    points: list[str] = []
    for token in re.findall(r"I-V\d{2}(?:\.(?:\*|P\d+(?:[/~][P0-9~/]+)*))?", bound):
        if re.fullmatch(r"I-V\d{2}", token):
            token += ".*"
        points.extend("I-" + point.replace("V-", "V", 1) for point in expand(token, universe))
    return sorted(set(points))


def check_run_packages(doc: str, failures: list[str]) -> dict[str, int]:
    """DD-02④：§3 `-run` 的包路径必须与 §1 绑定行的落点/命令一致。

    `go test -run` 零匹配仍 exit 0，所以「包写对了」是判据可执行的前提。
    明确标注「门禁未建/挂起/未覆盖」的命令不计入已执行，也不做包一致性校验。
    """
    s1_pairs: dict[str, set[tuple[str, frozenset[str]]]] = {}
    landing_dirs: dict[str, set[str]] = {}
    in_s1 = False
    for line in doc.splitlines():
        if line.startswith("## 1."):
            in_s1 = True
            continue
        if line.startswith("## 2."):
            in_s1 = False
        if not (in_s1 and line.startswith("| I-V")):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 7:
            continue
        landing_dirs[cells[0]] = landing_pkg_dirs(cells[4])
        command = cells[6]
        codes = set(E_CODE.findall(command))
        for match in RUN_CMD.finditer(command):
            pkg = match.group(1).lstrip("./")
            names = frozenset(_test_names(match.group(2)))
            for code in codes:
                s1_pairs.setdefault(code, set()).add((pkg, names))

    universe: dict[str, set[int]] = {}
    for point in landing_dirs:
        match = re.fullmatch(r"I-V(\d{2})\.P(\d+)", point)
        if match:
            universe.setdefault(match.group(1), set()).add(int(match.group(2)))

    stats = {"checked": 0, "skipped": 0}
    in_s3 = False
    for lineno, line in enumerate(doc.splitlines(), 1):
        if line.startswith("## 3."):
            in_s3 = True
            continue
        if line.startswith("## 4."):
            in_s3 = False
        if not (in_s3 and line.startswith("| E-V")):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 6:
            continue
        codes = E_CODE.findall(cells[0])
        if not codes:
            continue
        code, bound, command = codes[0], cells[2], cells[4]
        dirs: set[str] = set()
        for point in _bound_points(bound, universe):
            dirs |= landing_dirs.get(point, set())

        for clause in re.split(r"[；+]", command):
            live = RUN_CORRECTION_NOTE.sub("", clause)
            if any(word in live for word in RUN_UNEXECUTED):
                stats["skipped"] += 1
                if any(claim in live for claim in RUN_EXECUTED_CLAIM):
                    failures.append(
                        f"L{lineno}: {code} 标注「未执行」却同时声称已通过：{live[:60]}"
                    )
                continue
            for match in RUN_CMD.finditer(clause):
                pkg = match.group(1).lstrip("./")
                names = _test_names(match.group(2))
                stats["checked"] += 1
                if not pkg or pkg in CROSS_CUTTING_PKGS:
                    continue
                same_name = [(p, n) for p, n in s1_pairs.get(code, set()) if n & names]
                if same_name:
                    if any(p == pkg for p, _ in same_name):
                        continue
                    failures.append(
                        f"L{lineno}: {code} 的 §3 命令包 ./{pkg} 与 §1 同名用例所在包 "
                        f"{sorted({p for p, _ in same_name})} 不一致"
                    )
                    continue
                if pkg in dirs:
                    continue
                if pkg.startswith(ASSEMBLY_PREFIX) and dirs:
                    continue
                failures.append(
                    f"L{lineno}: {code} 的 §3 命令包 ./{pkg} 不在绑定行落点包 {sorted(dirs)} 内"
                )
    return stats


def check(high_level: Path, impl: Path) -> int:
    hl = read(high_level)
    doc = read(impl)
    failures: list[str] = []
    workspace = impl.parents[3] if len(impl.parents) > 3 else impl.parent

    hl_points = sorted(set(V_POINT.findall(hl)))
    seen: set[str] = set()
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
        if status not in STATUSES:
            failures.append(f"L{lineno}: {point} 状态非法：{status}（必须单一处置）")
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

    universe: dict[str, set[int]] = {}
    for point in i_points:
        v, p = point[2:].split(".P")
        universe.setdefault(v, set()).add(int(p))
    waves = parse_waves(doc, universe)
    for point in i_points:
        assigned = waves.get(point, [])
        if len(assigned) != 1:
            failures.append(f"{point} 波次数量={len(assigned)}（{','.join(assigned) or '无'}），必须恰好 1 个")
    unknown = sorted(set(waves) - set(i_points))
    if unknown:
        failures.append(f"施工单出现未定义的点：{unknown[:10]}")
    check_mermaid(doc, waves, i_points, failures)

    table_edges = parse_table_edges(doc)
    for a, b, lineno in parse_section_edges(doc):
        if (b, a) in table_edges and (a, b) not in table_edges:
            failures.append(f"L{lineno}: 边 {a} → {b} 与 §2.1 表方向相反")

    check_paths(doc, workspace, failures)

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
                found = re.findall(r"-run (\w+)", cells[6])
                for e in E_CODE.findall(cells[6]):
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
        if "e2e/v2" in command and kind != "X":
            failures.append(f"{code} 使用 e2e/v2 但类型为 {kind}，应为 X")

    run_stats = check_run_packages(doc, failures)

    print(f"高层 V 点：{len(hl_points)}；实现 I 点：{len(i_points)}；E 判据：{len(hl_e)}；矩阵行：{len(matrix_e)}")
    print(f"施工单点位：{len(waves)}；§2.1 边：{len(table_edges)}")
    print(
        f"§3 -run：已校验 {run_stats['checked']} 条；"
        f"标注未执行 {run_stats['skipped']} 条（不计入通过）"
    )
    if failures:
        print(f"FAIL：{len(failures)} 项")
        for item in failures:
            print(" -", item)
        return 1
    print("PASS：三层追溯、波次唯一、边方向、引用路径与门禁全部闭合")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", default=None, help="tellurion-docs 仓库根目录")
    args = parser.parse_args()
    root = Path(args.docs) if args.docs else Path(__file__).resolve().parent.parent
    return check(root / "docs/design/v2-0-high-level-design.md", root / "docs/design/v2-0-implementation-design.md")


if __name__ == "__main__":
    raise SystemExit(main())
