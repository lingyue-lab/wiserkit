#!/usr/bin/env python3
"""Bump the version declared in .version-bump.json across manifests.

Only the Python standard library is used, so the gate works on a bare
checkout. Targets are limited to a single top-level string field in YAML or
JSON manifests, which covers this repository's plugin manifests.
"""

import json
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
CONFIG_PATH = REPO_ROOT / ".version-bump.json"

NEW_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
YAML_FIELD_RE = re.compile(r"^(version[ \t]*:[ \t]*)(.*)$")
NON_STRING_YAML_RE = re.compile(
    r"^(?:[-+]?\d+|[-+]?(?:\d+\.\d*|\.\d+)|true|false|null|~|yes|no|on|off)$",
    re.IGNORECASE,
)
SKIP_DIR_NAMES = {
    ".git",
    ".leap-aide",
    ".pytest_cache",
    "__pycache__",
    "node_modules",
}


class BumpError(Exception):
    """A user-facing failure."""


def fail(message):
    raise BumpError(message)


def load_config():
    if not CONFIG_PATH.is_file():
        fail(f"{CONFIG_PATH} not found")
    try:
        with CONFIG_PATH.open(encoding="utf-8") as handle:
            config = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read {CONFIG_PATH}: {exc}")

    files = config.get("files")
    if not isinstance(files, list) or not files:
        fail(f"{CONFIG_PATH} must declare a non-empty 'files' list")
    for index, entry in enumerate(files):
        if not isinstance(entry, dict):
            fail(f"files[{index}] must be an object")
        if not isinstance(entry.get("path"), str) or not isinstance(
            entry.get("field"), str
        ):
            fail(f"files[{index}] needs string 'path' and 'field'")
    return config


def split_version_value(raw):
    """Split a YAML value into (value, quote, trailing).

    ``raw`` is the text after ``version:`` without its line ending. The
    returned ``trailing`` preserves an inline comment exactly as written.
    """
    if raw.startswith('"'):
        index = 1
        while index < len(raw):
            if raw[index] == "\\":
                index += 2
                continue
            if raw[index] == '"':
                break
            index += 1
        if index >= len(raw):
            fail("unterminated double-quoted version value")
        return raw[1:index], '"', raw[index + 1 :]

    if raw.startswith("'"):
        index = 1
        while index < len(raw):
            if raw[index] == "'":
                if index + 1 < len(raw) and raw[index + 1] == "'":
                    index += 2
                    continue
                break
            index += 1
        if index >= len(raw):
            fail("unterminated single-quoted version value")
        return raw[1:index].replace("''", "'"), "'", raw[index + 1 :]

    comment_at = raw.find(" #")
    if comment_at == -1:
        return raw.strip(), "", ""
    return raw[:comment_at].strip(), "", raw[comment_at:]


def parse_yaml_target(path, field):
    if field != "version":
        fail(f"unsupported field '{field}' in {path}")
    if path.suffix not in {".yaml", ".yml"}:
        fail(f"unsupported manifest format: {path}")

    try:
        with path.open(encoding="utf-8", newline="") as handle:
            text = handle.read()
    except OSError as exc:
        fail(f"cannot read {path}: {exc}")

    matches = []
    for line_number, line in enumerate(text.splitlines(keepends=True), start=1):
        ending = ""
        body = line
        if body.endswith("\r\n"):
            body, ending = body[:-2], "\r\n"
        elif body.endswith("\n") or body.endswith("\r"):
            body, ending = body[:-1], body[-1:]
        match = YAML_FIELD_RE.match(body)
        if match:
            matches.append((line_number, match.group(1), match.group(2), ending))

    if not matches:
        fail(f"{path} has no top-level '{field}:' line")
    if len(matches) > 1:
        fail(f"{path} has {len(matches)} top-level '{field}:' lines; expected one")

    line_number, prefix, raw_value, ending = matches[0]
    value, quote, trailing = split_version_value(raw_value)
    if not quote and (not value or NON_STRING_YAML_RE.match(value)):
        fail(
            f"{path}:{line_number} version {raw_value.strip()!r} is not a YAML "
            "string; quote it (for example version: \"1.0.0\")"
        )
    return {
        "kind": "yaml",
        "path": path,
        "text": text,
        "line_number": line_number,
        "prefix": prefix,
        "value": value,
        "quote": quote,
        "trailing": trailing,
        "ending": ending,
    }


def _scan_json_string(text, start):
    """Return ``(decoded, inner_start, inner_end, next_index)`` for a JSON string."""
    index = start + 1
    length = len(text)
    while index < length:
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == '"':
            decoded = json.loads(text[start : index + 1])
            return decoded, start + 1, index, index + 1
        index += 1
    fail("unterminated JSON string")


def _find_json_top_level_version_spans(text):
    """Return ``(spans, key_count)`` for top-level ``"version"`` keys."""
    spans = []
    key_count = 0
    stack = []
    expecting_key = False
    index = 0
    length = len(text)

    while index < length:
        char = text[index]
        if char in " \t\r\n":
            index += 1
            continue
        if char == "{":
            stack.append("{")
            expecting_key = True
            index += 1
            continue
        if char == "}":
            if stack:
                stack.pop()
            expecting_key = False
            index += 1
            continue
        if char == "[":
            stack.append("[")
            expecting_key = False
            index += 1
            continue
        if char == "]":
            if stack:
                stack.pop()
            expecting_key = False
            index += 1
            continue
        if char == ",":
            expecting_key = bool(stack and stack[-1] == "{")
            index += 1
            continue
        if char == '"':
            is_top_level_key = stack == ["{"] and expecting_key
            decoded, _inner_start, _inner_end, next_index = _scan_json_string(
                text, index
            )
            index = next_index
            if is_top_level_key:
                expecting_key = False
                while index < length and text[index] in " \t\r\n":
                    index += 1
                if index < length and text[index] == ":":
                    index += 1
                    while index < length and text[index] in " \t\r\n":
                        index += 1
                    if decoded == "version":
                        key_count += 1
                        if index < length and text[index] == '"':
                            _val, val_start, val_end, val_next = _scan_json_string(
                                text, index
                            )
                            spans.append((val_start, val_end))
                            index = val_next
            continue
        index += 1

    return spans, key_count


def parse_json_target(path, field):
    if field != "version":
        fail(f"unsupported field '{field}' in {path}")
    if path.suffix != ".json":
        fail(f"unsupported manifest format: {path}")

    try:
        with path.open(encoding="utf-8", newline="") as handle:
            text = handle.read()
    except OSError as exc:
        fail(f"cannot read {path}: {exc}")

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        fail(f"invalid JSON in {path}: {exc}")

    if not isinstance(data, dict):
        fail(f"{path} must contain a top-level JSON object")
    if field not in data:
        fail(f"{path} has no top-level '{field}' key")
    value = data[field]
    if not isinstance(value, str) or not value:
        fail(
            f"{path} '{field}' {value!r} is not a non-empty JSON string; "
            'quote it (for example "version": "1.0.0")'
        )

    spans, key_count = _find_json_top_level_version_spans(text)
    if key_count != 1:
        fail(
            f"{path} has {key_count} top-level '{field}' keys; expected one"
        )
    if len(spans) != 1:
        fail(
            f"{path} has {len(spans)} top-level '{field}' string entries; "
            "expected one"
        )
    start, end = spans[0]
    return {
        "kind": "json",
        "path": path,
        "text": text,
        "start": start,
        "end": end,
        "value": value,
    }


def read_targets(config):
    targets = []
    for entry in config["files"]:
        path = REPO_ROOT / entry["path"]
        if not path.is_file():
            fail(f"declared manifest is missing: {entry['path']}")
        if path.suffix in {".yaml", ".yml"}:
            targets.append(parse_yaml_target(path, entry["field"]))
        elif path.suffix == ".json":
            targets.append(parse_json_target(path, entry["field"]))
        else:
            fail(f"unsupported manifest format: {path}")
    return targets


def render_bumped_text(target, new_version):
    if target["kind"] == "json":
        text = target["text"]
        return f'{text[:target["start"]]}{new_version}{text[target["end"]:]}'
    body = f'{target["quote"]}{new_version}{target["quote"]}'
    new_line = f'{target["prefix"]}{body}{target["trailing"]}{target["ending"]}'
    lines = target["text"].splitlines(keepends=True)
    lines[target["line_number"] - 1] = new_line
    return "".join(lines)


def atomic_write(path, text):
    mode = path.stat().st_mode
    descriptor, temporary = tempfile.mkstemp(
        dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def check_targets(targets):
    versions = []
    has_error = False
    for target in targets:
        relative = target["path"].relative_to(REPO_ROOT)
        print(f"  {str(relative) + ' (version)':<45}  {target['value']}")
        versions.append(target["value"])

    if not versions:
        print("No declared manifests.", file=sys.stderr)
        return False

    if len(set(versions)) > 1:
        has_error = True
        print("", file=sys.stderr)
        print("DRIFT DETECTED — versions are not in sync:", file=sys.stderr)
        for version, count in Counter(versions).most_common():
            print(f"  {version} ({count} files)", file=sys.stderr)
    else:
        print("")
        print(f"All declared files are in sync at {versions[0]}")
    return not has_error


def excluded_sets(config):
    excluded_names = set()
    excluded_dirs = set()
    excluded_paths = set()
    for entry in config.get("audit", {}).get("exclude", []):
        if not isinstance(entry, str):
            continue
        normalized = entry.strip()
        if not normalized:
            continue
        if normalized.endswith("/"):
            excluded_dirs.add(normalized.rstrip("/"))
        elif "/" in normalized:
            excluded_paths.add(normalized)
        else:
            excluded_names.add(normalized)
    return excluded_names, excluded_dirs, excluded_paths


def audit(config, targets, exit_on_findings=True, current_version=None):
    if current_version is None:
        versions = [target["value"] for target in targets]
        if not versions:
            fail("cannot audit without a declared version")
        current_version = Counter(versions).most_common(1)[0][0]
    print("")
    print(f"Audit: scanning repo for version string '{current_version}'...")
    print("")

    excluded_names, excluded_dirs, excluded_paths = excluded_sets(config)
    declared = {
        str(target["path"].relative_to(REPO_ROOT)) for target in targets
    }
    version_pattern = re.compile(
        r"(?<![0-9.])" + re.escape(current_version) + r"(?![0-9])"
    )

    findings = 0
    for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
        relative_dir = os.path.relpath(dirpath, REPO_ROOT)
        if relative_dir == ".":
            relative_dir = ""
        dirnames[:] = sorted(
            name
            for name in dirnames
            if name not in SKIP_DIR_NAMES
            and not name.startswith(".migrate-")
            and name not in excluded_dirs
            and os.path.normpath(os.path.join(relative_dir, name))
            not in excluded_dirs
        )
        for filename in sorted(filenames):
            relative = (
                os.path.normpath(os.path.join(relative_dir, filename))
                if relative_dir
                else filename
            )
            if filename in excluded_names or relative in excluded_paths:
                continue
            if relative in declared:
                continue
            full_path = Path(dirpath) / filename
            try:
                data = full_path.read_bytes()
            except OSError:
                continue
            if b"\x00" in data:
                continue
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            for line_number, line in enumerate(text.splitlines(), start=1):
                if version_pattern.search(line):
                    findings += 1
                    print(f"  {relative}:{line_number}: {line.strip()}")
                    break

    if findings:
        print("")
        print(
            "Undeclared files contain the version string. If they should be "
            "bumped, add them to .version-bump.json; if they are historical or "
            "fixture data, add them to audit.exclude."
        )
        if exit_on_findings:
            return False
    else:
        print("No undeclared files contain the version string. All clear.")
    return True


def command_check(config):
    targets = read_targets(config)
    return 0 if check_targets(targets) else 1


def command_audit(config):
    targets = read_targets(config)
    in_sync = check_targets(targets)
    clean = audit(config, targets)
    return 0 if (in_sync and clean) else 1


def command_bump(config, new_version):
    if not NEW_VERSION_RE.match(new_version):
        fail(f"'{new_version}' does not look like a version (expected X.Y.Z)")

    targets = read_targets(config)
    updates = [
        (target, render_bumped_text(target, new_version)) for target in targets
    ]

    print(f"Bumping all declared files to {new_version}...")
    print("")
    written = []
    try:
        for target, new_text in updates:
            atomic_write(target["path"], new_text)
            written.append(target)
            relative = target["path"].relative_to(REPO_ROOT)
            print(f"  {relative}  {target['value']} -> {new_version}")
    except BaseException:
        for target in written:
            try:
                atomic_write(target["path"], target["text"])
            except OSError as exc:
                print(
                    f"error: could not restore {target['path']}: {exc}",
                    file=sys.stderr,
                )
        raise

    print("")
    audit(
        config,
        [target for target, _text in updates],
        exit_on_findings=False,
        current_version=new_version,
    )
    return 0


def usage():
    print("Usage: bump-version.py <new-version> | --check | --audit | --help")
    print("")
    print("  <new-version>  Bump all declared files to the given version")
    print("  --check        Show current versions and detect drift")
    print("  --audit        Check plus scan the repo for undeclared version strings")
    print("  --help         Show this help")


def main(argv):
    if not argv or argv[0] in {"--help", "-h"}:
        usage()
        return 0
    if argv[0] in {"--check", "--audit"}:
        config = load_config()
        if argv[0] == "--check":
            return command_check(config)
        return command_audit(config)
    if argv[0].startswith("--"):
        print(f"error: unknown flag '{argv[0]}'", file=sys.stderr)
        usage()
        return 2
    if len(argv) != 1:
        print("error: expected exactly one new version", file=sys.stderr)
        usage()
        return 2
    config = load_config()
    return command_bump(config, argv[0])


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BumpError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
