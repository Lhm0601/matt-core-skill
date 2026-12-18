import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "matt-core"
SCRIPT = SKILL_DIR / "scripts" / "flow.py"
STAGE_FILES = [
    "00-project-card.md",
    "01-grilling.md",
    "02-glossary.md",
    "03-adr.md",
    "03r-references.md",
    "04-prototype.md",
    "05-spec.md",
    "06-tickets.md",
    "07-acceptance.md",
    "08-retro.md",
]


class FlowCliTests(unittest.TestCase):
    def setUp(self):
        self.tempdir_obj = tempfile.TemporaryDirectory(prefix="matt core 测试 ")
        self.tempdir = Path(self.tempdir_obj.name)
        self.project = self.tempdir / "项目 with spaces"

    def tearDown(self):
        self.tempdir_obj.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, args)],
            cwd=str(self.tempdir),
            text=True,
            capture_output=True,
            check=False,
        )

    def init_project(self, tier="full", project=None, name="示例项目"):
        target = project or self.project
        result = self.run_cli(
            "init", target, "--name", name, "--type", "app", "--tier", tier,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return target

    def complete(self, filename, project=None):
        target = project or self.project
        path = target / ".matt-core" / filename
        original = path.read_text(encoding="utf-8")
        updated = original.replace("<!-- flow-status: pending -->", "<!-- flow-status: complete -->", 1)
        self.assertNotEqual(original, updated, f"missing pending marker in {path}")
        path.write_text(updated, encoding="utf-8")

    def record_confirmation(self, decision="发布账号为机构号", source="用户原话：这个发机构号", status="已确认", project=None):
        target = project or self.project
        flow = target / ".matt-core"
        ledger = flow / "00-confirmed.md"
        rows = [
            line for line in ledger.read_text(encoding="utf-8").splitlines()
            if line.strip().startswith("|")
        ]
        number = max(
            [int(re.match(r"\|\s*(\d+)", line).group(1)) for line in rows if re.match(r"\|\s*(\d+)", line)],
            default=0,
        ) + 1
        with ledger.open("a", encoding="utf-8") as handle:
            handle.write(f"| {number} | {decision} | {source} | 2026-12-19 | {status} |\n")
        if status == "已确认":
            card = flow / "00-project-card.md"
            card.write_text(
                card.read_text(encoding="utf-8")
                + f"- [已确认] {decision}（台账 #{number}）\n",
                encoding="utf-8",
            )
        return number

    def write_references(self, count=5, project=None, complete=False):
        target = project or self.project
        path = target / ".matt-core" / "03r-references.md"
        rows = "\n".join(
            f"| {index} | repo-{index}/demo | G | 1k | 2026-12-01 | MIT | 高 | 取 |"
            for index in range(1, count + 1)
        )
        marker = "complete" if complete else "pending"
        path.write_text(
            "# 参考与基准 · 示例项目\n"
            f"<!-- flow-status: {marker} -->\n\n"
            "## 2. 候选（≥5）\n"
            "| # | 仓库/作品 | 路 | 星数 | 最近更新 | 许可 | 相关度 | 取/舍 |\n"
            "|---|---|---|---|---|---|---|---|\n"
            f"{rows}\n\n"
            "## 3. 选定与借用点\n- repo-1 → 借方法；落到 05-spec.md（MIT）\n\n"
            "## 4. 达标线与停止条件\n- 参照物：demo\n\n"
            "## 6. 许可与排除\n- 采用许可：MIT\n",
            encoding="utf-8",
        )

    def fill_goal(self, project=None):
        card = (project or self.project) / ".matt-core" / "00-project-card.md"
        text = card.read_text(encoding="utf-8")
        text = (
            text.replace("- 目标：", "- 目标：把模糊需求收成可验收的交付")
            .replace("- 问题：", "- 问题：AI 常把工具当目标，范围会漂移")
            .replace("- 已确认 · 日期：", "- 已确认 · 日期：2026-12-19")
        )
        card.write_text(text, encoding="utf-8")

    def assert_card_marker_invalid(self):
        status = self.run_cli("status", self.project)
        self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
        self.assertIn("进度 0/10", status.stdout)
        self.assertIn("状态异常", status.stdout)
        next_result = self.run_cli("next", self.project)
        self.assertIn("第 0 段", next_result.stdout)
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 1)
        self.assertIn("flow-status 哨兵无效", checked.stdout)

    def test_full_init_status_and_next(self):
        self.init_project()
        flow = self.project / ".matt-core"
        for filename in STAGE_FILES:
            path = flow / filename
            self.assertTrue(path.is_file(), filename)
            text = path.read_text(encoding="utf-8")
            self.assertIn("<!-- flow-status: pending -->", text)
            self.assertNotIn("{{PROJECT_NAME}}", text)
            self.assertNotIn("{{DATE}}", text)
        state = json.loads((flow / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["name"], "示例项目")
        self.assertEqual(state["type"], "app")
        self.assertEqual(state["tier"], "full")
        self.assertNotIn("done", state)

        status = self.run_cli("status", self.project)
        self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
        self.assertIn("进度 0/10", status.stdout)
        next_result = self.run_cli("next", self.project)
        self.assertEqual(next_result.returncode, 0)
        self.assertIn("第 0 段", next_result.stdout)
        self.assertIn("00-project-card.md", next_result.stdout)

    def test_light_flow_requires_only_four_stages(self):
        self.init_project(tier="light")
        self.record_confirmation()
        self.fill_goal()
        for filename in ("00-project-card.md", "05-spec.md", "06-tickets.md", "07-acceptance.md"):
            self.complete(filename)
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertIn("确定性问题：0 个", checked.stdout)
        self.assertIn("提示：", checked.stdout)

        status = self.run_cli("status", self.project)
        self.assertIn("必修阶段全部完成（4/4）", status.stdout)
        next_result = self.run_cli("next", self.project)
        self.assertEqual(next_result.returncode, 0)
        self.assertIn("必修阶段全部完成", next_result.stdout)

    def test_full_completion_passes_check(self):
        self.init_project()
        self.record_confirmation()
        self.write_references()
        self.fill_goal()
        for filename in STAGE_FILES:
            self.complete(filename)
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertNotIn("提示：", checked.stdout)
        next_result = self.run_cli("next", self.project)
        self.assertIn("必修阶段全部完成", next_result.stdout)

    def test_init_never_overwrites_existing_flow(self):
        self.init_project()
        card = self.project / ".matt-core" / "00-project-card.md"
        card.write_text(card.read_text(encoding="utf-8") + "\n保留这段修改\n", encoding="utf-8")
        before = card.read_text(encoding="utf-8")
        duplicate = self.run_cli(
            "init", self.project, "--name", "覆盖尝试", "--type", "app", "--tier", "full",
        )
        self.assertEqual(duplicate.returncode, 2)
        self.assertEqual(card.read_text(encoding="utf-8"), before)

        other = self.tempdir / "preexisting"
        (other / ".matt-core").mkdir(parents=True)
        result = self.run_cli(
            "init", other, "--name", "已有目录", "--type", "app", "--tier", "full",
        )
        self.assertEqual(result.returncode, 2)
        self.assertFalse((other / ".matt-core" / "state.json").exists())

    def test_missing_required_spec_fails(self):
        self.init_project()
        (self.project / ".matt-core" / "05-spec.md").unlink()
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 1)
        self.assertIn("05-spec.md 缺失", checked.stdout)

    def test_unknown_placeholder_fails(self):
        self.init_project()
        card = self.project / ".matt-core" / "00-project-card.md"
        card.write_text(card.read_text(encoding="utf-8") + "\n{{UNRESOLVED}}\n", encoding="utf-8")
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 1)
        self.assertIn("占位符", checked.stdout)

    def test_code_block_complete_cannot_bypass_gate(self):
        self.init_project()
        card = self.project / ".matt-core" / "00-project-card.md"
        card.write_text(
            card.read_text(encoding="utf-8")
            + "\n```html\n<!-- flow-status: complete -->\n```\n",
            encoding="utf-8",
        )
        self.assert_card_marker_invalid()

    def test_duplicate_complete_markers_fail(self):
        self.init_project()
        self.complete("00-project-card.md")
        card = self.project / ".matt-core" / "00-project-card.md"
        card.write_text(
            card.read_text(encoding="utf-8") + "\n<!-- flow-status: complete -->\n",
            encoding="utf-8",
        )
        self.assert_card_marker_invalid()

    def test_misplaced_complete_marker_does_not_count(self):
        self.init_project()
        card = self.project / ".matt-core" / "00-project-card.md"
        text = card.read_text(encoding="utf-8").replace(
            "<!-- flow-status: pending -->\n", "", 1,
        )
        card.write_text(text + "\n<!-- flow-status: complete -->\n", encoding="utf-8")
        self.assert_card_marker_invalid()

    def test_invalid_custom_template_fails_before_creating_flow(self):
        custom = self.tempdir / "custom-templates"
        custom.mkdir()
        (custom / "00-project-card.md").write_text(
            "# 自定义\n<!-- flow-status: pending -->\n<!-- flow-status: complete -->\n",
            encoding="utf-8",
        )
        result = self.run_cli(
            "init", self.project, "--name", "非法模板", "--type", "app", "--tier", "full",
            "--template-dir", custom,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("状态哨兵无效", result.stdout)
        self.assertFalse((self.project / ".matt-core").exists())

    def test_strict_turns_optional_warnings_into_failure(self):
        self.init_project(tier="light")
        self.record_confirmation()
        self.fill_goal()
        for filename in ("00-project-card.md", "05-spec.md", "06-tickets.md", "07-acceptance.md"):
            self.complete(filename)
        normal = self.run_cli("check", self.project)
        strict = self.run_cli("check", self.project, "--strict")
        self.assertEqual(normal.returncode, 0, normal.stdout + normal.stderr)
        self.assertEqual(strict.returncode, 1)
        self.assertIn("--strict", strict.stdout)

    def test_invalid_state_is_rejected(self):
        self.init_project()
        state_path = self.project / ".matt-core" / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["tier"] = "unexpected"
        state_path.write_text(json.dumps(state), encoding="utf-8")
        status = self.run_cli("status", self.project)
        self.assertEqual(status.returncode, 2)
        self.assertIn("tier", status.stdout)

    def test_missing_custom_template_directory_is_rejected(self):
        result = self.run_cli(
            "init", self.project, "--name", "自定义模板", "--type", "app", "--tier", "full",
            "--template-dir", self.tempdir / "does-not-exist",
        )
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.project / ".matt-core").exists())

    def test_version(self):
        result = self.run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertIn("matt-core-flow 2.2.0", result.stdout)

    def test_goal_restatement_blocks_completing_project_card(self):
        self.init_project()
        self.record_confirmation()
        self.complete("00-project-card.md")
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 1)
        self.assertIn("目标复述", checked.stdout)

    def test_goal_restatement_without_confirmation_date_fails(self):
        self.init_project()
        self.record_confirmation()
        self.fill_goal()
        card = self.project / ".matt-core" / "00-project-card.md"
        card.write_text(
            card.read_text(encoding="utf-8").replace(
                "- 已确认 · 日期：2026-12-19", "- 已确认 · 日期：",
            ),
            encoding="utf-8",
        )
        self.complete("00-project-card.md")
        checked = self.run_cli("check", self.project)
        self.assertIn("缺少确认日期", checked.stdout)

    def test_goal_restatement_filled_clears_gate(self):
        self.init_project()
        self.record_confirmation()
        self.fill_goal()
        self.complete("00-project-card.md")
        checked = self.run_cli("check", self.project)
        self.assertNotIn("目标复述", checked.stdout)

    def test_next_points_to_3r_after_adr(self):
        self.init_project()
        for filename in ("00-project-card.md", "01-grilling.md", "02-glossary.md", "03-adr.md"):
            self.complete(filename)
        next_result = self.run_cli("next", self.project)
        self.assertIn("第 3R 段", next_result.stdout)
        self.assertIn("03r-references.md", next_result.stdout)

    def test_3r_requires_five_named_candidates(self):
        self.init_project()
        self.write_references(count=4, complete=True)
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 1)
        self.assertIn("候选不足 5", checked.stdout)

    def test_3r_requires_done_line(self):
        self.init_project()
        self.write_references(complete=True)
        path = self.project / ".matt-core" / "03r-references.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("## 4. 达标线与停止条件", "## 4. 其他"),
            encoding="utf-8",
        )
        checked = self.run_cli("check", self.project)
        self.assertIn("达标线", checked.stdout)

    def test_init_creates_confirmation_ledger_with_schema3(self):
        self.init_project()
        flow = self.project / ".matt-core"
        ledger = flow / "00-confirmed.md"
        self.assertTrue(ledger.is_file())
        self.assertIn("待确认", ledger.read_text(encoding="utf-8"))
        state = json.loads((flow / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["schema"], 3)

    def test_untagged_key_decision_fails(self):
        self.init_project()
        card = self.project / ".matt-core" / "00-project-card.md"
        card.write_text(
            card.read_text(encoding="utf-8") + "- 没标状态的决策\n",
            encoding="utf-8",
        )
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 1)
        self.assertIn("关键决定未标状态", checked.stdout)

    def test_confirmed_decision_without_ledger_row_fails(self):
        self.init_project()
        self.record_confirmation(decision="发布账号为机构号")
        card = self.project / ".matt-core" / "00-project-card.md"
        card.write_text(
            card.read_text(encoding="utf-8")
            + "- [已确认] 另一条没有台账的决定\n",
            encoding="utf-8",
        )
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 1)
        self.assertIn("台账没有对应确认记录", checked.stdout)

    def test_spec_complete_with_pending_decision_fails(self):
        self.init_project()
        self.record_confirmation()
        card = self.project / ".matt-core" / "00-project-card.md"
        card.write_text(
            card.read_text(encoding="utf-8") + "- [待确认] 做几条片\n",
            encoding="utf-8",
        )
        self.complete("00-project-card.md")
        self.complete("05-spec.md")
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 1)
        self.assertIn("仍有待确认项", checked.stdout)

    def test_schema2_project_skips_ledger_checks(self):
        self.init_project()
        self.record_confirmation()
        self.write_references()
        for filename in STAGE_FILES:
            self.complete(filename)
        state_path = self.project / ".matt-core" / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["schema"] = 2
        state_path.write_text(json.dumps(state), encoding="utf-8")
        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertNotIn("确认台账", checked.stdout)

    def test_schema1_project_keeps_nine_stage_behavior(self):
        self.init_project()
        self.write_references()
        for filename in STAGE_FILES:
            self.complete(filename)
        state_path = self.project / ".matt-core" / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["schema"] = 1
        state_path.write_text(json.dumps(state), encoding="utf-8")
        (self.project / ".matt-core" / "03r-references.md").unlink()

        checked = self.run_cli("check", self.project)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        status = self.run_cli("status", self.project)
        self.assertIn("必修阶段全部完成（9/9）", status.stdout)
        self.assertNotIn("03r-references.md", status.stdout)


class SkillFormatTests(unittest.TestCase):
    def test_frontmatter_and_local_links(self):
        skill = SKILL_DIR / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        frontmatter = text.split("---", 2)[1]
        name = re.search(r"^name:\s*([^\n]+)$", frontmatter, re.M)
        description = re.search(r"^description:\s*(.+)$", frontmatter, re.M)
        self.assertIsNotNone(name)
        self.assertEqual(name.group(1).strip(), "matt-core")
        self.assertIsNotNone(description)
        self.assertGreater(len(description.group(1).strip()), 20)

        for markdown in [skill, *(SKILL_DIR / "references").glob("*.md")]:
            body = markdown.read_text(encoding="utf-8")
            for target in re.findall(r"\]\(([^)]+)\)", body):
                if "://" in target or target.startswith("#"):
                    continue
                self.assertTrue((markdown.parent / target).exists(), f"broken link: {markdown}: {target}")

    def test_template_set_matches_ten_stages(self):
        template_dir = SKILL_DIR / "assets" / "templates"
        for filename in STAGE_FILES:
            self.assertTrue((template_dir / filename).is_file(), filename)


if __name__ == "__main__":
    unittest.main()
