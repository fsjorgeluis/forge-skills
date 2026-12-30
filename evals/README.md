# Skill evals

Functional eval cases for skills in this repository. Each case defines an isolated Git workspace, optional fixture patch, prompt, and deterministic assertions over the agent output and resulting files.

These evals invoke a real agent, so they are run on demand (not in the default pull request workflow) to avoid model cost and nondeterminism in CI. The default workflow validates that case files, fixtures, patches, and regexes are well-formed.

## List and validate cases

```bash
python3 scripts/run_skill_evals.py --list
python3 scripts/run_skill_evals.py --validate-only
```

## Run cases

The default agent command is:

```bash
opencode run --agent build --auto {prompt}
```

Pass a different agent command with `--agent-command` or `SKILL_EVAL_AGENT_CMD`. `{prompt}` is replaced with the case prompt; if omitted, the prompt is appended as the final argument. Examples:

```bash
# Run everything with OpenCode (default command)
python3 scripts/run_skill_evals.py

# Run cases for one skill
python3 scripts/run_skill_evals.py --skill pr-review

# Run one case with Claude Code and save outputs
python3 scripts/run_skill_evals.py \
  --case pr-review-buggy-diff \
  --agent-command 'claude -p {prompt}' \
  --output-dir /tmp/skill-eval-output
```

Each run creates a temporary workspace, initializes a baseline Git commit, applies fixture patches, installs the skill folder (including bundled files such as `references/`) under `.opencode/skills/<name>/` and `.claude/skills/<name>/`, and prepends the fixture's `bin/` directory to `PATH` so mocked tools such as `gh` are used.

## Assertion keys

Case files live in `evals/cases/<case-id>.json`:

- `output_contains`, `output_not_contains`: literal substring checks on agent stdout.
- `output_matches`: regular expression checks on agent stdout.
- `files`: list of `{ "path", "contains", "not_contains", "matches" }` checks against workspace files.
- `mock_log_contains`, `mock_log_not_contains`: substring checks against `mock-gh.log` written by fixture mocks.

Run the harness unit tests with:

```bash
python3 -m unittest discover -s tests -v
```
