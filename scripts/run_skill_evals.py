#!/usr/bin/env python3
"""Run functional eval cases for skills against a configurable agent command.

Each case creates an isolated Git fixture workspace, installs the skill's
folder (including bundled files such as references/), runs the agent command,
and checks deterministic assertions on the agent output and workspace files.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DEFAULT_AGENT_COMMAND = "opencode run --agent build --auto {prompt}"


@dataclass
class EvalCase:
    id: str
    skill: str
    prompt: str
    description: str
    fixture: str | None
    patches: list[str]
    expect: dict[str, Any]
    source: Path


def load_cases(root: Path) -> list[EvalCase]:
    cases_dir = root / "evals" / "cases"
    cases: list[EvalCase] = []
    if not cases_dir.is_dir():
        raise ValueError(f"{cases_dir}: eval cases directory is missing")
    for path in sorted(cases_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"{path}: case must be a JSON object")
        missing = [key for key in ("id", "skill", "prompt", "expect") if key not in raw]
        if missing:
            raise ValueError(f"{path}: missing required field(s): {', '.join(missing)}")
        patches = raw.get("patches", [])
        if not isinstance(patches, list) or not all(isinstance(p, str) for p in patches):
            raise ValueError(f"{path}: 'patches' must be a list of strings")
        fixture = raw.get("fixture")
        if fixture is not None and not isinstance(fixture, str):
            raise ValueError(f"{path}: 'fixture' must be a string")
        cases.append(
            EvalCase(
                id=str(raw["id"]),
                skill=str(raw["skill"]),
                prompt=str(raw["prompt"]),
                description=str(raw.get("description", "")),
                fixture=fixture,
                patches=patches,
                expect=raw["expect"],
                source=path,
            )
        )
    return cases


def validate_case(case: EvalCase, root: Path) -> list[str]:
    errors: list[str] = []
    label = f"{case.source.relative_to(root)}"

    if not ID_RE.match(case.id):
        errors.append(f"{label}: case id '{case.id}' must be lowercase hyphenated")
    elif case.source.stem != case.id:
        errors.append(f"{label}: file name must match case id '{case.id}.json'")
    if not (root / "skills" / case.skill / "SKILL.md").is_file():
        errors.append(f"{label}: skill '{case.skill}' does not exist")
    if not case.prompt.strip():
        errors.append(f"{label}: prompt must not be empty")
    if case.fixture is not None:
        fixture_path = root / case.fixture
        if not fixture_path.is_dir():
            errors.append(f"{label}: fixture directory does not exist: {case.fixture}")
    for patch in case.patches:
        if not (root / patch).is_file():
            errors.append(f"{label}: patch file does not exist: {patch}")

    expect = case.expect
    if not isinstance(expect, dict) or not expect:
        errors.append(f"{label}: 'expect' must be a non-empty object")
        return errors
    allowed_keys = {
        "output_contains",
        "output_not_contains",
        "output_matches",
        "files",
        "mock_log_contains",
        "mock_log_not_contains",
    }
    unknown = sorted(set(expect) - allowed_keys)
    if unknown:
        errors.append(f"{label}: unknown assertion key(s): {', '.join(unknown)}")
    for key in ("output_contains", "output_not_contains", "output_matches",
                "mock_log_contains", "mock_log_not_contains"):
        value = expect.get(key, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            errors.append(f"{label}: '{key}' must be a list of strings")
            continue
        if key.endswith("_matches"):
            for pattern in value:
                try:
                    re.compile(pattern)
                except re.error as exc:
                    errors.append(f"{label}: invalid regex in '{key}': {pattern!r} ({exc})")
    files = expect.get("files", [])
    if not isinstance(files, list):
        errors.append(f"{label}: 'files' must be a list of objects")
    else:
        for index, spec in enumerate(files):
            if not isinstance(spec, dict) or not isinstance(spec.get("path"), str):
                errors.append(f"{label}: files[{index}] must be an object with a string 'path'")
                continue
            for key in ("contains", "not_contains", "matches"):
                value = spec.get(key, [])
                if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                    errors.append(f"{label}: files[{index}].{key} must be a list of strings")
                    continue
                if key == "matches":
                    for pattern in value:
                        try:
                            re.compile(pattern)
                        except re.error as exc:
                            errors.append(
                                f"{label}: invalid regex in files[{index}].matches: "
                                f"{pattern!r} ({exc})"
                            )
    if not any(
        expect.get(key)
        for key in ("output_contains", "output_not_contains", "output_matches",
                    "files", "mock_log_contains", "mock_log_not_contains")
    ):
        errors.append(f"{label}: at least one assertion is required")
    return errors


def validate_cases(cases: list[EvalCase], root: Path) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for case in cases:
        if case.id in seen:
            errors.append(f"{case.source.relative_to(root)}: duplicate case id '{case.id}'")
        seen.add(case.id)
        errors.extend(validate_case(case, root))
    if not cases:
        errors.append(f"{root / 'evals' / 'cases'}: no eval cases found")
    return errors


def run_git(workspace: Path, args: list[str]) -> None:
    subprocess.run(
        ["git", *args],
        cwd=workspace,
        check=True,
        text=True,
        capture_output=True,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )


def prepare_workspace(case: EvalCase, root: Path, workspace: Path) -> None:
    workspace.mkdir(parents=True, exist_ok=True)
    if case.fixture:
        shutil.copytree(root / case.fixture, workspace, dirs_exist_ok=True)

    run_git(workspace, ["init", "-q"])
    run_git(workspace, ["config", "user.name", "Skill Eval"])
    run_git(workspace, ["config", "user.email", "skill-eval@example.invalid"])
    run_git(workspace, ["config", "commit.gpgsign", "false"])
    run_git(workspace, ["add", "-A"])
    run_git(workspace, ["commit", "-q", "--allow-empty", "-m", "fixture baseline"])

    for patch in case.patches:
        run_git(workspace, ["apply", "--whitespace=nowarn", str(root / patch)])

    skill_source = root / "skills" / case.skill
    for relative in (
        Path(".opencode") / "skills" / case.skill,
        Path(".claude") / "skills" / case.skill,
    ):
        destination = workspace / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(skill_source, destination, dirs_exist_ok=True)

    exclude_file = workspace / ".git" / "info" / "exclude"
    exclude_file.parent.mkdir(parents=True, exist_ok=True)
    existing = exclude_file.read_text(encoding="utf-8") if exclude_file.exists() else ""
    additions = [line for line in (".opencode/skills/", ".claude/skills/") if line not in existing]
    if additions:
        exclude_file.write_text(existing + "\n".join(additions) + "\n", encoding="utf-8")

    bin_dir = workspace / "bin"
    if bin_dir.is_dir():
        for script in bin_dir.iterdir():
            if script.is_file():
                script.chmod(script.stat().st_mode | 0o111)


def check_text_assertions(
    label: str,
    text: str,
    contains: list[str],
    not_contains: list[str],
    matches: list[str],
) -> list[str]:
    failures: list[str] = []
    for expected in contains:
        if expected not in text:
            failures.append(f"{label} does not contain: {expected!r}")
    for forbidden in not_contains:
        if forbidden in text:
            failures.append(f"{label} contains forbidden text: {forbidden!r}")
    for pattern in matches:
        if not re.search(pattern, text):
            failures.append(f"{label} does not match regex: {pattern!r}")
    return failures


def check_expectations(case: EvalCase, workspace: Path, stdout: str) -> list[str]:
    expect = case.expect
    failures = check_text_assertions(
        "stdout",
        stdout,
        expect.get("output_contains", []),
        expect.get("output_not_contains", []),
        expect.get("output_matches", []),
    )

    for spec in expect.get("files", []):
        relative = spec["path"]
        path = workspace / relative
        if not path.is_file():
            failures.append(f"expected file is missing: {relative}")
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        failures.extend(
            check_text_assertions(
                f"file {relative}",
                content,
                spec.get("contains", []),
                spec.get("not_contains", []),
                spec.get("matches", []),
            )
        )

    mock_log = workspace / "mock-gh.log"
    if expect.get("mock_log_contains") or expect.get("mock_log_not_contains"):
        log_text = mock_log.read_text(encoding="utf-8", errors="replace") if mock_log.exists() else ""
        failures.extend(
            check_text_assertions(
                "mock gh log",
                log_text,
                expect.get("mock_log_contains", []),
                expect.get("mock_log_not_contains", []),
                [],
            )
        )
    return failures


def build_command(agent_command: str, prompt: str) -> list[str]:
    parts = shlex.split(agent_command)
    if not parts:
        raise ValueError("agent command must not be empty")
    if any("{prompt}" in part for part in parts):
        return [part.replace("{prompt}", prompt) for part in parts]
    return [*parts, prompt]


def execute_case(
    case: EvalCase,
    root: Path,
    agent_command: str,
    timeout: float,
    output_dir: Path | None,
) -> tuple[bool, list[str], str, str]:
    with tempfile.TemporaryDirectory(prefix=f"skill-eval-{case.id}-") as tmp:
        workspace = Path(tmp) / "workspace"
        prepare_workspace(case, root, workspace)

        env = os.environ.copy()
        bin_dir = workspace / "bin"
        if bin_dir.is_dir():
            env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"

        command = build_command(agent_command, case.prompt)
        try:
            completed = subprocess.run(
                command,
                cwd=workspace,
                env=env,
                text=True,
                capture_output=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode() if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            return False, [f"agent command timed out after {timeout}s"], stdout, stderr
        except OSError as exc:
            return False, [f"failed to run agent command: {exc}"], "", ""

        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        failures: list[str] = []
        if completed.returncode != 0:
            failures.append(f"agent command exited with status {completed.returncode}")
        failures.extend(check_expectations(case, workspace, stdout))

        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            (output_dir / f"{case.id}.stdout.txt").write_text(stdout, encoding="utf-8")
            (output_dir / f"{case.id}.stderr.txt").write_text(stderr, encoding="utf-8")

        return not failures, failures, stdout, stderr


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repository root",
    )
    parser.add_argument("--skill", action="append", help="only run cases for this skill (repeatable)")
    parser.add_argument("--case", action="append", help="only run this case id (repeatable)")
    parser.add_argument("--list", action="store_true", help="list available eval cases")
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="validate case definitions, fixtures, and regexes without running an agent",
    )
    parser.add_argument(
        "--agent-command",
        default=os.environ.get("SKILL_EVAL_AGENT_CMD", DEFAULT_AGENT_COMMAND),
        help=(
            "command used to invoke the agent; '{prompt}' is replaced with the case prompt "
            f"(default: {DEFAULT_AGENT_COMMAND!r}, or $SKILL_EVAL_AGENT_CMD)"
        ),
    )
    parser.add_argument("--timeout", type=float, default=300.0, help="per-case timeout in seconds")
    parser.add_argument("--output-dir", type=Path, help="optional directory to save agent output")
    args = parser.parse_args()
    root = args.root.resolve()

    try:
        cases = load_cases(root)
        errors = validate_cases(cases, root)
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    if args.skill:
        cases = [case for case in cases if case.skill in args.skill]
    if args.case:
        cases = [case for case in cases if case.id in args.case]
    if not cases and (args.skill or args.case):
        print("ERROR: no eval cases matched the requested filters.", file=sys.stderr)
        return 1

    if args.list:
        for case in cases:
            print(f"{case.id} [{case.skill}]")
        return 0
    if args.validate_only:
        print(f"OK: validated {len(cases)} eval case(s).")
        return 0

    failed = 0
    for case in cases:
        passed, failures, stdout, stderr = execute_case(
            case,
            root,
            args.agent_command,
            args.timeout,
            args.output_dir.resolve() if args.output_dir else None,
        )
        if passed:
            print(f"PASS: {case.id} [{case.skill}]")
            continue
        failed += 1
        print(f"FAIL: {case.id} [{case.skill}]")
        for failure in failures:
            print(f"  - {failure}")
        if not stdout.strip():
            print("  - agent stdout was empty")
        if stderr.strip():
            tail = "\n".join(stderr.strip().splitlines()[-10:])
            print(f"  stderr (tail):\n{tail}")

    if failed:
        print(f"{failed} of {len(cases)} eval case(s) failed.", file=sys.stderr)
        return 1
    print(f"All {len(cases)} eval case(s) passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
