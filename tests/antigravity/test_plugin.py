"""Offline contract tests for the wiserkit Antigravity plugin manifest.

Uses the Python standard library only. Enforces the native plugin schema,
repository layout invariants (no root plugin.json/plugin.yaml that would break
Hermes, no hooks.json in v1), skill discoverability, and version sync.
"""

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ANTIGRAVITY_MANIFEST = REPO_ROOT / ".antigravity-plugin" / "plugin.json"
HERMES_MANIFEST = REPO_ROOT / ".hermes-plugin" / "plugin.yaml"
VERSION_CONFIG = REPO_ROOT / ".version-bump.json"
SKILLS_DIR = REPO_ROOT / "skills"

ALLOWED_TOP_LEVEL_FIELDS = {
    "name",
    "displayName",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "logo",
    "suggestedPrompts",
    "disabled",
}

_FRONTMATTER_RE = re.compile(r"^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)")
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def _frontmatter_value(content, key):
    match = _FRONTMATTER_RE.match(content)
    if not match:
        return ""
    for line in match.group(1).splitlines():
        name, separator, value = line.partition(":")
        if separator and name.strip() == key:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value
    return ""


def _hermes_version():
    for line in HERMES_MANIFEST.read_text(encoding="utf-8").splitlines():
        if line.startswith("version:"):
            _, _, raw = line.partition(":")
            return raw.strip().strip("\"'")
    raise AssertionError("Hermes manifest has no top-level version field")


class AntigravityManifestTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(
            ANTIGRAVITY_MANIFEST.is_file(),
            f"missing manifest: {ANTIGRAVITY_MANIFEST}",
        )
        self.manifest = json.loads(ANTIGRAVITY_MANIFEST.read_text(encoding="utf-8"))

    def test_manifest_is_object_with_allowed_fields_only(self):
        self.assertIsInstance(self.manifest, dict)
        unknown = set(self.manifest) - ALLOWED_TOP_LEVEL_FIELDS
        self.assertEqual(
            unknown,
            set(),
            f"unknown top-level fields are silently discarded: {sorted(unknown)}",
        )

    def test_required_metadata_fields(self):
        self.assertEqual(self.manifest.get("name"), "wiserkit")
        for field in ("displayName", "description"):
            value = self.manifest.get(field)
            self.assertIsInstance(value, str, f"{field} must be a string")
            self.assertTrue(value.strip(), f"{field} must be non-empty")

    def test_version_is_semver_and_matches_hermes(self):
        version = self.manifest.get("version")
        self.assertIsInstance(version, str)
        self.assertRegex(version, _SEMVER_RE)
        self.assertEqual(version, _hermes_version())

    def test_suggested_prompts_are_bounded_non_empty_strings(self):
        prompts = self.manifest.get("suggestedPrompts")
        self.assertIsInstance(prompts, list)
        self.assertGreaterEqual(len(prompts), 1)
        self.assertLessEqual(len(prompts), 3)
        for prompt in prompts:
            self.assertIsInstance(prompt, str)
            self.assertTrue(prompt.strip())


class LayoutAndVersionConfigTests(unittest.TestCase):
    def test_no_root_plugin_manifest_collision_or_v1_hooks(self):
        self.assertFalse((REPO_ROOT / "plugin.json").exists())
        self.assertFalse((REPO_ROOT / "plugin.yaml").exists())
        self.assertFalse((REPO_ROOT / "hooks.json").exists())

    def test_skills_tree_is_discoverable_with_frontmatter(self):
        skill_dirs = sorted(
            entry for entry in SKILLS_DIR.iterdir() if (entry / "SKILL.md").is_file()
        )
        skill_names = [entry.name for entry in skill_dirs]
        self.assertIn("auto-fix-git-issue", skill_names)
        for entry in skill_dirs:
            text = (entry / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(
                _frontmatter_value(text, "name").strip(),
                f"{entry.name}/SKILL.md missing frontmatter name",
            )
            self.assertTrue(
                _frontmatter_value(text, "description").strip(),
                f"{entry.name}/SKILL.md missing frontmatter description",
            )

    def test_version_config_tracks_both_manifests(self):
        config = json.loads(VERSION_CONFIG.read_text(encoding="utf-8"))
        self.assertIn(
            {"path": ".hermes-plugin/plugin.yaml", "field": "version"},
            config["files"],
        )
        self.assertIn(
            {"path": ".antigravity-plugin/plugin.json", "field": "version"},
            config["files"],
        )


if __name__ == "__main__":
    unittest.main()
