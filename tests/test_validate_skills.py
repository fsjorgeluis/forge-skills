import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import validate_skills  # noqa: E402

VALID_SKILL = """---
name: demo-skill
description: Demonstrates a repository workflow. Use when asked to run the demo workflow.
---

# Demo Skill

Follow these steps to complete the demo workflow.
"""


class ValidateSkillsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.skill_dir = self.root / "skills" / "demo-skill"
        self.skill_dir.mkdir(parents=True)
        (self.root / "README.md").write_text(
            "| [`demo-skill`](skills/demo-skill/SKILL.md) | Demo |\n", encoding="utf-8"
        )
        (self.root / "CHANGELOG.md").write_text(
            "## [Unreleased]\n\n### Added\n\n- `demo-skill` skill.\n", encoding="utf-8"
        )
        self.write_skill(VALID_SKILL)

    def tearDown(self):
        self.tmp.cleanup()

    def write_skill(self, text):
        (self.skill_dir / "SKILL.md").write_text(text, encoding="utf-8")

    def errors(self):
        errors, warnings, count = validate_skills.validate_repository(self.root)
        self.assertEqual(count, 1)
        return errors

    def test_valid_repository_passes(self):
        self.assertEqual(self.errors(), [])

    def test_missing_frontmatter_fails(self):
        self.write_skill("# Demo\n\nNo frontmatter.\n")
        self.assertTrue(any("missing YAML frontmatter" in error for error in self.errors()))

    def test_name_must_match_folder(self):
        self.write_skill(VALID_SKILL.replace("name: demo-skill", "name: other-name"))
        self.assertTrue(any("must match folder name" in error for error in self.errors()))

    def test_description_requires_trigger(self):
        self.write_skill(
            VALID_SKILL.replace(
                "Demonstrates a repository workflow. Use when asked to run the demo workflow.",
                "Demonstrates a repository workflow.",
            )
        )
        self.assertTrue(any("must state when to trigger" in error for error in self.errors()))

    def test_extra_files_are_rejected(self):
        (self.skill_dir / "references").mkdir()
        (self.skill_dir / "references" / "guide.md").write_text("guide\n", encoding="utf-8")
        self.assertTrue(any("extra files are not allowed" in error for error in self.errors()))

    def test_placeholders_and_external_references_are_rejected(self):
        body = (
            VALID_SKILL
            + "\nTODO: finish this.\nSee references/guide.md and [guide](guide.md).\n"
        )
        self.write_skill(body)
        errors = self.errors()
        self.assertTrue(any("placeholder" in error for error in errors))
        self.assertTrue(any("references/" in error for error in errors))
        self.assertTrue(any("relative Markdown link" in error for error in errors))

    def test_unbalanced_code_fence_is_rejected(self):
        self.write_skill(VALID_SKILL + "\n```bash\necho hi\n")
        self.assertTrue(any("unbalanced fenced code block" in error for error in self.errors()))

    def test_missing_docs_mentions_are_rejected(self):
        (self.root / "README.md").write_text("No skills table here.\n", encoding="utf-8")
        (self.root / "CHANGELOG.md").write_text("No entries here.\n", encoding="utf-8")
        errors = self.errors()
        self.assertTrue(any("README.md must link" in error for error in errors))
        self.assertTrue(any("CHANGELOG.md must mention" in error for error in errors))

    def test_unsupported_frontmatter_key_is_rejected(self):
        self.write_skill(VALID_SKILL.replace("---\n\n# Demo", "extra: value\n---\n\n# Demo"))
        self.assertTrue(any("unsupported frontmatter key" in error for error in self.errors()))


if __name__ == "__main__":
    unittest.main()
