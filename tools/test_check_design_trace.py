#!/usr/bin/env python3
"""check_design_trace.py 的 DD-02④ 夹具测试（stdlib unittest，无依赖）。

跑法：
    python tools/test_check_design_trace.py
    python -m unittest discover -s tools -p 'test_*.py'

为什么要有夹具：`go test -run` 零匹配仍 exit 0，真文档今天写对包只是常态，
把「§3 命令包必须与 §1 绑定行落点/同名用例包一致」这段删掉也照样绿。
这里用最小 §1/§3 表格逐类钉住：同包放行、同仓错包变红、标注行不计入已执行。
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_design_trace as subject  # noqa: E402

HEADER = "| 点 | a | b | 状态 | 落点 | e | 验收 |\n|---|---|---|---|---|---|---|\n"


def s1_row(point, status, landing, acceptance):
    return f"| {point} | x | x | {status} | {landing} | x | {acceptance} |\n"


def s3_row(code, bound, kind, command):
    return f"| {code} | x | {bound} | {kind} | {command} | x |\n"


def make_doc(s1_body, s3_body):
    return (
        "## 1. 实现设计\n\n"
        "| 点 | a | b | 状态 | 落点 | e | 验收 |\n"
        "|---|---|---|---|---|---|---|\n"
        + s1_body
        + "\n## 2. 依赖\n\n"
        + "## 3. 验收矩阵\n\n"
        "| E-ID | a | b | 类型 | 命令 | 失败 |\n"
        "|---|---|---|---|---|---|\n"
        + s3_body
        + "\n## 4. 其他\n"
    )


def run(doc):
    failures = []
    stats = subject.check_run_packages(doc, failures)
    return failures, stats


class RunPackageBindingTest(unittest.TestCase):
    def test_matching_package_is_green(self):
        doc = make_doc(
            s1_row("I-V01.P1", "新建", "core:`pkg/decision/model.go`",
                   "E-V01-1；`go test ./pkg/decision -run TestDecisionRecord -v`"),
            s3_row("E-V01-1", "I-V01.P1", "T",
                   "`go test ./pkg/decision -run TestDecisionRecord -v`"),
        )
        failures, stats = run(doc)
        self.assertEqual(failures, [])
        self.assertEqual(stats, {"checked": 1, "skipped": 0})

    def test_same_name_different_package_is_red(self):
        """§3 改到同仓错误包：§1 同名用例仍写着正确包，必须报红。"""
        doc = make_doc(
            s1_row("I-V01.P1", "新建", "core:`pkg/decision/model.go`",
                   "E-V01-1；`go test ./pkg/decision -run TestDecisionRecord -v`"),
            s3_row("E-V01-1", "I-V01.P1", "T",
                   "`go test ./pkg/storage -run TestDecisionRecord -v`"),
        )
        failures, _ = run(doc)
        self.assertEqual(len(failures), 1, failures)
        self.assertIn("与 §1 同名用例所在包", failures[0])
        self.assertIn("pkg/storage", failures[0])

    def test_name_absent_from_s1_must_hit_landing_package(self):
        doc = make_doc(
            s1_row("I-V01.P1", "新建", "core:`pkg/decision/model.go`",
                   "E-V01-1；`go test ./pkg/decision -run TestDecisionRecord -v`"),
            s3_row("E-V01-1", "I-V01.P1", "T",
                   "`go test ./pkg/storage -run TestUndeclaredCase -v`"),
        )
        failures, _ = run(doc)
        self.assertEqual(len(failures), 1, failures)
        self.assertIn("不在绑定行落点包", failures[0])

    def test_marked_command_is_not_counted_as_executed(self):
        """标注「门禁未建」的行：不做包校验，也不得算进已执行。"""
        doc = make_doc(
            s1_row("I-V01.P1", "新建", "core:`pkg/decision/model.go`",
                   "E-V01-1；`go test ./pkg/decision -run TestDecisionRecord -v`"),
            s3_row("E-V01-1", "I-V01.P1", "T",
                   "`go test ./pkg/storage -run TestDecisionRecord -v`：**门禁未建**，建成前不得声称通过"),
        )
        failures, stats = run(doc)
        self.assertEqual(failures, [])
        self.assertEqual(stats, {"checked": 0, "skipped": 1})

    def test_marked_command_cannot_claim_executed(self):
        """标注「门禁未建」又把同一腿写成「已实跑 exit 0」⇒ 伪报，必须红。"""
        doc = make_doc(
            s1_row("I-V01.P1", "新建", "core:`pkg/decision/model.go`",
                   "E-V01-1；`go test ./pkg/decision -run TestDecisionRecord -v`"),
            s3_row("E-V01-1", "I-V01.P1", "T",
                   "`go test ./pkg/storage -run TestDecisionRecord -v`：**门禁未建**，实测已实跑 exit 0"),
        )
        failures, stats = run(doc)
        self.assertEqual(len(failures), 1, failures)
        self.assertIn("标注「未执行」却同时声称已通过", failures[0])
        self.assertEqual(stats, {"checked": 0, "skipped": 1})

    def test_correction_note_is_not_a_live_unexecuted_marker(self):
        """历史订正注「原写「门禁未建」已过期」不是当前标注：命令照查、claims 放行。"""
        doc = make_doc(
            s1_row("I-V01.P1", "新建", "core:`pkg/decision/model.go`",
                   "E-V01-1；`go test ./pkg/decision -run TestDecisionRecord -v`"),
            s3_row("E-V01-1", "I-V01.P1", "T",
                   "`go test ./pkg/decision -run TestDecisionRecord -v`；证据 `reports/v2/E-V01-1/mutation.log` exit 0。"
                   "**2026-12-01 订正**：原写「门禁未建」已过期"),
        )
        failures, stats = run(doc)
        self.assertEqual(failures, [])
        self.assertEqual(stats, {"checked": 1, "skipped": 0})

    def test_unmarked_leg_still_checked_when_row_has_marked_leg(self):
        """同一行里「真命令 + 动作级门禁未建」：真命令照查，标注腿只计未执行。"""
        doc = make_doc(
            s1_row("I-V01.P1", "新建", "core:`pkg/decision/model.go`",
                   "E-V01-1；`go test ./pkg/decision -run TestDecisionRecord -v`"),
            s3_row("E-V01-1", "I-V01.P1", "T",
                   "`go test ./pkg/decision -run TestDecisionRecord -v` + 动作级 **门禁未建**，由后续单补"),
        )
        failures, stats = run(doc)
        self.assertEqual(failures, [])
        self.assertEqual(stats, {"checked": 1, "skipped": 1})

    def test_repoguard_gate_is_allowed(self):
        doc = make_doc(
            s1_row("I-V01.P1", "新建", "contracts:`domain/intent.go`",
                   "E-V01-1；`go test ./internal/repoguard -run TestV2Evidence -v`"),
            s3_row("E-V01-1", "I-V01.P1", "R",
                   "`reports/v2/E-V01-1/x.md` + `go test ./internal/repoguard -run TestV2Evidence -v`"),
        )
        failures, _ = run(doc)
        self.assertEqual(failures, [])

    def test_cmd_assembly_package_is_allowed(self):
        doc = make_doc(
            s1_row("I-V01.P1", "改造", "core:`pkg/risk/gate_order.go`",
                   "E-V01-1；`go test ./pkg/risk -run TestPostprocessOrder -v`"),
            s3_row("E-V01-1", "I-V01.P1", "T",
                   "`go test ./cmd/analysis/wiring -run TestWiring -v`"),
        )
        failures, _ = run(doc)
        self.assertEqual(failures, [])

    def test_bound_range_expands_to_all_points(self):
        """`I-V44.P1~P4` 必须展开，不能只认 P1/丢掉 P2~P4。"""
        s1 = "".join(
            s1_row(f"I-V44.P{i}", "新建", f"data:`internal/part{i}/x.go`",
                   f"E-V44-1；`go test ./internal/part{i} -run TestE{i} -v`")
            for i in range(1, 5)
        )
        doc = make_doc(
            s1,
            s3_row("E-V44-1", "I-V44.P1~P4", "R",
                   "`go test ./internal/part4 -run TestE4 -v`"),
        )
        failures, _ = run(doc)
        self.assertEqual(failures, [])


class LandingDirsTest(unittest.TestCase):
    def test_braces_and_bare_packages(self):
        dirs = subject.landing_pkg_dirs("core:`pkg/event/{model,fill}.go` + `pkg/settlement`")
        self.assertIn("pkg/event", dirs)
        self.assertIn("pkg/settlement", dirs)

    def test_quoted_dirs_are_parsed(self):
        dirs = subject.landing_pkg_dirs("analytics:`internal/analysis`")
        self.assertEqual(dirs, {"internal/analysis"})


class TestNamesTest(unittest.TestCase):
    def test_regex_alternation_and_anchor(self):
        self.assertEqual(subject._test_names("'A\\|B$'"), {"A", "B"})
        self.assertEqual(subject._test_names("TestX$"), {"TestX"})


if __name__ == "__main__":
    unittest.main()
