# Contributing to forge-skills

Thanks for your interest in improving `forge-skills`. This guide explains how to propose, add, test, and document skills so they stay easy to install individually.

## Ways to contribute

- **Add a new skill** that solves a recurring workflow problem for coding agents.
- **Improve an existing skill** or fix unclear instructions.
- **Improve the documentation** or installation instructions.

## Ground rules

- Keep each skill self-contained in `skills/<skill-name>/` so users can install it with the `skills` CLI or by copying the folder. Prefer a single `SKILL.md`; put optional bundled resources under `references/`, `scripts/`, or `assets/`.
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
- `description` must state both what the skill does and when it should be triggered, using a clear trigger phrase such as `Use when ...`.
- The body should define a clear goal, workflow or decision rules, expected output format, and scope boundaries to avoid unnecessary work or looping.
- The skill must work with its own folder only (no external dependencies). Bundled files are allowed under `references/`, `scripts/`, or `assets/`, and every path mentioned in `SKILL.md` must exist inside the skill folder.

## Validate locally

Run the repository validator, unit tests, and eval definition checks:

```bash
python3 scripts/validate_skills.py
python3 scripts/run_skill_evals.py --validate-only
python3 -m unittest discover -s tests -v
```

The validator checks folder/name matching, description trigger phrases, bundled files and the paths that reference them, placeholders, local links, code fences, machine paths, secrets, and README/CHANGELOG references.

## Test locally

1. Copy the skill into the skills directory of the agent you use. For Claude Code (global):

   ```bash
   mkdir -p ~/.claude/skills/my-skill
   cp -R skills/my-skill/. ~/.claude/skills/my-skill/
   ```

   For OpenCode (global), use `~/.config/opencode/skills/my-skill/`. Project-local locations are listed in `README.md`.

2. Restart or reload your agent session.
3. Run at least one realistic prompt that should trigger the skill and verify that it follows the expected workflow, output format, and scope boundaries. When adding a skill or changing its behavior, add or update a functional eval case under `evals/cases/` and run it:

   ```bash
   python3 scripts/run_skill_evals.py --skill my-skill
   ```

   See [`evals/README.md`](evals/README.md) for fixtures, mocked tools, and agent command configuration.

## Pull request checklist

- [ ] The skill is at `skills/<skill-name>/SKILL.md` and its `name` matches the folder.
- [ ] The skill folder is self-contained, any bundled files are under `references/`, `scripts/`, or `assets/`, and every referenced path exists.
- [ ] If the skill bundles files, the README documents how to install them manually.
- [ ] `python3 scripts/validate_skills.py` and the unit tests pass.
- [ ] Local validation and a realistic skill run (or eval case) were performed.
- [ ] `README.md` and `CHANGELOG.md` are updated when needed.
- [ ] The PR description explains what changed, why, and which checks were actually run.

When opening a pull request, use the repository's PR template if one exists. If not, include `Summary`, `Design notes`, `How to test`, and `Verification` sections.

By contributing, you agree that your contributions are licensed under the repository's [LICENSE](LICENSE).
