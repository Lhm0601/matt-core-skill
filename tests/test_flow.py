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

    def complete(self, stage_id, project=None):
        target = project or self.project
        path = target / ".matt-core" / STAGE_FILES[stage_id]
        original = path.read_text(encoding="utf-8")
        updated = original.replace("<!-- flow-status: pending -->", "<!-- flow-status: complete -->", 1)
        self.assertNotEqual(original, updated, f"missing pending marker in {path}")
        path.write_text(updated, encoding="utf-8")

    def assert_card_marker_invalid(self):
        status = self.run_cli("status", self.project)
        self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
        self.assertIn("进度 0/9", status.stdout)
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
        self.assertIn("进度 0/9", status.stdout)
        next_result = self.run_cli("next", self.project)
        self.assertEqual(next_result.returncode, 0)
        self.assertIn("第 0 段", next_result.stdout)
        self.assertIn("00-project-card.md", next_result.stdout)

    def test_light_flow_requires_only_four_stages(self):
        self.init_project(tier="light")
        for stage_id in (0, 5, 6, 7):
            self.complete(stage_id)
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
        for stage_id in range(9):
            self.complete(stage_id)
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
        self.complete(0)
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
        for stage_id in (0, 5, 6, 7):
            self.complete(stage_id)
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
        self.assertIn("matt-core-flow 1.0.0", result.stdout)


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

    def test_template_set_matches_nine_stages(self):
        template_dir = SKILL_DIR / "assets" / "templates"
        for filename in STAGE_FILES:
            self.assertTrue((template_dir / filename).is_file(), filename)


if __name__ == "__main__":
    unittest.main()
