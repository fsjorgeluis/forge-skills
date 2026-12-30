import json
import shlex
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import run_skill_evals  # noqa: E402

PATCH = """diff --git a/src/value.txt b/src/value.txt
--- a/src/value.txt
+++ b/src/value.txt
@@ -1 +1 @@
-before
+after
"""


class RunSkillEvalsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        skill_dir = self.root / "skills" / "demo-skill"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text("---\nname: demo-skill\n---\n", encoding="utf-8")
        (skill_dir / "references").mkdir()
        (skill_dir / "references" / "guide.md").write_text("guide\n", encoding="utf-8")
        fixture = self.root / "evals" / "fixtures" / "demo"
        (fixture / "src").mkdir(parents=True)
        (fixture / "src" / "value.txt").write_text("before\n", encoding="utf-8")
        patch_path = self.root / "evals" / "fixtures" / "demo.patch"
        patch_path.write_text(PATCH, encoding="utf-8")
        (self.root / "evals" / "cases").mkdir(parents=True)
        self.case_data = {
            "id": "demo-case",
            "skill": "demo-skill",
            "prompt": "Run the demo.",
            "fixture": "evals/fixtures/demo",
            "patches": ["evals/fixtures/demo.patch"],
            "expect": {
                "output_contains": ["changed after", "Run the demo."],
                "files": [{"path": "result.txt", "contains": ["ok"]}],
            },
        }
        self.write_case(self.case_data)

    def tearDown(self):
        self.tmp.cleanup()

    def write_case(self, data):
        (self.root / "evals" / "cases" / f"{data['id']}.json").write_text(
            json.dumps(data), encoding="utf-8"
        )

    def make_agent(self, body: str) -> str:
        script = self.root / "fake_agent.py"
        script.write_text(body, encoding="utf-8")
        return f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {{prompt}}"

    def test_valid_case_passes_validation(self):
        cases = run_skill_evals.load_cases(self.root)
        self.assertEqual(run_skill_evals.validate_cases(cases, self.root), [])

    def test_validation_rejects_bad_regex_and_missing_fixture(self):
        self.case_data["id"] = "bad-case"
        self.case_data["fixture"] = "evals/fixtures/missing"
        self.case_data["expect"]["output_matches"] = ["("]
        self.write_case(self.case_data)
        cases = run_skill_evals.load_cases(self.root)
        errors = run_skill_evals.validate_cases(cases, self.root)
        joined = "\n".join(errors)
        self.assertIn("fixture directory does not exist", joined)
        self.assertIn("invalid regex", joined)

    def test_execute_case_prepares_workspace_and_passes(self):
        agent = self.make_agent(
            "import pathlib, subprocess, sys\n"
            "assert pathlib.Path('.opencode/skills/demo-skill/SKILL.md').is_file()\n"
            "assert pathlib.Path('.claude/skills/demo-skill/SKILL.md').is_file()\n"
            "assert pathlib.Path('.opencode/skills/demo-skill/references/guide.md').is_file()\n"
            "assert pathlib.Path('.claude/skills/demo-skill/references/guide.md').is_file()\n"
            "assert pathlib.Path('src/value.txt').read_text() == 'after\\n'\n"
            "status = subprocess.check_output(['git', 'status', '--short']).decode()\n"
            "assert '.opencode' not in status and '.claude' not in status, status\n"
            "pathlib.Path('result.txt').write_text('ok', encoding='utf-8')\n"
            "print('changed after ' + sys.argv[1])\n"
        )
        case = run_skill_evals.load_cases(self.root)[0]
        passed, failures, stdout, _ = run_skill_evals.execute_case(
            case, self.root, agent, 30, None
        )
        self.assertTrue(passed, failures)
        self.assertIn("changed after", stdout)

    def test_execute_case_reports_assertion_failures(self):
        agent = self.make_agent("print('nothing useful')\n")
        case = run_skill_evals.load_cases(self.root)[0]
        passed, failures, _, _ = run_skill_evals.execute_case(
            case, self.root, agent, 30, None
        )
        self.assertFalse(passed)
        self.assertTrue(any("does not contain" in failure for failure in failures))

    def test_build_command_replaces_placeholder_or_appends_prompt(self):
        self.assertEqual(
            run_skill_evals.build_command("agent --prompt {prompt}", "hello world"),
            ["agent", "--prompt", "hello world"],
        )
        self.assertEqual(
            run_skill_evals.build_command("agent run", "hello world"),
            ["agent", "run", "hello world"],
        )


if __name__ == "__main__":
    unittest.main()
