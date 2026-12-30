#!/usr/bin/env python3
"""Validate every skill in the repository using only the Python standard library."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TRIGGER_RE = re.compile(r"\b(?:use when|use this (?:skill )?when|trigger(?:ed)? when)\b", re.I)
PLACEHOLDER_RE = re.compile(r"\b(?:TODO|FIXME|TBD|PLACEHOLDER)\b")
LOCAL_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
BUNDLED_REF_RE = re.compile(
    r"(?<![\w/])((?:references|scripts|assets)/[A-Za-z0-9][A-Za-z0-9._-]*(?:/[A-Za-z0-9._-]+)*)"
)
MACHINE_PATH_RE = re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\Users\\)")
SECRET_RE = re.compile(r"(?:ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})")
ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "compatibility"}
BUNDLED_DIRS = {"references", "scripts", "assets"}
MAX_LINES = 500


def parse_frontmatter(text: str) -> tuple[dict[str, str], str, list[str]]:
    errors: list[str] = []
    if not text.startswith("---\n"):
        return {}, text, ["missing YAML frontmatter: file must start with '---'"]
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text, ["frontmatter is not closed with a '---' line"]
    raw = text[4:end]
    body = text[end + 5 :]
    fields: dict[str, str] = {}
    lines = raw.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip():
            continue
        if line.startswith((" ", "\t")):
            errors.append(f"frontmatter line {i + 1}: unexpected indented line")
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):(?:\s*(.*))?$", line)
        if not match:
            errors.append(f"frontmatter line {i + 1}: expected 'key: value'")
            continue
        key, value = match.group(1), (match.group(2) or "").strip()
        if key in fields:
            errors.append(f"frontmatter: duplicate key '{key}'")
            continue
        if value in {"|", ">"}:
            block: list[str] = []
            while i < len(lines) and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
                block.append(lines[i].strip())
                i += 1
            fields[key] = ("\n" if value == "|" else " ").join(block).strip()
        else:
            if "\t" in line:
                errors.append(f"frontmatter line {i}: tabs are not allowed")
            if (
                len(value) >= 2
                and value[0] == value[-1]
                and value[0] in {"'", '"'}
            ):
                value = value[1:-1]
            fields[key] = value
    return fields, body, errors


def validate_bundled_file(path: Path, skill_dir: Path) -> list[str]:
    relative = path.relative_to(skill_dir).as_posix()
    label = f"skills/{skill_dir.name}/{relative}"
    errors: list[str] = []

    if path.is_symlink():
        errors.append(f"{label}: symlinks are not allowed in skill folders")
        return errors
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return errors

    placeholder = PLACEHOLDER_RE.search(text)
    if placeholder:
        errors.append(f"{label}: unresolved placeholder '{placeholder.group(0)}'")
    machine_path = MACHINE_PATH_RE.search(text)
    if machine_path:
        errors.append(f"{label}: machine-specific path found: {machine_path.group(0)}")
    secret = SECRET_RE.search(text)
    if secret:
        errors.append(f"{label}: possible secret or token found in bundled file")
    return errors


def validate_skill(skill_dir: Path, root: Path) -> tuple[list[str], list[str]]:
    label = f"skills/{skill_dir.name}/SKILL.md"
    errors: list[str] = []
    warnings: list[str] = []

    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        errors.append(f"{label}: SKILL.md is missing")
        return errors, warnings

    for path in sorted(p for p in skill_dir.rglob("*") if p.is_file() or p.is_symlink()):
        if path == skill_file:
            continue
        relative = path.relative_to(skill_dir)
        if len(relative.parts) < 2 or relative.parts[0] not in BUNDLED_DIRS:
            errors.append(
                f"{label}: bundled file must live under references/, scripts/, or assets/: "
                f"{relative.as_posix()}"
            )
            continue
        errors.extend(validate_bundled_file(path, skill_dir))

    text = skill_file.read_text(encoding="utf-8")
    fields, body, frontmatter_errors = parse_frontmatter(text)
    errors.extend(f"{label}: {error}" for error in frontmatter_errors)

    if not NAME_RE.match(skill_dir.name):
        errors.append(
            f"{label}: folder name must be lowercase alphanumeric words separated by single hyphens"
        )

    unknown = sorted(set(fields) - ALLOWED_KEYS)
    if unknown:
        errors.append(f"{label}: unsupported frontmatter key(s): {', '.join(unknown)}")

    name = fields.get("name", "")
    if not name:
        errors.append(f"{label}: frontmatter 'name' is required")
    else:
        if name != skill_dir.name:
            errors.append(
                f"{label}: frontmatter name '{name}' must match folder name '{skill_dir.name}'"
            )
        if len(name) > 64:
            errors.append(f"{label}: frontmatter 'name' must be 64 characters or fewer")

    description = fields.get("description", "")
    if not description:
        errors.append(f"{label}: frontmatter 'description' is required")
    else:
        if len(description) > 1024:
            errors.append(f"{label}: frontmatter 'description' must be 1024 characters or fewer")
        if not TRIGGER_RE.search(description):
            errors.append(
                f"{label}: description must state when to trigger the skill (for example 'Use when ...')"
            )

    if not body.strip():
        errors.append(f"{label}: skill body is empty")
    else:
        if not re.search(r"(?m)^#{1,6}\s+\S", body):
            errors.append(f"{label}: skill body must contain at least one Markdown heading")
        placeholder = PLACEHOLDER_RE.search(body)
        if placeholder:
            errors.append(f"{label}: unresolved placeholder '{placeholder.group(0)}' in body")
        skill_root = skill_dir.resolve()
        for target in LOCAL_LINK_RE.findall(body):
            target = target.strip()
            if not target or re.match(r"^(?:https?://|mailto:|#)", target):
                continue
            path_part = re.split(r"[?#]", target, maxsplit=1)[0]
            if not path_part:
                continue
            if path_part.startswith(("/", "\\")) or "\\" in path_part:
                errors.append(f"{label}: relative Markdown link is invalid: {target}")
                continue
            resolved = (skill_dir / path_part).resolve()
            if not resolved.is_relative_to(skill_root):
                errors.append(f"{label}: relative Markdown link escapes skill folder: {target}")
            elif not resolved.is_file():
                errors.append(f"{label}: relative Markdown link is broken: {target}")
        for bundled_ref in BUNDLED_REF_RE.findall(body):
            bundled_ref = bundled_ref.rstrip(".,;:)")
            if not (skill_dir / bundled_ref).is_file():
                errors.append(f"{label}: bundled file does not exist: {bundled_ref}")
        machine_path = MACHINE_PATH_RE.search(body)
        if machine_path:
            errors.append(f"{label}: machine-specific path found: {machine_path.group(0)}")
        secret = SECRET_RE.search(body)
        if secret:
            errors.append(f"{label}: possible secret or token found in skill body")
        fence_count = sum(1 for line in body.splitlines() if line.lstrip().startswith("```"))
        if fence_count % 2:
            errors.append(f"{label}: unbalanced fenced code block")

    line_count = len(text.splitlines())
    if line_count > MAX_LINES:
        warnings.append(f"{label}: {line_count} lines exceeds the recommended {MAX_LINES}")

    readme = root / "README.md"
    readme_text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    if f"(skills/{skill_dir.name}/SKILL.md)" not in readme_text:
        errors.append(f"{label}: README.md must link to skills/{skill_dir.name}/SKILL.md")

    changelog = root / "CHANGELOG.md"
    changelog_text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    if f"`{skill_dir.name}`" not in changelog_text:
        errors.append(f"{label}: CHANGELOG.md must mention `{skill_dir.name}`")

    return errors, warnings


def validate_repository(root: Path) -> tuple[list[str], list[str], int]:
    skills_dir = root / "skills"
    errors: list[str] = []
    warnings: list[str] = []
    if not skills_dir.is_dir():
        return [f"{skills_dir}: skills directory is missing"], warnings, 0

    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    if not skill_dirs:
        errors.append(f"{skills_dir}: no skills found")
    for skill_dir in skill_dirs:
        skill_errors, skill_warnings = validate_skill(skill_dir, root)
        errors.extend(skill_errors)
        warnings.extend(skill_warnings)
    return errors, warnings, len(skill_dirs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repository root (defaults to the parent of this script's directory)",
    )
    args = parser.parse_args()
    errors, warnings, count = validate_repository(args.root.resolve())

    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)

    if errors:
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1
    print(f"OK: validated {count} skill(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
