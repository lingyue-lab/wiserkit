import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _support


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.plugin = _support.load_plugin_module()
        self.ctx = _support.FakeCtx()
        self.plugin.register(self.ctx)

    def test_registers_every_skill_directory(self):
        expected = {
            entry.name
            for entry in _support.SKILLS_DIR.iterdir()
            if (entry / "SKILL.md").is_file()
        }
        self.assertEqual(set(self.ctx.skills), expected)

    def test_skill_paths_are_pathlib_paths(self):
        self.assertTrue(self.ctx.skills)
        for name, path in self.ctx.skills.items():
            self.assertIsInstance(path, Path)
            self.assertEqual(path.name, "SKILL.md")
            self.assertEqual(path.parent.name, name)
            self.assertTrue(path.is_file())

    def test_descriptions_are_non_empty_and_match_frontmatter(self):
        self.assertEqual(set(self.ctx.descriptions), set(self.ctx.skills))
        for name, description in self.ctx.descriptions.items():
            self.assertTrue(description.strip(), f"{name} has a blank description")
            text = self.ctx.skills[name].read_text(encoding="utf-8")
            self.assertEqual(
                description, self.plugin._frontmatter_value(text, "description")
            )

    def test_registers_only_the_declared_hook(self):
        self.assertEqual(list(self.ctx.hooks), ["pre_llm_call"])


class ManifestTests(unittest.TestCase):
    def test_manifest_name_and_hooks(self):
        fields = _support.manifest_fields()
        self.assertEqual(fields["name"], "wiserkit")
        self.assertEqual(fields["provides_hooks"], ["pre_llm_call"])

    def test_manifest_version_is_a_quoted_semver_string(self):
        raw = _support.MANIFEST.read_text(encoding="utf-8")
        version_lines = [
            line for line in raw.splitlines() if line.startswith("version:")
        ]
        self.assertEqual(len(version_lines), 1)
        self.assertRegex(version_lines[0], r'^version:\s*"(\d+\.\d+\.\d+)"$')

    def test_version_config_tracks_the_manifest(self):
        config = json.loads(_support.VERSION_CONFIG.read_text(encoding="utf-8"))
        self.assertIn(
            {"path": ".hermes-plugin/plugin.yaml", "field": "version"},
            config["files"],
        )


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.plugin = _support.load_plugin_module()

    def test_bare_value(self):
        content = "---\nname: demo\ndescription: Bare value\n---\nbody"
        self.assertEqual(
            self.plugin._frontmatter_value(content, "description"),
            "Bare value",
        )

    def test_double_quoted_value(self):
        content = '---\nname: demo\ndescription: "Quoted value."\n---\nbody'
        self.assertEqual(
            self.plugin._frontmatter_value(content, "description"),
            "Quoted value.",
        )

    def test_single_quoted_value(self):
        content = "---\nname: demo\ndescription: 'Quoted value.'\n---\nbody"
        self.assertEqual(
            self.plugin._frontmatter_value(content, "description"),
            "Quoted value.",
        )

    def test_missing_key(self):
        content = "---\nname: demo\n---\nbody"
        self.assertEqual(self.plugin._frontmatter_value(content, "description"), "")

    def test_no_frontmatter(self):
        self.assertEqual(
            self.plugin._frontmatter_value("no frontmatter at all", "description"),
            "",
        )

    def test_crlf_frontmatter(self):
        content = "---\r\nname: demo\r\ndescription: CRLF value\r\n---\r\nbody"
        self.assertEqual(
            self.plugin._frontmatter_value(content, "description"),
            "CRLF value",
        )


class LayoutTests(unittest.TestCase):
    def test_clone_layout_resolves_sibling_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            init = _support.stage_layout(tmp, "clone")
            plugin = _support.load_plugin_module(init)
            ctx = _support.FakeCtx()
            plugin.register(ctx)
            self.assertIn("auto-fix-git-issue", ctx.skills)

    def test_flat_layout_resolves_nested_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            init = _support.stage_layout(tmp, "flat")
            plugin = _support.load_plugin_module(init)
            ctx = _support.FakeCtx()
            plugin.register(ctx)
            self.assertIn("auto-fix-git-issue", ctx.skills)

    def test_missing_skills_raises_loudly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init = root / ".hermes-plugin" / "__init__.py"
            init.parent.mkdir(parents=True)
            shutil.copy(_support.PLUGIN_INIT, init)
            plugin = _support.load_plugin_module(init)
            with self.assertRaisesRegex(RuntimeError, "cannot find the skills"):
                plugin.register(_support.FakeCtx())

    def test_empty_skills_tree_raises_loudly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            init = root / ".hermes-plugin" / "__init__.py"
            init.parent.mkdir(parents=True)
            shutil.copy(_support.PLUGIN_INIT, init)
            plugin = _support.load_plugin_module(init)
            with self.assertRaisesRegex(RuntimeError, "cannot find the skills"):
                plugin.register(_support.FakeCtx())

    def test_blank_description_raises_loudly(self):
        with tempfile.TemporaryDirectory() as tmp:
            init = _support.stage_layout(tmp, "clone", skill_names=("demo",))
            skill_md = Path(tmp) / "skills" / "demo" / "SKILL.md"
            skill_md.write_text("---\nname: demo\n---\n\nBody\n", encoding="utf-8")
            plugin = _support.load_plugin_module(init)
            with self.assertRaisesRegex(RuntimeError, "no frontmatter description"):
                plugin.register(_support.FakeCtx())

    def test_discover_skills_rejects_empty_directory(self):
        plugin = _support.load_plugin_module()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "no skill directories"):
                plugin._discover_skills(tmp)


if __name__ == "__main__":
    unittest.main()
