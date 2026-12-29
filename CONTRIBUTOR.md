# Contributing to forge-skills

Thanks for your interest in improving `forge-skills`. This guide explains how to propose, add, test, and document skills so they stay easy to install individually.

## Ways to contribute

- **Add a new skill** that solves a recurring workflow problem for coding agents.
- **Improve an existing skill** or fix unclear instructions.
- **Improve the documentation** or installation instructions.

## Ground rules

- Keep each skill self-contained in `skills/<skill-name>/SKILL.md` so users can install it by downloading a single file.
- Write skills, documentation, commit messages, and pull request text in English.
- Keep pull requests focused. Prefer one skill per pull request.
- Update the skills table in `README.md` and add an entry under `## [Unreleased]` in `CHANGELOG.md` when adding or changing a skill's behavior.
- Do not include secrets, private URLs, or machine-specific paths.

## Skill format

Every skill lives at `skills/<skill-name>/SKILL.md` and starts with YAML frontmatter:

```markdown
---
name: my-skill
description: One clear sentence explaining what the skill does and when an agent should use it.
---

# My Skill

...
```

Requirements:

- `name` must be lowercase, use hyphens for word separation, and exactly match the folder name.
- `description` must state both what the skill does and when it should be triggered.
- The body should define a clear goal, workflow or decision rules, expected output format, and scope boundaries to avoid unnecessary work or looping.
- The skill must work without extra files or external dependencies.

## Test locally

1. Copy the skill into the skills directory of the agent you use. For Claude Code (global):

   ```bash
   mkdir -p ~/.claude/skills/my-skill
   cp skills/my-skill/SKILL.md ~/.claude/skills/my-skill/SKILL.md
   ```

   For OpenCode (global), use `~/.config/opencode/skills/my-skill/SKILL.md`. Project-local locations are listed in `README.md`.

2. Validate the frontmatter and folder name:

   ```bash
   python3 - <<'PY'
   import pathlib, re

   skill = pathlib.Path("skills/my-skill/SKILL.md")
   text = skill.read_text()
   match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
   assert match, "missing YAML frontmatter"
   frontmatter = match.group(1)
   name = skill.parent.name
   assert re.search(rf"^name:\s*{re.escape(name)}\s*$", frontmatter, re.M), "name must match folder"
   assert re.search(r"^description:\s*\S+", frontmatter, re.M), "description is required"
   print(f"OK: {skill} frontmatter is valid")
   PY
   ```

3. Restart or reload your agent session.
4. Run at least one realistic prompt that should trigger the skill and verify that it follows the expected workflow, output format, and scope boundaries.

## Pull request checklist

- [ ] The skill is at `skills/<skill-name>/SKILL.md` and its `name` matches the folder.
- [ ] The skill is self-contained and works via single-file installation.
- [ ] Local frontmatter validation and a realistic skill run were performed.
- [ ] `README.md` and `CHANGELOG.md` are updated when needed.
- [ ] The PR description explains what changed, why, and which checks were actually run.

When opening a pull request, use the repository's PR template if one exists. If not, include `Summary`, `Design notes`, `How to test`, and `Verification` sections.

By contributing, you agree that your contributions are licensed under the repository's [LICENSE](LICENSE).
