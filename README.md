# forge-skills

A small collection of reusable skills for AI coding agents that support the Agent Skills format (`SKILL.md` with `name` and `description` frontmatter), such as [Claude Code](https://claude.com/claude-code) and [OpenCode](https://opencode.ai).

Most skills are a single self-contained `SKILL.md` file; `pr-review` also bundles a reference file under `references/`. You can install only the skills you need — no need to clone the whole repository.

## Available skills

| Skill | What it does |
| --- | --- |
| [`pr-address-feedback`](skills/pr-address-feedback/SKILL.md) | Evaluates unresolved inline review comments on a GitHub pull request, applies valid fixes, replies in each review thread in English, and resolves completed threads. |
| [`pr-review`](skills/pr-review/SKILL.md) | Reviews code changes in PRs, branches, commits, or uncommitted diffs to report concrete bugs and behavioral risks in English with fixed severity levels. Uses the same Markdown from `references/output-template.md` for findings in the final response and inline PR comments. |
| [`pr-writer`](skills/pr-writer/SKILL.md) | Creates or updates GitHub Pull Requests in English, following the repository's PR template, using only existing labels and only ticking verification items that were actually run. |
| [`review-openspec-change`](skills/review-openspec-change/SKILL.md) | Audits an OpenSpec change before implementation and reports only verified blockers with code evidence, or approves it with a single line. |

Raw file URL pattern:

```text
https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/<skill-name>/SKILL.md
```

## Where skills live

Pick the location for your agent and whether you want the skill available globally or only in one project.

| Agent | Scope | Folder |
| --- | --- | --- |
| OpenCode | Global | `~/.config/opencode/skills/<skill-name>/SKILL.md` |
| OpenCode | Project | `.opencode/skills/<skill-name>/SKILL.md` |
| Claude Code | Global | `~/.claude/skills/<skill-name>/SKILL.md` |
| Claude Code | Project | `.claude/skills/<skill-name>/SKILL.md` |

The folder name **must** match the skill `name` in the file (`pr-writer`, `review-openspec-change`, etc.).

## Install with the `skills` CLI (recommended)

If you use the [`skills`](https://github.com/vercel-labs/skills) CLI (Node.js 22.20+), you can install skills directly into your project without cloning this repository.

Preview the available skills:

```bash
npx skills add fsjorgeluis/forge-skills --list
```

Install one skill into the current project:

```bash
npx skills add fsjorgeluis/forge-skills --skill pr-writer -a claude-code
```

- Replace `pr-writer` with any skill from the table above (for example `pr-review` or `pr-address-feedback`).
- Replace `claude-code` with `opencode`, `codex`, `cursor`, or another supported agent; omit `-a` to choose interactively.
- Add `-g` for a global, user-wide install and `-y` to skip confirmation prompts.
- Use `--all` to install all skills for all agents.
- The CLI installs the skill's full folder, including bundled files such as `pr-review`'s `references/output-template.md`.
- Current `skills` CLI versions store project skills in the universal `.agents/skills/<skill-name>/` folder and copy or symlink them for the selected agent(s). The table below lists direct manual locations.

Run a skill without installing it:

```bash
npx skills use fsjorgeluis/forge-skills@pr-writer -a claude-code
```

Manage installed skills:

```bash
npx skills list
npx skills update
npx skills remove pr-writer
```

Project installs are tracked in `skills-lock.json` so you can restore or update them later.

## Install a single skill without the CLI

If you prefer not to use the `skills` CLI, download the `SKILL.md` file you need with `curl`. Skills that bundle extra files (currently `pr-review`) also need those files; see [Skills with bundled references](#skills-with-bundled-references).

### OpenCode (global)

```bash
curl --create-dirs -fsSL -o ~/.config/opencode/skills/pr-writer/SKILL.md \
  https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/pr-writer/SKILL.md
```

### OpenCode (project)

Run from your project root:

```bash
curl --create-dirs -fsSL -o .opencode/skills/pr-writer/SKILL.md \
  https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/pr-writer/SKILL.md
```

### Claude Code (global)

```bash
curl --create-dirs -fsSL -o ~/.claude/skills/pr-writer/SKILL.md \
  https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/pr-writer/SKILL.md
```

### Claude Code (project)

Run from your project root:

```bash
curl --create-dirs -fsSL -o .claude/skills/pr-writer/SKILL.md \
  https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/pr-writer/SKILL.md
```

To install another skill, replace `pr-writer` with its name (for example `pr-review` or `pr-address-feedback`) in both the destination path and the URL.

### Reusable one-liner

Set the skill name once and reuse the command:

```bash
SKILL=review-openspec-change
curl --create-dirs -fsSL -o "$HOME/.claude/skills/$SKILL/SKILL.md" \
  "https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/$SKILL/SKILL.md"
```

For OpenCode, replace `$HOME/.claude` with `$HOME/.config/opencode`.

### Skills with bundled references

`pr-review` also ships `references/output-template.md`. The `skills` CLI copies the whole folder automatically. If you install manually, download both files; for Claude Code (global):

```bash
mkdir -p ~/.claude/skills/pr-review/references
curl -fsSL -o ~/.claude/skills/pr-review/SKILL.md \
  https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/pr-review/SKILL.md
curl -fsSL -o ~/.claude/skills/pr-review/references/output-template.md \
  https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/pr-review/references/output-template.md
```

For OpenCode, replace `~/.claude` with `~/.config/opencode`.

### Windows (PowerShell)

```powershell
$skill = "pr-writer"
$dir = "$HOME\.claude\skills\$skill"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
Invoke-WebRequest "https://raw.githubusercontent.com/fsjorgeluis/forge-skills/main/skills/$skill/SKILL.md" -OutFile "$dir\SKILL.md"
```

For OpenCode, use `$HOME\.config\opencode\skills\$skill` instead.

### Manual install

1. Open the skill's `SKILL.md` in this repository (or open its raw URL).
2. Save it as `SKILL.md` inside `<skills-folder>/<skill-name>/`, using the location table above.
3. If the skill has bundled files under `references/`, save them inside `<skills-folder>/<skill-name>/references/` preserving the same relative paths.

## Verify the installation

The file should start with the skill's frontmatter:

```bash
head -n 5 ~/.claude/skills/pr-writer/SKILL.md
```

Expected:

```yaml
---
name: pr-writer
description: Creates or updates GitHub Pull Requests consistently in English, ...
---
```

For `pr-review`, also confirm the bundled template exists:

```bash
ls ~/.claude/skills/pr-review/references/output-template.md
```

Restart your agent session if it does not pick up the skill automatically.

## Update or remove a skill

- **Update:** run the same install command again; it overwrites the existing skill files. For manual installs, download bundled files again too.
- **Remove:** delete the skill folder (for example `~/.claude/skills/pr-writer/`) and restart your agent.

## Validate skills

Run the repository checks locally:

```bash
python3 scripts/validate_skills.py
python3 scripts/run_skill_evals.py --validate-only
python3 -m unittest discover -s tests -v
```

Functional evals against an agent are documented in [`evals/README.md`](evals/README.md).

## Contributing

Contributions are welcome. See [CONTRIBUTOR.md](CONTRIBUTOR.md) for the skill format, local testing steps, and the pull request checklist.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for the project history and notable changes.
